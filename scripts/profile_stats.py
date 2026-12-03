"""Render Dawn/Dusk GitHub profile panels (overview, activity, trophies) using Python stdlib."""

import argparse
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from html import escape
import json
import math
import os
from pathlib import Path
import re
import urllib.error
import urllib.request

ASSETS = Path(__file__).resolve().parents[1] / "assets"
OWNER = os.environ.get("GITHUB_REPOSITORY_OWNER", "L1angYun")
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""

UI_FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, system-ui, sans-serif"
MONO_FONT = "'JetBrains Mono', 'Cascadia Code', ui-monospace, SFMono-Regular, Menlo, monospace"

THEMES = {
    "light": {
        "bg": "#f4f7f6",
        "border": "#d5e1df",
        "rail": "#e2ecea",
        "ink": "#203f51",
        "muted": "#536d75",
        "warm": "#c76846",
        "glow": "#e4cab1",
        "cool": "#4c98a4",
        "lang": ["#4c98a4", "#7b78a8", "#c76846", "#6c9a76", "#86959e"],
    },
    "dark": {
        "bg": "#172234",
        "border": "#2b3c55",
        "rail": "#24344c",
        "ink": "#f5efe0",
        "muted": "#9db0c4",
        "warm": "#f2b285",
        "glow": "#fff3d9",
        "cool": "#5faab5",
        "lang": ["#5faab5", "#9490c7", "#e0956e", "#84b58c", "#8c9baa"],
    },
}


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


def collect() -> dict:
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

    today = datetime.now(timezone.utc).date()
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


def fmt_short_date(iso_str: str) -> str:
    if not iso_str:
        return ""
    return datetime.strptime(iso_str, "%Y-%m-%d").strftime("%b %d")


def rect(x, y, w, h, fill, rx=0, stroke=None, opacity=None):
    attrs = [
        f'x="{x:.2f}"',
        f'y="{y:.2f}"',
        f'width="{w:.2f}"',
        f'height="{h:.2f}"',
        f'rx="{rx}"',
        f'fill="{fill}"',
    ]
    if stroke:
        attrs.append(f'stroke="{stroke}" stroke-width="1"')
    if opacity is not None:
        attrs.append(f'opacity="{opacity}"')
    return f"<rect {' '.join(attrs)}/>"


def txt(x, y, value, size, color, weight=450, anchor=None, mono=False, spacing=None):
    attrs = [f'x="{x:.2f}"', f'y="{y:.2f}"', f'font-size="{size}"', f'font-weight="{weight}"', f'fill="{color}"']
    if anchor:
        attrs.append(f'text-anchor="{anchor}"')
    if mono:
        attrs.append(f'font-family="{MONO_FONT}"')
    if spacing is not None:
        attrs.append(f'letter-spacing="{spacing}"')
    return f"<text {' '.join(attrs)}>{escape(str(value))}</text>"


def render_overview(data: dict, dark: bool, compact: bool) -> str:
    t = THEMES["dark" if dark else "light"]
    cw, ch, gap = 298, 118, 8
    variant = ("d" if dark else "l") + ("m" if compact else "w")

    def card(idx: int, title: str, icon: str, body: str) -> str:
        x = 0 if compact else (idx % 2) * (cw + gap)
        y = idx * (ch + gap) if compact else (idx // 2) * (ch + gap)
        return (
            f'<g transform="translate({x} {y})">'
            + rect(0.5, 0.5, cw - 1, ch - 1, t["bg"], 10, stroke=t["border"])
            + txt(16, 23, title, 11, t["muted"], weight=700, spacing=0.9)
            + icon
            + body
            + "</g>"
        )

    # Card 0: Top Languages
    langs = Counter(data["languages"])
    top = langs.most_common(4)
    rest = sum(langs.values()) - sum(n for _, n in top)
    if rest:
        top.append(("Other", rest))
    total_bytes = sum(langs.values()) or 1

    clip_id = f"langClip_{variant}"
    bar_parts = [rect(16, 35, 266, 9, t["rail"], 4.5)]
    bar_segments = []
    left = 16.0
    legend = []
    for i, (lang, amt) in enumerate(top):
        seg_w = 266.0 * amt / total_bytes
        bar_segments.append(rect(left, 35, seg_w, 9, t["lang"][i], 0))
        left += seg_w
        col = i % 2
        row = i // 2
        lx = 16 + col * 138
        ly = 65 + row * 19
        legend.append(rect(lx, ly - 7, 7, 7, t["lang"][i], 2))
        legend.append(txt(lx + 12, ly, f"{lang} {amt / total_bytes:.0%}", 11, t["ink"], weight=500))
    if not top:
        legend.append(txt(16, 68, "No language data", 12, t["muted"]))
    lang_body = (
        f'<defs><clipPath id="{clip_id}">{rect(16, 35, 266, 9, "#000", 4.5)}</clipPath></defs>'
        + "".join(bar_parts)
        + f'<g clip-path="url(#{clip_id})">{"".join(bar_segments)}</g>'
        + "".join(legend)
    )
    lang_icon = f'<path d="M268 15l-4 4 4 4m8-8l4 4-4 4m-5 1l3-10" fill="none" stroke="{t["cool"]}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'

    # Card 1: Repositories (Stars & Forks)
    repo_icon = f'<path d="M272 13l1.7 3.5 3.8.5-2.8 2.7.7 3.8-3.4-1.8-3.4 1.8.7-3.8-2.8-2.7 3.8-.5z" fill="none" stroke="{t["warm"]}" stroke-width="1.5" stroke-linejoin="round"/>'
    repo_body = (
        txt(16, 64, f"{data['stars']:,}", 30, t["ink"], weight=700, mono=True)
        + txt(16, 84, "Stars", 12, t["muted"], weight=500)
        + rect(142, 38, 1, 50, t["border"])
        + txt(162, 64, f"{data['forks']:,}", 30, t["ink"], weight=700, mono=True)
        + txt(162, 84, "Forks", 12, t["muted"], weight=500)
        + txt(16, 105, f"Across {data.get('public_repos', data['repos'])} public repositories", 11, t["muted"])
    )

    # Card 2: Release Downloads
    dl_icon = f'<path d="M272 13v8m-3.5-3.5 3.5 3.5 3.5-3.5M266 24h12" fill="none" stroke="{t["warm"]}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
    dl_badge = (
        rect(236, 40, 44, 44, t["rail"], 10)
        + f'<path d="M258 51v14m-6-6 6 6 6-6M249 70v3h18v-3" fill="none" stroke="{t["warm"]}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    dl_body = (
        txt(16, 68, f"{data['downloads']:,}", 32, t["ink"], weight=700, mono=True)
        + txt(16, 94, f"Across {data['releases']} public releases", 11.5, t["muted"])
        + dl_badge
    )

    # Card 3: 30-Day Activity
    days = [cnt for _, cnt in data["days_30"]]
    sum_30 = sum(days)
    active_30 = sum(1 for v in days if v > 0)
    peak = max(days) if days else 0
    scale = peak or 1
    bars = []
    for i, cnt in enumerate(days):
        bh = 2.5 + 42.0 * cnt / scale
        bx = 118.0 + i * 5.5
        by = 86.0 - bh
        color = t["warm"] if (cnt > 0 and cnt == peak) else (t["cool"] if cnt > 0 else t["rail"])
        bars.append(rect(bx, by, 3.8, bh, color, 1.2))
    act_icon = f'<path d="M265 21h3l2-6 3 10 2-4h3" fill="none" stroke="{t["cool"]}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
    act_body = (
        txt(16, 62, f"{sum_30:,}", 28, t["ink"], weight=700, mono=True)
        + txt(16, 82, "contributions", 11.5, t["muted"])
        + txt(16, 102, f"{active_30} / 30 active days", 11, t["muted"])
        + "".join(bars)
        + txt(282, 102, f"Peak {peak}", 11, t["muted"], anchor="end")
    )

    w, h = (cw, ch * 4 + gap * 3) if compact else (cw * 2 + gap, ch * 2 + gap)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="{UI_FONT}" role="img" aria-label="GitHub Overview">'
        f'<title>GitHub Overview · {data["date"]}</title>'
        + card(0, "TOP LANGUAGES", lang_icon, lang_body)
        + card(1, "REPOSITORIES", repo_icon, repo_body)
        + card(2, "RELEASE DOWNLOADS", dl_icon, dl_body)
        + card(3, "30-DAY ACTIVITY", act_icon, act_body)
        + "</svg>\n"
    )


