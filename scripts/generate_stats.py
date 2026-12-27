"""Generate colored analytics cards from public GitHub repository metadata."""
import os, json, urllib.request, html, math
from pathlib import Path
from collections import Counter

USER = "senithkuruvitage"
def api(path):
    req = urllib.request.Request("https://api.github.com/" + path, headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Accept": "application/vnd.github+json", "User-Agent": "profile-statistics"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)

repos = []
for page in range(1, 101):
    batch = api(f"users/{USER}/repos?per_page=100&page={page}&type=owner")
    repos.extend(batch)
    if len(batch) < 100:
        break
else:
    raise RuntimeError("Repository pagination limit reached")
repos = [r for r in repos if not r["fork"] and not r["private"]]
# Aggregate GitHub Linguist byte counts, not repository counts.
languages = Counter()
for repo in repos:
    languages.update(api(f'repos/{USER}/{repo["name"]}/languages'))
top_languages = languages.most_common()
user = api(f"users/{USER}")
# Public contribution metrics from GitHub GraphQL.
from datetime import datetime, timezone, timedelta
end = datetime.now(timezone.utc)
start = end - timedelta(days=365)
query = """query($login:String!, $from:DateTime!, $to:DateTime!) {
 user(login:$login) {
 pullRequests { totalCount }
 issues { totalCount }
 contributionsCollection(from:$from,to:$to) {
 totalCommitContributions
 totalRepositoriesWithContributedCommits
 }
 }
}"""
req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query":query,"variables":{"login":USER,"from":start.isoformat(),"to":end.isoformat()}}).encode(), headers={"Authorization":"Bearer "+os.environ["GITHUB_TOKEN"],"Content-Type":"application/json","User-Agent":"profile-statistics"})
with urllib.request.urlopen(req, timeout=30) as response:
    result = json.load(response)
if result.get("errors"):
    raise RuntimeError(str(result["errors"]))
metrics = result["data"]["user"]
collection = metrics["contributionsCollection"]
out = Path("stats")
out.mkdir(exist_ok=True)
for theme, bg, fg, muted, border in [("dark","#161b2b","#e6edf7","#aabbd4","#36435c"),("light","#f5f8ff","#17233d","#475569","#cbd5e1")]:
    accent = "#a78bfa" if theme == "dark" else "#6d28d9"
    cyan = "#67e8f9" if theme == "dark" else "#087e99"
    language_colors = {"C#":"#178600","JavaScript":"#f1e05a","C":"#555555","CSS":"#663399","Python":"#3572A5","C++":"#f34b7d","ShaderLab":"#9b4f96","Go":"#00ADD8","GDScript":"#355570","TypeScript":"#3178c6","HTML":"#e34c26","PowerShell":"#012456","XML":"#0060ac","NSIS":"#a0e0a0","HLSL":"#aace60","Shell":"#89e051","Batchfile":"#C1F12E"}
    def card(name, title, rows):
        height = 320 if name == "overview" else max(320, 105 + 23 * len(top_languages))
        body = [f'<svg xmlns="http://www.w3.org/2000/svg" width="480" height="{height}" viewBox="0 0 480 {height}"><rect x="1" y="1" width="478" height="{height-2}" rx="16" fill="{bg}" stroke="{border}"/><g font-family="Arial,sans-serif" fill="{fg}"><text x="24" y="30" font-size="10" letter-spacing="2" fill="{muted}">DEVELOPER ANALYTICS</text><text x="24" y="57" font-size="22" font-weight="bold" fill="{cyan}">{title}</text>']
        if name == "overview":
            for i, (label, value) in enumerate(rows):
                x, y = 24, 76 + i*48
                body.append(f'<rect x="{x}" y="{y}" width="432" height="42" rx="9" fill="{bg}" stroke="{border}"/><text x="{x+418}" y="{y+28}" text-anchor="end" font-size="23" font-weight="bold">{value}</text><text x="{x+14}" y="{y+26}" font-size="12" fill="{muted}">{html.escape(label)}</text>')
        else:
            total = sum(languages.values()) or 1
            palette = ["#eeeeee","#bcbcbc","#929292","#707070","#535353","#3c3c3c"] if theme == "dark" else ["#222222","#454545","#666666","#888888","#aaaaaa","#cccccc"]
            radius = 73
            circumference = 2 * math.pi * radius
            offset = 0
            body.append(f'<circle cx="365" cy="160" r="{radius}" fill="none" stroke="{border}" stroke-width="28"/>')
            for i, (label, value) in enumerate(rows):
                y = 83 + i*23
                shade = language_colors.get(label, palette[i % len(palette)])
                length = circumference * value / total
                if length > 0:
                    body.append(f'<circle cx="365" cy="160" r="{radius}" fill="none" stroke="{shade}" stroke-width="28" stroke-dasharray="{length:.3f} {circumference:.3f}" stroke-dashoffset="{-offset:.3f}" transform="rotate(-90 365 160)"/>')
                offset += length
                body.append(f'<rect x="24" y="{y-10}" width="9" height="9" rx="2" fill="{shade}"/><text x="40" y="{y}" font-size="12">{html.escape(label)}</text><text x="245" y="{y}" text-anchor="end" font-size="12">{100*value/total:.1f}%</text>')
            body.append(f'<text x="365" y="157" text-anchor="middle" font-size="24" font-weight="bold">{len(languages)}</text><text x="365" y="177" text-anchor="middle" font-size="11" fill="{muted}">LANGUAGES</text>')
        body.append(f'<text x="24" y="{height-16}" font-size="11" fill="{muted}">Public data · excludes forks</text></g></svg>')
        (out / f"{name}-{theme}.svg").write_text("".join(body), encoding="utf-8")
    # Compact summary with a community-style activity rank (not an official GitHub grade).
    rows = [("Total stars earned",sum(r["stargazers_count"] for r in repos)),("Commits (last year)",collection["totalCommitContributions"]),("Total PRs",metrics["pullRequests"]["totalCount"]),("Total issues",metrics["issues"]["totalCount"]),("Repositories committed to (year)",collection["totalRepositoriesWithContributedCommits"])]
    body = [f'<svg xmlns="http://www.w3.org/2000/svg" width="480" height="230" viewBox="0 0 480 230"><rect x="1" y="1" width="478" height="228" rx="8" fill="{bg}" stroke="{border}"/><g font-family="Arial,sans-serif" fill="{fg}"><text x="24" y="32" font-size="19" font-weight="bold" fill="{cyan}">Senith Kuruvitage’s GitHub Stats</text>']
    for i,(label,value) in enumerate(rows):
        y = 65+i*29
        body.append(f'<text x="24" y="{y}" font-size="13" fill="{muted}">{html.escape(label)}</text><text x="285" y="{y}" text-anchor="end" font-size="15" font-weight="bold" fill="{cyan}">{value:,}</text>')
    score = sum(w * min(v/t, 1) for v,t,w in [(rows[0][1],100,25),(rows[1][1],1000,35),(rows[2][1],50,20),(rows[3][1],25,10),(user["followers"],100,10)])
    grade = next(g for threshold,g in [(95,"S"),(80,"A+"),(65,"A"),(50,"B+"),(35,"B"),(20,"C+"),(0,"C")] if score >= threshold)
    arc = 2*math.pi*45
    body.append(f'<circle cx="390" cy="123" r="45" fill="none" stroke="{border}" stroke-width="7"/><circle cx="390" cy="123" r="45" fill="none" stroke="{accent}" stroke-width="7" stroke-linecap="round" stroke-dasharray="{arc*score/100:.2f} {arc:.2f}" transform="rotate(-90 390 123)"/><text x="390" y="130" text-anchor="middle" font-size="26" font-weight="bold" fill="{accent}">{grade}</text><text x="390" y="185" text-anchor="middle" font-size="10" fill="{muted}">ACTIVITY RANK</text><text x="24" y="216" font-size="10" fill="{muted}">Public data · custom activity rank</text></g></svg>')
    (out / f"overview-{theme}.svg").write_text("".join(body), encoding="utf-8")
    card("languages", "Language distribution", top_languages or [("No language data",0)])

    # Recent public events: GitHub exposes a limited event history, not total contributions.
    events = api(f"users/{USER}/events/public?per_page=100")
    counts = Counter(e["created_at"][:10] for e in events)
    from datetime import datetime, timezone, timedelta
    today = datetime.now(timezone.utc).date()
    days = [(today-timedelta(days=i)).isoformat() for i in range(29,-1,-1)]
    peak = max([counts[d] for d in days] + [1])
    body = [f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="245" viewBox="0 0 960 245"><rect x="1" y="1" width="958" height="243" rx="16" fill="{bg}" stroke="{border}"/><g font-family="Arial,sans-serif" fill="{fg}"><text x="26" y="35" font-size="21" font-weight="bold">Recent public activity</text><text x="26" y="58" font-size="12" fill="{muted}">Last 30 days · latest 100 public events only</text>']
    for i, day in enumerate(days):
        x = 28+i*30
        h = 110*counts[day]/peak
        body.append(f'<rect x="{x}" y="80" width="19" height="110" rx="3" fill="{border}" opacity=".45"/><rect x="{x}" y="{190-h}" width="19" height="{h}" rx="3" fill="{muted}"><title>{day}: {counts[day]} public events</title></rect>')
    body.append(f'<text x="28" y="215" font-size="12" fill="{muted}">{days[0]}</text><text x="928" y="215" text-anchor="end" font-size="12" fill="{muted}">{days[-1]}</text></g></svg>')
    (out / f"activity-{theme}.svg").write_text("".join(body), encoding="utf-8")
