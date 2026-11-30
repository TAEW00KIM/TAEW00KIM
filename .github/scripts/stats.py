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
      totalPullRequestReviewContributions
    }
    followers { totalCount }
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

# 등급: github-readme-stats의 calculateRank와 같은 식(올해 커밋 기준)
def exp_cdf(x):
    return 1 - 2 ** -x

def lognorm_cdf(x):
    return x / (1 + x)

commits = rows[1][1]
parts = [
    (2, exp_cdf(commits / 250)),
    (3, exp_cdf(u["pullRequests"]["totalCount"] / 50)),
    (1, exp_cdf(u["issues"]["totalCount"] / 25)),
    (1, exp_cdf(u["thisYear"]["totalPullRequestReviewContributions"] / 2)),
    (4, lognorm_cdf(rows[0][1] / 50)),
    (1, lognorm_cdf(u["followers"]["totalCount"] / 10)),
]
pct = (1 - sum(w * v for w, v in parts) / sum(w for w, _ in parts)) * 100
LEVELS = [(1, "S"), (12.5, "A+"), (25, "A"), (37.5, "A-"), (50, "B+"), (62.5, "B"), (75, "B-"), (87.5, "C+"), (100, "C")]
level = next(name for t, name in LEVELS if pct <= t)

BG, ACCENT, TEXT = "#0D1117", "#58A6FF", "#C9D1D9"
W, H = 467, 195
title = f"{escape(u['name'] or login)}'s GitHub Stats"
ring = 251.3 * (100 - pct) / 100
lines = []
for i, (label, value) in enumerate(rows):
    y = 72 + i * 25
    lines.append(
        f'<circle cx="32" cy="{y - 5}" r="4" fill="{ACCENT}"/>'
        f'<text x="46" y="{y}" class="t">{escape(label)}:</text>'
        f'<text x="250" y="{y}" class="t b">{value:,}</text>'
    )

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{title}">
<style>
.h {{ font: 600 18px 'Segoe UI', Ubuntu, -apple-system, sans-serif; fill: {ACCENT}; }}
.t {{ font: 400 14px 'Segoe UI', Ubuntu, -apple-system, sans-serif; fill: {TEXT}; }}
.b {{ font-weight: 700; }}
.r {{ font: 800 24px 'Segoe UI', Ubuntu, -apple-system, sans-serif; fill: {TEXT}; }}
</style>
<rect width="{W}" height="{H}" rx="6" fill="{BG}"/>
<text x="25" y="35" class="h">{title}</text>
<g transform="translate(395 110)">
<circle r="40" fill="none" stroke="{ACCENT}" stroke-opacity="0.2" stroke-width="6"/>
<circle r="40" fill="none" stroke="{ACCENT}" stroke-width="6" stroke-linecap="round"
 stroke-dasharray="{ring:.1f} 251.3" transform="rotate(-90)"/>
<text y="9" text-anchor="middle" class="r">{level}</text>
</g>
{''.join(lines)}
</svg>
"""
open(out, "w", encoding="utf-8").write(svg)
print(dict(rows), {'level': level, 'top_pct': round(pct, 1)})
