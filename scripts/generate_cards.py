"""Render profile stat cards as SVG from the GitHub GraphQL API.

Usage: GITHUB_TOKEN=... python scripts/generate_cards.py <username> <repo> [<repo> ...]
Writes assets/stats.svg, assets/top-langs.svg and assets/pin-<repo>.svg.
"""
import json
import os
import sys
import urllib.request
from html import escape
from pathlib import Path

BG, BORDER, TITLE, TEXT, MUTED, ICON = "#1a1b27", "#2a2e42", "#70a5fd", "#c0caf5", "#8b93b8", "#bf91f3"
STAR = "M8 .25a.75.75 0 01.673.418l1.882 3.815 4.21.612a.75.75 0 01.416 1.279l-3.046 2.97.719 4.192a.75.75 0 01-1.088.791L8 12.347l-3.766 1.98a.75.75 0 01-1.088-.79l.72-4.194L.818 6.374a.75.75 0 01.416-1.28l4.21-.611L7.327.668A.75.75 0 018 .25z"
FORK = "M5 3.25a.75.75 0 11-1.5 0 .75.75 0 011.5 0zm0 2.122a2.25 2.25 0 10-1.5 0v.878A2.25 2.25 0 005.75 8.5h1.5v2.128a2.251 2.251 0 101.5 0V8.5h1.5a2.25 2.25 0 002.25-2.25v-.878a2.25 2.25 0 10-1.5 0v.878a.75.75 0 01-.75.75h-4.5A.75.75 0 015 6.25v-.878zm3.75 7.378a.75.75 0 11-1.5 0 .75.75 0 011.5 0zm3-8.75a.75.75 0 100-1.5.75.75 0 000 1.5z"
FONT = "font-family:'Segoe UI',Ubuntu,'Helvetica Neue',Sans-Serif"
OUT = Path(__file__).resolve().parent.parent / "assets"

QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
    }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      totalCount
      nodes {
        name
        description
        stargazerCount
        forkCount
        primaryLanguage { name color }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""


def gql(token, login):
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


def card(width, height, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" style="{FONT}">'
        f'<rect x="0.5" y="0.5" rx="6" width="{width - 1}" height="{height - 1}" fill="{BG}" stroke="{BORDER}"/>'
        f"{body}</svg>\n"
    )


def fmt(n):
    return f"{n / 1000:.1f}k" if n >= 1000 else str(n)


def stats_card(u):
    repos = u["repositories"]["nodes"]
    cc = u["contributionsCollection"]
    rows = [
        ("Total stars", sum(r["stargazerCount"] for r in repos)),
        ("Commits (last year)", cc["totalCommitContributions"] + cc["restrictedContributionsCount"]),
        ("Pull requests", u["pullRequests"]["totalCount"]),
        ("Issues", u["issues"]["totalCount"]),
        ("Public repositories", u["repositories"]["totalCount"]),
        ("Followers", u["followers"]["totalCount"]),
    ]
    body = f'<text x="25" y="35" fill="{TITLE}" font-size="18" font-weight="600">{escape(u["name"] or "")}\'s GitHub stats</text>'
    for i, (label, value) in enumerate(rows):
        y = 70 + i * 25
        body += (
            f'<circle cx="31" cy="{y - 5}" r="4" fill="{ICON}"/>'
            f'<text x="45" y="{y}" fill="{TEXT}" font-size="14">{label}</text>'
            f'<text x="370" y="{y}" fill="{TEXT}" font-size="14" font-weight="700" text-anchor="end">{fmt(value)}</text>'
        )
    return card(400, 215, body)


def langs_card(u, count=8):
    totals = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            name = e["node"]["name"]
            size, color = totals.get(name, (0, e["node"]["color"] or MUTED))
            totals[name] = (size + e["size"], color)
    top = sorted(totals.items(), key=lambda kv: -kv[1][0])[:count]
    total = sum(s for _, (s, _) in top) or 1
    width, bar_w = 400, 350
    body = f'<text x="25" y="35" fill="{TITLE}" font-size="18" font-weight="600">Most used languages</text>'
    body += f'<clipPath id="bar"><rect x="25" y="52" width="{bar_w}" height="8" rx="4"/></clipPath><g clip-path="url(#bar)">'
    x = 25.0
    for _, (size, color) in top:
        w = bar_w * size / total
        body += f'<rect x="{x:.2f}" y="52" width="{w + 0.5:.2f}" height="8" fill="{color}"/>'
        x += w
    body += "</g>"
    for i, (name, (size, color)) in enumerate(top):
        col, row = i % 2, i // 2
        cx, cy = 30 + col * 185, 85 + row * 25
        body += (
            f'<circle cx="{cx}" cy="{cy - 4}" r="5" fill="{color}"/>'
            f'<text x="{cx + 12}" y="{cy}" fill="{TEXT}" font-size="13">{escape(name)} '
            f'<tspan fill="{MUTED}">{100 * size / total:.1f}%</tspan></text>'
        )
    return card(width, 215, body)


def wrap(text, limit=52, lines=2):
    out, cur = [], ""
    for word in text.split():
        if len(cur) + len(word) + 1 > limit:
            out.append(cur)
            cur = word
            if len(out) == lines:
                out[-1] = out[-1].rstrip(".,") + "..."
                return out
        else:
            cur = f"{cur} {word}".strip()
    return out + [cur] if cur else out


def pin_card(repo):
    desc = repo["description"] or ", ".join(e["node"]["name"] for e in repo["languages"]["edges"][:4])
    body = (
        f'<path transform="translate(25,22)" fill="{MUTED}" d="M2 2.5A2.5 2.5 0 014.5 0h8.75a.75.75 0 01.75.75v12.5a.75.75 0 01-.75.75h-2.5a.75.75 0 110-1.5h1.75v-2h-8a1 1 0 00-.714 1.7.75.75 0 01-1.072 1.05A2.495 2.495 0 012 11.5v-9zm10.5-1V9h-8c-.356 0-.694.074-1 .208V2.5a1 1 0 011-1h8z"/>'
        f'<text x="48" y="35" fill="{TITLE}" font-size="16" font-weight="600">{escape(repo["name"])}</text>'
    )
    for i, line in enumerate(wrap(desc)):
        body += f'<text x="25" y="{62 + i * 18}" fill="{TEXT}" font-size="13">{escape(line)}</text>'
    x = 25
    lang = repo["primaryLanguage"]
    if lang:
        body += (
            f'<circle cx="{x + 6}" cy="101" r="6" fill="{lang["color"] or MUTED}"/>'
            f'<text x="{x + 18}" y="106" fill="{MUTED}" font-size="13">{escape(lang["name"])}</text>'
        )
        x += 30 + 8 * len(lang["name"])
    for path, value in ((STAR, repo["stargazerCount"]), (FORK, repo["forkCount"])):
        body += (
            f'<path transform="translate({x},94)" fill="{MUTED}" d="{path}"/>'
            f'<text x="{x + 20}" y="106" fill="{MUTED}" font-size="13">{fmt(value)}</text>'
        )
        x += 30 + 8 * len(fmt(value))
    return card(400, 125, body)


def main():
    login, featured = sys.argv[1], sys.argv[2:]
    user = gql(os.environ["GITHUB_TOKEN"], login)
    OUT.mkdir(exist_ok=True)
    (OUT / "stats.svg").write_text(stats_card(user))
    (OUT / "top-langs.svg").write_text(langs_card(user))
    by_name = {r["name"]: r for r in user["repositories"]["nodes"]}
    for name in featured:
        if name not in by_name:
            sys.exit(f"Featured repo not found among public repos: {name}")
        (OUT / f"pin-{name}.svg").write_text(pin_card(by_name[name]))


if __name__ == "__main__":
    main()
