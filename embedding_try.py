"""Score another embedding model without touching the database: python embedding_try.py BAAI/bge-base-en-v1.5"""

import sys
import tomllib

from sentence_transformers import SentenceTransformer

from countries import countries_in
from ingest import ROOT, connect
from score import TOP, rank, usable_titles

if __name__ == "__main__":
    model = SentenceTransformer(sys.argv[1], device="cpu")
    chunks = connect().execute("SELECT title, body, countries FROM page_chunks ORDER BY id").fetchall()
    vectors = model.encode([title + "\n" + body for title, body, _ in chunks], normalize_embeddings=True)
    hits = []
    for question in tomllib.loads((ROOT / "questions.toml").read_text())["question"]:
        if question["type"] == "unanswerable":
            continue
        wanted = countries_in(question["ask"])
        scores = vectors @ model.encode(question["ask"], normalize_embeddings=True)
        results = [chunks[i] for i in scores.argsort()[::-1] if not wanted or not chunks[i][2] or wanted & set(chunks[i][2])]
        hits.append(rank(question, usable_titles(question, [(title, body) for title, body, _ in results])) <= TOP)
    print(f"{sys.argv[1]}: {sum(hits)} of {len(hits)} found in the top {TOP}")
