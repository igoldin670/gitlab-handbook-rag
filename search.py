"""Print the chunks closest in meaning to a question: python search.py "your question" """

import sys

from ingest import connect, load_model


def search(db, model, question, top=5):
    vector = model.encode(question, normalize_embeddings=True)
    return db.execute(
        "SELECT 1 - (embedding <=> %s), path, title, body FROM page_chunks ORDER BY embedding <=> %s LIMIT %s",
        (vector, vector, top),
    ).fetchall()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit('usage: python search.py "your question"')
    for score, path, title, _ in search(connect(), load_model(), sys.argv[1]):
        print(f"{score:.3f}  {title}\n       {path}")
