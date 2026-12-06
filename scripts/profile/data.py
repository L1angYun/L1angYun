"""Collect everything the renderers need into one snapshot dict (and download the avatar)."""
from __future__ import annotations

import datetime as dt
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import config

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import profile_stats  # noqa: E402  the existing collector: repos, stars, releases, languages, calendar

UA = {"User-Agent": "profile-readme"}


def _get(url: str, timeout: int = 20) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def weather(city: str) -> dict | None:
    """Current conditions from wttr.in; None when it cannot be reached (the scene then shows a clear sky)."""
    try:
        cur = json.loads(_get(f"https://wttr.in/{urllib.parse.quote(city)}?format=j1"))["current_condition"][0]
        return {"temp": int(cur["temp_C"]), "cloud": int(cur["cloudcover"]), "code": int(cur["weatherCode"]),
                "desc": cur["weatherDesc"][0]["value"]}
    except Exception as e:  # noqa: BLE001
        print(f"weather unavailable: {e}", file=sys.stderr)
        return None


# what a commit is about, from its subject line: a conventional prefix if it has one, else its first verb
KINDS = {
    "build": "feat feature add adds added implement introduce create allow support enable initial init new make export install detect include enrich animate bind",
    "fix": "fix fixes fixed bugfix hotfix handle repair correct resolve prevent guard avoid restore recover revert keep retain return",
    "polish": "refactor perf polish style improve simplify clean cleanup optimize optimise shorten unify tidy rework tune tweak rename move reconcile round rebuild refresh",
    "docs": "docs doc document readme guide changelog",
    "test": "test tests testing verify",
    "ship": "release publish chore ci build bump prepare merge deploy version update upgrade",
}
_KIND_OF = {w: k for k, ws in KINDS.items() for w in ws.split()}


def kind_of(subject: str) -> str:
    import re
    m = re.match(r"\s*([A-Za-z]+)", subject)
    return _KIND_OF.get(m.group(1).lower(), "other") if m else "other"


def habits(login: str, since: str) -> dict:
    """When the commits happen (local time) and what they are about, plus the year's commit / PR / issue split.

    Everything comes from the search API. Returns {} when it cannot be reached; the panels then leave those parts out.
    """
    out: dict = {}
    try:
        tz = dt.timezone(dt.timedelta(hours=config.UTC_OFFSET))
        hours, matrix, kinds, seq, commits, page = [0] * 24, [[0] * 24 for _ in range(7)], {}, [], 0, 1
        while page <= 10:
            res = profile_stats.http_json("https://api.github.com/search/commits?q=" + urllib.parse.quote(f"author:{login} author-date:>={since}")
                                          + f"&sort=author-date&order=desc&per_page=100&page={page}")
            commits = res.get("total_count", commits)
            for it in res.get("items", []):
                when = dt.datetime.fromisoformat(it["commit"]["author"]["date"].replace("Z", "+00:00")).astimezone(tz)
                hours[when.hour] += 1
                matrix[when.weekday()][when.hour] += 1                      # rows Mon..Sun
                k = kind_of(it["commit"]["message"])
                kinds[k] = kinds.get(k, 0) + 1
                seq.append(k[0])
            if len(res.get("items", [])) < 100:
                break
            page += 1
        out.update(hours=hours, matrix=matrix, kinds=kinds, seq="".join(reversed(seq[:160])))   # seq: oldest -> newest
        count = lambda kind: profile_stats.http_json("https://api.github.com/search/issues?q=" + urllib.parse.quote(f"author:{login} type:{kind} created:>={since}") + "&per_page=1").get("total_count", 0)
        out["mix"] = {"commits": commits, "prs": count("pr"), "issues": count("issue")}
    except Exception as e:  # noqa: BLE001
        print(f"habits unavailable: {e}", file=sys.stderr)
    return out


def collect(cache: Path) -> dict:
    cache.mkdir(parents=True, exist_ok=True)
    stats = profile_stats.collect(dt.timezone(dt.timedelta(hours=config.UTC_OFFSET)))
    avatar = cache / "avatar.png"
    try:
        url = stats.get("avatar_url") or f"https://github.com/{stats['login']}.png"
        avatar.write_bytes(_get(url + ("&" if "?" in url else "?") + "s=460"))
    except Exception as e:  # noqa: BLE001  keep the previous download if there is one
        print(f"avatar download failed: {e}", file=sys.stderr)
    since = (dt.date.fromisoformat(stats["date"]) - dt.timedelta(days=364)).isoformat()
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=config.UTC_OFFSET)))       # local time: the title painting follows it
    return {"stats": stats, "weather": weather(config.CITY), "avatar": str(avatar) if avatar.exists() else None, "hour": now.hour + now.minute / 60,
            "habits": habits(stats["login"], since)}
