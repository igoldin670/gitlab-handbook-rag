"""Run with: python test_app.py (doesn't need the model or the database)"""

from contextlib import nullcontext

import numpy as np
from fastapi import HTTPException
from pydantic import ValidationError

import app

glasses = app.Question(question="Glasses in Ireland?")
chunks = [(0.9, "a.md", "Ireland > Eye Care", "140 euros")]
app.connect = nullcontext
app.search = lambda db, model, question: chunks
app.answer = lambda db, model, question: ("Up to 140 euros [1].", chunks)
app.kept_ids = lambda db, countries: [7, 8]
app.chunk_id = lambda db, path, title, body: 7
assert app.find(glasses) == {
    "countries": ["Ireland"],
    "kept": [7, 8],
    "chunks": [{"id": 7, "score": 0.9, "path": "a.md", "title": "Ireland > Eye Care", "body": "140 euros"}],
}
assert app.write(glasses) == {"answer": "Up to 140 euros [1]."}


def refused(call, message):
    try:
        call()
    except HTTPException as error:
        return (error.status_code, error.detail) == (503, message)


# When something is off, the page gets a message it can show, and the app keeps running.
def model_is_off(db, model, question):
    raise SystemExit("Can't reach the model. Run ./model.sh\ntechnical details")


def database_is_off():
    raise SystemExit("Can't reach the database. Run ./db.sh start\ntechnical details")


app.answer = model_is_off
assert refused(lambda: app.write(glasses), "Can't reach the model. Run ./model.sh")
app.connect = database_is_off
assert refused(app.handbook_map, "Can't reach the database. Run ./db.sh start")
assert refused(lambda: app.find(glasses), "Can't reach the database. Run ./db.sh start")

for bad in ("", "x" * 501):
    try:
        app.Question(question=bad)
        raise AssertionError("should have been refused")
    except ValidationError:
        pass

# The map keeps similar pieces together: two groups with different meanings must not mix.
random = np.random.default_rng(0)
vectors = np.repeat(np.eye(2, 20), 60, axis=0) + random.normal(0, 0.05, (120, 20))
vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
spots, nearest = app.flatten(vectors)
assert np.abs(spots).max() <= 1
assert all((i < 60) == (near < 60) and i != near for i, near in enumerate(nearest))
spots = np.array(spots)
gap = np.linalg.norm(spots[:60].mean(axis=0) - spots[60:].mean(axis=0))
assert gap > np.linalg.norm(spots[:60] - spots[:60].mean(axis=0), axis=1).mean()
print("All tests passed")
