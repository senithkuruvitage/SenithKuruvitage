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
# Aggregate GitHub Linguist byte counts, not repository counts.
languages = Counter()
for repo in repos:
    languages.update(api(f'repos/{USER}/{repo["name"]}/languages'))
top_languages = languages.most_common(5)
remaining = sum(languages.values()) - sum(v for _, v in top_languages)
if remaining:
    top_languages.append(("Other", remaining))
user = api(f"users/{USER}")
out = Path("stats")
out.mkdir(exist_ok=True)
for theme, bg, fg, muted, border in [("dark","#101010","#ffffff","#b0b0b0","#404040"),("light","#ffffff","#151515","#555555","#dddddd")]:
    def card(name, title, rows):
        body = [f'<svg xmlns="http://www.w3.org/2000/svg" width="480" height="290" viewBox="0 0 480 290"><rect x="1" y="1" width="478" height="288" rx="16" fill="{bg}" stroke="{border}"/><g font-family="Arial,sans-serif" fill="{fg}"><text x="24" y="30" font-size="10" letter-spacing="2" fill="{muted}">DEVELOPER ANALYTICS</text><text x="24" y="57" font-size="22" font-weight="bold">{title}</text>']
        if name == "overview":
            for i, (label, value) in enumerate(rows):
                x, y = 24 + (i % 2)*220, 76 + (i // 2)*88
                body.append(f'<rect x="{x}" y="{y}" width="212" height="78" rx="9" fill="{bg}" stroke="{border}"/><text x="{x+14}" y="{y+32}" font-size="27" font-weight="bold">{value}</text><text x="{x+14}" y="{y+57}" font-size="12" fill="{muted}">{html.escape(label)}</text>')
        else:
            total = sum(languages.values()) or 1
            for i, (label, value) in enumerate(rows):
                y = 82 + i*30
                body.append(f'<text x="24" y="{y}" font-size="13">{html.escape(label)}</text><text x="456" y="{y}" text-anchor="end" font-size="13">{100*value/total:.1f}%</text><rect x="24" y="{y+7}" width="432" height="5" rx="2" fill="{border}"/><rect x="24" y="{y+7}" width="{432*value/total:.1f}" height="5" rx="2" fill="{muted}"/>')
        body.append(f'<text x="24" y="274" font-size="11" fill="{muted}">Public data · excludes forks</text></g></svg>')
        (out / f"{name}-{theme}.svg").write_text("".join(body), encoding="utf-8")
    card("overview", "GitHub overview", [("Original public repositories",len(repos)),("Stars received",sum(r["stargazers_count"] for r in repos)),("Forks received",sum(r["forks_count"] for r in repos)),("Followers",user["followers"])])
    card("languages", "Language distribution", top_languages or [("No language data",0)])