def monotone_cubic_path(pts: list[tuple[float, float]]) -> str:
    n = len(pts)
    if n == 0:
        return ""
    if n == 1:
        return f"M{pts[0][0]:.2f},{pts[0][1]:.2f}"

    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    dx = [xs[i + 1] - xs[i] for i in range(n - 1)]
    dy = [ys[i + 1] - ys[i] for i in range(n - 1)]
    slopes = [dy[i] / dx[i] if dx[i] != 0 else 0.0 for i in range(n - 1)]

    m = [0.0] * n
    m[0] = slopes[0]
    m[-1] = slopes[-1]
    for i in range(1, n - 1):
        if slopes[i - 1] * slopes[i] <= 0:
            m[i] = 0.0
        else:
            m[i] = (slopes[i - 1] + slopes[i]) * 0.5

    # Fritsch-Carlson monotonicity limiter so curves never overshoot below baseline
    for i in range(n - 1):
        if abs(slopes[i]) < 1e-9:
            m[i] = 0.0
            m[i + 1] = 0.0
        else:
            a = m[i] / slopes[i]
            b = m[i + 1] / slopes[i]
            s = a * a + b * b
            if s > 9.0:
                tau = 3.0 / (s ** 0.5)
                m[i] = tau * a * slopes[i]
                m[i + 1] = tau * b * slopes[i]

    min_y = min(ys)
    max_y = max(ys)
    segs = [f"M{xs[0]:.2f},{ys[0]:.2f}"]
    for i in range(n - 1):
        h = dx[i] / 3.0
        c1x = xs[i] + h
        c1y = max(min_y, min(max_y, ys[i] + m[i] * h))
        c2x = xs[i + 1] - h
        c2y = max(min_y, min(max_y, ys[i + 1] - m[i + 1] * h))
        segs.append(f"C{c1x:.2f},{c1y:.2f} {c2x:.2f},{c2y:.2f} {xs[i + 1]:.2f},{ys[i + 1]:.2f}")
    return " ".join(segs)


