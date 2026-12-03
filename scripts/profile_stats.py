"""Render the four profile metrics using GitHub CLI and Python's standard library."""

from collections import Counter
from datetime import datetime, timedelta, timezone
from html import escape
import json
import os
from pathlib import Path
import subprocess

ASSETS = Path(__file__).resolve().parents[1] / "assets"
OWNER = os.environ.get("GITHUB_REPOSITORY_OWNER", "L1angYun")
COLORS = ["#4c98a4", "#8480b6", "#cb805e", "#7ba982", "#88939e"]


def api(*args):
    return json.loads(subprocess.check_output(["gh", "api", *args]))


def items(endpoint):
    page = 1
    while True:
        batch = api(f"{endpoint}?per_page=100&page={page}")
        yield from batch
        if len(batch) < 100:
            return
        page += 1


def collect():
    repos = [repo for repo in items(f"users/{OWNER}/repos")
             if not repo["private"] and not repo["fork"]]
    languages = Counter()
    downloads = releases = 0
    for repo in repos:
        path = f"repos/{repo['full_name']}"
        languages.update(api(f"{path}/languages"))
        for release in items(f"{path}/releases"):
            if release["draft"]:
                continue
            releases += 1
            assets = items(f"{path}/releases/{release['id']}/assets")
            downloads += sum(asset["download_count"] for asset in assets)

    today = datetime.now(timezone.utc).date()
    first = today - timedelta(days=29)
    query = """
        query($login: String!, $start: DateTime!, $end: DateTime!) {
          user(login: $login) {
            contributionsCollection(from: $start, to: $end) {
              contributionCalendar { weeks { contributionDays { date contributionCount } } }
            }
          }
        }
    """
    result = api("graphql", "-f", f"query={query}", "-f", f"login={OWNER}",
                 "-f", f"start={first}T00:00:00Z", "-f", f"end={today}T23:59:59Z")
    weeks = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    daily = {day["date"]: day["contributionCount"] for week in weeks for day in week["contributionDays"]}
    return {
        "languages": languages, "downloads": downloads, "releases": releases,
        "stars": sum(repo["stargazers_count"] for repo in repos),
        "forks": sum(repo["forks_count"] for repo in repos),
        "repos": len(repos),
        "days": [daily[(first + timedelta(days=i)).isoformat()] for i in range(30)],
        "date": str(today)
    }


def rect(x, y, width, height, color, radius=0):
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{width:.2f}" height="{height:.2f}" rx="{radius}" fill="{color}"/>'


def label(x, y, value, size, color, bold=False):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{650 if bold else 450}"'
            f' fill="{color}">{escape(str(value))}</text>')


def render(data, dark, compact):
    bg, ink, muted, rail = (("#182335", "#f3efdf", "#b2c1d1", "#344458") if dark else
                            ("#f3f6f5", "#223e49", "#52666c", "#d9e3e2"))
    accent = "#f2b285" if dark else "#a75b38"
    # Each card uses the same coordinates in the stacked and wide versions.
    def card(index, title, body):
        x = 0 if compact else (index % 2) * 306
        y = index * 121 if compact else (index // 2) * 121
        return (f'<g transform="translate({x} {y})">' + rect(0, 0, 298, 113, bg, 10)
                + label(16, 24, title, 14, muted, True) + body + '</g>')

    langs = data["languages"]
    top = langs.most_common(4)
    rest = sum(langs.values()) - sum(n for _, n in top)
    if rest:
        top.append(("其他", rest))
    total = sum(langs.values())
    language_bar = rect(16, 35, 264, 9, rail)
    left = 16
    for i, (language, amount) in enumerate(top):
        width = 264 * amount / total
        language_bar += rect(left, 35, width, 9, COLORS[i])
        left += width
        x, y = 17 + i % 3 * 94, 68 + i // 3 * 22
        language_bar += rect(x, y - 7, 6, 6, COLORS[i], 1)
        language_bar += label(x + 10, y, f"{language} {amount / total:.0%}", 10.6, ink)
    if not top:
        language_bar += label(16, 71, "暂无语言数据", 13, muted)

    stars = label(16, 68, f"{data['stars']:,}", 31, ink, True) + label(16, 93, "Stars", 13, muted)
    stars += rect(140, 44, 1, 47, rail)
    stars += label(160, 68, f"{data['forks']:,}", 31, ink, True) + label(160, 93, "Forks", 13, muted)
    downloads = label(16, 70, f"{data['downloads']:,}", 34, ink, True)
    downloads += label(16, 95, f"来自 {data['releases']} 个公开 Release", 12, muted)
    downloads += '<path d="M254 46v25m-9-9 9 9 9-9m-20 14v4h22v-4" fill="none" stroke="'+accent+'" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'

    days = data["days"]
    activity = label(16, 61, f"{sum(days):,}", 28, ink, True)
    activity += label(16, 83, "次贡献", 12, muted)
    peak = max(days) or 1
    for i, count in enumerate(days):
        h = 2 + 40 * count / peak
        activity += rect(109 + i * 5.6, 82 - h, 4, h, accent if count else rail, 1)
    activity += label(109, 99, f"{sum(v > 0 for v in days)} 天有贡献", 11, muted)
    w, h = (298, 476) if compact else (604, 234)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
            f'font-family="system-ui,sans-serif" role="img"><title>GitHub 数据 · {data["date"]}</title>'
            + card(0, "代码语言占比", language_bar) + card(1, "原创公开仓库", stars)
            + card(2, "发行附件累计下载", downloads) + card(3, "近 30 天贡献", activity) + '</svg>\n')


if __name__ == "__main__":
    stats = collect()
    for dark in (False, True):
        for compact in (False, True):
            name = "overview" + ("-dark" if dark else "") + ("-mobile" if compact else "")
            (ASSETS / f"{name}.svg").write_text(render(stats, dark, compact), encoding="utf-8")
    print(f"Rendered {stats['repos']} repositories, {stats['releases']} releases and 30 activity days.")
