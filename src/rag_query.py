import argparse
import csv
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List
import chromadb
from openai import OpenAI


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def write_retrieval_log(log_path: Path, row: Dict[str, Any]) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    file_exists = log_path.exists()

    fieldnames = [
        "timestamp",
        "query",
        "top_k",
        "result_rank",
        "distance",
        "doc_id",
        "source_file",
        "title_guess",
        "chunk_index",
        "chunk_id",
    ]

    with log_path.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            w.writeheader()
        w.writerow(row)


def format_sources(results: Dict[str, Any], max_snippet_chars: int = 300) -> List[Dict[str, Any]]:
    # Chroma returns lists inside lists
    ids = results.get("ids", [[]])[0]
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    dists = results.get("distances", [[]])[0]

    out = []
    for rank, (cid, doc, meta, dist) in enumerate(zip(ids, docs, metas, dists), start=1):
        snippet = (doc or "").strip().replace("\n", " ")
        if len(snippet) > max_snippet_chars:
            snippet = snippet[:max_snippet_chars] + "..."
        out.append(
            {
                "rank": rank,
                "chunk_id": cid,
                "distance": dist,
                "doc_id": meta.get("doc_id", "Not provided") if meta else "Not provided",
                "source_file": meta.get("source_file", "Not provided") if meta else "Not provided",
                "title_guess": meta.get("title_guess", "Not provided") if meta else "Not provided",
                "chunk_index": meta.get("chunk_index", "Not provided") if meta else "Not provided",
                "snippet": snippet,
            }
        )
    return out

def get_bias_score(meta: dict, query: str) -> float:
    bias = 0.0

    authority = (meta.get("authority_level") or "").lower()
    doc_type = (meta.get("doc_type") or "").lower()
    jurisdiction = (meta.get("jurisdiction") or "").lower()

    # Stronger source preference
    if authority == "regulatory":
        bias -= 0.12
    elif authority == "primary":
        bias -= 0.10
    elif authority == "analytical":
        bias -= 0.04
    elif authority == "commentary":
        bias += 0.08

    # Document type preference
    if doc_type == "framework":
        bias -= 0.06
    elif doc_type == "regulation":
        bias -= 0.06
    elif doc_type == "implementation_guide":
        bias -= 0.03
    elif doc_type == "certification_guide":
        bias += 0.05
    elif doc_type == "blog":
        bias += 0.10

    # Jurisdiction preference
    query_lower = query.lower()
    if "eu ai act" in query_lower or "european union" in query_lower or "human oversight" in query_lower:
        if jurisdiction == "eu":
            bias -= 0.08
        elif jurisdiction not in ("eu", "global"):
            bias += 0.05

    if "nist" in query_lower or "ai rmf" in query_lower:
        if jurisdiction == "us":
            bias -= 0.05

    return bias