def render_activity(data: dict, dark: bool, compact: bool) -> str:
    t = THEMES["dark" if dark else "light"]
    variant = ("d" if dark else "l") + ("m" if compact else "w")
    gap = 8
    ch = 182
    w_left = 298 if compact else 234
    w_right = 298 if compact else 362

    # Left Card: Contribution Streak
    cx = w_left / 2
    cy = 67
    r = 28
    circ = 2 * 3.14159265 * r
    cur = data["current_streak"]
    lng = data["longest_streak"]
    denom = max(lng, 7)
    ratio = min(1.0, max(0.08 if cur > 0 else 0.0, cur / denom))
    arc = circ * ratio

    if cur > 0 and data["current_range"][0]:
        s0, s1 = data["current_range"]
        cur_sub = fmt_short_date(s0) if s0 == s1 else f"{fmt_short_date(s0)} – {fmt_short_date(s1)}"
    else:
        cur_sub = "Start a new streak today"

    longest_sub = (
        f"{fmt_short_date(data['longest_range'][0])} – {fmt_short_date(data['longest_range'][1])}"
        if lng > 0 and data["longest_range"][0]
        else "No active days"
    )

    flame_icon = f'<path d="M{w_left - 24} 13c1.8 2.1 2.7 3.8 2.7 5.4a3.7 3.7 0 1 1-7.4 0c0-1.9 1.1-3.6 2.3-4.8.2 1.2.9 1.9 1.6 2.1-.3-1 .1-2 .8-2.7z" fill="none" stroke="{t["warm"]}" stroke-width="1.4" stroke-linejoin="round"/>'
    ring_svg = (
        f'<circle cx="{cx:.1f}" cy="{cy}" r="{r}" fill="none" stroke="{t["rail"]}" stroke-width="6"/>'
        + (
            f'<circle cx="{cx:.1f}" cy="{cy}" r="{r}" fill="none" stroke="{t["warm"]}" stroke-width="6" '
            f'stroke-linecap="round" stroke-dasharray="{arc:.2f} {circ:.2f}" transform="rotate(-90 {cx:.1f} {cy})"/>'
            if cur > 0
            else ""
        )
        + txt(cx, cy + 5, f"{cur}", 21, t["ink"], weight=700, anchor="middle", mono=True)
        + txt(cx, cy + 17, "DAYS" if cur != 1 else "DAY", 8.5, t["muted"], weight=700, anchor="middle", spacing=0.8)
        + txt(cx, 111, cur_sub, 10.5, t["muted"], anchor="middle")
    )
    streak_bottom = (
        rect(16, 123, w_left - 32, 1, t["border"])
        + rect(w_left / 2, 134, 1, 34, t["border"])
        + txt(w_left * 0.25, 152, f"{data['total_year']:,}", 16, t["ink"], weight=700, anchor="middle", mono=True)
        + txt(w_left * 0.25, 168, "Past Year", 10.5, t["muted"], anchor="middle")
        + txt(w_left * 0.75, 152, f"{lng}d", 16, t["ink"], weight=700, anchor="middle", mono=True)
        + txt(w_left * 0.75, 168, "Longest", 10.5, t["muted"], anchor="middle")
    )
    left_card = (
        f'<g transform="translate(0 0)">'
        f'<title>Current streak: {cur} days ({cur_sub}) · Longest: {lng} days ({longest_sub})</title>'
        + rect(0.5, 0.5, w_left - 1, ch - 1, t["bg"], 10, stroke=t["border"])
        + txt(16, 23, "CONTRIBUTION STREAK", 11, t["muted"], weight=700, spacing=0.9)
        + flame_icon
        + ring_svg
        + streak_bottom
        + "</g>"
    )

    # Right Card: 30-Day Activity Curve
    days_30 = data["days_30"]
    counts = [c for _, c in days_30]
    dates = [d for d, _ in days_30]
    peak = max(counts) if counts else 0
    y_max = peak if peak > 0 else 4
    mid_val = max(1, round(y_max / 2))

    plot_l = 38.0
    plot_r = float(w_right - 18)
    plot_t = 60.0
    plot_b = 146.0
    plot_h = plot_b - plot_t
    step_x = (plot_r - plot_l) / max(1, len(counts) - 1)

    pts = [
        (plot_l + i * step_x, plot_b - (c / y_max) * plot_h)
        for i, c in enumerate(counts)
    ]
    curve_d = monotone_cubic_path(pts)
    area_d = f"{curve_d} L{pts[-1][0]:.2f},{plot_b:.2f} L{pts[0][0]:.2f},{plot_b:.2f} Z"

    # Gridlines & Y labels
    grid = []
    for ratio_y, label_v in ((0.0, "0"), (0.5, str(mid_val)), (1.0, str(y_max))):
        gy = plot_b - ratio_y * plot_h
        dash = ' stroke-dasharray="3 3"' if ratio_y > 0 else ""
        grid.append(f'<line x1="{plot_l:.1f}" y1="{gy:.1f}" x2="{plot_r:.1f}" y2="{gy:.1f}" stroke="{t["border"]}" stroke-width="1"{dash}/>')
        grid.append(txt(plot_l - 7, gy + 3.5, label_v, 9.5, t["muted"], anchor="end", mono=True))

    # Peak marker & safe badge placement (cleanly above dot, never colliding with curve or header)
    peak_idx = counts.index(peak) if counts else 0
    px, py = pts[peak_idx]
    badge_w = 56 if peak < 100 else 64
    badge_x = max(plot_l, min(plot_r - badge_w, px - badge_w / 2))
    badge_y = max(34.0, py - 24.0)
    peak_svg = (
        f'<circle cx="{px:.2f}" cy="{py:.2f}" r="8" fill="{t["warm"]}" opacity="0.22"/>'
        f'<circle cx="{px:.2f}" cy="{py:.2f}" r="3.8" fill="{t["warm"]}" stroke="{t["bg"]}" stroke-width="1.6"/>'
        + rect(badge_x, badge_y, badge_w, 17, t["rail"], 8.5, stroke=t["border"])
        + txt(badge_x + badge_w / 2, badge_y + 11.8, f"Peak {peak}", 9.5, t["ink"], weight=650, anchor="middle")
    )

    grad_id = f"curveFill_{variant}"
    rx_off = 0 if compact else w_left + gap
    ry_off = ch + gap if compact else 0
    right_card = (
        f'<g transform="translate({rx_off} {ry_off})">'
        f'<defs><linearGradient id="{grad_id}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{t["warm"]}" stop-opacity="0.28"/>'
        f'<stop offset="1" stop-color="{t["warm"]}" stop-opacity="0"/>'
        f'</linearGradient></defs>'
        + rect(0.5, 0.5, w_right - 1, ch - 1, t["bg"], 10, stroke=t["border"])
        + txt(16, 23, "ACTIVITY CURVE", 11, t["muted"], weight=700, spacing=0.9)
        + txt(w_right - 16, 23, "Last 30 days", 10.5, t["muted"], anchor="end")
        + "".join(grid)
        + f'<path d="{area_d}" fill="url(#{grad_id})"/>'
        + f'<path d="{curve_d}" fill="none" stroke="{t["warm"]}" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>'
        + peak_svg
        + txt(plot_l, 165, fmt_short_date(dates[0]), 9.5, t["muted"])
        + txt((plot_l + plot_r) / 2, 165, fmt_short_date(dates[len(dates) // 2]), 9.5, t["muted"], anchor="middle")
        + txt(plot_r, 165, fmt_short_date(dates[-1]), 9.5, t["muted"], anchor="end")
        + "</g>"
    )

    total_w = 298 if compact else w_left + gap + w_right
    total_h = ch * 2 + gap if compact else ch
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w} {total_h}" font-family="{UI_FONT}" role="img" aria-label="Contribution Streak and Activity Curve">'
        f'<title>Contribution Streak &amp; 30-Day Activity Curve · {data["date"]}</title>'
        + left_card
        + right_card
        + "</svg>\n"
    )


def rank_for(val: int, tiers: tuple[int, int, int, int]):
    # tiers: (B_min, A_min, S_min, SS_cap)
    b_min, a_min, s_min, s_cap = tiers
    if val >= s_min:
        rank = "S"
        pct = min(1.0, max(0.35, (val - s_min) / max(1, s_cap - s_min) * 0.65 + 0.35))
    elif val >= a_min:
        rank = "A"
        pct = (val - a_min) / max(1, s_min - a_min)
    elif val >= b_min:
        rank = "B"
        pct = (val - b_min) / max(1, a_min - b_min)
    else:
        rank = "C"
        pct = val / max(1, b_min)
    return rank, max(0.14, min(1.0, pct))


def render_trophies(data: dict, dark: bool, compact: bool) -> str:
    t = THEMES["dark" if dark else "light"]
    gap = 8
    items_cfg = [
        {
            "title": "Experience",
            "display": f"{data['years_active']}+ yrs",
            "val": data["years_active"],
            "tiers": (1, 3, 5, 8),
            "icon": lambda c: f'<circle cx="19" cy="19" r="5.5" fill="none" stroke="{c}" stroke-width="1.5"/><path d="M19 16v3.2l2.2 1.3" fill="none" stroke="{c}" stroke-width="1.5" stroke-linecap="round"/>',
        },
        {
            "title": "Contributions",
            "display": f"{data['total_year']:,}",
            "val": data["total_year"],
            "tiers": (50, 200, 500, 1000),
            "icon": lambda c: f'<path d="M13 21h3l2-6 2.5 8.5 2-4h3.5" fill="none" stroke="{c}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>',
        },
        {
            "title": "Downloads",
            "display": f"{data['downloads']:,}",
            "val": data["downloads"],
            "tiers": (50, 250, 1000, 3000),
            "icon": lambda c: f'<path d="M19 14v7m-3-3 3 3 3-3m-7 5h8" fill="none" stroke="{c}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>',
        },
        {
            "title": "Releases",
            "display": f"{data['releases']}",
            "val": data["releases"],
            "tiers": (1, 5, 15, 30),
            "icon": lambda c: f'<path d="M14 14h5l5 5-5 5-5-5v-5zm3 3h.01" fill="none" stroke="{c}" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round"/>',
        },
        {
            "title": "Polyglot",
            "display": f"{data['lang_count']} langs",
            "val": data["lang_count"],
            "tiers": (2, 4, 8, 16),
            "icon": lambda c: f'<path d="M16 15l-3 4 3 4m6-8l3 4-3 4" fill="none" stroke="{c}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>',
        },
    ]

    cards = []
    if not compact:
        cw = 114.4
        ch = 106
        total_w, total_h = 604, ch
        positions = [(i * (cw + gap), 0, cw, ch) for i in range(5)]
    else:
        ch = 98
        total_w, total_h = 298, 204
        positions = [
            (0, 0, 94.0, ch),
            (102.0, 0, 94.0, ch),
            (204.0, 0, 94.0, ch),
            (0, 106, 145.0, ch),
            (153.0, 106, 145.0, ch),
        ]

    for item, (x, y, cw, ch) in zip(items_cfg, positions):
        rank, pct = rank_for(item["val"], item["tiers"])
        accent = t["warm"] if rank == "S" else t["cool"]
        bar_w = cw - 24
        val_size = 14.5 if (compact and cw < 100 and len(item["display"]) >= 7) else (16 if (compact and cw < 100) else 18)
        cards.append(
            f'<g transform="translate({x:.2f} {y})">'
            + rect(0.5, 0.5, cw - 1, ch - 1, t["bg"], 10, stroke=t["border"])
            + item["icon"](accent)
            + rect(cw - 34, 12, 22, 16, t["rail"], 8)
            + txt(cw - 23, 23.5, rank, 10, accent, weight=750, anchor="middle", mono=True)
            + txt(12, 56, item["display"], val_size, t["ink"], weight=700, mono=True)
            + txt(12, 74, item["title"], 10.5, t["muted"], weight=500)
            + rect(12, ch - 16, bar_w, 4, t["rail"], 2)
            + rect(12, ch - 16, bar_w * pct, 4, accent, 2)
            + "</g>"
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w} {total_h}" font-family="{UI_FONT}" role="img" aria-label="GitHub Milestones">'
        f'<title>GitHub Milestones · {data["date"]}</title>'
        + "".join(cards)
        + "</svg>\n"
    )


