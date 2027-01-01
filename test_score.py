"""Run with: python test_score.py"""

from score import found, rank, usable_titles
from score_answers import add_grades, group

either = {"type": "simple", "source": ["A", "B"]}
both = {"type": "multi-page", "source": ["A", "B"]}

assert found(either, ["X", "B"])
assert not found(either, ["X", "Y"])
assert found(both, ["B", "X", "A"])
assert not found(both, ["A", "X"])

assert rank(either, ["X", "B", "A"]) == 2
assert rank(both, ["X", "B", "A"]) == 3
assert rank(both, ["A", "X"]) is None
split = {"type": "simple", "source": ["A"], "contains": "formula"}
chunks = [("A", "intro"), ("A", "the formula")]
assert rank(split, usable_titles(split, chunks)) == 2
assert usable_titles(either, chunks) == ["A", "A"]

answers = [{"id": 1, "found": True}, {"id": 2, "found": None}]
grades = [{"id": 2, "grade": "wrong"}, {"id": 1, "grade": "right"}]
assert [r["grade"] for r in add_grades(answers, grades)] == ["right", "wrong"]
for bad in (grades[:1], grades + grades[:1], [grades[0], grades[0]]):
    try:
        add_grades(answers, bad)
    except SystemExit:
        continue
    raise AssertionError(f"accepted {bad}")
assert [group({"found": f}) for f in (True, False, None)] == ["Search found it", "Search missed it", "Not in the handbook"]
print("All tests passed")
