"""GitHub 통계 카드(stats.svg)를 만든다. 외부 카드 서버 없이 GitHub API만 쓴다.

usage: python3 stats.py <login> <out.svg>   (gh CLI와 GH_TOKEN 필요)
"""
import datetime as dt
import json
import subprocess
import sys
from html import escape

login, out = sys.argv[1], sys.argv[2]
year = dt.datetime.now(dt.timezone.utc).year
since = f"{year}-01-01T00:00:00Z"

QUERY = """
query($login: String!, $since: DateTime!) {
  user(login: $login) {
    name
    repositories(ownerAffiliations: OWNER, isFork: false, first: 100, privacy: PUBLIC) {
      nodes { stargazerCount }
    }
    thisYear: contributionsCollection(from: $since) {
      totalCommitContributions
      restrictedContributionsCount
    }
    pullRequests { totalCount }
    issues { totalCount }
    repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, ISSUE, REPOSITORY]) { totalCount }
  }
}
"""

raw = subprocess.run(
    ["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"login={login}", "-f", f"since={since}"],
    check=True, capture_output=True, text=True,
).stdout
u = json.loads(raw)["data"]["user"]

rows = [
    ("Total Stars", sum(n["stargazerCount"] for n in u["repositories"]["nodes"])),
    (f"Commits ({year})", u["thisYear"]["totalCommitContributions"] + u["thisYear"]["restrictedContributionsCount"]),
    ("Total PRs", u["pullRequests"]["totalCount"]),
    ("Total Issues", u["issues"]["totalCount"]),
    ("Contributed to (last year)", u["repositoriesContributedTo"]["totalCount"]),
]

BG, ACCENT, TEXT = "#0D1117", "#58A6FF", "#C9D1D9"
W, H = 467, 195
title = f"{escape(u['name'] or login)}'s GitHub Stats"
lines = []
for i, (label, value) in enumerate(rows):
    y = 72 + i * 25
    lines.append(
        f'<circle cx="32" cy="{y - 5}" r="4" fill="{ACCENT}"/>'
        f'<text x="46" y="{y}" class="t">{escape(label)}:</text>'
        f'<text x="300" y="{y}" class="t b">{value:,}</text>'
    )

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{title}">
<style>
.h {{ font: 600 18px 'Segoe UI', Ubuntu, -apple-system, sans-serif; fill: {ACCENT}; }}
.t {{ font: 400 14px 'Segoe UI', Ubuntu, -apple-system, sans-serif; fill: {TEXT}; }}
.b {{ font-weight: 700; }}
</style>
<rect width="{W}" height="{H}" rx="6" fill="{BG}"/>
<text x="25" y="35" class="h">{title}</text>
{''.join(lines)}
</svg>
"""
open(out, "w", encoding="utf-8").write(svg)
print(dict(rows))
