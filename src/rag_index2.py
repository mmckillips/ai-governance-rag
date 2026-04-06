import argparse
import json
import logging
import os
import csv
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple
#from sentence_transformers import SentenceTransformer

import chromadb
import tiktoken
from openai import OpenAI

LOCAL_TZ = "America/Los_Angeles"


def setup_logger() -> logging.Logger:
    logger = logging.getLogger("rag_index")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        h = logging.StreamHandler()
        h.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
        logger.addHandler(h)
    return logger

def strip_leading_metadata_block(text: str) -> str:
    lines = [line.strip() for line in text.splitlines()]

    cleaned = []
    skipping = True

    for line in lines:
        if skipping:
            # Skip empty lines
            if not line:
                continue

# Skip obvious title/byline/category lines
            lower = line.lower()
            if (
                lower.startswith("by ")
                or " permalink" in lower
                or " comments" in lower
                or " share" in lower
                or "intermediate" in lower
                or "artificial intelligence" in lower
                or "best practices" in lower
            ):
                continue

# Once we hit a real content line, stop skipping
            skipping = False

        cleaned.append(line)

    return "\n".join(cleaned)

def clean_article_boilerplate(text: str) -> str:
    boilerplate_phrases = [
        " Permalink ",
        " Comments ",
        " Share ",
        "Intermediate (200)",
        "Best Practices",
        "Generative AI",
        "Artificial Intelligence,",
    ]

    cleaned = text
    for phrase in boilerplate_phrases:
        cleaned = cleaned.replace(phrase, " ")

    return " ".join(cleaned.split())

def chunk_text(text: str, max_tokens: int, overlap_tokens: int, model: str = "gpt-4o-mini") -> List[str]:
    enc = tiktoken.encoding_for_model(model)
    tokens = enc.encode(text)

    chunks: List[str] = []
    start = 0
    n = len(tokens)

    while start < n:
        end = min(start + max_tokens, n)
        chunk_tokens = tokens[start:end]
        chunk = enc.decode(chunk_tokens).strip()
        if chunk:
            chunks.append(chunk)
        if end == n:
            break
        start = max(0, end - overlap_tokens)

    return chunks

def load_source_metadata(metadata_csv: Path) -> Dict[str, Dict[str, str]]:
    if not metadata_csv.exists():
        return {}

    metadata_map: Dict[str, Dict[str, str]] = {}

    with metadata_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            source_file = (row.get("source_file") or "").strip()
            if not source_file:
                continue

            metadata_map[source_file] = {
                "authority_level": (row.get("authority_level") or "unknown").strip(),
                "doc_type": (row.get("doc_type") or "unknown").strip(),
                "jurisdiction": (row.get("jurisdiction") or "unknown").strip(),
                "topic_focus": (row.get("topic_focus") or "").strip(),
            }

    return metadata_map

def load_processed_docs(processed_dir: Path) -> List[Dict]:
    docs = []
    for p in processed_dir.glob("*.json"):
        if p.name.lower() == "manifest.csv":
            continue
        with p.open("r", encoding="utf-8") as f:
            docs.append(json.load(f))
    return docs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--processed_dir", default="data/processed", help="Directory with processed JSON docs")
    parser.add_argument("--chroma_dir", default="data/chroma", help="Chroma persistence directory")
    parser.add_argument("--metadata-csv", default="data/source_metadata.csv", help="CSV file with source metadata")
    parser.add_argument("--collection", default="aims_docs", help="Chroma collection name")
    parser.add_argument("--max_tokens", type=int, default=500, help="Chunk size in tokens")
    parser.add_argument("--overlap_tokens", type=int, default=75, help="Chunk overlap in tokens")
    parser.add_argument("--embed_model", default="text-embedding-3-small", help="OpenAI embedding model")
    args = parser.parse_args()

    logger = setup_logger()

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set in environment.")

    client = OpenAI()

    processed_dir = Path(args.processed_dir)
    metadata_csv = Path(args.metadata_csv)
    source_metadata = load_source_metadata(metadata_csv)
    logger.info(f"Loaded source metadata rows: {len(source_metadata)} from {metadata_csv.resolve()}")
    chroma_dir = Path(args.chroma_dir)
    chroma_dir.mkdir(parents=True, exist_ok=True)

    raw_docs = load_processed_docs(processed_dir)
    logger.info(f"Loaded processed docs: {len(raw_docs)} from {processed_dir.resolve()}")

    # Chroma persistent client
    chroma = chromadb.PersistentClient(path=str(chroma_dir))
    collection = chroma.get_or_create_collection(name=args.collection, metadata={"source": "ai-aims"})

    ids: List[str] = []
    metadatas: List[Dict] = []
    documents: List[str] = []

    for d in raw_docs:
        doc_id = d.get("doc_id", "unknown")
        source_file = d.get("source_file", "unknown")
        text = d.get("text", "") or ""
        text = clean_article_boilerplate(text)
        title_guess = (d.get("metadata") or {}).get("title_guess", source_file)

        chunks = chunk_text(text, max_tokens=args.max_tokens, overlap_tokens=args.overlap_tokens)
        for i, ch in enumerate(chunks):
            chunk_id = f"{doc_id}::chunk::{i}"
            ids.append(chunk_id)
            documents.append(ch)
            source_meta = source_metadata.get(source_file, {})

            metadatas.append(
                {
                    "doc_id": doc_id,
                    "source_file": source_file,
                    "title_guess": title_guess,
                    "chunk_index": i,
                    "ingested_at": d.get("ingested_at", "Not provided"),
                    "authority_level": source_meta.get("authority_level", "unknown"),
                    "doc_type": source_meta.get("doc_type", "unknown"),
                    "jurisdiction": source_meta.get("jurisdiction", "unknown"),
                    "topic_focus": source_meta.get("topic_focus", ""),
            }
        )
    if source_file not in source_metadata:
        logger.warning(f"No metadata found for source_file={source_file}")

    logger.info(f"Prepared chunks: {len(ids)}")

    # Embed in batches via OpenAI
    import time
    from openai import RateLimitError
    batch_size = 96
    vectors: List[List[float]] = []
    for i in range(0, len(documents), batch_size):
        batch = documents[i : i + batch_size]
        while True:
            try:
                resp = client.embeddings.create(model=args.embed_model, input=batch)
                break
            except RateLimitError:
                print("Rate limit hit, waiting 2 seconds...")
                time.sleep(2)
        vectors.extend([item.embedding for item in resp.data])
        logger.info(f"Embedded {min(i+batch_size, len(documents))}/{len(documents)}")

    # Local embeddings using SentenceTransformers
    #from sentence_transformers import SentenceTransformer

    #logger.info("Generating embeddings locally using SentenceTransformers...")

    #model = SentenceTransformer("all-MiniLM-L6-v2")

    #vectors = model.encode(
    #    documents,
    #    batch_size=32,
    #    show_progress_bar=True
    #).tolist()

    logger.info(f"ids count: {len(ids)}")
    logger.info(f"documents count: {len(documents)}")
    logger.info(f"metadatas count: {len(metadatas)}")
    logger.info(f"embeddings count: {len(vectors)}")
    logger.info(f"Generated embeddings for {len(vectors)} chunks")

    # Upsert
    collection.upsert(ids=ids, embeddings=vectors, documents=documents, metadatas=metadatas)

    logger.info(
        f"Index complete | collection={args.collection} | chunks={len(ids)} | chroma_dir={chroma_dir.resolve()} | time={datetime.now().isoformat(timespec='seconds')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())