def poly(pts: list[tuple[float, float]], fill: str, stroke: str | None = None, stroke_w: float = 0.4, opacity: float | None = None) -> str:
    p_str = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
    attrs = [f'points="{p_str}"', f'fill="{fill}"']
    if stroke:
        attrs.append(f'stroke="{stroke}" stroke-width="{stroke_w}" stroke-linejoin="round"')
    if opacity is not None:
        attrs.append(f'opacity="{opacity}"')
    return f"<polygon {' '.join(attrs)}/>"


def short_host_name(company: str) -> str:
    tokens = re.findall(r"[A-Za-z0-9]+", company or "")
    return tokens[0].lower() if tokens else "github"


def format_bio(bio: str, company: str, max_chars: int = 26) -> str:
    val = (bio or company or "Open Source Developer").strip()
    if len(val) > max_chars:
        val = val.replace("University", "Univ.")
    if len(val) > max_chars:
        val = val[: max_chars - 1].rstrip() + "…"
    return val


def format_location(loc: str, max_chars: int = 26) -> str:
    val = re.sub(r",\s*", ", ", (loc or "").strip())
    if not val:
        return "GitHub"
    if len(val) > max_chars:
        val = val[: max_chars - 1].rstrip() + "…"
    return val


def format_builds(names: list[str], max_chars: int = 28) -> str:
    cleaned = []
    seen = set()
    for raw in names:
        short = raw
        if len(raw) > 12 and ("_" in raw or "-" in raw):
            parts = [p for p in re.split(r"[_-]+", raw) if p]
            if parts:
                short = parts[0]
        if short not in seen:
            seen.add(short)
            cleaned.append(short)
    if not cleaned:
        return "Open Source"
    top3 = " · ".join(cleaned[:3])
    if len(top3) <= max_chars:
        return top3
    if len(cleaned) > 2:
        cand = f"{cleaned[0]} · {cleaned[1]} +{len(cleaned) - 2}"
        if len(cand) <= max_chars:
            return cand
    top2 = " · ".join(cleaned[:2])
    if len(top2) <= max_chars:
        return top2
    return cleaned[0][: max_chars - 1] + "…" if len(cleaned[0]) > max_chars else cleaned[0]


