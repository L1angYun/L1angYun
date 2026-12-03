"""Collect everything the renderers need into one snapshot dict (and download the avatar)."""
from __future__ import annotations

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


def collect(cache: Path) -> dict:
    cache.mkdir(parents=True, exist_ok=True)
    stats = profile_stats.collect()
    avatar = cache / "avatar.png"
    try:
        url = stats.get("avatar_url") or f"https://github.com/{stats['login']}.png"
        avatar.write_bytes(_get(url + ("&" if "?" in url else "?") + "s=460"))
    except Exception as e:  # noqa: BLE001  keep the previous download if there is one
        print(f"avatar download failed: {e}", file=sys.stderr)
    return {"stats": stats, "weather": weather(config.CITY), "avatar": str(avatar) if avatar.exists() else None}
