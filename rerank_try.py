"""Re-sort the top search results with a reranker, and score it: python rerank_try.py 10   (how many to re-sort)"""

import sys
import time
import tomllib

from sentence_transformers import CrossEncoder

from ingest import ROOT, connect, load_model
from score import TOP, rank, usable_titles
from search import search

RERANKER = "BAAI/bge-reranker-base"


def rerank(reranker, question, chunks):
    """Sort (title, body) chunks by how well each one answers the question."""
    scores = reranker.predict([(question, title + "\n" + body) for title, body in chunks])
    return [chunk for _, chunk in sorted(zip(scores, chunks), key=lambda pair: -pair[0])]


if __name__ == "__main__":
    depth = int(sys.argv[1])
    db, model = connect(), load_model()
    reranker = CrossEncoder(RERANKER, device="cpu", max_length=512)
    before = after = total = seconds = 0
    for question in tomllib.loads((ROOT / "questions.toml").read_text())["question"]:
        if question["type"] == "unanswerable":
            continue
        chunks = [(title, body) for _, _, title, body in search(db, model, question["ask"], top=depth)]
        start = time.time()
        reranked = rerank(reranker, question["ask"], chunks)
        seconds += time.time() - start
        old = rank(question, usable_titles(question, chunks)) or 999
        new = rank(question, usable_titles(question, reranked)) or 999
        total += 1
        before += old <= TOP
        after += new <= TOP
        if (old <= TOP) != (new <= TOP):
            print("FIXED " if new <= TOP else "BROKEN", f"rank {old} -> {new}".ljust(16), question["ask"], flush=True)
    print(f"\nCurrent search: {before} of {total}.  Top {depth} reranked: {after} of {total}.  {seconds / total:.1f} seconds per question.")
