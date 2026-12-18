"""Run with: python test_ingest.py (needs ./db.sh start). Leaves nothing behind in the database."""

import tempfile
from pathlib import Path

from chunking import split_long, split_page
from ingest import connect, ingest, load_model
from search import search

PAGE = """---
title: "Testland"
---
## Leave
Intro text.
<details markdown="1"> <summary>Sick Leave</summary>

Ten days.
</details>
<summary\\>Bereavement</summary>
Five days.
## Pension
Four percent.
"""


def words(text):
    return len(text.split())


def test_split_page():
    chunks = dict(split_page(PAGE))
    assert chunks["Testland > Leave"] == "Intro text."
    assert chunks["Testland > Leave > Sick Leave"] == "Ten days."
    assert chunks["Testland > Leave > Bereavement"] == "Five days."
    assert chunks["Testland > Pension"] == "Four percent."


def test_split_long():
    body = "\n".join(f"line number {n}" for n in range(20))
    pieces = split_long("Title", body, words, limit=10)
    assert len(pieces) > 1
    assert all(words(title + "\n" + piece) <= 10 for title, piece in pieces)
    assert "\n".join(piece for _, piece in pieces) == body


def test_ingest():
    db, model = connect(), load_model()
    with tempfile.TemporaryDirectory() as name, db.transaction(force_rollback=True):
        db.execute("CREATE SCHEMA ingest_test")
        db.execute("SET LOCAL search_path TO ingest_test, public")
        folder = Path(name)
        (folder / "a.md").write_text(PAGE)
        (folder / "b.md").write_text(PAGE.replace("Testland", "Otherland"))

        assert ingest(db, model, folder) == (2, 0, 0)
        assert ingest(db, model, folder) == (0, 2, 0)
        assert search(db, model, "Testland pension")[0][2] == "Testland > Pension"

        (folder / "a.md").write_text(PAGE.replace("Four percent", "Nine percent"))
        assert ingest(db, model, folder) == (1, 1, 0)
        bodies = [row[0] for row in db.execute("SELECT body FROM page_chunks WHERE path = 'a.md'")]
        assert "Nine percent." in bodies and "Four percent." not in bodies

        (folder / "b.md").unlink()
        assert ingest(db, model, folder) == (0, 1, 1)
        assert db.execute("SELECT count(*) FROM page_chunks WHERE path = 'b.md'").fetchone()[0] == 0


if __name__ == "__main__":
    test_split_page()
    test_split_long()
    test_ingest()
    print("All tests passed")
