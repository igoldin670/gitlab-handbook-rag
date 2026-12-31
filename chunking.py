import re
from pathlib import Path

PAGE = Path("data/content/handbook/total-rewards/benefits/general-and-entity-benefits/gitlab-ireland-ltd.md")


def split_page(text):
    page_title = re.search(r'^title: "?(.*?)"?$', text, re.M).group(1)
    text = re.sub(r"(<details[^>]*> *)?<summary\\?>", "<summary>", text)
    chunks = []
    path, body = [(0, page_title)], []
    for line in text.splitlines():
        if re.match(r"</?details|{{%", line):
            continue
        if re.match(r"#{1,6} |<summary>", line):
            chunks.append((" > ".join(name for _, name in path), "\n".join(body).strip()))
            level = 7 if line.startswith("<summary>") else line.index(" ")
            name = re.sub(r"^#+|<[^>]+>", "", line).strip()
            path = [p for p in path if p[0] < level] + [(level, name)]
            body = []
        else:
            body.append(line)
    chunks.append((" > ".join(name for _, name in path), "\n".join(body).strip()))
    return chunks


def split_long(title, body, count_tokens, limit=512):
    # shortcut: a single line over the limit is still cut off by the model, split by sentence if one appears
    pieces, piece = [], ""
    for line in body.splitlines():
        if piece and count_tokens(title + "\n" + piece + line) > limit:
            pieces.append((title, piece.strip()))
            piece = ""
        piece += line + "\n"
    pieces.append((title, piece.strip()))
    return pieces


def chunk_page(text, count_tokens):
    return [piece for title, body in split_page(text) if body for piece in split_long(title, body, count_tokens)]


if __name__ == "__main__":
    chunks = split_page(PAGE.read_text())
    print(len(chunks), "chunks")
    for title, body in chunks:
        print(len(body.split()), "words:", title)
