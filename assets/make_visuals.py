"""Draw the README's pictures, each in a light and a dark version: python assets/make_visuals.py"""

import json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
FONT = "system-ui, -apple-system, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'DejaVu Sans Mono', monospace"

THEMES = {
    "light": dict(card="#f6f8fa", inner="#ffffff", line="#d1d9e0", ink="#191919", soft="#59636e", quiet="#c2c8ce",
                  blue="#257de0", blue_wash="#e3effc", orange="#f47230", orange_wash="#fdeade",
                  good="#0a7f1c", good_wash="#e2f5e5"),
    "dark": dict(card="#161b22", inner="#0d1117", line="#3d444d", ink="#efefef", soft="#9ba4ae", quiet="#4a525c",
                 blue="#338ced", blue_wash="#12294a", orange="#e76624", orange_wash="#40210f",
                 good="#53c556", good_wash="#12301a"),
}


def text(x, y, words, fill, size=14, weight=400, anchor="start", font=None, extra=""):
    family = f' font-family="{font}"' if font else ""
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}"{family} {extra}>{escape(words)}</text>')


def box(x, y, w, h, fill, stroke="none", r=10, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" {extra}/>'


def path(d, stroke, width=2, extra=""):
    return f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" {extra}/>'


def dot(x, y, r, fill, extra=""):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" {extra}/>'


def save(name, theme, width, height, title, parts):
    (HERE / f"{name}-{theme}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        f'font-family="{FONT}" role="img" aria-label="{escape(title)}">\n<title>{escape(title)}</title>\n'
        "<style>@media (prefers-reduced-motion: no-preference) {"
        ".flow { stroke-dasharray: 5 7; animation: flow 1.1s linear infinite; }"
        ".ping { animation: ping 2.4s ease-out infinite; }"
        "@keyframes flow { to { stroke-dashoffset: -12; } }"
        "@keyframes ping { 0% { r: 6px; opacity: .8; } 80%, 100% { r: 26px; opacity: 0; } }"
        "}</style>\n" + "\n".join(parts) + "\n</svg>\n"
    )


def how_it_works(theme, c):
    W, CW, GAP, CH = 960, 168, 28, 214
    xs = [4 + i * (CW + GAP) for i in range(5)]
    top, bottom = 40, 330
    out = []

    def arrow(x1, y1, x2, y2, color):
        head = f"M{x2 - 6} {y2 - 5} L{x2} {y2} L{x2 - 6} {y2 + 5}" if y1 == y2 else f"M{x2 - 5} {y2 - 6} L{x2} {y2} L{x2 + 5} {y2 - 6}"
        out.append(path(f"M{x1} {y1} L{x2} {y2}", color, 2.5, 'class="flow"'))
        out.append(path(head, color, 2.5))

    def card(x, y, number, title, caption, color):
        out.append(box(x, y, CW, CH, c["card"], c["line"]))
        out.append(dot(x + 21, y + 24, 11, color))
        out.append(text(x + 21, y + 29, str(number), "#ffffff", 13, 700, "middle"))
        out.append(text(x + 39, y + 29, title, c["ink"], 14, 650))
        for i, line in enumerate(caption):
            out.append(text(x + CW / 2, y + CH - 33 + i * 18, line, c["soft"], 13.5, 400, "middle"))

    # Lane 1: prepare the handbook
    out.append(text(4, 24, "ONCE, BEFORE ANYONE ASKS", c["soft"], 13, 700, extra='letter-spacing=".6"'))
    card(xs[0], top, 1, "Read pages", ["29 GitLab", "HR pages"], c["blue"])
    for i in (2, 1, 0):
        x, y = xs[0] + 47 + i * 11, top + 50 + (2 - i) * 7
        out.append(box(x, y, 54, 72, c["inner"], c["line"], 5, 'stroke-width="1.5"'))
    for i, w in enumerate((34, 26, 34, 34, 20)):
        out.append(box(xs[0] + 57, top + 76 + i * 11, w, 4, c["blue"] if i == 0 else c["quiet"], r=2))

    card(xs[1], top, 2, "Split up", ["951 chunks, each", "with its page path"], c["blue"])
    for i, label in enumerate(("Ireland > Eye Care", "UK > Maternity", "Japan > Pension")):
        y, hot = top + 50 + i * 37, i == 1
        out.append(box(xs[1] + 14, y, CW - 28, 30, c["blue_wash"] if hot else c["inner"], c["blue"] if hot else c["line"], 6, 'stroke-width="1.5"'))
        out.append(text(xs[1] + CW / 2, y + 20, label, c["ink"] if hot else c["soft"], 13, 600 if hot else 400, "middle"))

    def numbers(x, y, values, color, wash):
        out.append(box(x + 14, y + 50, CW - 28, 104, wash, color, 8, 'stroke-width="1.5"'))
        for i, value in enumerate(values):
            out.append(text(x + 14 + (39 if i % 2 == 0 else 101), y + 75 + i // 2 * 22, value, c["ink"], 13, 400, "middle", MONO))
        out.append(text(x + CW / 2, y + 143, "... 384 in all", c["soft"], 12.5, 400, "middle"))

    card(xs[2], top, 3, "Make numbers", ["Similar meanings get", "similar numbers"], c["blue"])
    numbers(xs[2], top, UK_CHUNK, c["blue"], c["blue_wash"])

    card(xs[3], top, 4, "Save them", ["Postgres keeps text,", "numbers and country"], c["blue"])
    x, y = xs[3] + CW / 2, top + 62
    out.append(f'<path d="M{x - 42} {y} v74 a42 13 0 0 0 84 0 v-74" fill="{c["blue_wash"]}" stroke="{c["blue"]}" stroke-width="2"/>')
    out.append(f'<ellipse cx="{x}" cy="{y}" rx="42" ry="13" fill="{c["inner"]}" stroke="{c["blue"]}" stroke-width="2"/>')
    for i in (1, 2):
        out.append(path(f"M{x - 42} {y + i * 25} a42 13 0 0 0 84 0", c["blue"], 2))

    for i in range(3):
        arrow(xs[i] + CW + 4, top + CH / 2, xs[i + 1] - 4, top + CH / 2, c["blue"])

    # Key, in the space above the last step
    kx = xs[4] + 6
    out.append(text(kx, top + 62, "Follow the colors", c["ink"], 14, 650))
    out.append(dot(kx + 7, top + 86, 6, c["blue"]))
    out.append(text(kx + 24, top + 91, "The handbook", c["soft"]))
    out.append(dot(kx + 7, top + 112, 6, c["orange"]))
    out.append(text(kx + 24, top + 117, "The question", c["soft"]))
    out.append(dot(kx + 7, top + 138, 6, c["good"]))
    out.append(text(kx + 24, top + 143, "The answer", c["soft"]))

    # Lane 2: answer a question
    out.append(text(4, bottom - 16, "EVERY TIME SOMEONE ASKS", c["soft"], 13, 700, extra='letter-spacing=".6"'))
    card(xs[0], bottom, 5, "Ask", ["In everyday words,", "not the page's"], c["orange"])
    x, y = xs[0] + 14, bottom + 50
    out.append(f'<path d="M{x + 8} {y} h124 a8 8 0 0 1 8 8 v78 a8 8 0 0 1 -8 8 h-94 l-14 13 v-13 h-16 a8 8 0 0 1 -8 -8 v-78 a8 8 0 0 1 8 -8 z" '
               f'fill="{c["orange_wash"]}" stroke="{c["orange"]}" stroke-width="1.5"/>')
    for i, line in enumerate(("How many weeks", "of maternity", "leave do I get", "in the UK?")):
        out.append(text(x + 70, y + 23 + i * 18.5, line, c["ink"], 13.5, 600 if i == 3 else 400, "middle"))

    card(xs[1], bottom, 6, "Make numbers", ["Same model, so the", "two can be compared"], c["orange"])
    numbers(xs[1], bottom, QUESTION, c["orange"], c["orange_wash"])

    card(xs[2], bottom, 7, "Filter", ["UK is named, so 951", "chunks become 381"], c["orange"])
    for i, (label, keep) in enumerate((("UK", True), ("Company-wide", True), ("Netherlands", False), ("Belgium", False))):
        y = bottom + 48 + i * 27.5
        out.append(box(xs[2] + 14, y, CW - 28, 23, c["good_wash"] if keep else c["inner"], c["good"] if keep else c["line"], 6, 'stroke-width="1.5"'))
        out.append(path(f"M{xs[2] + 24} {y + 12} l4 4 l7 -8" if keep else f"M{xs[2] + 25} {y + 8} l8 8 m0 -8 l-8 8", c["good"] if keep else c["soft"]))
        out.append(text(xs[2] + 44, y + 16.5, label, c["ink"] if keep else c["soft"], 13, 600 if keep else 400))

    card(xs[3], bottom, 8, "Find the top 5", ["The closest meanings.", "UK maternity is 1st"], c["orange"])
    x, y = xs[3], bottom
    out.append(box(x + 14, y + 48, CW - 28, 110, c["inner"], c["line"], 8, 'stroke-width="1.5"'))
    qx, qy = x + 80, y + 102
    for dx, dy in ((-54, -40), (50, -38), (56, 34), (-56, 40), (-22, -44), (-60, 4), (24, 46)):
        out.append(dot(qx + dx, qy + dy, 4, c["quiet"]))
    near = ((13, -13), (-21, -14), (26, 12), (-16, 21), (7, 27))
    for dx, dy in near:
        out.append(path(f"M{qx} {qy} L{qx + dx} {qy + dy}", c["orange"], 1.25, 'opacity=".6"'))
    out.append(f'<circle class="ping" cx="{qx}" cy="{qy}" r="6" fill="none" stroke="{c["orange"]}" stroke-width="1.5" opacity="0"/>')
    for dx, dy in near:
        out.append(dot(qx + dx, qy + dy, 5, c["blue"], f'stroke="{c["inner"]}" stroke-width="1.5"'))
    out.append(dot(qx, qy, 6.5, c["orange"], f'stroke="{c["inner"]}" stroke-width="2"'))

    card(xs[4], bottom, 9, "Answer", ["A model on my laptop", "reads only those 5"], c["good"])
    x, y = xs[4] + 14, bottom + 50
    out.append(box(x, y, CW - 28, 104, c["good_wash"], c["good"], 8, 'stroke-width="1.5"'))
    for i, line in enumerate(("Up to 52 weeks.", "The first 39", "are paid.")):
        out.append(text(x + 70, y + 23 + i * 18.5, line, c["ink"], 13.5, 600 if i == 0 else 400, "middle"))
    out.append(box(x + 15, y + 71, 110, 23, c["inner"], c["good"], 11.5))
    out.append(text(x + 70, y + 87, "[1] UK page", c["ink"], 13, 600, "middle"))

    for i in range(4):
        arrow(xs[i] + CW + 4, bottom + CH / 2, xs[i + 1] - 4, bottom + CH / 2, c["orange"] if i < 3 else c["good"])
    # The saved chunks feed the filter
    y1, mid, x1, x2 = top + CH + 4, top + CH + 26, xs[3] + CW / 2, xs[2] + CW / 2
    out.append(path(f"M{x1} {y1} V{mid - 8} q0 8 -8 8 H{x2 + 8} q-8 0 -8 8 V{bottom - 4}", c["blue"], 2.5, 'class="flow"'))
    out.append(path(f"M{x2 - 5} {bottom - 10} L{x2} {bottom - 4} L{x2 + 5} {bottom - 10}", c["blue"], 2.5))

    save("how-it-works", theme, W, bottom + CH + 6, "How it works, following one question: how many weeks of maternity leave do I get in the UK?", out)


# The first six of the 384 numbers for the UK maternity chunk and the question.
UK_CHUNK = ("-.034", "-.027", "-.023", "-.024", ".026", ".013")
QUESTION = ("-.041", "-.058", "-.007", "-.016", ".052", ".012")


def before_after(theme, c):
    W, LW, RX = 960, 428, 528
    out = []
    before = [("1", "Netherlands", "Statutory Maternity Leave", ".830"), ("2", "Belgium", "Maternity Leave Details", ".806"),
              ("3", "Denmark", "Statutory Leave Policies", ".800"), ("4", "Singapore", "Maternity, 12 weeks", ".797"),
              ("5", "Singapore", "Maternity, 16 weeks", ".794")]
    after = [("1", "UK", "Maternity Leave Entitlement", ".786"), ("2", "Company-wide", "Parental Leave", ".782"),
             ("3", "UK", "Neonatal Care Leave", ".779"), ("4", "UK", "Maternity: How to Apply", ".778"),
             ("5", "UK", "Paternity Leave", ".775")]

    def row(x, y, item, right=False):
        rank, place, what, score = item
        out.append(box(x, y, LW, 36, c["good_wash"] if right else c["card"], c["good"] if right else c["line"], 8, 'stroke-width="1.5"'))
        out.append(text(x + 22, y + 23.5, rank, c["ink"] if right else c["soft"], 14, 700, "middle"))
        out.append(text(x + 44, y + 23.5, place, c["ink"], 14.5, 650))
        out.append(text(x + 164, y + 23.5, what, c["ink"] if right else c["soft"], 14))
        out.append(text(x + LW - 14, y + 23.5, score, c["soft"], 13.5, 400, "end", MONO))

    out.append(text(4, 24, "Before: meaning only", c["ink"], 17, 700))
    out.append(text(4, 46, "Right topic, wrong countries", c["soft"], 14.5))
    out.append(text(RX, 24, "After: with the country filter", c["ink"], 17, 700))
    out.append(text(RX, 46, "Other countries are skipped, so the UK moves up", c["soft"], 14.5))
    for i in range(5):
        row(4, 62 + i * 43, before[i])
        row(RX, 62 + i * 43, after[i], right=i == 0)
    cut = 62 + 5 * 43 + 8
    out.append(path(f"M4 {cut} H{4 + LW}", c["soft"], 1.5, 'stroke-dasharray="6 4"'))
    out.append(text(4, cut + 20, "Only the top 5 count. Below this line is a miss.", c["soft"], 13.5))
    y9 = cut + 34
    row(4, y9, ("9", "UK", "Maternity Leave Entitlement", ".786"), right=True)
    x1, x2, y1, y2 = 4 + LW + 5, RX - 6, y9 + 18, 62 + 18
    out.append(path(f"M{x1} {y1} C{x1 + 58} {y1} {x2 - 58} {y2} {x2} {y2}", c["good"], 2.5, 'class="flow"'))
    out.append(path(f"M{x2 - 7} {y2 - 5} L{x2} {y2} L{x2 - 7} {y2 + 5}", c["good"], 2.5))
    out.append(path(f"M{RX + 4} {y9 + 18} l5 5 l10 -11", c["good"], 3))
    out.append(text(RX + 30, y9 + 23, "The right answer goes from 9th to 1st", c["ink"], 15.5, 650))
    save("country-filter", theme, W, y9 + 42, "Before and after the country filter: the UK maternity answer moves from 9th to 1st", out)


SCORES = [("Meaning only (stage 1)", 23, False), ("Meaning + keywords, equal weight", 21, False), ("Meaning + keywords, weight 0.25", 24, False),
          ("Meaning + reranking the top 10", 24, False), ("Meaning + country filter", 27, True),
          ("Country filter + keywords, 0.25", 27, False), ("Country filter + reranking", 27, False), ("Country filter + larger model", 26, False)]
OUT_OF = 31


def scores(theme, c):
    W, X, STEP, TOP = 960, 268, 34, 66
    unit = (W - X - 40) / OUT_OF
    base = TOP + STEP * len(SCORES)
    out = [text(4, 22, "The country filter found the most, and nothing added on top beat it", c["ink"], 17, 700),
           text(4, 45, f"Practice questions with the right chunk in the top 5, out of {OUT_OF}", c["soft"], 14.5)]
    # Every bar carries its number, so there is only a baseline and no grid.
    out.append(path(f"M{X} {TOP} V{base}", c["quiet"], 1))
    for i, (label, value, kept) in enumerate(SCORES):
        y, w = TOP + i * STEP + 7, value * unit
        out.append(f'<path d="M{X} {y} h{w - 4:.1f} a4 4 0 0 1 4 4 v12 a4 4 0 0 1 -4 4 h-{w - 4:.1f} z" fill="{c["blue"] if kept else c["quiet"]}"/>')
        out.append(text(X - 12, y + 15, label, c["ink"] if kept else c["soft"], 14, 700 if kept else 400, "end"))
        out.append(text(f"{X + w + 9:.1f}", y + 15, str(value), c["ink"], 14.5, 700 if kept else 500))
    out.append(box(X, base + 14, 13, 13, c["blue"], r=3))
    out.append(text(X + 20, base + 25, "Kept", c["ink"], 14))
    out.append(box(X + 72, base + 14, 13, 13, c["quiet"], r=3))
    out.append(text(X + 92, base + 25, "Other versions", c["ink"], 14))
    save("stage-3-scores", theme, W, base + 36, "Stage 3 scores: the country filter found 27 of 31, up from 23", out)


def answers(theme, c):
    """One square per practice question, from the latest run of score_answers.py."""
    W, X, STEP, TOP, SIZE = 960, 200, 46, 66, 18
    results = json.loads((HERE.parent / "answers.json").read_text())
    right = sum(r["grade"] == "right" for r in results)
    rows = [("Search found the text", True), ("Search missed the text", False), ("Not in the handbook", None)]
    out = [text(4, 22, f"{right} of {len(results)} answers are right, but none when search missed the text", c["ink"], 17, 700),
           text(4, 45, "Each square is one practice question", c["soft"], 14.5)]
    for i, (label, found) in enumerate(rows):
        y = TOP + i * STEP + 8
        row = sorted((r["grade"] == "right" for r in results if r["found"] is found), reverse=True)
        out.append(text(X - 12, y + 14, label, c["ink"], 14, 600, "end"))
        for n, good in enumerate(row):
            x = X + n * (SIZE + 4)
            out.append(box(x, y, SIZE, SIZE, c["blue"] if good else "none", c["blue"] if good else c["orange"], 4, 'stroke-width="2"'))
            if not good:
                out.append(path(f"M{x + 5.5} {y + 5.5} l7 7 m0 -7 l-7 7", c["orange"], 2))
        note = f'{sum(row)} of {len(row)}' + (' said "I don\'t know"' if found is None else " right")
        out.append(text(X + len(row) * (SIZE + 4) + 8, y + 14, note, c["soft"], 14))
    base = TOP + STEP * len(rows)
    out.append(box(X, base + 8, 13, 13, c["blue"], r=3))
    out.append(text(X + 20, base + 19, "Right", c["ink"], 14))
    out.append(box(X + 76, base + 8, 13, 13, "none", c["orange"], 3, 'stroke-width="2"'))
    out.append(text(X + 96, base + 19, "Wrong, incomplete or not answered", c["ink"], 14))
    save("stage-4-answers", theme, W, base + 32, f"Stage 4: {right} of {len(results)} answers are right", out)


if __name__ == "__main__":
    for theme, colors in THEMES.items():
        how_it_works(theme, colors)
        before_after(theme, colors)
        scores(theme, colors)
        answers(theme, colors)
