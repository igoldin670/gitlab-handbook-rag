"""Print the chunks closest in meaning to a question: python search.py "your question" """

import sys

from countries import countries_in
from ingest import connect, load_model

# A question that names countries skips chunks about other countries. Company-wide chunks always stay.
COUNTRY_FILTER = "(%(countries)s::text[] = '{}' OR countries = '{}' OR countries && %(countries)s::text[])"


def search(db, model, question, top=5):
    vector = model.encode(question, normalize_embeddings=True)
    return db.execute(
        f"""
        SELECT 1 - (embedding <=> %(vector)s), path, title, body FROM page_chunks
        WHERE {COUNTRY_FILTER}
        ORDER BY embedding <=> %(vector)s LIMIT %(top)s
        """,
        {"vector": vector, "countries": sorted(countries_in(question)), "top": top},
    ).fetchall()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit('usage: python search.py "your question"')
    for score, path, title, _ in search(connect(), load_model(), sys.argv[1]):
        print(f"{score:.3f}  {title}\n       {path}")
