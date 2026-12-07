"""Render the GitHub profile as a 16-bit JRPG.

Writes five scenes to assets/: title.svg, dialog.svg, status.svg, quests.svg, log.svg.
Everything (pixel font, sprite, windows) is drawn here; no external fonts or services.

Usage: GITHUB_TOKEN=... python scripts/generate_profile.py <login> <repo> [<repo> ...]

Stat mapping: LV = contributions in the last year / 50, HP = those contributions,
MP = pull requests, GOLD = stars, PARTY = followers, COMBO = contribution streak.
"""
import datetime as dt
import json
import math
import os
import random
import sys
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets"
W = 880

# ---------------------------------------------------------------- character sheet (edit me)
HERO = "RYASRK"
CLASS = "ML SORCERER"
SUBTITLE = "THE MACHINE LEARNING CHRONICLES"
# Each inner list is one page of the dialog box (max 4 lines, 54 characters each).
DIALOG = [
    ["WELCOME, TRAVELER! I AM RYAS,", "A SORCERER OF MACHINE LEARNING."],
    ["BY DAY I TRAIN NEURAL NETS TO SEE, READ", "AND REASON: COMPUTER VISION, NLP AND", "LARGE LANGUAGE MODELS."],
    ["BY NIGHT I TAME GPUS WITH HAND-WRITTEN PTX,", "SQUEEZING EVERY LAST TOKEN PER SECOND", "OUT OF LLM INFERENCE."],
    ["LATELY I HAVE BEEN SUMMONING AI AGENTS", "THAT PLAN, WRITE AND BUILD ALONGSIDE ME."],
    ["MY QUESTS AWAIT BELOW. CHOOSE WISELY,", "AND MAY YOUR LOSS ALWAYS CONVERGE!"],
]
EQUIPMENT = [
    ("WEAPON", "PYTORCH"),
    ("OFF-HAND", "CUDA / PTX"),
    ("HEAD", "LINUX"),
    ("ARMOR", "DOCKER"),
    ("CLOAK", "HUGGING FACE"),
    ("RELIC", "RUST"),
    ("RING", "TYPESCRIPT"),
]
SKILLS = [
    ("MAGIC", ["COMPUTER VISION", "NLP", "LLM INFERENCE", "AI AGENTS", "GPU KERNELS"]),
    ("TECHNIQUES", ["PYTORCH", "TENSORFLOW", "SCIKIT-LEARN", "OPENCV", "YOLO"]),
    ("CRAFTS", ["REACT", "NEXT.JS", "NODE.JS", "FASTAPI", "FLASK", "POSTGRESQL"]),
    ("TONGUES", ["PYTHON", "TYPESCRIPT", "JAVASCRIPT", "GO", "RUST", "C++ / C", "BASH"]),
]