def render_telemetry(data: dict, dark: bool, compact: bool) -> str:
    t = THEMES["dark" if dark else "light"]
    variant = ("d" if dark else "l") + ("m" if compact else "w")
    gap = 8
    w_left = 298 if compact else 346
    h_left = 196 if compact else 198
    w_right = 298 if compact else 250
    h_right = 194 if compact else 198

    langs = Counter(data["languages"])
    total_bytes = sum(langs.values()) or 1
    abbr = {"TypeScript": "TS", "JavaScript": "JS", "PowerShell": "PS"}
    top2 = langs.most_common(2)
    if len(top2) >= 2:
        (l1, b1), (l2, b2) = top2
        top_str = f"{abbr.get(l1, l1)} {round(b1 * 100 / total_bytes)}% · {abbr.get(l2, l2)} {round(b2 * 100 / total_bytes)}%"
    elif len(top2) == 1:
        l1, b1 = top2[0]
        top_str = f"{abbr.get(l1, l1)} {round(b1 * 100 / total_bytes)}%"
    else:
        top_str = "N/A"

    live_color = "#84b58c" if dark else "#6c9a76"
    sky_bg = "#1b2b44" if dark else "#d8e9e8"
    sun_col = "#fff3d9" if dark else "#f2b285"
    mtn1 = "#414e74" if dark else "#899aa1"
    mtn2 = "#192e43" if dark else "#2e5666"
    lake = "#2b405c" if dark else "#577f88"

    emblem_defs = ""
    emblem = ""
    if not compact:
        clip_id = f"emblemClip_{variant}"
        emblem_defs = f'<defs><clipPath id="{clip_id}"><rect x="0" y="0" width="56" height="48" rx="6"/></clipPath></defs>'
        emblem = (
            f'<g transform="translate(16 58)">'
            f'<g clip-path="url(#{clip_id})" shape-rendering="crispEdges">'
            f'<rect x="0" y="0" width="56" height="48" fill="{sky_bg}"/>'
            f'<rect x="37" y="8" width="9" height="9" fill="{sun_col}"/>'
            f'<polygon points="2,34 18,18 33,34" fill="{mtn1}"/>'
            f'<polygon points="22,34 40,15 54,34" fill="{mtn1}"/>'
            f'<polygon points="0,34 12,24 26,34" fill="{mtn2}"/>'
            f'<rect x="0" y="34" width="56" height="14" fill="{lake}"/>'
            f'<rect x="36" y="38" width="10" height="2" fill="{sun_col}" opacity="0.8"/>'
            f'<rect x="39" y="42" width="6" height="2" fill="{sun_col}" opacity="0.65"/>'
            f'</g>'
            f'<rect x="0.5" y="0.5" width="55" height="47" rx="5.5" fill="none" stroke="{t["border"]}" stroke-width="1"/>'
            f'</g>'
        )

    login = data.get("login") or OWNER
    company = data.get("company") or ""
    titlebar = f"{login}@{short_host_name(company)} — fetch"
    bio_val = format_bio(data.get("bio", ""), company, 28 if compact else 26)
    loc_val = format_location(data.get("location", ""), 28 if compact else 26)
    builds_val = format_builds(data.get("top_repos", []), 30 if compact else 28)

    kx = 16 if compact else 86
    vx = kx + 54
    rows = [
        ("bio", bio_val),
        ("loc", loc_val),
        ("builds", builds_val),
        ("top", top_str),
        ("output", f"{data['releases']} rel · {data['downloads']:,} dl"),
    ]
    kv_svg = []
    for idx, (k, v) in enumerate(rows):
        ry = 71 + idx * 18.5
        kv_svg.append(txt(kx, ry, k, 10.5, t["cool"], weight=600, mono=True))
        kv_svg.append(txt(vx, ry, v, 10.5, t["ink"], weight=500, mono=True))

    stat_y = 71 + 5 * 18.5
    kv_svg.append(txt(kx, stat_y, "status", 10.5, t["cool"], weight=600, mono=True))
    kv_svg.append(f'<circle cx="{vx + 4}" cy="{stat_y - 3.5:.1f}" r="3.4" fill="{live_color}" class="pulse"/>')
    kv_svg.append(txt(vx + 13, stat_y, f"Active · {data['total_year']:,} / yr", 10.5, t["ink"], weight=550, mono=True))

    term_card = (
        f'<g transform="translate(0 0)">'
        + rect(0.5, 0.5, w_left - 1, h_left - 1, t["bg"], 10, stroke=t["border"])
        + rect(1, 26.5, w_left - 2, 1, t["border"])
        + f'<circle cx="16" cy="14" r="3.6" fill="{t["warm"]}" opacity="0.85"/>'
        + f'<circle cx="28" cy="14" r="3.6" fill="{t["glow"]}" opacity="0.85"/>'
        + f'<circle cx="40" cy="14" r="3.6" fill="{t["cool"]}" opacity="0.85"/>'
        + txt(w_left / 2, 17.5, titlebar, 10, t["muted"], anchor="middle", mono=True)
        + txt(16, 46, "❯", 11, t["warm"], weight=700, mono=True)
        + txt(29, 46, "fetch --profile", 10.5, t["ink"], weight=600, mono=True)
        + txt(130, 46, "--live", 10.5, t["cool"], weight=500, mono=True)
        + emblem
        + "".join(kv_svg)
        + txt(16, h_left - 13, "❯", 11, t["warm"], weight=700, mono=True)
        + rect(29, h_left - 23, 6, 12, t["cool"], 1)
        + "</g>"
    )
    # Give the cursor rect the blink class cleanly
    term_card = term_card.replace(f'height="12.00" rx="1" fill="{t["cool"]}"/>', f'height="12.00" rx="1" fill="{t["cool"]}" class="blink"/>')

    # Right Card: 7-Axis Weekly Rhythm Radar
    wd_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    wd_vals = data.get("weekdays", [0] * 7)
    max_wd = max(wd_vals) or 1
    total_wd = sum(wd_vals) or 1
    best_idx = wd_vals.index(max(wd_vals))
    best_day = wd_names[best_idx]
    best_pct = round(wd_vals[best_idx] * 100 / total_wd)

    rcx = w_right / 2
    rcy = 104.0
    rad = 52.0 if compact else 50.0
    angles = [-math.pi / 2 + 2 * math.pi * i / 7 for i in range(7)]

    radar_grid = []
    for scale in (0.34, 0.67, 1.0):
        ring_pts = [(rcx + rad * scale * math.cos(a), rcy + rad * scale * math.sin(a)) for a in angles]
        p_str = " ".join(f"{x:.2f},{y:.2f}" for x, y in ring_pts)
        radar_grid.append(f'<polygon points="{p_str}" fill="none" stroke="{t["border"]}" stroke-width="1"/>')
    for a in angles:
        ax = rcx + rad * math.cos(a)
        ay = rcy + rad * math.sin(a)
        radar_grid.append(f'<line x1="{rcx:.2f}" y1="{rcy:.2f}" x2="{ax:.2f}" y2="{ay:.2f}" stroke="{t["border"]}" stroke-width="0.9"/>')

    data_pts = []
    for val, a in zip(wd_vals, angles):
        r_i = rad * (0.16 + 0.84 * (val / max_wd))
        data_pts.append((rcx + r_i * math.cos(a), rcy + r_i * math.sin(a)))
    dp_str = " ".join(f"{x:.2f},{y:.2f}" for x, y in data_pts)

    dots_svg = []
    labels_svg = []
    for i, ((dx, dy), a, name) in enumerate(zip(data_pts, angles, wd_names)):
        if i == best_idx:
            dots_svg.append(f'<circle cx="{dx:.2f}" cy="{dy:.2f}" r="6.5" fill="{t["warm"]}" opacity="0.24"/>')
        dots_svg.append(f'<circle cx="{dx:.2f}" cy="{dy:.2f}" r="2.8" fill="{t["warm"]}" stroke="{t["bg"]}" stroke-width="1.2"/>')
        lx = rcx + (rad + 14.5) * math.cos(a)
        ly = rcy + (rad + 14.5) * math.sin(a) + 3.2
        is_best = i == best_idx
        labels_svg.append(txt(lx, ly, name, 9.5, t["warm"] if is_best else t["muted"], weight=700 if is_best else 500, anchor="middle"))

    rx_off = 0 if compact else w_left + gap
    ry_off = h_left + gap if compact else 0
    radar_card = (
        f'<g transform="translate({rx_off} {ry_off})">'
        + rect(0.5, 0.5, w_right - 1, h_right - 1, t["bg"], 10, stroke=t["border"])
        + txt(16, 22, "WEEKLY RHYTHM", 11, t["muted"], weight=700, spacing=0.9)
        + txt(w_right - 16, 22, f"Peak: {best_day}", 10, t["warm"], weight=650, anchor="end")
        + "".join(radar_grid)
        + f'<polygon points="{dp_str}" fill="{t["warm"]}" fill-opacity="0.24" stroke="{t["warm"]}" stroke-width="2" stroke-linejoin="round"/>'
        + "".join(dots_svg)
        + "".join(labels_svg)
        + txt(rcx, h_right - 13, f"{best_day} leads · {best_pct}% of yearly commits", 10, t["muted"], anchor="middle")
        + "</g>"
    )

    total_w = 298 if compact else w_left + gap + w_right
    total_h = h_left + gap + h_right if compact else h_left
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w} {total_h}" font-family="{UI_FONT}" role="img" aria-label="Developer Telemetry and Weekly Rhythm">'
        f'<title>Developer Telemetry &amp; Weekly Rhythm · {data["date"]}</title>'
        + emblem_defs
        + f'<style>'
        f'.blink{{animation:blink 1.15s steps(2,start) infinite}}'
        f'.pulse{{animation:pulse 2.4s ease-in-out infinite}}'
        f'@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0.2}}}}'
        f'@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:0.42}}}}'
        f'@media(prefers-reduced-motion:reduce){{.blink,.pulse{{animation:none;opacity:1}}}}'
        f'</style>'
        + term_card
        + radar_card
        + "</svg>\n"
    )


