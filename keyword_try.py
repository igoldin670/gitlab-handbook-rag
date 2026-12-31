"""Search by matching words instead of meaning: python keyword_try.py "your question" """

import sys

from countries import countries_in
from ingest import connect
from search import COUNTRY_FILTER

SQL = f"""
    SELECT ts_rank_cd(to_tsvector('english', title || ' ' || body), query, 1) AS score, title, body
    FROM page_chunks, to_tsquery('english', %(query)s) AS query
    WHERE to_tsvector('english', title || ' ' || body) @@ query AND {COUNTRY_FILTER}
    ORDER BY score DESC LIMIT %(top)s
"""


def keyword_search(db, question, top=5):
    # Keep the useful words ("the", "do" and "I" are dropped), and match chunks containing any of them.
    words = db.execute("SELECT tsvector_to_array(to_tsvector('english', %s))", (question,)).fetchone()[0]
    if not words:
        return []
    query = " | ".join(f"'{word}'" for word in words)
    return db.execute(SQL, {"query": query, "countries": sorted(countries_in(question)), "top": top}).fetchall()


if __name__ == "__main__":
    for score, title, _ in keyword_search(connect(), sys.argv[1]):
        print(f"{score:.3f}  {title}")