# ---------------------------------------------------------------- data
QUERY = """
query($login: String!) {
  user(login: $login) {
    name login createdAt
    followers { totalCount }
    pullRequests { totalCount }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      totalCount
      nodes {
        name description stargazerCount forkCount pushedAt
        primaryLanguage { name color }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""


def fetch(token, login):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        body = json.load(r)
    if body.get("errors"):
        sys.exit(f"GraphQL error: {body['errors']}")
    return body["data"]["user"]


def streaks(days):
    counts = [d["contributionCount"] for d in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    current = 0
    for c in reversed(counts[:-1] if counts and counts[-1] == 0 else counts):
        if not c:
            break
        current += 1
    return current, longest


# ---------------------------------------------------------------- pixel font (5x7)
# Special glyphs: ~ star, > menu cursor, } "more text" arrow.
_F = """
A .###. #...# #...# ##### #...# #...# #...#
B ####. #...# #...# ####. #...# #...# ####.
C .###. #...# #.... #.... #.... #...# .###.
D ####. #...# #...# #...# #...# #...# ####.
E ##### #.... #.... ####. #.... #.... #####
F ##### #.... #.... ####. #.... #.... #....
G .###. #...# #.... #.### #...# #...# .####
H #...# #...# #...# ##### #...# #...# #...#
I ##### ..#.. ..#.. ..#.. ..#.. ..#.. #####
J ..### ...#. ...#. ...#. ...#. #..#. .##..
K #...# #..#. #.#.. ##... #.#.. #..#. #...#
L #.... #.... #.... #.... #.... #.... #####
M #...# ##.## #.#.# #.#.# #...# #...# #...#
N #...# ##..# #.#.# #..## #...# #...# #...#
O .###. #...# #...# #...# #...# #...# .###.
P ####. #...# #...# ####. #.... #.... #....
Q .###. #...# #...# #...# #.#.# #..#. .##.#
R ####. #...# #...# ####. #.#.. #..#. #...#
S .#### #.... #.... .###. ....# ....# ####.
T ##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..
U #...# #...# #...# #...# #...# #...# .###.
V #...# #...# #...# #...# #...# .#.#. ..#..
W #...# #...# #...# #.#.# #.#.# #.#.# .#.#.
X #...# #...# .#.#. ..#.. .#.#. #...# #...#
Y #...# #...# .#.#. ..#.. ..#.. ..#.. ..#..
Z ##### ....# ...#. ..#.. .#... #.... #####
0 .###. #...# #..## #.#.# ##..# #...# .###.
1 ..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.
2 .###. #...# ....# ...#. ..#.. .#... #####
3 ##### ...#. ..#.. ...#. ....# #...# .###.
4 ...#. ..##. .#.#. #..#. ##### ...#. ...#.
5 ##### #.... ####. ....# ....# #...# .###.
6 ..##. .#... #.... ####. #...# #...# .###.
7 ##### ....# ...#. ..#.. .#... .#... .#...
8 .###. #...# #...# .###. #...# #...# .###.
9 .###. #...# #...# .#### ....# ...#. .##..
. ..... ..... ..... ..... ..... ..... ..#..
, ..... ..... ..... ..... ..... ..#.. .#...
: ..... ..#.. ..... ..... ..... ..#.. .....
! ..#.. ..#.. ..#.. ..#.. ..#.. ..... ..#..
? .###. #...# ....# ...#. ..#.. ..... ..#..
' ..#.. ..#.. ..... ..... ..... ..... .....
" .#.#. .#.#. ..... ..... ..... ..... .....
- ..... ..... ..... .###. ..... ..... .....
+ ..... ..#.. ..#.. ##### ..#.. ..#.. .....
/ ....# ....# ...#. ..#.. .#... #.... #....
% ##..# ##..# ...#. ..#.. .#... #..## #..##
( ...#. ..#.. .#... .#... .#... ..#.. ...#.
) .#... ..#.. ...#. ...#. ...#. ..#.. .#...
* ..... #.#.# .###. ##### .###. #.#.# .....
# .#.#. .#.#. ##### .#.#. ##### .#.#. .#.#.
_ ..... ..... ..... ..... ..... ..... #####
= ..... ..... ##### ..... ##### ..... .....
& .##.. #..#. #.#.. .#... #.#.# #..#. .##.#
@ .###. #...# #.### #.#.# #.### #.... .###.
~ ..#.. ..#.. ##### .###. .#.#. #...# .....
> #.... ##... ###.. ####. ###.. ##... #....
} ..... ##### ##### .###. .###. ..#.. .....
"""
FONT = {" ": ["....."] * 7}
for _line in _F.strip().splitlines():
    _ch, *_rows = _line.split(" ")
    FONT[_ch] = _rows


def text_path(s, x, y, sc):
    d = []
    for i, ch in enumerate(s):
        gx = x + i * 6 * sc
        for r, row in enumerate(FONT.get(ch, FONT["?"])):
            c = 0
            while c < 5:
                if row[c] != "#":
                    c += 1
                    continue
                start = c
                while c < 5 and row[c] == "#":
                    c += 1
                n = (c - start) * sc
                d.append(f"M{gx + start * sc:g} {y + r * sc:g}h{n:g}v{sc:g}h{-n:g}z")
    return "".join(d)


def tw(s, sc):
    return len(s) * 6 * sc - sc


def text(s, x, y, sc=2, fill="#f4f6ff", shadow=True, anchor="start", cls="", outline=None):
    s = s.upper()
    if anchor == "end":
        x -= tw(s, sc)
    elif anchor == "middle":
        x -= tw(s, sc) / 2
    d = text_path(s, x, y, sc)
    out = []
    if outline:
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            out.append(f'<path transform="translate({dx * 3} {dy * 3})" fill="{outline}" d="{d}"/>')
        out.append(f'<path transform="translate(5 7)" fill="#000" fill-opacity=".6" d="{d}"/>')
    if shadow:
        out.append(f'<path transform="translate({sc} {sc})" fill="#000" fill-opacity="0.55" d="{d}"/>')
    out.append(f'<path fill="{fill}" d="{d}"/>')
    inner = "".join(out)
    return f'<g class="{cls}">{inner}</g>' if cls else inner


# ---------------------------------------------------------------- sprite
PAL = {
    "K": "#140d26", "H": "#6a4ce0", "h": "#3e2a9a", "Y": "#ffd34d", "S": "#f5c7a1", "s": "#d99b74",
    "E": "#140d26", "A": "#2c2942", "R": "#2f73e0", "r": "#1d4799", "W": "#eef3ff", "B": "#9a6532",
    "C": "#6af4ff", "c": "#1fa9d1", "D": "#3a2b55",
}


def sorcerer():
    w, h = 21, 27
    g = [["."] * w for _ in range(h)]

    def put(r, c, v):
        if 0 <= r < h and 0 <= c < w:
            g[r][c] = v

    for r in range(5, 26):  # staff
        put(r, 17, "B")
    for r, (a, b) in enumerate([(17, 17), (16, 18), (15, 19), (16, 18), (17, 17)], start=1):  # crystal
        for c in range(a, b + 1):
            put(r, c, "c" if c > 17 or r > 3 else "C")
    put(2, 17, "W")
    for r in range(1, 8):  # hat
        half = (r - 1) * 0.75
        for c in range(round(8.5 - half), round(8.5 + half) + 1):
            put(r, c, "h" if c > 9 else "H")
    put(0, 8, "H")
    put(4, 8, "Y")
    put(5, 8, "Y")
    for c in range(2, 15):  # brim
        put(8, c, "h" if c > 11 else "H")
    for c in range(4, 13):  # hair
        put(9, c, "A")
    for r in (10, 11, 12):  # face
        put(r, 4, "A")
        put(r, 12, "A")
        for c in range(5, 12):
            put(r, c, "S")
    put(11, 7, "E")
    put(11, 9, "E")
    put(12, 11, "s")
    for c in range(6, 11):
        put(13, c, "s" if c in (6, 10) else "S")
    for r in range(14, 25):  # robe
        grow = (r - 14) // 3
        a, b = 5 - grow, 11 + grow
        for c in range(a, b + 1):
            put(r, c, "r" if c < a + 2 else "R")
        put(r, 8, "W")
    for c in range(7, 10):
        put(14, c, "W")
    for c in range(1, 16):
        if g[24][c] != ".":
            put(24, c, "W")
    for c in range(12, 16):  # arm
        put(16, c, "R")
        put(17, c, "r")
    for r in (16, 17):  # hand on staff
        put(r, 16, "S")
        put(r, 17, "S")
    for c in (5, 6, 10, 11):  # boots
        put(25, c, "D")
    out = [row[:] for row in g]  # auto outline
    for r in range(h):
        for c in range(w):
            if g[r][c] != ".":
                continue
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                rr, cc = r + dr, c + dc
                if 0 <= rr < h and 0 <= cc < w and g[rr][cc] != ".":
                    out[r][c] = "K"
                    break
    return out


def sprite_svg(grid, x, y, sc, rows=None, cols=None):
    rows = list(rows or range(len(grid)))
    cols = list(cols or range(len(grid[0])))
    by_color = {}
    for ri, r in enumerate(rows):
        i = 0
        while i < len(cols):
            v = grid[r][cols[i]]
            if v == ".":
                i += 1
                continue
            j = i
            while j < len(cols) and grid[r][cols[j]] == v:
                j += 1
            by_color.setdefault(v, []).append(f"M{x + i * sc} {y + ri * sc}h{(j - i) * sc}v{sc}h{-(j - i) * sc}z")
            i = j
    return "".join(f'<path fill="{PAL[v]}" d="{"".join(d)}"/>' for v, d in by_color.items())


SHORT = {"Jupyter Notebook": "JUPYTER", "Dockerfile": "DOCKER"}

# ---------------------------------------------------------------- building blocks
DEFS = """
<linearGradient id="win" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3550d8"/><stop offset="1" stop-color="#0f1a66"/></linearGradient>
<linearGradient id="hp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9dffa0"/><stop offset="1" stop-color="#2fb54a"/></linearGradient>
<linearGradient id="mp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9fe8ff"/><stop offset="1" stop-color="#2a7de0"/></linearGradient>
<linearGradient id="xp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff2a8"/><stop offset="1" stop-color="#e09a12"/></linearGradient>
<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff6c2"/><stop offset=".5" stop-color="#ffc83a"/><stop offset="1" stop-color="#d9740a"/></linearGradient>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#07061f"/><stop offset=".55" stop-color="#211552"/><stop offset="1" stop-color="#6b2f74"/></linearGradient>
<radialGradient id="glow"><stop offset="0" stop-color="#8ff7ff" stop-opacity=".9"/><stop offset="1" stop-color="#8ff7ff" stop-opacity="0"/></radialGradient>
<radialGradient id="stage" cx=".5" cy=".85" r=".7"><stop offset="0" stop-color="#3b2f7a"/><stop offset="1" stop-color="#0a0b2e"/></radialGradient>
"""
# Every animation leaves its element visible when animations do not run.
STYLE = """<style>
.blink{animation:blink 1s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
.bob{animation:bob 1.1s steps(1) infinite}
@keyframes bob{50%{transform:translateY(-6px)}}
.pulse{animation:pulse 1.6s ease-in-out infinite alternate}
@keyframes pulse{from{opacity:.35}to{opacity:.95}}
.tw{animation:tw 2.4s steps(1) infinite}
@keyframes tw{0%{opacity:1}40%{opacity:.25}60%{opacity:1}}
.rise{animation:rise 2.2s linear infinite}
@keyframes rise{0%{transform:translateY(0);opacity:0}20%{opacity:1}100%{transform:translateY(-46px);opacity:0}}
.grow{transform-box:fill-box;transform-origin:left center;animation:grow 1.4s cubic-bezier(.2,.8,.2,1) backwards}
@keyframes grow{from{transform:scaleX(0)}}
.rise-in{animation:risein 1.2s ease-out backwards}
@keyframes risein{from{opacity:0;transform:translateY(14px)}}
.type{transform-box:fill-box;transform-origin:left center;animation-name:type;animation-fill-mode:backwards}
@keyframes type{from{transform:scaleX(0)}}
</style>"""


def svg(h, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
        f'shape-rendering="crispEdges">{STYLE}<defs>{DEFS}</defs>{body}</svg>\n'
    )


def window(x, y, w, h, title=None):
    s = (
        f'<rect x="{x + 5}" y="{y + 6}" width="{w}" height="{h}" rx="8" fill="#000" fill-opacity=".45"/>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="url(#win)" stroke="#f4f6ff" stroke-width="3"/>'
        f'<rect x="{x + 5}" y="{y + 5}" width="{w - 10}" height="{h - 10}" rx="5" fill="none" stroke="#7d89d8" stroke-width="1.5"/>'
    )
    if title:
        s += text(title, x + 20, y + 16, 2, "#ffd34d")
        s += f'<rect x="{x + 20}" y="{y + 36}" width="{w - 40}" height="2" fill="#7d89d8" opacity=".6"/>'
    return s


def gauge(x, y, w, frac, grad, label, value, delay=0.2):
    frac = max(0.0, min(1.0, frac))
    return (
        text(label, x, y + 1, 2, "#9fb0ff")
        + f'<rect x="{x + 48}" y="{y - 1}" width="{w}" height="16" fill="#060a2e" stroke="#f4f6ff" stroke-width="2"/>'
        + f'<rect class="grow" style="animation-delay:{delay}s" x="{x + 50}" y="{y + 1}" width="{(w - 4) * frac:.1f}" height="12" fill="url(#{grad})"/>'
        + text(value, x + 58 + w + 4, y + 1, 2)
    )


# ---------------------------------------------------------------- scenes
def scene_title(u):
    h = 330
    rnd = random.Random(7)
    b = [f'<rect width="{W}" height="{h}" fill="url(#sky)"/>']
    for i in range(90):
        x, y = rnd.randrange(0, W), rnd.randrange(30, 210)
        size = rnd.choice((2, 2, 2, 3, 4))
        cls = ' class="tw"' if i % 3 == 0 else ""
        b.append(
            f'<rect{cls} style="animation-delay:{rnd.random() * 2.4:.2f}s" x="{x}" y="{y}" width="{size}" height="{size}" '
            f'fill="{rnd.choice(("#ffffff", "#cfd6ff", "#ffe9a8"))}"/>'
        )
    for r in range(-18, 19, 3):  # crescent moon
        for c in range(-18, 19, 3):
            if r * r + c * c <= 18 * 18 and (r + 6) ** 2 + (c - 7) ** 2 > 15 * 15:
                b.append(f'<rect x="{760 + c}" y="{78 + r}" width="3" height="3" fill="#fff1b8"/>')
    for base, amp, color, seed in ((250, 70, "#2a1a55", 3), (275, 45, "#170f38", 9)):  # stepped hills
        rr = random.Random(seed)
        pts, y = [], base
        for x in range(0, W + 16, 16):
            y = max(base - amp, min(base, y + rr.choice((-16, -8, 0, 8, 16))))
            pts.append(f"{x},{y} {x + 16},{y}")
        b.append(f'<polygon fill="{color}" points="0,{h} {" ".join(pts)} {W},{h}"/>')
    b.append('<rect x="120" y="170" width="34" height="120" fill="#100a28"/>')  # lone tower
    b.append('<polygon fill="#100a28" points="112,172 137,138 162,172"/>')
    b.append('<rect class="pulse" x="132" y="192" width="8" height="12" fill="#ffd34d"/>')
    b.append(f'<rect width="{W}" height="26" fill="#000"/><rect y="{h - 26}" width="{W}" height="26" fill="#000"/>')
    b.append('<g class="rise-in" style="animation-delay:.3s">')
    b.append(text(HERO, W / 2, 58, 10, "url(#gold)", shadow=False, anchor="middle", outline="#3a1440"))
    b.append("</g>")
    b.append('<g class="rise-in" style="animation-delay:.9s">')
    b.append(text(SUBTITLE, W / 2, 152, 2, "#cfd6ff", anchor="middle"))
    b.append("</g>")
    b.append(text("> PRESS START", W / 2, 226, 3, "#ffffff", anchor="middle", cls="blink"))
    b.append(text(f"{dt.date.today().year}  {u['name'] or u['login']}", W / 2, h - 17, 1, "#8b8fb8", shadow=False, anchor="middle"))
    return svg(h, "".join(b))


def scene_dialog(grid):
    """A dialog box that streams several pages in a loop, typewriter style.

    Pure CSS: each line, cursor and page gets its own keyframes on one shared
    cycle. Without animation support only the first page is shown, fully typed.
    """
    h = 172
    cps, hold, gap, start = 0.045, 2.4, 0.35, 0.5  # seconds per char, page hold, line gap, intro
    x0, y0, lh = 176, 62, 22

    # timeline
    pages, t = [], start
    for lines in DIALOG:
        p = {"start": t, "lines": []}
        for line in lines:
            dur = len(line) * cps
            p["lines"].append((line, t, t + dur))
            t += dur + gap
        p["typed"] = t - gap
        t = p["typed"] + hold
        p["end"] = t
        pages.append(p)
    total = t
    pct = lambda sec: f"{100 * sec / total:.3f}%"  # noqa: E731

    css, b = [], [window(10, 10, W - 20, h - 24)]
    b.append('<rect x="32" y="32" width="122" height="112" fill="url(#stage)"/>')
    b.append(sprite_svg(grid, 28, 38, 6, rows=range(0, 18), cols=range(0, 21)))
    # talking mouth: visible only while a line is typing
    talk = ["0%{opacity:0;animation-timing-function:step-end}"]
    for p in pages:
        for _, s0, s1 in p["lines"]:
            talk.append(f"{pct(s0)}{{opacity:1;animation-timing-function:step-end}}{pct(s1)}{{opacity:0;animation-timing-function:step-end}}")
    css.append("@keyframes talk{" + "".join(talk) + "}")
    b.append(
        f'<g style="opacity:0;animation:talk {total:.2f}s infinite"><rect class="chat" x="76" y="110" width="6" height="6" fill="#8a2f3a"/></g>'
    )
    b.append('<rect x="32" y="32" width="122" height="112" fill="none" stroke="#f4f6ff" stroke-width="2"/>')
    b.append(text("RYAS", x0, 32, 2, "#ffd34d"))

    k = 0
    for pi, p in enumerate(pages):
        css.append(
            f"@keyframes pg{pi}{{0%{{opacity:0;animation-timing-function:step-end}}"
            f"{pct(p['start'])}{{opacity:1;animation-timing-function:step-end}}"
            f"{pct(p['end'] - 0.001)}{{opacity:0;animation-timing-function:step-end}}100%{{opacity:0}}}}"
        )
        b.append(f'<g style="opacity:{1 if pi == 0 else 0};animation:pg{pi} {total:.2f}s infinite">')
        for li, (line, s0, s1) in enumerate(p["lines"]):
            n, y = len(line), y0 + li * lh
            width = n * 12
            nxt = p["lines"][li + 1][1] if li + 1 < len(p["lines"]) else p["end"]
            css.append(
                f"@keyframes ty{k}{{0%{{transform:scaleX(0);animation-timing-function:step-end}}"
                f"{pct(s0)}{{transform:scaleX(0);animation-timing-function:steps({n},end)}}"
                f"{pct(s1)}{{transform:scaleX(1)}}100%{{transform:scaleX(1)}}}}"
            )
            css.append(
                f"@keyframes cu{k}{{0%{{opacity:0;transform:translateX(0);animation-timing-function:step-end}}"
                f"{pct(s0)}{{opacity:1;transform:translateX(0);animation-timing-function:steps({n},end)}}"
                f"{pct(s1)}{{opacity:1;transform:translateX({width}px);animation-timing-function:step-end}}"
                f"{pct(nxt - 0.001)}{{opacity:0;transform:translateX({width}px)}}100%{{opacity:0}}}}"
            )
            b.append(
                f'<clipPath id="tl{k}"><rect style="transform-box:fill-box;transform-origin:left center;'
                f'animation:ty{k} {total:.2f}s infinite" x="{x0}" y="{y - 2}" width="{width + 2}" height="20"/></clipPath>'
            )
            b.append(f'<g clip-path="url(#tl{k})">{text(line, x0, y, 2)}</g>')
            b.append(
                f'<g style="opacity:0;animation:cu{k} {total:.2f}s infinite">'
                f'<rect class="blink" x="{x0 + 2}" y="{y}" width="8" height="14" fill="#9fe8ff"/></g>'
            )
            k += 1
        b.append("</g>")
    # "more" arrow: only while a fully typed page is on hold
    arrow = ["0%{opacity:0;animation-timing-function:step-end}"]
    for p in pages:
        arrow.append(f"{pct(p['typed'])}{{opacity:1;animation-timing-function:step-end}}{pct(p['end'] - 0.001)}{{opacity:0;animation-timing-function:step-end}}")
    css.append("@keyframes more{" + "".join(arrow) + "}")
    b.append(f'<g style="animation:more {total:.2f}s infinite">{text("}", W - 48, h - 44, 2, "#ffd34d", cls="blink")}</g>')
    css.append(".chat{animation:chat .16s steps(1) infinite}@keyframes chat{50%{opacity:0}}")
    return svg(h, "<style>" + "".join(css) + "</style>" + "".join(b))


def scene_status(u, grid):
    repos = u["repositories"]["nodes"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    cur, longest = streaks(days)
    contrib = cal["totalContributions"]
    prs = u["pullRequests"]["totalCount"]
    stars = sum(r["stargazerCount"] for r in repos)
    lv = min(99, contrib // 50)
    hp_max = max(500, math.ceil((contrib + 1) / 500) * 500)
    mp_max = max(50, math.ceil((prs + 1) / 50) * 50)

    b = [window(10, 10, W - 20, 232)]
    b.append('<rect x="32" y="32" width="176" height="188" fill="url(#stage)"/>')
    b.append('<ellipse cx="114" cy="206" rx="46" ry="7" fill="#000" fill-opacity=".45"/>')
    b.append('<circle class="pulse" cx="167" cy="68" r="28" fill="url(#glow)"/>')
    b.append(f'<g class="bob">{sprite_svg(grid, 51, 48, 6)}</g>')
    rnd = random.Random(5)
    for i in range(7):
        x, y = 146 + rnd.randrange(0, 44), 74 + rnd.randrange(0, 50)
        b.append(f'<rect class="rise" style="animation-delay:{i * 0.31:.2f}s" x="{x}" y="{y}" width="3" height="3" fill="#bdfcff"/>')
    b.append('<rect x="32" y="32" width="176" height="188" fill="none" stroke="#f4f6ff" stroke-width="2"/>')
    b.append(text(HERO, 236, 34, 4, "#ffd34d"))
    b.append(text(f"LV {lv}", W - 34, 34, 4, "#ffffff", anchor="end"))
    b.append(text(CLASS, 236, 74, 2, "#9fe8ff"))
    b.append(text(f"ON QUEST SINCE {u['createdAt'][:4]}", W - 34, 74, 2, "#9fb0ff", anchor="end"))
    b.append(gauge(236, 108, 380, contrib / hp_max, "hp", "HP", f"{contrib}/{hp_max}", 0.3))
    b.append(gauge(236, 138, 380, prs / mp_max, "mp", "MP", f"{prs}/{mp_max}", 0.5))
    b.append(gauge(236, 168, 380, (contrib % 50) / 50, "xp", "EXP", f"NEXT {50 - contrib % 50}", 0.7))
    b.append(text(f"GOLD {stars}G", 236, 204, 2, "#ffd34d"))
    b.append(text(f"PARTY {u['followers']['totalCount']}", 400, 204, 2))
    b.append(text(f"COMBO {cur}", 540, 204, 2))
    b.append(text(f"MAX COMBO {longest}", W - 34, 204, 2, anchor="end"))

    y0 = 258
    b.append(window(10, y0, 424, 236, "AFFINITY"))
    totals, colors = {}, {}
    for r in repos:
        for e in r["languages"]["edges"]:
            n = e["node"]["name"]
            totals[n] = totals.get(n, 0) + e["size"]
            colors[n] = e["node"]["color"] or "#cccccc"
    grand = sum(totals.values()) or 1
    top = sorted(totals.items(), key=lambda kv: -kv[1])[:7]
    peak = top[0][1] if top else 1
    for i, (name, size) in enumerate(top):
        y = y0 + 54 + i * 24
        b.append(f'<rect x="30" y="{y + 1}" width="12" height="12" fill="{colors[name]}" stroke="#000" stroke-width="1"/>')
        b.append(text(SHORT.get(name, name)[:13], 52, y, 2))
        b.append(f'<rect x="222" y="{y + 1}" width="126" height="12" fill="#060a2e"/>')
        b.append(
            f'<rect class="grow" style="animation-delay:{0.4 + i * 0.08:.2f}s" x="222" y="{y + 1}" '
            f'width="{126 * size / peak:.1f}" height="12" fill="{colors[name]}"/>'
        )
        b.append(text(f"{100 * size / grand:.0f}%", 410, y, 2, "#cfd6ff", anchor="end"))

    b.append(window(446, y0, 424, 236, "EQUIPMENT"))
    for i, (slot, item) in enumerate(EQUIPMENT):
        y = y0 + 54 + i * 24
        b.append(text(slot, 466, y, 2, "#9fb0ff"))
        b.append(text(item, 594, y, 2))

    y1 = y0 + 252
    hs = 90 + max(len(v) for _, v in SKILLS) * 24
    b.append(window(10, y1, W - 20, hs, "SKILLS"))
    widths = [max(tw(g, 2), *(18 + tw(i, 2) for i in items)) for g, items in SKILLS]
    gap = (W - 68 - sum(widths)) / (len(SKILLS) - 1)
    for ci, (group, items) in enumerate(SKILLS):
        x = 34 + sum(widths[:ci]) + gap * ci
        b.append(text(group, x, y1 + 52, 2, "#9fe8ff"))
        for i, item in enumerate(items):
            b.append(text("~", x, y1 + 80 + i * 24, 2, "#ffd34d"))
            b.append(text(item, x + 18, y1 + 80 + i * 24, 2))
    return svg(y1 + hs + 16, "".join(b))


def wrap(s, n):
    lines, cur = [], ""
    for wd in s.split():
        if cur and len(cur) + len(wd) + 1 > n:
            lines.append(cur)
            cur = wd
        else:
            cur = f"{cur} {wd}".strip()
    return lines + ([cur] if cur else [])


def scene_quests(repos, now):
    row_h = 104
    h = 66 + row_h * len(repos) + 22
    b = [window(10, 10, W - 20, h - 24, "QUEST LOG")]
    for i, r in enumerate(repos):
        y = 66 + i * row_h
        if i:
            b.append(f'<rect x="30" y="{y - 13}" width="{W - 60}" height="2" fill="#7d89d8" opacity=".45"/>')
        pushed = dt.datetime.fromisoformat(r["pushedAt"].replace("Z", "+00:00"))
        status, scol = ("ACTIVE", "#7dff8a") if (now - pushed).days <= 60 else ("CLEARED", "#ffd34d")
        if i == 0:
            b.append(text(">", 30, y, 2, "#ffffff", cls="blink"))
        b.append(text(r["name"], 50, y, 2, "#ffd34d"))
        b.append(text(status, W - 34, y, 2, scol, anchor="end"))
        desc = r["description"] or "UNCHARTED LANDS. FORGED IN " + ", ".join(e["node"]["name"] for e in r["languages"]["edges"][:3])
        for j, line in enumerate(wrap(desc.upper(), 64)[:2]):
            b.append(text(line, 50, y + 24 + j * 20, 2, "#e6e9ff"))
        lang = r["primaryLanguage"] or {"name": "MIXED", "color": "#cccccc"}
        my = y + 72
        b.append(f'<rect x="50" y="{my + 1}" width="12" height="12" fill="{lang["color"] or "#ccc"}" stroke="#000"/>')
        b.append(text(f"ELEMENT {lang['name']}", 70, my, 2, "#9fb0ff"))
        b.append(text(f"~ {r['stargazerCount']}   FORK {r['forkCount']}", W - 34, my, 2, "#cfd6ff", anchor="end"))
    return svg(h, "".join(b))


def scene_log(u):
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    _, longest = streaks(days)
    nonzero = sorted(d["contributionCount"] for d in days if d["contributionCount"])
    q = [nonzero[int(len(nonzero) * f)] for f in (0.25, 0.5, 0.85)] if nonzero else [1, 1, 1]
    palette = ["#1b2466", "#3f4fbf", "#7b5cff", "#c77dff", "#ffd34d"]

    def level(c):
        if not c:
            return 0
        return 1 if c <= q[0] else 2 if c <= q[1] else 3 if c <= q[2] else 4

    cell, gap = 12, 3
    gx = round((W - len(weeks) * (cell + gap)) / 2 + 14)
    gy = 84
    h = gy + 7 * (cell + gap) + 72
    b = [window(10, 10, W - 20, h - 24, "ADVENTURE LOG  /  LAST 52 WEEKS")]
    last = -10
    for i, wk in enumerate(weeks):
        x = gx + i * (cell + gap)
        for d in wk["contributionDays"]:
            y = gy + d["weekday"] * (cell + gap)
            b.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{palette[level(d["contributionCount"])]}"/>')
        first = dt.date.fromisoformat(wk["contributionDays"][0]["date"])
        if any(dt.date.fromisoformat(d["date"]).day == 1 for d in wk["contributionDays"]) and i - last >= 4:
            month = (first + dt.timedelta(days=6)).strftime("%b")
            b.append(text(month, x, gy - 14, 1, "#9fb0ff", shadow=False))
            last = i
    for k, name in ((1, "MON"), (3, "WED"), (5, "FRI")):
        b.append(text(name, gx - 24, gy + k * (cell + gap) + 3, 1, "#9fb0ff", shadow=False))
    yb = gy + 7 * (cell + gap) + 18
    b.append(text(f"{cal['totalContributions']} BATTLES WON", 34, yb, 2))
    b.append(text(f"MAX COMBO {longest} DAYS", 360, yb, 2, "#ffd34d"))
    lx = W - 34 - tw("MORE", 1) - 6 - 5 * 16
    b.append(text("LESS", lx - 6 - tw("LESS", 1), yb + 4, 1, "#9fb0ff", shadow=False))
    for k, c in enumerate(palette):
        b.append(f'<rect x="{lx + k * 16}" y="{yb + 1}" width="12" height="12" fill="{c}"/>')
    b.append(text("MORE", lx + 5 * 16 + 2, yb + 4, 1, "#9fb0ff", shadow=False))
    return svg(h, "".join(b))


# ---------------------------------------------------------------- main
def main():
    login, featured = sys.argv[1], sys.argv[2:]
    u = fetch(os.environ["GITHUB_TOKEN"], login)
    now = dt.datetime.now(dt.timezone.utc)
    by_name = {r["name"]: r for r in u["repositories"]["nodes"]}
    missing = [n for n in featured if n not in by_name]
    if missing:
        sys.exit(f"Featured repos not found among public repos: {missing}")
    grid = sorcerer()
    OUT.mkdir(exist_ok=True)
    (OUT / "title.svg").write_text(scene_title(u))
    (OUT / "dialog.svg").write_text(scene_dialog(grid))
    (OUT / "status.svg").write_text(scene_status(u, grid))
    (OUT / "quests.svg").write_text(scene_quests([by_name[n] for n in featured], now))
    (OUT / "log.svg").write_text(scene_log(u))


if __name__ == "__main__":
    main()