def render_contrib3d(data: dict, dark: bool, compact: bool) -> str:
    t = THEMES["dark" if dark else "light"]
    variant = ("d" if dark else "l") + ("m" if compact else "w")
    w_svg = 298 if compact else 604
    h_svg = 210 if compact else 296

    grid = data.get("grid_18w", [])
    all_cells = [cell for col in grid for cell in col]
    peak = max((c["count"] for c in all_cells), default=0)
    total_18w = sum(c["count"] for c in all_cells)

    if dark:
        levels = [
            ("#203048", "#182538", "#121d2d"),
            ("#3d5a7c", "#2d4563", "#223650"),
            ("#647fa3", "#4c6588", "#3a5070"),
            ("#b493a8", "#8f7187", "#6f556a"),
            ("#ffd5a5", "#f2b285", "#c8885e"),
        ]
        plinth_colors = ("#1f2d43", "#152134", "#0f1929")
        shadow_col = "#070c14"
        sky_glow = "#f2b285"
    else:
        levels = [
            ("#e6eeec", "#d2dfdc", "#c0d2cf"),
            ("#9ec4c2", "#7ca9a8", "#618f91"),
            ("#5fa0ab", "#488490", "#376d79"),
            ("#d89a78", "#bd7c5b", "#9f6244"),
            ("#e68a63", "#c76846", "#a14e31"),
        ]
        plinth_colors = ("#e8f0ef", "#d2e0de", "#bececc")
        shadow_col = "#203f51"
        sky_glow = "#e4cab1"

    if compact:
        step_x, step_y = 10.2, 3.8
        tw, th = 8.9, 3.3
        origin_x = 149.0 - 5.5 * step_x
        origin_y = 86.0
        max_h, base_h, plinth_t = 42.0, 1.8, 6.0
    else:
        step_x, step_y = 18.5, 6.4
        tw, th = 16.2, 5.6
        origin_x = 302.0 - 5.5 * step_x
        origin_y = 108.0
        max_h, base_h, plinth_t = 64.0, 2.6, 9.0

    def proj(w_idx: float, d_idx: float) -> tuple[float, float]:
        return (origin_x + (w_idx - d_idx) * step_x, origin_y + (w_idx + d_idx) * step_y)

    # Sky atmosphere (twinkling stars in Dusk, soft drifting cloud dashes in Dawn)
    sky_decor = []
    if dark:
        star_pts = [(48, 50, "0s"), (116, 40, "1.1s"), (234, 46, "2.0s"), (452, 42, "0.6s"), (546, 56, "1.7s")] if not compact else [(28, 40, "0s"), (260, 44, "1.3s")]
        for sx, sy, delay in star_pts:
            sky_decor.append(
                f'<g class="tw" style="animation-delay:{delay}" shape-rendering="crispEdges" fill="{t["glow"]}">'
                f'<rect x="{sx}" y="{sy - 3}" width="1.8" height="7.5"/>'
                f'<rect x="{sx - 2.8}" y="{sy}" width="7.5" height="1.8"/>'
                f'</g>'
            )
    else:
        clouds = [(46, 52, 26), (496, 48, 32)] if not compact else [(24, 42, 18), (244, 45, 20)]
        for cx0, cy0, cw0 in clouds:
            sky_decor.append(f'<rect x="{cx0}" y="{cy0}" width="{cw0}" height="3" rx="1.5" fill="{t["border"]}" opacity="0.7" class="drift"/>')

    # Floating 3D base plinth
    p_top = proj(-0.55, -0.55)
    p_right = proj(17.55, -0.55)
    p_bot = proj(17.55, 6.55)
    p_left = proj(-0.55, 6.55)
    sh_off = plinth_t + (5 if compact else 8)

    plinth_svg = [
        poly([(x, y + sh_off) for x, y in (p_top, p_right, p_bot, p_left)], shadow_col, opacity=0.14 if not dark else 0.35),
        poly([p_left, p_bot, (p_bot[0], p_bot[1] + plinth_t), (p_left[0], p_left[1] + plinth_t)], plinth_colors[1], stroke=plinth_colors[1]),
        poly([p_bot, p_right, (p_right[0], p_right[1] + plinth_t), (p_bot[0], p_bot[1] + plinth_t)], plinth_colors[2], stroke=plinth_colors[2]),
        poly([p_top, p_right, p_bot, p_left], plinth_colors[0], stroke=t["border"], stroke_w=0.8),
    ]

    # Columns drawn strictly back-to-front
    cols_svg = []
    peak_coords = None
    for w_i, col in enumerate(grid):
        for d_i, cell in enumerate(col):
            cx, cy = proj(w_i, d_i)
            cnt = cell["count"]
            if cell.get("future"):
                top_pts = [(cx, cy - th), (cx + tw, cy), (cx, cy + th), (cx - tw, cy)]
                cols_svg.append(poly(top_pts, "none", stroke=t["border"], stroke_w=0.5, opacity=0.45))
                continue

            if cnt <= 0 or peak <= 0:
                h_col = base_h
                lvl = 0
            else:
                ratio = cnt / peak
                h_col = (base_h + (3.8 if compact else 5.5)) + (max_h - base_h - (3.8 if compact else 5.5)) * (ratio ** 0.62)
                if ratio <= 0.20:
                    lvl = 1
                elif ratio <= 0.45:
                    lvl = 2
                elif ratio <= 0.75:
                    lvl = 3
                else:
                    lvl = 4

            c_top, c_left, c_right = levels[lvl]
            by = cy
            ty = cy - h_col
            top_pts = [(cx, ty - th), (cx + tw, ty), (cx, ty + th), (cx - tw, ty)]
            left_pts = [(cx - tw, ty), (cx, ty + th), (cx, by + th), (cx - tw, by)]
            right_pts = [(cx, ty + th), (cx + tw, ty), (cx + tw, by), (cx, by + th)]

            cols_svg.append(
                poly(left_pts, c_left, stroke=c_left)
                + poly(right_pts, c_right, stroke=c_right)
                + poly(top_pts, c_top, stroke=c_top)
            )
            if peak > 0 and cnt == peak and peak_coords is None:
                peak_coords = (cx, ty - th, cell["date"])

    # Peak beacon floating above tallest column
    beacon_svg = ""
    if peak_coords is not None:
        pkx, pky, _ = peak_coords
        bw = 46 if peak < 100 else 54
        bx = max(16.0, min(w_svg - bw - 16.0, pkx - bw / 2))
        by_pill = max(34.0, pky - (24 if compact else 28))
        stem_top = by_pill + 16
        if pky - stem_top >= 3:
            beacon_svg += f'<line x1="{pkx:.2f}" y1="{pky - 2:.2f}" x2="{pkx:.2f}" y2="{stem_top:.2f}" stroke="{t["warm"]}" stroke-width="1.2" stroke-dasharray="2 2"/>'
        beacon_svg += (
            f'<g class="bob">'
            + rect(bx, by_pill, bw, 16, t["rail"], 8, stroke=t["warm"])
            + txt(bx + bw / 2, by_pill + 11.3, f"▲ {peak}", 9.5, t["warm"], weight=700, anchor="middle", mono=True)
            + "</g>"
        )

    # Month labels along front-right edge (d = 6.9) on desktop
    months_svg = []
    if not compact and grid:
        last_m = ""
        for w_i in range(0, len(grid), 2):
            dt_str = grid[w_i][0]["date"]
            m_lbl = datetime.strptime(dt_str, "%Y-%m-%d").strftime("%b")
            if m_lbl != last_m:
                mx, my = proj(w_i, 7.6)
                months_svg.append(txt(mx, my + 8, m_lbl, 9.5, t["muted"], anchor="middle"))
                last_m = m_lbl

    # 5-swatch intensity legend at bottom-left
    leg_y = h_svg - 16
    legend = [txt(16, leg_y + 7, "Less", 9.5, t["muted"])]
    for i, (c_top, _, _) in enumerate(levels):
        legend.append(rect(44 + i * 11, leg_y, 8, 8, c_top, 2, stroke=t["border"] if i == 0 else None))
    legend.append(txt(44 + 5 * 11 + 4, leg_y + 7, "More", 9.5, t["muted"]))

    icon_svg = f'<path d="M{w_svg - 22} 14l5 2.8v5.4l-5 2.8-5-2.8v-5.4z" fill="none" stroke="{t["warm"]}" stroke-width="1.4" stroke-linejoin="round"/>'
    sub_right = f"18-Week Isometric · {total_18w:,} contribs" if not compact else f"{total_18w:,} / 18w"
    glow_id = f"skyGlow_{variant}"

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w_svg} {h_svg}" font-family="{UI_FONT}" role="img" aria-label="3D Contribution Skyline">'
        f'<title>3D Contribution Skyline · {data["date"]}</title>'
        f'<defs><radialGradient id="{glow_id}" cx="0.5" cy="0.5" r="0.5">'
        f'<stop offset="0" stop-color="{sky_glow}" stop-opacity="{0.18 if dark else 0.35}"/>'
        f'<stop offset="1" stop-color="{sky_glow}" stop-opacity="0"/>'
        f'</radialGradient></defs>'
        f'<style>'
        f'.tw{{animation:tw 4.4s ease-in-out infinite}}'
        f'.bob{{animation:bob 3.6s ease-in-out infinite}}'
        f'.drift{{animation:drift 10s ease-in-out infinite}}'
        f'@keyframes tw{{0%,100%{{opacity:0.25}}50%{{opacity:0.95}}}}'
        f'@keyframes bob{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-2.5px)}}}}'
        f'@keyframes drift{{0%,100%{{transform:translateX(0)}}50%{{transform:translateX(6px)}}}}'
        f'@media(prefers-reduced-motion:reduce){{.tw,.bob,.drift{{animation:none}}}}'
        f'</style>'
        + rect(0.5, 0.5, w_svg - 1, h_svg - 1, t["bg"], 10, stroke=t["border"])
        + f'<ellipse cx="{w_svg * 0.52:.1f}" cy="{h_svg * 0.45:.1f}" rx="{w_svg * 0.38:.1f}" ry="{h_svg * 0.34:.1f}" fill="url(#{glow_id})"/>'
        + "".join(sky_decor)
        + txt(16, 23, "3D CONTRIBUTION SKYLINE", 11, t["muted"], weight=700, spacing=0.9)
        + txt(w_svg - 34, 23, sub_right, 10, t["muted"], anchor="end")
        + icon_svg
        + "".join(plinth_svg)
        + "".join(cols_svg)
        + "".join(months_svg)
        + beacon_svg
        + "".join(legend)
        + "</svg>\n"
    )


