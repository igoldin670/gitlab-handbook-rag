"""Run with: python test_answer.py (doesn't need the model or the database)"""

from answer import build_prompt, cited

chunks = [(0.9, "a.md", "Ireland > Eye Care", "Up to 140 euros"), (0.8, "b.md", "Japan > Leave", "25 days")]
prompt = build_prompt("How much?", chunks)
assert "[1] Ireland > Eye Care\nUp to 140 euros" in prompt
assert "[2] Japan > Leave\n25 days" in prompt
assert prompt.endswith("Question: How much?")

assert cited("Yes [2][1]. Also [2].") == [2, 1]
assert cited("Yes [1, 3].") == [1, 3]
assert cited("I don't know.") == []
assert cited("See [the page](https://example.com) [4]") == [4]
print("All tests passed")
