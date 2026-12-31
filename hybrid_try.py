"""Merge meaning and keyword search, and score it: python hybrid_try.py 1.0   (the keyword weight)"""

import sys
import tomllib

from ingest import ROOT, connect, load_model
from keyword_try import keyword_search
from score import TOP, rank, usable_titles
from search import search


def merge(meaning, keywords, keyword_weight, k=60):
    """Reciprocal rank fusion: each list gives a chunk 1 / (k + its rank), and the points are added up."""
    points = {}
    for results, weight in ((meaning, 1), (keywords, keyword_weight)):
        for place, chunk in enumerate(results, start=1):
            points[chunk] = points.get(chunk, 0) + weight / (k + place)
    return sorted(points, key=points.get, reverse=True)


if __name__ == "__main__":
    weight = float(sys.argv[1])
    db, model = connect(), load_model()
    before = after = total = 0
    for question in tomllib.loads((ROOT / "questions.toml").read_text())["question"]:
        if question["type"] == "unanswerable":
            continue
        meaning = [(title, body) for _, _, title, body in search(db, model, question["ask"], top=50)]
        keywords = [(title, body) for _, title, body in keyword_search(db, question["ask"], top=50)]
        old = rank(question, usable_titles(question, meaning)) or 999
        new = rank(question, usable_titles(question, merge(meaning, keywords, weight))) or 999
        total += 1
        before += old <= TOP
        after += new <= TOP
        if (old <= TOP) != (new <= TOP):
            print("FIXED " if new <= TOP else "BROKEN", f"rank {old} -> {new}".ljust(16), question["ask"])
    print(f"\nCurrent search: {before} of {total}.  Merged, keyword weight {weight}: {after} of {total}.")
