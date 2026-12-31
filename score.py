"""Score search: how often is the right chunk in the top 5?

python score.py                         the practice questions
python score.py questions_final.toml    the final exam, only once at the end
"""

import sys
import tomllib
from collections import defaultdict

from ingest import ROOT, connect, load_model
from search import search

TOP = 5
DEPTH = 50  # how far down to look, to show how close a miss was


def found(question, titles):
    if question["type"] == "multi-page":
        return all(source in titles for source in question["source"])
    return any(source in titles for source in question["source"])


def usable_titles(question, chunks):
    """Titles of (title, body) chunks, blanked where a chunk lacks the text the question says it must contain."""
    return [title if question.get("contains", "") in body else "" for title, body in chunks]


def rank(question, titles):
    """The smallest number of results that would count as found, or None."""
    return next((n for n in range(1, len(titles) + 1) if found(question, titles[:n])), None)


if __name__ == "__main__":
    file = sys.argv[1] if len(sys.argv) > 1 else "questions.toml"
    questions = tomllib.loads((ROOT / file).read_text())["question"]
    db, model = connect(), load_model()
    results = defaultdict(list)
    for question in questions:
        if question["type"] == "unanswerable":
            continue
        chunks = [(title, body) for _, _, title, body in search(db, model, question["ask"], top=DEPTH)]
        titles = usable_titles(question, chunks)
        place = rank(question, titles)
        hit = place is not None and place <= TOP
        results[question["type"]].append(hit)
        print("found " if hit else "MISSED", f"rank {place or f'>{DEPTH}'}".ljust(9), question["ask"])

    print()
    for kind, hits in results.items():
        print(f"{kind:<11} {sum(hits)} of {len(hits)}")
    every = [hit for hits in results.values() for hit in hits]
    print(f"{'TOTAL':<11} {sum(every)} of {len(every)} found in the top {TOP} ({sum(every) / len(every):.0%})")
