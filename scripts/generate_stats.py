"""Generate monochrome cards from public GitHub repository metadata."""
import os, json, urllib.request, html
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
languages = Counter(r["language"] for r in repos if r["language"])
user = api(f"users/{USER}")
out = Path("stats")
out.mkdir(exist_ok=True)
for theme, bg, fg, muted, border in [("dark","#101010","#ffffff","#b0b0b0","#404040"),("light","#ffffff","#151515","#555555","#dddddd")]:
    def card(name, title, rows):
        body = [f'<svg xmlns="http://www.w3.org/2000/svg" width="480" height="250" viewBox="0 0 480 250"><rect x="1" y="1" width="478" height="248" rx="12" fill="{bg}" stroke="{border}"/><g font-family="Arial,sans-serif" fill="{fg}"><text x="24" y="37" font-size="19" font-weight="bold">{title}</text>']
        for i, (label, value) in enumerate(rows):
            y = 70 + i * 30
            body.append(f'<text x="24" y="{y}" font-size="14" fill="{muted}">{html.escape(str(label))}</text><text x="456" y="{y}" text-anchor="end" font-size="15" font-weight="bold">{html.escape(str(value))}</text>')
        body.append(f'<text x="24" y="231" font-size="11" fill="{muted}">Public data · excludes forks</text></g></svg>')
        (out / f"{name}-{theme}.svg").write_text("".join(body), encoding="utf-8")
    card("overview", "GitHub overview", [("Original public repositories",len(repos)),("Stars received",sum(r["stargazers_count"] for r in repos)),("Forks received",sum(r["forks_count"] for r in repos)),("Followers",user["followers"])])
    card("languages", "Primary repository languages", languages.most_common(5) or [("No language data",0)])
