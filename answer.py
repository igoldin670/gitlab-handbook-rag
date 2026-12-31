"""Answer a question from the handbook and name the sources: python answer.py "your question" """

import json
import re
import sys
import urllib.error
import urllib.request

from ingest import connect, load_model
from search import search

URL = "http://127.0.0.1:8080/v1/chat/completions"

RULES = """You answer questions about GitLab's pay, benefits and time-off policies.
Use only the numbered sources in the message. Do not use anything else you know.
After each fact, cite the source it came from, like [1].
Policies differ by country. Never give one country's rule as the answer for another country.
If the sources do not contain the answer, reply only: I don't know.
Keep the answer under 80 words."""


def build_prompt(question, chunks):
    sources = "\n\n".join(f"[{n}] {title}\n{body}" for n, (_, _, title, body) in enumerate(chunks, 1))
    return f"{sources}\n\nQuestion: {question}"


def ask_model(prompt, rules=RULES):
    request = {
        "messages": [{"role": "system", "content": rules}, {"role": "user", "content": prompt}],
        "temperature": 0,  # Always pick the likeliest word. Answers can still vary slightly between runs.
        "max_tokens": 500,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    http = urllib.request.Request(URL, json.dumps(request).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(http, timeout=120) as reply:
            choice = json.load(reply)["choices"][0]
    except urllib.error.HTTPError as error:
        if error.code == 503:
            sys.exit("The model is still loading. Try again in a minute.")
        sys.exit(f"The model returned an error: {error.read().decode()}")
    except OSError as error:
        sys.exit(f"Can't reach the model. Run ./model.sh in another terminal\n{error}")
    text = choice["message"]["content"].strip()
    return text + " [cut off]" if choice["finish_reason"] == "length" else text


def cited(text):
    """Source numbers in the answer, in order: "Yes [2][1]. Also [2]" gives [2, 1]."""
    groups = re.findall(r"\[(\d+(?:\s*,\s*\d+)*)\]", text)
    return list(dict.fromkeys(int(n) for group in groups for n in group.split(",")))


def answer(db, model, question):
    chunks = search(db, model, question)
    return ask_model(build_prompt(question, chunks)), chunks


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit('usage: python answer.py "your question"')
    text, chunks = answer(connect(), load_model(), sys.argv[1])
    print(f"\n{text}\n")
    for n in cited(text):
        if 1 <= n <= len(chunks):
            _, path, title, _ = chunks[n - 1]
            print(f"[{n}] {title}\n    {path}")
        else:
            print(f"[{n}] The model made this source up")
