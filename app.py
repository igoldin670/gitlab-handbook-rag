"""The chat page: python app.py, then open http://127.0.0.1:8000 (needs ./db.sh start and ./model.sh)"""

from contextlib import contextmanager
from functools import cache

import numpy as np
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sklearn.manifold import TSNE

from answer import answer
from countries import countries_in
from ingest import ROOT, connect, load_model
from search import COUNTRY_FILTER, search

app = FastAPI()
model = None  # The search model. Loaded once at the bottom of this file, then reused for every question.


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=500)


@contextmanager
def database():
    try:
        with connect() as db:
            yield db
    except SystemExit as error:  # How answer.py and ingest.py report that the model or the database is off.
        raise HTTPException(503, str(error).split("\n")[0])


def flatten(vectors):
    """Squeeze embeddings into 3 numbers each, keeping pieces with similar meaning close together.

    Also finds each piece's nearest neighbour, using the full embedding. Takes about 2 seconds.
    """
    spots = TSNE(3, metric="cosine", init="pca", random_state=0).fit_transform(vectors)
    spots -= spots.mean(axis=0)
    spots /= np.linalg.norm(spots, axis=1).max()
    likeness = vectors @ vectors.T
    np.fill_diagonal(likeness, -1)
    return spots.round(3).tolist(), likeness.argmax(axis=1).tolist()


# shortcut: worked out once, so after running ingest.py again, restart the app to redraw the map.
@app.get("/map")
@cache
def handbook_map():
    """Every chunk and its place on the 3D map."""
    with database() as db:
        rows = db.execute("SELECT id, title, countries, embedding FROM page_chunks ORDER BY path, id").fetchall()
    if len(rows) < 100:
        raise HTTPException(503, "The database has no handbook pages yet. Run python ingest.py")
    spots, nearest = flatten(np.array([row[3].to_numpy() for row in rows]))
    return [
        {"id": id, "title": title, "countries": countries, "spot": spot, "nearest": near}
        for (id, title, countries, _), spot, near in zip(rows, spots, nearest)
    ]


def kept_ids(db, countries):
    """The chunks left after the country filter, which search.py applies before it compares meanings."""
    return [id for id, in db.execute(f"SELECT id FROM page_chunks WHERE {COUNTRY_FILTER}", {"countries": countries})]


def chunk_id(db, path, title, body):
    return db.execute(
        "SELECT id FROM page_chunks WHERE path = %s AND title = %s AND body = %s", (path, title, body)
    ).fetchone()[0]


# Two requests, so the page can show what the search found while the slower model is still writing.
@app.post("/search")
def find(asked: Question):
    countries = sorted(countries_in(asked.question))
    with database() as db:
        return {
            "countries": countries,
            "kept": kept_ids(db, countries),
            "chunks": [
                {"id": chunk_id(db, path, title, body), "score": score, "path": path, "title": title, "body": body}
                for score, path, title, body in search(db, model, asked.question)
            ],
        }


@app.post("/answer")
def write(asked: Question):
    with database() as db:
        return {"answer": answer(db, model, asked.question)[0]}


app.mount("/", StaticFiles(directory=ROOT / "web", html=True))


if __name__ == "__main__":
    model = load_model()
    uvicorn.run(app, host="127.0.0.1", port=8000)  # 127.0.0.1 means only this computer can open the page.
