"""Generate neon-themed SVG stat cards for the profile README.

Uses only the GitHub REST API. Writes stats.svg and languages.svg to the
directory given as the first argument.
"""
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime

USER = os.environ.get("GH_USER", "hsinemt")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = sys.argv[1] if len(sys.argv) > 1 else "dist"


def api(path):
    req = urllib.request.Request(
        "https://api.github.com" + path,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-cards"},
    )
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def search_count(kind, query):
    return api(f"/search/{kind}?per_page=1&q=" + urllib.parse.quote(query))["total_count"]


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


user = api(f"/users/{USER}")
repos = []
page = 1
while True:
    batch = api(f"/users/{USER}/repos?per_page=100&type=owner&page={page}")
    repos += batch
    if len(batch) < 100:
        break
    page += 1
own = [r for r in repos if not r["fork"]]
stars = sum(r["stargazers_count"] for r in own)
forks = sum(r["forks_count"] for r in own)

commits = search_count("commits", f"author:{USER}")
prs = search_count("issues", f"author:{USER} type:pr")
issues = search_count("issues", f"author:{USER} type:issue")

langs = {}
for r in own:
    if r["size"] == 0:
        continue
    try:
        for name, n in api(f"/repos/{USER}/{r['name']}/languages").items():
            langs[name] = langs.get(name, 0) + n
    except Exception:
        pass
total = sum(langs.values()) or 1
top = sorted(langs.items(), key=lambda kv: kv[1], reverse=True)[:6]

since = datetime.strptime(user["created_at"], "%Y-%m-%dT%H:%M:%SZ").year

BG1, BG2, ACC, ACC2, TXT, MUTED = "#0f0c29", "#1b1646", "#00f5d4", "#9d7bff", "#e6e8ff", "#8b8fb8"
FONT = "font-family=\"'Segoe UI', Ubuntu, Helvetica, Arial, sans-serif\""

defs = f"""<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG1}"/><stop offset="1" stop-color="{BG2}"/></linearGradient>
<linearGradient id="bar" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{ACC2}"/><stop offset="1" stop-color="{ACC}"/></linearGradient>
</defs>"""


def frame(w, h, title, body):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">
{defs}
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12" fill="url(#bg)" stroke="{ACC}" stroke-opacity="0.45"/>
<text x="24" y="38" {FONT} font-size="18" font-weight="600" fill="{ACC}">{esc(title)}</text>
<rect x="24" y="48" width="48" height="3" rx="1.5" fill="url(#bar)"/>
{body}
</svg>
"""


items = [
    ("Commits", commits), ("Pull requests", prs), ("Issues", issues),
    ("Stars earned", stars), ("Public repositories", user["public_repos"]),
    ("Forks of my repos", forks), ("Followers", user["followers"]), ("On GitHub since", since),
]
rows = []
for i, (label, value) in enumerate(items):
    col, row = i % 2, i // 2
    x = 24 + col * 215
    y = 88 + row * 44
    rows.append(
        f'<text x="{x}" y="{y}" {FONT} font-size="22" font-weight="700" fill="{TXT}">{esc(value)}</text>'
        f'<text x="{x}" y="{y+18}" {FONT} font-size="12" fill="{MUTED}">{esc(label)}</text>'
    )
stats_svg = frame(450, 280, f"GitHub stats: {USER}", "\n".join(rows))

lrows = []
for i, (name, n) in enumerate(top):
    y = 78 + i * 34
    pct = n / total * 100
    w = max(4, 372 * pct / 100)
    lrows.append(
        f'<text x="24" y="{y}" {FONT} font-size="13" fill="{TXT}">{esc(name)}</text>'
        f'<text x="396" y="{y}" {FONT} font-size="13" fill="{MUTED}" text-anchor="end">{pct:.1f}%</text>'
        f'<rect x="24" y="{y+7}" width="372" height="8" rx="4" fill="#ffffff" fill-opacity="0.08"/>'
        f'<rect x="24" y="{y+7}" width="{w:.1f}" height="8" rx="4" fill="url(#bar)"/>'
    )
lang_svg = frame(420, 78 + len(top) * 34 + 6, "Top languages", "\n".join(lrows))

os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, "stats.svg"), "w").write(stats_svg)
open(os.path.join(OUT, "languages.svg"), "w").write(lang_svg)
print("commits", commits, "prs", prs, "issues", issues, "stars", stars, "langs", top)
