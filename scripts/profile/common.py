"""Shared data + drawing helpers. Data comes from the snapshot build.py writes (see data.py)."""
from __future__ import annotations

import datetime as dt
import json
import math
import os
from functools import lru_cache
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

import config

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "v2"
SNAP = json.loads(Path(os.environ["PROFILE_DATA"]).read_text(encoding="utf-8"))
STATS = SNAP["stats"]
DAILY = {k: int(v) for k, v in STATS["daily"].items()}
WEATHER = SNAP.get("weather")
AVATAR = Path(SNAP["avatar"]) if SNAP.get("avatar") else None
HOURS = (SNAP.get("habits") or {}).get("hours")              # commits per local hour, or None
MIX = (SNAP.get("habits") or {}).get("mix")                  # {"commits", "prs", "issues"}, or None
MATRIX = (SNAP.get("habits") or {}).get("matrix")            # commits per [weekday Mon..Sun][local hour], or None
KINDS = (SNAP.get("habits") or {}).get("kinds")              # {"build": n, "fix": n, ...}, or None
SEQ = (SNAP.get("habits") or {}).get("seq") or ""            # one letter per recent commit, oldest first
# local time of day (0..24) the artwork is drawn for; PROFILE_HOUR overrides it for previews
HOUR = float(os.environ.get("PROFILE_HOUR") or SNAP.get("hour") or
             (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=config.UTC_OFFSET)).hour) % 24
LOGIN = STATS.get("login") or "L1angYun"
BIO = (STATS.get("bio") or "").strip() or "Developer"          # the intro always mirrors the GitHub bio

TODAY = dt.date.fromisoformat(STATS["date"])
DAYS = [(d, DAILY.get(d.isoformat(), 0)) for d in (TODAY - dt.timedelta(days=364 - i) for i in range(365))]
WEEKS = [sum(c for _, c in DAYS[1 + w * 7: 8 + w * 7]) for w in range(52)]
TOTAL = sum(c for _, c in DAYS)
ACTIVE_DAYS = sum(1 for _, c in DAYS if c > 0)
PEAK_DAY = max(DAYS, key=lambda x: x[1])
CMAX = PEAK_DAY[1] or 1
COMMITTED_TODAY = DAYS[-1][1] > 0 or DAYS[-2][1] > 0
STREAK = STATS["current_streak"]

_nz = sorted(c for _, c in DAYS if c > 0)
_q = lambda p: _nz[min(len(_nz) - 1, int(p * len(_nz)))] if _nz else 1
Q = (_q(.25), _q(.5), _q(.75))


def level(c: int) -> int:
    return 0 if c <= 0 else 1 if c <= Q[0] else 2 if c <= Q[1] else 3 if c <= Q[2] else 4


# calendar grid like GitHub's: 53 columns x 7 rows (Sun..Sat)
_start = DAYS[0][0] - dt.timedelta(days=(DAYS[0][0].weekday() + 1) % 7)
CAL = [[{"d": (dd := _start + dt.timedelta(days=c * 7 + r)), "c": DAILY.get(dd.isoformat(), 0),
         "future": dd > TODAY, "today": dd == TODAY} for r in range(7)] for c in range(53)]

_lang_total = sum(STATS["languages"].values()) or 1
LANGS = [(k, v / _lang_total) for k, v in sorted(STATS["languages"].items(), key=lambda kv: -kv[1])]


# ------------------------------------------------------------------ sky + weather
def moon_phase(day: dt.date) -> float:
    """0 = new, .5 = full, 1 = new again."""
    ref = dt.datetime(2000, 1, 6, 18, 14)
    return ((dt.datetime(day.year, day.month, day.day, 12) - ref).total_seconds() / 86400 / 29.530588853) % 1.0


MOON = moon_phase(TODAY)


def moon_name(p: float = MOON) -> str:
    names = ["New moon", "Waxing crescent", "First quarter", "Waxing gibbous", "Full moon", "Waning gibbous",
             "Last quarter", "Waning crescent"]
    return names[int((p * 8 + .5) % 8)]


def season(day: dt.date = TODAY) -> str:
    return {12: "winter", 1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring",
            6: "summer", 7: "summer", 8: "summer"}.get(day.month, "autumn")


def weather_kind() -> str:
    """clear / cloudy / mist / rain / snow - from wttr.in's condition code; 'clear' when the weather is unknown."""
    if not WEATHER:
        return "clear"
    c, desc = WEATHER.get("code", 113), (WEATHER.get("desc") or "").lower()
    if c in (179, 182, 185, 227, 230, 317, 320, 323, 326, 329, 332, 335, 338, 350, 368, 371, 374, 377, 392, 395):
        return "snow"
    if c in (176, 200, 263, 266, 281, 284, 293, 296, 299, 302, 305, 308, 311, 314, 353, 356, 359, 386, 389):
        return "rain"
    if c in (143, 248, 260) or any(k in desc for k in ("haze", "mist", "fog", "smok")):
        return "mist"
    if c in (119, 122) or WEATHER.get("cloud", 0) >= 70:
        return "cloudy"
    return "clear"


# ------------------------------------------------------------------ svg utils
def esc(s) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def n(v: float, p: int = 1) -> str:
    s = f"{v:.{p}f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


def hex2rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a: str, b: str, k: float) -> str:
    A, B = hex2rgb(a), hex2rgb(b)
    return "#" + "".join(f"{max(0, min(255, round(A[i] + (B[i] - A[i]) * k))):02x}" for i in range(3))


