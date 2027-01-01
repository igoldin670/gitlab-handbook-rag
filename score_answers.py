"""Score the written answers. A stronger model (GPT-6.1 Terra, through Codex) compares each with the correct one.

python score_answers.py                         the practice questions
python score_answers.py questions_final.toml    the final exam, only once at the end

Needs ./model.sh running and a Codex sign-in. Saves every answer and grade in answers.json,
or answers_final.json for the final exam.
"""

import json
import subprocess
import sys
import tempfile
import tomllib
from collections import Counter
from pathlib import Path

from answer import answer
from ingest import ROOT, connect, load_model
from score import found, usable_titles

GRADES = ["right", "incomplete", "wrong", "no answer"]

GRADER = """Grade each answer below by comparing it with the correct answer. Use only the text here. Do not open files or run commands.

Grade only what the question asks. The correct answer often adds conditions or details that the question didn't ask for, and leaving those out is not a mistake. Compare meaning, not wording.

right: answers everything the question asks, and nothing in it contradicts the correct answer. Extra detail is fine.
incomplete: part of what the question asks is not answered, but nothing contradicts the correct answer.
wrong: contradicts the correct answer or itself, or presents a rule for one group or country as if it covered another.
no answer: says it doesn't know, or that the sources don't say, without answering the question.

When the correct answer is "The handbook pages don't say.", an answer that says it doesn't know is right, and any other is wrong.
Give the reason in one short sentence. Return one grade for every id.

"""

SCHEMA = {
    "type": "object",
    "properties": {
        "grades": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "grade": {"type": "string", "enum": GRADES},
                    "reason": {"type": "string"},
                },
                "required": ["id", "grade", "reason"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["grades"],
    "additionalProperties": False,
}


def grade(results):
    fields = ("id", "question", "correct", "answer")
    prompt = GRADER + json.dumps([{key: r[key] for key in fields} for r in results], indent=1)
    # An empty folder, so the grader doesn't come across the rest of the project.
    with tempfile.TemporaryDirectory() as folder:
        schema, reply = Path(folder, "schema.json"), Path(folder, "reply.json")
        schema.write_text(json.dumps(SCHEMA))
        command = ["codex", "exec", "-m", "gpt-6.1-terra", "-c", 'model_reasoning_effort="medium"', "-s", "read-only"]
        command += ["--skip-git-repo-check", "--ephemeral", "-C", folder, "--output-schema", schema, "-o", reply, "-"]
        run = subprocess.run(command, input=prompt, text=True, capture_output=True)
        if run.returncode or not reply.exists():
            sys.exit(f"The grader failed. The answers are saved.\n{run.stderr[-1000:]}")
        return json.loads(reply.read_text())["grades"]


def add_grades(results, grades):
    by_id = {g["id"]: g for g in grades}
    if len(grades) != len(results) or by_id.keys() != {r["id"] for r in results}:
        sys.exit("The grader skipped or repeated a question. Run this again.")
    return [r | by_id[r["id"]] for r in results]


def group(result):
    if result["found"] is None:
        return "Not in the handbook"
    return "Search found it" if result["found"] else "Search missed it"


if __name__ == "__main__":
    file = sys.argv[1] if len(sys.argv) > 1 else "questions.toml"
    questions = tomllib.loads((ROOT / file).read_text())["question"]
    db, model = connect(), load_model()
    results = []
    for number, question in enumerate(questions, 1):
        text, chunks = answer(db, model, question["ask"])
        titles = usable_titles(question, [(title, body) for _, _, title, body in chunks])
        results.append({
            "id": number,
            "type": question["type"],
            "question": question["ask"],
            "correct": question["answer"],
            "answer": text,
            "found": None if question["type"] == "unanswerable" else found(question, titles),
        })
        print(f"answered {number} of {len(questions)}", end="\r", flush=True)

    output = ROOT / file.replace("questions", "answers").replace(".toml", ".json")
    output.write_text(json.dumps(results, indent=1, ensure_ascii=False))
    print("\nGrading")
    results = add_grades(results, grade(results))
    output.write_text(json.dumps(results, indent=1, ensure_ascii=False))

    for r in results:
        if r["grade"] != "right":
            print(f"\n{r['id']}. {r['grade'].upper()} ({group(r).lower()}): {r['question']}\n   {r['reason']}")

    print(f"\n{'':<20}" + "".join(f"{name:>12}" for name in GRADES))
    counts = Counter((group(r), r["grade"]) for r in results)
    for name in ("Search found it", "Search missed it", "Not in the handbook"):
        print(f"{name:<20}" + "".join(f"{counts[name, g]:>12}" for g in GRADES))
    right = sum(r["grade"] == "right" for r in results)
    print(f"\nTOTAL {right} of {len(results)} right ({right / len(results):.0%})")
