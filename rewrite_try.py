"""Rewrite each question in handbook words before searching, and score it: python rewrite_try.py   (needs ./model.sh)"""

import tomllib

from answer import ask_model
from countries import countries_in
from hybrid_try import merge
from ingest import ROOT, connect, load_model
from score import TOP, found, rank, usable_titles
from search import search

REWRITE = """Rewrite the question as a short search phrase for a company's HR handbook.
Use the formal words an HR policy would use instead of everyday words.
Keep every country and every benefit the question names. Do not add a country. Do not answer the question.
Reply with the phrase only.

Example
Question: My boss let me go. Do I get anything?
Phrase: Severance pay after involuntary termination"""


def rewrite(question):
    phrase = ask_model(f"Question: {question}\nPhrase:", REWRITE)
    named = countries_in(question)
    if countries_in(phrase) - named:
        return question  # An added country would filter out the right chunks.
    return " ".join(sorted(named - countries_in(phrase)) + [phrase])


if __name__ == "__main__":
    db, model = connect(), load_model()

    def look_up(text):
        return [(title, body) for _, _, title, body in search(db, model, text, top=50)]

    versions = ["question only", "rewrite only", "both in one search", "two searches, merged", "merged, rewrite at 0.5"]
    ranks = {version: [] for version in versions}
    from_each = 0
    for question in tomllib.loads((ROOT / "questions.toml").read_text())["question"]:
        if question["type"] == "unanswerable":
            continue
        ask, phrase = question["ask"], rewrite(question["ask"])
        plain, rewritten = look_up(ask), look_up(phrase)
        results = [
            plain, rewritten, look_up(f"{ask} {phrase}"), merge(plain, rewritten, 1), merge(plain, rewritten, 0.5),
        ]
        places = [rank(question, usable_titles(question, chunks)) or 999 for chunks in results]
        from_each += found(question, usable_titles(question, plain[:TOP] + rewritten[:TOP]))
        for version, place in zip(versions, places):
            ranks[version].append(place)
        if len({place <= TOP for place in places}) > 1 or places[0] > TOP:
            print(f"{ask}\n   -> {phrase}\n   ranks: {places}", flush=True)
    print()
    for version, places in ranks.items():
        print(f"{version:<24} {sum(place <= TOP for place in places)} of {len(places)}")
    print(f"{f'top {TOP} of each search':<24} {from_each} of {len(places)}   (sends up to {2 * TOP} chunks)")
