import argparse
import csv
import hashlib
import json
import logging
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from dateutil import tz
from bs4 import BeautifulSoup
from docx import Document

try:
    from pypdf import PdfReader
except Exception:  # keep Week 1 resilient
    PdfReader = None


LOCAL_TZ = tz.gettz("America/Los_Angeles")


@dataclass
class IngestResult:
    source_file: str
    doc_id: str
    mime_type: str
    file_size_bytes: int
    pages: Optional[int]
    chars_extracted: int
    parse_status: str  # success|failed
    parse_warnings: List[str]
    error: str


def setup_logging(log_path: Path) -> logging.Logger:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("ingestion")
    logger.setLevel(logging.INFO)

    # Avoid duplicate handlers if re-run in same session
    if not logger.handlers:
        fmt = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
        fh = logging.FileHandler(log_path, encoding="utf-8")
        fh.setFormatter(fmt)
        sh = logging.StreamHandler()
        sh.setFormatter(fmt)
        logger.addHandler(fh)
        logger.addHandler(sh)

    return logger


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()


def guess_mime_type(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in [".pdf"]:
        return "application/pdf"
    if ext in [".txt", ".md"]:
        return "text/plain"
    if ext in [".docx"]:
        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    if ext in [".html", ".htm"]:
        return "text/html"
    if ext in [".json"]:
        return "application/json"
    return "application/octet-stream"


def now_iso_local() -> str:
    return datetime.now(tz=LOCAL_TZ).isoformat(timespec="seconds")


def extract_text_pdf(path: Path) -> Tuple[str, Optional[int], List[str]]:
    warnings: List[str] = []
    if PdfReader is None:
        raise RuntimeError("pypdf import failed; PdfReader not available.")

    reader = PdfReader(str(path))
    pages = len(reader.pages)
    parts: List[str] = []

    low_text_pages = 0
    for i, page in enumerate(reader.pages):
        try:
            txt = page.extract_text() or ""
        except Exception:
            txt = ""
        if len(txt.strip()) < 40:
            low_text_pages += 1
        parts.append(txt)

    if pages > 0 and (low_text_pages / pages) >= 0.6:
        warnings.append("scanned_pdf_possible_low_text")
    return "\n".join(parts), pages, warnings


def extract_text_text(path: Path) -> Tuple[str, Optional[int], List[str]]:
    warnings: List[str] = []
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        text = path.read_text(encoding="cp1252", errors="replace")
        warnings.append("encoding_fallback_cp1252")
    return text, None, warnings


def extract_text_html(path: Path) -> Tuple[str, Optional[int], List[str]]:
    warnings: List[str] = []
    raw = path.read_bytes()
    soup = BeautifulSoup(raw, "html.parser")

    # Remove scripts/styles for cleaner text
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    text = soup.get_text(separator="\n")
    # basic cleanup
    text = "\n".join([line.strip() for line in text.splitlines() if line.strip()])
    return text, None, warnings

def extract_text_docx(path: Path):
    warnings = []
    doc = Document(str(path))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    text = "\n".join(paragraphs)

    if len(text.strip()) < 50:
        warnings.append("low_text_extracted_docx")

    return text, None, warnings

def title_guess_from_text(text: str, fallback: str) -> str:
    # naive Week 1 heuristic: first non-empty line up to 120 chars
    for line in text.splitlines():
        line = line.strip()
        if line and len(line) <= 120:
            return line
    return fallback


def ingest_one(path: Path, out_dir: Path, logger: logging.Logger) -> IngestResult:
    start = datetime.now(tz=LOCAL_TZ)
    doc_id = sha256_file(path)
    size = path.stat().st_size
    mime = guess_mime_type(path)

    warnings: List[str] = []
    pages: Optional[int] = None
    text = ""
    error = ""
    status = "success"

    try:
        if mime == "application/pdf":
            text, pages, w = extract_text_pdf(path)
            warnings.extend(w)
        elif mime == "text/html":
            text, pages, w = extract_text_html(path)
            warnings.extend(w)
        elif mime == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            text, pages, w = extract_text_docx(path)
            warnings.extend(w)
        else:
            warnings.append("unsupported_mime_fallback_text_attempt")
            text, pages, w = extract_text_text(path)
            warnings.extend(w)

        if len(text.strip()) == 0:
            warnings.append("no_text_extracted")

        record: Dict[str, Any] = {
            "doc_id": doc_id,
            "source_file": path.name,
            "ingested_at": now_iso_local(),
            "mime_type": mime,
            "file_size_bytes": size,
            "text": text,
            "pages": pages if pages is not None else None,
            "parse_warnings": warnings,
            "metadata": {
                "title_guess": title_guess_from_text(text, path.stem),
                "org_guess": "Not provided",
                "effective_date_guess": "Not provided",
                "confidentiality_guess": "Not provided",
            },
        }

        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"{doc_id.replace(':', '_')}.json"
        with out_path.open("w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)

        dur = (datetime.now(tz=LOCAL_TZ) - start).total_seconds()
        logger.info(
            f"INGEST success | file={path.name} | mime={mime} | bytes={size} | pages={pages} | chars={len(text)} | sec={dur:.2f} | warnings={warnings}"
        )

        return IngestResult(
            source_file=path.name,
            doc_id=doc_id,
            mime_type=mime,
            file_size_bytes=size,
            pages=pages,
            chars_extracted=len(text),
            parse_status="success",
            parse_warnings=warnings,
            error="",
        )

    except Exception as ex:
        status = "failed"
        error = f"{type(ex).__name__}: {ex}"
        dur = (datetime.now(tz=LOCAL_TZ) - start).total_seconds()
        logger.error(
            f"INGEST failed | file={path.name} | mime={mime} | bytes={size} | sec={dur:.2f} | error={error}",
            exc_info=True,
        )
        return IngestResult(
            source_file=path.name,
            doc_id=doc_id,
            mime_type=mime,
            file_size_bytes=size,
            pages=None,
            chars_extracted=0,
            parse_status=status,
            parse_warnings=warnings,
            error=error,
        )

    except Exception as ex:
        status = "failed"
        error = f"{type(ex).__name__}: {ex}"
        dur = (datetime.now(tz=LOCAL_TZ) - start).total_seconds()
        logger.error(
            f"INGEST failed | file={path.name} | mime={mime} | bytes={size} | sec={dur:.2f} | error={error}",
            exc_info=True,
        )
        return IngestResult(
            source_file=path.name,
            doc_id=doc_id,
            mime_type=mime,
            file_size_bytes=size,
            pages=None,
            chars_extracted=0,
            parse_status=status,
            parse_warnings=warnings,
            error=error,
        )


def write_manifest(manifest_path: Path, results: List[IngestResult]) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with manifest_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "source_file",
                "doc_id",
                "mime_type",
                "file_size_bytes",
                "pages",
                "chars_extracted",
                "parse_status",
                "parse_warnings",
                "error",
            ]
        )
        for r in results:
            w.writerow(
                [
                    r.source_file,
                    r.doc_id,
                    r.mime_type,
                    r.file_size_bytes,
                    r.pages if r.pages is not None else "",
                    r.chars_extracted,
                    r.parse_status,
                    "|".join(r.parse_warnings),
                    r.error,
                ]
            )


