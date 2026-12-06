"""Collect the GitHub numbers the profile artwork is drawn from (repos, stars, releases, languages, calendar).

Used by scripts/profile/data.py; run directly to print the snapshot as JSON.
"""

from collections import Counter
from datetime import date, datetime, timedelta, timezone
import json
import os
import re
import urllib.request

OWNER = os.environ.get("GITHUB_REPOSITORY_OWNER", "L1angYun")
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""


def http_json(url: str, data: dict | None = None):
    headers = {
        "User-Agent": "L1angYun-Profile-Stats",
        "Accept": "application/vnd.github+json",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def http_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "L1angYun-Profile-Stats"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", "ignore")


def items(endpoint: str):
    page = 1
    sep = "&" if "?" in endpoint else "?"
    while True:
        batch = http_json(f"https://api.github.com/{endpoint}{sep}per_page=100&page={page}")
        yield from batch
        if len(batch) < 100:
            return
        page += 1


def fetch_calendar_graphql(owner: str, start: date, end: date) -> dict[str, int]:
    query = """
        query($login: String!, $start: DateTime!, $end: DateTime!) {
          user(login: $login) {
            contributionsCollection(from: $start, to: $end) {
              contributionCalendar {
                weeks {
                  contributionDays { date contributionCount }
                }
              }
            }
          }
        }
    """
    payload = {
        "query": query,
        "variables": {
            "login": owner,
            "start": f"{start.isoformat()}T00:00:00Z",
            "end": f"{end.isoformat()}T23:59:59Z",
        },
    }
    result = http_json("https://api.github.com/graphql", payload)
    weeks = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {
        day["date"]: int(day["contributionCount"])
        for week in weeks
        for day in week["contributionDays"]
    }


def fetch_calendar_public(owner: str) -> dict[str, int]:
    html_doc = http_text(f"https://github.com/users/{owner}/contributions")
    id_to_date = {}
    for m in re.finditer(r'id="(contribution-day-component-[^"]+)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', html_doc):
        id_to_date[m.group(1)] = m.group(2)
    for m in re.finditer(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="(contribution-day-component-[^"]+)"', html_doc):
        id_to_date[m.group(2)] = m.group(1)

    daily: dict[str, int] = {}
    for m in re.finditer(r'<tool-tip[^>]*for="(contribution-day-component-[^"]+)"[^>]*>([^<]+)</tool-tip>', html_doc):
        cid, text = m.group(1), m.group(2).strip()
        day = id_to_date.get(cid)
        if not day:
            continue
        if text.startswith("No contributions"):
            daily[day] = 0
        else:
            num_match = re.match(r"([\d,]+)\s+contribution", text)
            daily[day] = int(num_match.group(1).replace(",", "")) if num_match else 0
    return daily


def compute_streaks(series: list[tuple[str, int]]):
    # Longest streak across the 1-year window
    longest = 0
    longest_range = ("", "")
    run = 0
    run_start = ""
    for d_str, cnt in series:
        if cnt > 0:
            if run == 0:
                run_start = d_str
            run += 1
            if run > longest:
                longest = run
                longest_range = (run_start, d_str)
        else:
            run = 0

    # Current streak ending today (or yesterday if today has 0 so far)
    current = 0
    current_range = ("", "")
    if series:
        idx = len(series) - 1
        if series[idx][1] == 0 and idx > 0 and series[idx - 1][1] > 0:
            idx -= 1
        end_d = series[idx][0]
        start_d = ""
        while idx >= 0 and series[idx][1] > 0:
            current += 1
            start_d = series[idx][0]
            idx -= 1
        if current > 0:
            current_range = (start_d, end_d)

    return current, current_range, longest, longest_range


def collect(tz: timezone = timezone.utc) -> dict:
    user = http_json(f"https://api.github.com/users/{OWNER}")
    created_date = datetime.fromisoformat(user["created_at"].replace("Z", "+00:00")).date()

    all_public = [
        repo
        for repo in items(f"users/{OWNER}/repos")
        if not repo["private"]
    ]
    repos = [repo for repo in all_public if not repo["fork"]]
    languages = Counter()
    downloads = releases = 0
    for repo in repos:
        path = f"repos/{repo['full_name']}"
        languages.update(http_json(f"https://api.github.com/{path}/languages"))
        for release in items(f"{path}/releases"):
            if release["draft"]:
                continue
            releases += 1
            assets = release.get("assets")
            if assets is None or len(assets) >= 30:
                assets = list(items(f"{path}/releases/{release['id']}/assets"))
            downloads += sum(asset["download_count"] for asset in assets)

    today = datetime.now(tz).date()
    year_start = today - timedelta(days=364)
    if TOKEN:
        daily = fetch_calendar_graphql(OWNER, year_start, today)
    else:
        daily = fetch_calendar_public(OWNER)

    series_year = []
    for i in range(365):
        d = (year_start + timedelta(days=i)).isoformat()
        series_year.append((d, daily.get(d, 0)))

    series_30 = series_year[-30:]
    current_streak, current_range, longest_streak, longest_range = compute_streaks(series_year)
    years_active = max(1, (today - created_date).days // 365)

    weekdays = [0] * 7
    for d_str, cnt in series_year:
        wd = datetime.strptime(d_str, "%Y-%m-%d").weekday()
        weekdays[wd] += cnt

    end_sun = today - timedelta(days=(today.weekday() + 1) % 7)
    start_sun = end_sun - timedelta(weeks=17)
    grid_18w = []
    for w in range(18):
        col = []
        for d in range(7):
            cur = start_sun + timedelta(days=w * 7 + d)
            cur_iso = cur.isoformat()
            col.append({
                "date": cur_iso,
                "count": daily.get(cur_iso, 0),
                "future": cur > today,
            })
        grid_18w.append(col)

    ranked_repos = sorted(
        (r for r in repos if r["name"].lower() != OWNER.lower()),
        key=lambda r: (r["stargazers_count"], r.get("pushed_at") or r.get("updated_at") or ""),
        reverse=True,
    )

    return {
        "login": user.get("login") or OWNER,
        "since": created_date.year,
        "avatar_url": user.get("avatar_url") or "",
        "daily": {d: c for d, c in series_year},
        "bio": (user.get("bio") or "").strip(),
        "company": (user.get("company") or "").strip().lstrip("@"),
        "location": (user.get("location") or "").strip(),
        "top_repos": [r["name"] for r in ranked_repos],
        "languages": dict(languages),
        "lang_count": len(languages),
        "downloads": downloads,
        "releases": releases,
        "stars": sum(repo["stargazers_count"] for repo in all_public),
        "forks": sum(repo["forks_count"] for repo in all_public),
        "repos": len(repos),
        "public_repos": len(all_public),
        "years_active": years_active,
        "total_year": sum(cnt for _, cnt in series_year),
        "current_streak": current_streak,
        "current_range": list(current_range),
        "longest_streak": longest_streak,
        "longest_range": list(longest_range),
        "days_30": series_30,
        "weekdays": weekdays,
        "grid_18w": grid_18w,
        "date": today.isoformat(),
    }


if __name__ == "__main__":
    print(json.dumps(collect(), indent=2))