def rng(seed: int):
    state = [seed & 0x7fffffff]

    def r() -> float:
        state[0] = (state[0] * 1103515245 + 12345) & 0x7fffffff
        return state[0] / 0x7fffffff
    return r


RM = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"


def svg(w: float, h: float, body: str, style: str = "", defs: str = "") -> str:
    st = f"<style>{style}{RM}</style>" if style else ""
    df = f"<defs>{defs}</defs>" if defs else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n(w)} {n(h)}">{st}{df}{body}</svg>\n'


def smil(attr: str, kf, total: float, mode: str = "linear") -> str:
    """kf = [(t, value), ...]; pads to 0..total."""
    k = list(kf)
    if k[0][0] > 0:
        k.insert(0, (0, k[0][1]))
    if k[-1][0] < total:
        k.append((total, k[-1][1]))
    kt, prev = [], 0.0
    for t, _ in k:
        v = max(prev, round(min(1.0, max(0.0, t / total)), 5))
        kt.append(v)
        prev = v
    kt[0], kt[-1] = 0, 1
    tag = ('animateTransform attributeName="transform" type="translate"' if attr == "transform"
           else f'animate attributeName="{attr}"')
    return (f'<{tag} dur="{total:.2f}s" repeatCount="indefinite" calcMode="{mode}" '
            f'keyTimes="{";".join(n(v, 5) for v in kt)}" values="{";".join(str(v) for _, v in k)}"/>')


def curve(pts) -> str:
    """Smooth path through points (Catmull-Rom -> cubic)."""
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        d += (f"C{p1[0] + (p2[0] - p0[0]) / 6:.1f} {p1[1] + (p2[1] - p0[1]) / 6:.1f} "
              f"{p2[0] - (p3[0] - p1[0]) / 6:.1f} {p2[1] - (p3[1] - p1[1]) / 6:.1f} {p2[0]:.1f} {p2[1]:.1f}")
    return d


# ------------------------------------------------------------------ text -> outlines
# GitHub shows READMEs' SVGs as images, which cannot load web fonts, so every string is drawn as
# vector outlines here. The font file is only needed while this script runs.
_FONT_DIRS = [Path(p) for p in (os.environ.get("PROFILE_FONT_DIR", ""), ROOT / ".cache" / "fonts", "C:/Windows/Fonts",
                                Path.home() / ".local/share/fonts", "/usr/share/fonts", "/Library/Fonts") if p]


def _find(names) -> Path | None:
    for d in _FONT_DIRS:
        if not d.is_dir():
            continue
        for name in names:
            hit = d / name
            if hit.is_file():
                return hit
            deep = next(d.rglob(name), None) if d.name == "fonts" else None
            if deep:
                return deep
    return None


class Font:
    def __init__(self, weight: str):
        fam = config.FONT_FAMILY
        main = _find([f"{fam}Latin-{weight}.ttf", f"{fam}-{weight}.ttf"])
        if main is None:
            raise SystemExit(f"{fam} {weight} not found. Put the font files in .cache/fonts/ or set PROFILE_FONT_DIR "
                             f"(the workflow downloads them from {config.FONT_URL}).")
        extra = [p for p in (_find([f"{fam}-{weight}.ttf"]), _find(["NotoSansCJK-Regular.ttc", "NotoSansSC-VF.ttf"])) if p and p != main]
        self.src = []
        for path in [main] + extra:        # later sources only fill glyphs the first one lacks (e.g. a Chinese bio)
            tt = TTFont(str(path), fontNumber=0, lazy=True)
            self.src.append((tt.getGlyphSet(), tt.getBestCmap(), tt["head"].unitsPerEm))

    def _glyph(self, ch: str):
        for gs, cmap, upm in self.src:
            name = cmap.get(ord(ch))
            if name is not None:
                return gs, name, upm
        return None

    def width(self, text: str, size: float, ls: float = 0) -> float:
        w, cnt = 0.0, 0
        for ch in text:
            g = self._glyph(ch)
            if g:
                w += g[0][g[1]].width * size / g[2]
                cnt += 1
        return w + ls * max(0, cnt - 1)

    def d(self, text: str, size: float, x: float = 0, y: float = 0, anchor: str = "start", ls: float = 0) -> str:
        w = self.width(text, size, ls)
        cx = x - (w / 2 if anchor == "middle" else w if anchor == "end" else 0)
        out = []
        for ch in text:
            g = self._glyph(ch)
            if not g:
                continue
            gs, name, upm = g
            s = size / upm
            pen = SVGPathPen(gs, ntos=lambda v: n(v, 2))
            gs[name].draw(TransformPen(pen, (s, 0, 0, -s, cx, y)))
            out.append(pen.getCommands())
            cx += gs[name].width * s + ls
        return "".join(out)

    def text(self, text: str, size: float, x: float = 0, y: float = 0, fill: str = "#000", anchor: str = "start",
             ls: float = 0, extra: str = "") -> str:
        return f'<path d="{self.d(text, size, x, y, anchor, ls)}" fill="{fill}" {extra}/>'


@lru_cache(maxsize=None)
def font(weight: str) -> Font:
    return Font(weight)


def fit(f: Font, text: str, size: float, max_w: float, ls: float = 0, min_size: float = 9.5):
    """Shrink (then ellipsize) a line so it never overflows its slot; returns (text, size)."""
    w = f.width(text, size, ls)
    if w <= max_w:
        return text, size
    size = max(min_size, size * max_w / w)
    while f.width(text, size, ls) > max_w and len(text) > 4:
        text = text[:-2].rstrip() + "…"
    return text, size


def write(name: str, content: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(content, encoding="utf-8", newline="\n")