def main() -> int:
    parser = argparse.ArgumentParser(description="Week 1 ingestion pipeline")
    parser.add_argument("--in_dir", default="data/raw", help="Input directory")
    parser.add_argument("--out_dir", default="data/processed", help="Output directory")
    parser.add_argument("--manifest", default="data/processed/MANIFEST.csv", help="Manifest path")
    parser.add_argument("--log", default="logs/ingestion.log", help="Log file path")
    args = parser.parse_args()

    in_dir = Path(args.in_dir)
    out_dir = Path(args.out_dir)
    manifest_path = Path(args.manifest)
    log_path = Path(args.log)

    logger = setup_logging(log_path)

    if not in_dir.exists():
        logger.error(f"Input dir does not exist: {in_dir.resolve()}")
        return 2

    files = [p for p in in_dir.rglob("*") if p.is_file()]
    logger.info(f"RUN start | in_dir={in_dir.resolve()} | files={len(files)}")

    results: List[IngestResult] = []
    ok = 0
    fail = 0

    for path in files:
        res = ingest_one(path, out_dir, logger)
        results.append(res)
        if res.parse_status == "success":
            ok += 1
        else:
            fail += 1

    write_manifest(manifest_path, results)
    logger.info(f"RUN end | success={ok} | failed={fail} | manifest={manifest_path.resolve()}")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())