def rerank_sources(sources: list[dict], query: str, max_per_file: int = 2) -> list[dict]:
    rescored = []

    for s in sources:
        meta = {
            "authority_level": s.get("authority_level", "unknown"),
            "doc_type": s.get("doc_type", "unknown"),
            "jurisdiction": s.get("jurisdiction", "unknown"),
        }

        base_distance = s["distance"]
        bias = get_bias_score(meta, query)
        final_score = base_distance + bias

        s["bias"] = bias
        s["final_score"] = final_score
        rescored.append(s)

    rescored.sort(key=lambda x: x["final_score"])

    # simple diversity control
    file_counts = {}
    diversified = []

    for s in rescored:
        file_name = s["source_file"]
        count = file_counts.get(file_name, 0)

        if count < max_per_file:
            diversified.append(s)
            file_counts[file_name] = count + 1

    # reassign display ranks
    for i, s in enumerate(diversified, start=1):
        s["rank"] = i

    return diversified


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--chroma_dir", default="data/chroma", help="Chroma persistence directory")
    parser.add_argument("--collection", default="aims_docs", help="Chroma collection name")
    parser.add_argument("--authority_level", default=None, help="Filter by authority level")
    parser.add_argument("--doc_type", default=None, help="Filter by document type")
    parser.add_argument("--jurisdiction", default=None, help="Filter by jurisdiction")
    parser.add_argument("--query", required=True, help="User query")
    parser.add_argument("--top_k", type=int, default=15, help="Top K retrieval")
    parser.add_argument("--retrieve_only", action="store_true", help="Only retrieve sources, do not generate answer")
    parser.add_argument("--model", default="gpt-4o-mini", help="LLM model for answering")
    parser.add_argument("--log", default="logs/retrieval_log.csv", help="Retrieval log CSV path")
    args = parser.parse_args()

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set in environment.")

    chroma = chromadb.PersistentClient(path=str(Path(args.chroma_dir)))
    collection = chroma.get_collection(name=args.collection)

    client = OpenAI()

    # Create query embedding using the same embedding model used for indexing
    q = client.embeddings.create(
        model="text-embedding-3-small",
        input=[args.query],
    )
    query_embedding = q.data[0].embedding

    # Query Chroma using explicit query embeddings
    where_clauses = []

    if args.authority_level:
        where_clauses.append({"authority_level": args.authority_level})

    if args.doc_type:
        where_clauses.append({"doc_type": args.doc_type})

    if args.jurisdiction:
        where_clauses.append({"jurisdiction": args.jurisdiction})

    where_filter = None
    if len(where_clauses) == 1:
        where_filter = where_clauses[0]
    elif len(where_clauses) > 1:
        where_filter = {"$and": where_clauses}

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=args.top_k,
        where=where_filter,
        include=["documents", "metadatas", "distances"]
    )

    # Format retrieved results
    sources = format_sources(results)
    sources = rerank_sources(sources, args.query)
    sources = sources[:args.top_k]

    # Log retrieval results
    for s in sources:
        write_retrieval_log(
            Path(args.log),
            {
                "timestamp": now_iso(),
                "query": args.query,
                "top_k": args.top_k,
                "result_rank": s["rank"],
                "distance": s["distance"],
                "doc_id": s["doc_id"],
                "source_file": s["source_file"],
                "title_guess": s["title_guess"],
                "chunk_index": s["chunk_index"],
                "chunk_id": s["chunk_id"],
            },
        )

    print("\nSOURCES (top-k):")
    for s in sources:
        print(f"\n[{s['rank']}] doc_id={s['doc_id']} | file={s['source_file']} | chunk={s['chunk_index']} | distance={s['distance']}")
        print(f"     title={s['title_guess']}")
        print(f"     snippet={s['snippet']}")

    if args.retrieve_only:
        print("\nRETRIEVE-ONLY mode: no answer generated.")
        return 0

    # Build grounded answer prompt
    context_blocks = []
    for s in sources:
        context_blocks.append(
            f"SOURCE {s['rank']} | doc_id={s['doc_id']} | file={s['source_file']} | chunk={s['chunk_index']}\n{s['snippet']}"
        )
    context = "\n\n".join(context_blocks)

    system = (
        "You are an AI governance assistant. Answer using only the provided sources. "
        "If the answer is not supported by the sources, say 'Not supported by provided sources.' "
        "Cite sources by SOURCE number in square brackets, like [1] or [2]. "
        "Do not guess."
    )

    user = f"Question: {args.query}\n\nSources:\n{context}\n\nAnswer:"

    resp = client.chat.completions.create(
        model=args.model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0.2,
    )

    answer = resp.choices[0].message.content.strip()
    print("\nANSWER:")
    print(answer)
    return 0

    print(
        f"     authority={s.get('authority_level')} | "
        f"doc_type={s.get('doc_type')} | "
        f"jurisdiction={s.get('jurisdiction')} | "
        f"distance={s['distance']:.4f} | "
        f"bias={s.get('bias', 0):.4f} | "
        f"final_score={s.get('final_score', s['distance']):.4f}"
    )

if __name__ == "__main__":
    raise SystemExit(main())