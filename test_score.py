"""Run with: python test_score.py"""

from score import found, rank, usable_titles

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
print("All tests passed")