def render_stack(data: dict, dark: bool, compact: bool) -> str:
    t = THEMES["dark" if dark else "light"]
    dot_map = {
        "Rust": t["warm"],
        "TypeScript": t["cool"],
        "C#": "#9490c7" if dark else "#7b78a8",
        "C++": "#84b58c" if dark else "#6c9a76",
        "JavaScript": "#e3b16d" if dark else "#c78f46",
        "Python": "#72a6cc" if dark else "#5a87a8",
        "Dart": t["cool"],
    }
    langs = Counter(data["languages"])
    top_langs = [(lang, dot_map.get(lang, t["cool"])) for lang, _ in langs.most_common(5)]
    tools = [
        ("Tauri", "#e3b16d" if dark else "#c78f46"),
        ("React", t["cool"]),
        ("WinUI 3", "#72a6cc" if dark else "#5a87a8"),
        ("Unity", t["muted"]),
        ("Git", t["warm"]),
    ]
    items_cfg = top_langs + tools

    w = 298 if compact else 604
    h = 170 if compact else 98
    cols = 2 if compact else 5
    pill_w = 129 if compact else 108
    pill_h = 21 if compact else 24
    gap_x, gap_y = 8, 6
    start_x = 16
    start_y = 33 if compact else 34

    pills = []
    for idx, (label_text, dot_color) in enumerate(items_cfg):
        col = idx % cols
        row = idx // cols
        px = start_x + col * (pill_w + gap_x)
        py = start_y + row * (pill_h + gap_y)
        r = pill_h / 2
        cy = py + pill_h / 2
        text_y = py + (14.5 if compact else 16)
        pills.append(
            f'<g>'
            f'<rect x="{px}" y="{py}" width="{pill_w}" height="{pill_h}" rx="{r:.1f}" fill="{t["rail"]}"/>'
            f'<circle cx="{px + 13}" cy="{cy:.1f}" r="3.5" fill="{dot_color}"/>'
            f'<text x="{px + 23}" y="{text_y:.1f}" font-size="{11 if compact else 11.5}" font-weight="550" fill="{t["ink"]}">{escape(label_text)}</text>'
            f'</g>'
        )

    subtitle = (
        f'<text x="{w - 16}" y="21.5" text-anchor="end" font-size="10.5" font-weight="450" fill="{t["muted"]}">Top Languages &amp; Tools</text>'
        if not compact
        else ""
    )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="{UI_FONT}" role="img" aria-label="Tech Stack">'
        f'<title>Tech Stack · {data["date"]}</title>'
        + rect(0.5, 0.5, w - 1, h - 1, t["bg"], 10, stroke=t["border"])
        + f'<g transform="translate(16 12)" fill="{t["cool"]}">'
        + '<rect x="0" y="0" width="4.5" height="4.5" rx="1"/>'
        + '<rect x="6" y="0" width="4.5" height="4.5" rx="1" opacity="0.65"/>'
        + '<rect x="0" y="6" width="4.5" height="4.5" rx="1" opacity="0.65"/>'
        + '<rect x="6" y="6" width="4.5" height="4.5" rx="1"/>'
        + '</g>'
        + txt(32, 21.5, "TECH STACK", 11, t["muted"], weight=700, spacing=0.9)
        + subtitle
        + "".join(pills)
        + "</svg>\n"
    )


