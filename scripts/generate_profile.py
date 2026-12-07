"""Render the profile as a 1970s computing-center artifact.

  assets/printout.svg  green-bar fanfold printout: job separator page + profile report
  assets/deck.svg      punch-card deck of featured repositories (real IBM 029 Hollerith codes)

Usage: GITHUB_TOKEN=... python scripts/generate_profile.py <login> <repo> [<repo> ...]
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.request
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets"

# ---------------------------------------------------------------- profile text
DISCIPLINE = "MACHINE LEARNING, DEEP LEARNING, LARGE LANGUAGE MODELS"
SPECIALTY = "COMPUTER VISION, NLP, AI MODEL DEVELOPMENT"
CURRENT = "LLM INFERENCE (HAND-WRITTEN PTX/CUDA), AI AGENT TOOLING"
TAGLINES = [
    "MACHINE LEARNING  *  DEEP LEARNING  *  LARGE LANGUAGE MODELS",
    "COMPUTER VISION  *  NLP  *  GPU KERNELS  *  AI AGENTS",
]
SOFTWARE = [
    ("LANGUAGES", "PYTHON  TYPESCRIPT  JAVASCRIPT  GO  RUST  C++  C  BASH"),
    ("AI / ML", "PYTORCH  TENSORFLOW  SCIKIT-LEARN  OPENCV  CUDA  HUGGING FACE  YOLO"),
    ("WEB / BACKEND", "REACT  NEXT.JS  NODE.JS  FASTAPI  FLASK  POSTGRESQL"),
    ("OPERATIONS", "DOCKER  LINUX  GIT  GITHUB ACTIONS"),
]

# ---------------------------------------------------------------- data
QUERY = """
query($login: String!) {
  user(login: $login) {
    name login databaseId createdAt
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
        name description stargazerCount forkCount
        primaryLanguage { name }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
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
    tail = counts[:-1] if counts and counts[-1] == 0 else counts  # today may not have started
    for c in reversed(tail):
        if not c:
            break
        current += 1
    return current, longest


# ---------------------------------------------------------------- printout
COLS, CW, LH, FS = 100, 7.8, 17, 13
STRIP, GUTTER, RIGHT = 40, 30, 24
PAPER_W = STRIP * 2 + GUTTER + COLS * CW + RIGHT
MARGIN = 14
PAD_LINES = 2
MONO = "'Courier New',Courier,'Liberation Mono','Nimbus Mono PS',monospace"

BLOCK = {
    "R": ["######.", "#.....#", "#.....#", "######.", "#...#..", "#....#.", "#.....#"],
    "Y": ["#.....#", ".#...#.", "..#.#..", "...#...", "...#...", "...#...", "...#..."],
    "A": ["..###..", ".#...#.", "#.....#", "#.....#", "#######", "#.....#", "#.....#"],
    "S": [".#####.", "#.....#", "#......", ".#####.", "......#", "#.....#", ".#####."],
    "K": ["#....#.", "#...#..", "#..#...", "###....", "#..#...", "#...#..", "#....#."],
}


def banner(word):
    rows = []
    for r in range(7):
        line = "  ".join("".join(ch * 2 if px == "#" else "  " for px in BLOCK[ch][r]) for ch in word)
        rows += [line, line]
    return rows


def center(s):
    return s.center(COLS).rstrip()


def dots(label, value, width):
    value = str(value)
    return f"{label} {'.' * max(2, width - len(label) - len(value) - 2)} {value}"


def separator_page(u, now):
    stamp = now.strftime("%I.%M.%S %p %d %b %y").upper().lstrip("0")
    job = f"JOB{u['databaseId'] % 100000:05d}"
    head = f"****A  START  {job}  {u['login'].upper()}  ROOM GH01  {stamp}  PRT1  START  A****"
    head = center(head)
    lines = [head, head, ""]
    lines += [center(l) for l in banner(u["login"].upper())]
    lines += ["", center("  ".join(" ".join(w) for w in (u["name"] or u["login"]).upper().split())), ""]
    lines += [center(t) for t in TAGLINES]
    lines += ["", head, head]
    return lines


def report_page(u, now):
    repos = u["repositories"]["nodes"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    cur, longest = streaks(days)
    since = dt.datetime.fromisoformat(u["createdAt"].replace("Z", "+00:00")).strftime("%b %Y").upper()

    L = []
    L.append(f"{u['login'].upper()}.PROFILE.REPORT".ljust(36) + "OPERATOR PROFILE REPORT".ljust(52) + "PAGE 0001")
    L.append(f"PGM=PRF001  RUN {now:%d %b %y %H.%M} UTC".upper().ljust(88) + "LEVEL 26.12")
    L.append("-" * COLS)
    L.append("1. OPERATOR")
    L.append(f"   NAME ................ {(u['name'] or u['login']).upper()}")
    L.append(f"   HANDLE .............. @{u['login'].upper()}")
    L.append(f"   ON SYSTEM SINCE ..... {since}")
    L.append(f"   DISCIPLINE .......... {DISCIPLINE}")
    L.append(f"   SPECIALTY ........... {SPECIALTY}")
    L.append(f"   CURRENT WORK ........ {CURRENT}")
    L.append("")
    L.append("2. INSTALLED SOFTWARE")
    for label, value in SOFTWARE:
        L.append(f"   {label} {'.' * (20 - len(label))} {value}")
    L.append("")
    L.append("3. JOB STATISTICS")
    left = [
        ("STARS EARNED", sum(r["stargazerCount"] for r in repos)),
        ("CONTRIBUTIONS, 52 WEEKS", f"{cal['totalContributions']:,}"),
        ("CURRENT STREAK", f"{cur} DAYS"),
    ]
    right = [
        ("PUBLIC REPOSITORIES", u["repositories"]["totalCount"]),
        ("PULL REQUESTS", u["pullRequests"]["totalCount"]),
        ("LONGEST STREAK", f"{longest} DAYS"),
    ]
    for (a, av), (b, bv) in zip(left, right):
        L.append("   " + dots(a, av, 44) + "     " + dots(b, bv, 44))
    L.append("")
    L.append("4. LANGUAGE UTILIZATION  (BYTES OF SOURCE, PUBLIC REPOSITORIES)")
    totals = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            totals[e["node"]["name"]] = totals.get(e["node"]["name"], 0) + e["size"]
    top = sorted(totals.items(), key=lambda kv: -kv[1])[:8]
    grand = sum(totals.values()) or 1
    peak = top[0][1] if top else 1
    for name, size in top:
        bar = "#" * max(1, round(56 * size / peak))
        L.append(f"   {name.upper():<18}|{bar:<56}| {100 * size / grand:5.1f}%")
    L.append("")
    L.append("5. ACTIVITY LOG, LAST 52 WEEKS".ljust(56) + ".=NONE  :=LOW  +=MED  #=HIGH  @=PEAK")
    L += activity(cal["weeks"])
    L.append("")
    L.append(center("*** END OF REPORT ***"))
    return L


def activity(weeks):
    nonzero = sorted(d["contributionCount"] for w in weeks for d in w["contributionDays"] if d["contributionCount"])
    q = [nonzero[int(len(nonzero) * f)] for f in (0.25, 0.5, 0.85)] if nonzero else [1, 1, 1]

    def mark(c):
        if not c:
            return "."
        return ":" if c <= q[0] else "+" if c <= q[1] else "#" if c <= q[2] else "@"

    grid = [[" "] * len(weeks) for _ in range(7)]
    months = [" "] * (len(weeks) + 4)
    for i, w in enumerate(weeks):
        for d in w["contributionDays"]:
            grid[d["weekday"]][i] = mark(d["contributionCount"])
            date = dt.date.fromisoformat(d["date"])
            if date.day == 1 and " " == months[i] and all(m == " " for m in months[max(0, i - 1):i]):
                months[i:i + 3] = date.strftime("%b").upper()
    pad = "   " + " " * 6
    out = [pad + "".join(months).rstrip()]
    for wd, name in enumerate(["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]):
        out.append(f"   {name}   " + "".join(grid[wd]))
    return out


def printout(pages, animate_first=True):
    page_h = [(len(p) + PAD_LINES * 2) * LH for p in pages]
    h = sum(page_h)
    W, H = PAPER_W + MARGIN * 2, h + MARGIN * 2
    x0, y0 = MARGIN, MARGIN
    tx = x0 + STRIP + GUTTER
    body_l, body_r = x0 + STRIP, x0 + PAPER_W - STRIP

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H}" viewBox="0 0 {W:.0f} {H}">']
    s.append(
        "<style>"
        f"text{{font-family:{MONO};}}"
        f".t{{font-size:{FS}px;font-weight:700;fill:#232a24;stroke:#232a24;stroke-width:0.35px;}}"
        ".n{font-size:7px;fill:#7fae86;}"
        "@keyframes pr{from{opacity:0}to{opacity:0}}"
        ".p{animation:pr 1ms linear backwards;}"
        "</style>"
    )
    s.append(
        "<defs>"
        '<filter id="ink" x="-2%" y="-2%" width="104%" height="104%">'
        '<feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="2" seed="7" result="n"/>'
        '<feDisplacementMap in="SourceGraphic" in2="n" scale="1.3"/>'
        '<feGaussianBlur stdDeviation="0.18"/></filter>'
        '<filter id="shadow" x="-5%" y="-5%" width="110%" height="110%">'
        '<feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#000" flood-opacity="0.35"/></filter>'
        f'<mask id="holes" maskUnits="userSpaceOnUse" x="0" y="0" width="{W:.0f}" height="{H}">'
        f'<rect width="{W:.0f}" height="{H}" fill="#fff"/>'
    )
    pitch = LH * 3
    for i in range(int(h // pitch) + 1):
        cy = y0 + pitch / 2 + i * pitch
        if cy < y0 + h - 6:
            s.append(f'<circle cx="{x0 + STRIP / 2}" cy="{cy}" r="6.5" fill="#000"/>')
            s.append(f'<circle cx="{x0 + PAPER_W - STRIP / 2}" cy="{cy}" r="6.5" fill="#000"/>')
    s.append("</mask></defs>")

    s.append('<g mask="url(#holes)"><g filter="url(#shadow)">')
    s.append(f'<rect x="{x0}" y="{y0}" width="{PAPER_W}" height="{h}" fill="#f6f3e8"/>')
    s.append("</g>")
    # green bars, line numbers, perforations
    y = y0
    for pi, ph in enumerate(page_h):
        n = ph // LH
        for b in range(0, n, 6):
            s.append(f'<rect x="{body_l}" y="{y + b * LH}" width="{body_r - body_l}" height="{min(3, n - b) * LH}" fill="#cfe5cc" opacity="0.75"/>')
        for k in range(n):
            s.append(f'<text class="n" x="{body_l + 8}" y="{y + k * LH + LH - 5}">{k + 1:02d}</text>')
        if pi:
            s.append(f'<line x1="{x0}" y1="{y}" x2="{x0 + PAPER_W}" y2="{y}" stroke="#a9a28a" stroke-width="1" stroke-dasharray="2 3"/>')
        y += ph
    for xl in (body_l, body_r):
        s.append(f'<line x1="{xl}" y1="{y0}" x2="{xl}" y2="{y0 + h}" stroke="#bdb7a0" stroke-width="1" stroke-dasharray="1 3"/>')

    # text
    s.append('<g filter="url(#ink)">')
    y, k = y0, 0
    for pi, page in enumerate(pages):
        for li, line in enumerate(page):
            if not line.strip():
                continue
            ly = y + (li + PAD_LINES) * LH + LH - 4
            text = line.rstrip()
            cls = "t p" if animate_first and pi == 0 else "t"
            style = f' style="animation-delay:{0.3 + 0.12 * li:.2f}s"' if "p" in cls else ""
            s.append(
                f'<text class="{cls}"{style} x="{tx}" y="{ly}" textLength="{len(text) * CW:.1f}" '
                f'lengthAdjust="spacing" xml:space="preserve">{escape(text)}</text>'
            )
        y += page_h[pi]
    s.append("</g></g></svg>")
    return "\n".join(s) + "\n"


# ---------------------------------------------------------------- punch cards
# IBM 029 keypunch code: rows are 12, 11, 0..9
H029 = {" ": []}
for i, c in enumerate("123456789"):
    H029[c] = [int(c)]
H029["0"] = [0]
for i, c in enumerate("ABCDEFGHI"):
    H029[c] = [12, i + 1]
for i, c in enumerate("JKLMNOPQR"):
    H029[c] = [11, i + 1]
for i, c in enumerate("STUVWXYZ"):
    H029[c] = [0, i + 2]
H029.update({
    "&": [12], "-": [11], "/": [0, 1], ".": [12, 3, 8], "<": [12, 4, 8], "(": [12, 5, 8], "+": [12, 6, 8],
    "|": [12, 7, 8], "!": [11, 2, 8], "$": [11, 3, 8], "*": [11, 4, 8], ")": [11, 5, 8], ";": [11, 6, 8],
    ",": [0, 3, 8], "%": [0, 4, 8], "_": [0, 5, 8], ">": [0, 6, 8], "?": [0, 7, 8], ":": [2, 8], "#": [3, 8],
    "@": [4, 8], "'": [5, 8], "=": [6, 8], '"': [7, 8],
})
ROWS = [12, 11, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
STOCK = ["#efe2b8", "#d8e6cc", "#efd3cb", "#d3e0ea"]


def card_text(repo):
    desc = repo["description"] or "LANGUAGES: " + ", ".join(e["node"]["name"] for e in repo["languages"]["edges"][:4])
    name = f"{repo['name'].upper():<20}"
    desc = desc.upper()
    if len(name) + len(desc) > 80:
        desc = re.sub(r"\s*\(.*?\)", "", desc)
    while len(name) + len(desc) > 80:
        desc = desc.rsplit(" ", 1)[0]
    return "".join(c if c in H029 else " " for c in name + desc)


def card(repo, idx, cx, cy, W, rot, full):
    inch = W / 7.375
    H = 3.25 * inch
    col = lambda c: (0.251 + c * 0.087) * inch  # noqa: E731
    row = lambda r: 0.25 * inch * (ROWS.index(r) + 1)  # noqa: E731
    hw, hh = 0.055 * inch, 0.125 * inch
    text = card_text(repo)
    mid = f"m{idx}"

    s = [f'<g transform="translate({cx},{cy}) rotate({rot} {W / 2} {H / 2})">']
    s.append(f'<mask id="{mid}" maskUnits="userSpaceOnUse" x="-20" y="-20" width="{W + 40}" height="{H + 40}">')
    s.append(f'<rect x="-20" y="-20" width="{W + 40}" height="{H + 40}" fill="#fff"/>')
    for c, ch in enumerate(text):
        for r in H029[ch]:
            s.append(f'<rect x="{col(c) - hw / 2:.1f}" y="{row(r) - hh / 2:.1f}" width="{hw:.1f}" height="{hh:.1f}" rx="0.8" fill="#000"/>')
    s.append("</mask>")
    cut = 0.25 * inch
    s.append(f'<g mask="url(#{mid})">')
    s.append(
        f'<path filter="url(#cshadow)" d="M{cut} 0 H{W} V{H} H0 V{cut * 1.6} Z" fill="{STOCK[idx % len(STOCK)]}"/>'
    )
    # printed digits rows 0-9 and column numbers
    span = 80 * 0.087 * inch
    x_start = col(0) - 0.0435 * inch
    for r in range(10):
        s.append(
            f'<text class="d" x="{x_start:.1f}" y="{row(r) + 3.5:.1f}" textLength="{span:.1f}" '
            f'lengthAdjust="spacing">{str(r) * 80}</text>'
        )
    for c in range(80):
        for r in (0, 9):
            s.append(f'<text class="cn" x="{col(c):.1f}" y="{row(r) + 0.11 * inch:.1f}">{c + 1}</text>')
    # interpreted line printed by the keypunch
    s.append(
        f'<text class="kp" x="{x_start:.1f}" y="{0.15 * inch:.1f}" textLength="{span:.1f}" '
        f'lengthAdjust="spacing" xml:space="preserve">{escape(text.rstrip().ljust(80))}</text>'
    )
    # rubber stamp
    lang = (repo["primaryLanguage"] or {}).get("name", "MIXED").upper()
    stamp = f"{lang}  /  {repo['stargazerCount']} STARS  /  {repo['forkCount']} FORKS"
    sw = len(stamp) * 9.6 + 28
    sx, sy = W - sw - 0.35 * inch, 0.36 * inch
    s.append(f'<g class="stamp" transform="rotate({-3 + idx % 2 * 1.5} {sx + sw / 2} {sy + 20})" filter="url(#stampfx)">')
    s.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="38" rx="3" fill="none" stroke="#b3261e" stroke-width="2.6"/>')
    s.append(f'<rect x="{sx + 4}" y="{sy + 4}" width="{sw - 8}" height="30" rx="2" fill="none" stroke="#b3261e" stroke-width="1"/>')
    s.append(f'<text class="st" x="{sx + sw / 2}" y="{sy + 25}" text-anchor="middle">{escape(stamp)}</text>')
    s.append("</g>")
    if full:
        s.append(f'<text class="ft" x="{col(0):.1f}" y="{H - 0.06 * inch:.1f}">FORM RK-5081  /  FEATURED PROGRAMS DECK</text>')
    s.append("</g>")
    for c, ch in enumerate(text):
        for r in H029[ch]:
            s.append(f'<rect class="hole" x="{col(c) - hw / 2:.1f}" y="{row(r) - hh / 2:.1f}" width="{hw:.1f}" height="{hh:.1f}" rx="0.8"/>')
    s.append("</g>")
    return s, H


def deck(repos):
    W, off, m = 860, 104, 18
    H = W / 7.375 * 3.25
    total_h = m * 2 + off * (len(repos) - 1) + H
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W + m * 2}" height="{total_h:.0f}" viewBox="0 0 {W + m * 2} {total_h:.0f}">']
    s.append(
        "<style>"
        f"text{{font-family:{MONO};}}"
        ".d{font-size:9.5px;fill:#9c8f6a;}"
        ".cn{font-size:5px;fill:#9c8f6a;text-anchor:middle;}"
        ".kp{font-size:11.5px;font-weight:700;fill:#2a2a2a;}"
        ".st{font-size:15px;font-weight:700;fill:#b3261e;letter-spacing:1px;}"
        ".hole{fill:rgba(0,0,0,0.28);stroke:rgba(60,45,20,0.55);stroke-width:0.9px;}"
        ".ft{font-size:8px;fill:#8a7d58;letter-spacing:1px;}"
        "</style>"
        "<defs>"
        '<filter id="cshadow" x="-3%" y="-6%" width="106%" height="116%">'
        '<feDropShadow dx="0" dy="2" stdDeviation="2.5" flood-color="#000" flood-opacity="0.35"/></filter>'
        '<filter id="stampfx"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="3" result="n"/>'
        '<feColorMatrix in="n" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -3 2.1" result="m"/>'
        '<feComposite in="SourceGraphic" in2="m" operator="in" result="c"/>'
        '<feComponentTransfer in="c"><feFuncA type="linear" slope="0.88"/></feComponentTransfer></filter>'
        "</defs>"
    )
    rots = [-0.7, 0.5, -0.35, 0.25]
    for i, repo in enumerate(repos):
        part, _ = card(repo, i, m, m + i * off, W, rots[i % 4], i == len(repos) - 1)
        s += part
    s.append("</svg>")
    return "\n".join(s) + "\n"


# ---------------------------------------------------------------- main
def main():
    login, featured = sys.argv[1], sys.argv[2:]
    u = fetch(os.environ["GITHUB_TOKEN"], login)
    now = dt.datetime.now(dt.timezone.utc)
    OUT.mkdir(exist_ok=True)
    (OUT / "printout.svg").write_text(printout([separator_page(u, now), report_page(u, now)]))
    by_name = {r["name"]: r for r in u["repositories"]["nodes"]}
    missing = [n for n in featured if n not in by_name]
    if missing:
        sys.exit(f"Featured repos not found among public repos: {missing}")
    (OUT / "deck.svg").write_text(deck([by_name[n] for n in featured]))


if __name__ == "__main__":
    main()
