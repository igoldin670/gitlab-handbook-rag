"""Read the handbook pages, cut them into chunks, and save the new or changed ones in Postgres."""

import hashlib
import sys
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

from chunking import chunk_page
from countries import countries_in

ROOT = Path(__file__).resolve().parent
MODEL = "BAAI/bge-small-en-v1.5"


def connect():
    try:
        db = psycopg.connect(host=str(ROOT / ".pg"), user="rag", dbname="postgres", autocommit=True)
    except psycopg.OperationalError as error:
        sys.exit(f"Can't reach the database. Run ./db.sh start\n{error}")
    register_vector(db)
    return db


def load_model():
    return SentenceTransformer(MODEL, device="cpu", cache_folder=str(ROOT / ".models"))


def fingerprint(page):
    # Includes the code and model that shape the saved chunks, so changing any of them re-indexes every page.
    recipe = (ROOT / "chunking.py").read_bytes() + (ROOT / "countries.py").read_bytes() + MODEL.encode()
    return hashlib.sha256(recipe + page.read_bytes()).hexdigest()


def ingest(db, model, folder):
    pages = {str(page.relative_to(folder)): page for page in sorted(folder.rglob("*.md"))}
    if not pages:
        sys.exit("No handbook pages found. Run ./fetch_data.sh")

    db.execute("CREATE TABLE IF NOT EXISTS pages (path text PRIMARY KEY, hash text NOT NULL)")
    db.execute("""
        CREATE TABLE IF NOT EXISTS page_chunks (
            id serial PRIMARY KEY,
            path text NOT NULL REFERENCES pages ON DELETE CASCADE,
            title text NOT NULL,
            body text NOT NULL,
            embedding vector(384) NOT NULL
        )""")
    # Empty means the chunk is company-wide.
    db.execute("ALTER TABLE page_chunks ADD COLUMN IF NOT EXISTS countries text[] NOT NULL DEFAULT '{}'")

    saved = dict(db.execute("SELECT path, hash FROM pages").fetchall())
    removed = saved.keys() - pages.keys()
    for path in removed:
        db.execute("DELETE FROM pages WHERE path = %s", (path,))

    indexed = 0
    for path, page in pages.items():
        page_hash = fingerprint(page)
        if saved.get(path) == page_hash:
            continue
        chunks = chunk_page(page.read_text(), lambda text: len(model.tokenizer(text)["input_ids"]))
        vectors = model.encode([title + "\n" + body for title, body in chunks], normalize_embeddings=True)
        # One transaction per page: if this stops halfway, the page keeps its old chunks.
        with db.transaction():
            db.execute("DELETE FROM pages WHERE path = %s", (path,))
            db.execute("INSERT INTO pages VALUES (%s, %s)", (path, page_hash))
            for (title, body), vector in zip(chunks, vectors):
                db.execute(
                    "INSERT INTO page_chunks (path, title, body, embedding, countries) VALUES (%s, %s, %s, %s, %s)",
                    (path, title, body, vector, sorted(countries_in(f"{path} {title}"))),
                )
        indexed += 1
        print("indexed", path)
    return indexed, len(pages) - indexed, len(removed)


if __name__ == "__main__":
    db = connect()
    indexed, unchanged, removed = ingest(db, load_model(), ROOT / "data/content")
    total = db.execute("SELECT count(*) FROM page_chunks").fetchone()[0]
    print(f"{indexed} pages indexed, {unchanged} unchanged, {removed} removed. {total} chunks in the database.")