def render_all(stats: dict):
    for dark in (False, True):
        for compact in (False, True):
            suffix = ("-dark" if dark else "") + ("-mobile" if compact else "")
            (ASSETS / f"stack{suffix}.svg").write_text(render_stack(stats, dark, compact), encoding="utf-8")
            (ASSETS / f"overview{suffix}.svg").write_text(render_overview(stats, dark, compact), encoding="utf-8")
            (ASSETS / f"activity{suffix}.svg").write_text(render_activity(stats, dark, compact), encoding="utf-8")
            (ASSETS / f"trophies{suffix}.svg").write_text(render_trophies(stats, dark, compact), encoding="utf-8")
            (ASSETS / f"telemetry{suffix}.svg").write_text(render_telemetry(stats, dark, compact), encoding="utf-8")
            (ASSETS / f"contrib3d{suffix}.svg").write_text(render_contrib3d(stats, dark, compact), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Generate Dawn/Dusk GitHub profile SVG panels.")
    parser.add_argument("--from-json", type=Path, help="Load stats snapshot from JSON instead of calling GitHub.")
    parser.add_argument("--save-json", type=Path, help="Save collected stats snapshot to JSON.")
    args = parser.parse_args()

    if args.from_json:
        stats = json.loads(args.from_json.read_text(encoding="utf-8"))
    else:
        stats = collect()
        if args.save_json:
            args.save_json.parent.mkdir(parents=True, exist_ok=True)
            args.save_json.write_text(json.dumps(stats, indent=2), encoding="utf-8")

    render_all(stats)
    print(
        f"Rendered {stats['repos']} repos, {stats['releases']} releases, "
        f"{stats['downloads']} downloads, {stats['total_year']} yearly contribs, "
        f"streak {stats['current_streak']}d (best {stats['longest_streak']}d)."
    )


if __name__ == "__main__":
    main()
