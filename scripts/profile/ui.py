"""The game-UI look: palette, chamfered shapes, and the backdrop + header every panel shares."""
from __future__ import annotations

from common import font, mix, n, rng, svg

W = 1000
T = {
    True: dict(bg0="#070b1a", bg1="#141b3a", glow1="#5ec8ff", glow2="#7f6bff", gold="#f4d68c", goldT="#f4d68c", gold2="#c99a45",
               ink="#eef2fb", ink2="#c9d2ec", mu="#9aa7c8", mu2="#55628a", panel="#9cc2ff", pa=.07, line="#ffffff", la=.17,
               edge="#9cc8ff", ea=.24, hi="#ffffff", ha=.12, shade=None, track="#9cc2ff", ta=.14, card="#0d1330",
               cyan="#7fe0ff", violet="#b693ff", lang=["#ff9a62", "#62b0ff", "#b693ff", "#5fe0b0"], star="#ffffff"),
    False: dict(bg0="#f2f6fd", bg1="#d9e3f5", glow1="#a9dcff", glow2="#d6d0ff", gold="#cf9620", goldT="#96680c", gold2="#c9a04a",
                ink="#18203c", ink2="#3a4568", mu="#56648a", mu2="#b3c0da", panel="#ffffff", pa=.94, line="#18203c", la=.13,
                edge="#c2cfe9", ea=1, hi="#ffffff", ha=1, shade="#1b2a55", track="#1b2a55", ta=.10, card="#f3f6fd",
                cyan="#1f8fc6", violet="#7d58d6", lang=["#e8703a", "#2f7fe0", "#7d58d6", "#1fa37a"], star="#1f8fc6"),
}

# One type scale (viewBox px, same on both widths). MICRO is the floor for any glyph.
MICRO, CAP, HEAD, TITLE = 9.5, 10.5, 11, 16
NUM_S, NUM_M, NUM_L, NUM_XL = 16, 22, 30, 34
LS_MICRO, LS_CAP, LS_HEAD = 1.1, 1.5, 2.0
TOP = 84                # first content top on every stage card


def pad_of(w: int = W) -> int:
    return 50 if w >= 600 else 30


def safe_bottom(h: float, w: int = W) -> float:
    """Lowest y any content may reach (keeps clear of the bottom brackets)."""
    return h - 26 if w >= 600 else h - 34


def mid(y_mid: float, size: float) -> float:
    """Baseline that optically centres caps of `size` on y_mid."""
    return y_mid + .36 * size


def _dark(t: dict) -> bool:
    return t is T[True] or t.get("shade") is None


def cham(x, y, w, h, c, tl=True, tr=True, br=True, bl=True) -> str:
    """Rectangle path with the chosen corners cut off."""
    p = [f"M{x + (c if tl else 0)} {y}", f"H{x + w - (c if tr else 0)}"]
    if tr:
        p.append(f"L{x + w} {y + c}")
    p.append(f"V{y + h - (c if br else 0)}")
    if br:
        p.append(f"L{x + w - c} {y + h}")
    p.append(f"H{x + (c if bl else 0)}")
    if bl:
        p.append(f"L{x} {y + h - c}")
    p.append(f"V{y + (c if tl else 0)}")
    return "".join(p) + "Z"



def run(x: float, y: float, parts: list, anchor: str = "start", gap: float = 5) -> tuple[str, float]:
    """Mixed run on one baseline: parts = [(text, weight, size, fill, ls), ...]. Returns (svg, total width)."""
    parts = [p for p in parts if p and p[0] != ""]
    ws = [font(wt).width(tx, sz, ls) for tx, wt, sz, _, ls in parts]
    total = sum(ws) + gap * max(0, len(parts) - 1)
    cx = x - (total / 2 if anchor == "middle" else total if anchor == "end" else 0)
    out = []
    for (tx, wt, sz, fill, ls), pw in zip(parts, ws):
        out.append(font(wt).text(tx, sz, cx, y, fill, "start", ls))
        cx += pw + gap
    return "".join(out), total


def tile(t: dict, x: float, y: float, w: float, h: float, accent: str | None = None, c: float = 10, tr: bool = False,
         bl: bool = False, fill: str | None = None, fa: float | None = None) -> str:
    """The one tile surface: chamfered TL+BR, token fill/stroke, top highlight, light-theme shadow, optional accent bar."""
    d = cham(x, y, w, h, c, tr=tr, bl=bl)
    o = []
    if t["shade"]:
        o.append(f'<path d="{d}" transform="translate(0 2)" fill="{t["shade"]}" opacity=".07"/>')
    o.append(f'<path d="{d}" fill="{fill or t["panel"]}" fill-opacity="{t["pa"] if fa is None else fa}" stroke="{t["edge"]}" stroke-opacity="{t["ea"]}"/>')
    o.append(f'<path d="M{x + c + 1} {y + 1}H{x + w - (c if tr else 0) - 1}" stroke="{t["hi"]}" stroke-opacity="{t["ha"]}"/>')
    if accent:
        y0 = y + (c if c > 8 else 8)
        o.append(f'<rect x="{x + .5}" y="{y0}" width="2.5" height="{max(0, y + h - 8 - y0)}" rx="1" fill="{t[accent] if accent in t else accent}"/>')
    return "".join(o)


def pill(t: dict, x: float, y: float, text: str, tone: str = "gold", h: float = 20, anchor: str = "start",
         size: float = MICRO) -> tuple[str, float]:
    """Chamfered chip; y = top edge. tones: gold | cyan | mu | solid. Returns (svg, width)."""
    f = font("Demibold")
    w = f.width(text, size, 1.2) + 20
    x -= w / 2 if anchor == "middle" else w if anchor == "end" else 0
    d = cham(round(x, 1), round(y, 1), round(w, 1), h, 5, tr=False, bl=False)
    o = []
    if t["shade"]:
        o.append(f'<path d="{d}" transform="translate(0 1)" fill="{t["shade"]}" opacity=".05"/>')
    if tone == "solid":
        o.append(f'<path d="{d}" fill="{t["gold"]}"/>')
        ink = "#18203c"
    else:
        stroke = {"gold": f'stroke="{t["gold2"]}" stroke-opacity=".9"', "cyan": f'stroke="{t["cyan"]}" stroke-opacity=".7"',
                  "mu": f'stroke="{t["edge"]}" stroke-opacity="{t["ea"]}" stroke-dasharray="3 2"'}.get(tone, f'stroke="{t["gold2"]}" stroke-opacity=".9"')
        o.append(f'<path d="{d}" fill="{t["panel"]}" fill-opacity="{t["pa"]}" {stroke}/>')
        ink = t["mu"] if tone == "mu" else t["ink"]
    o.append(f.text(text, size, x + 10, mid(y + h / 2, size), ink, "start", 1.2))
    return "".join(o), w


def tag(t: dict, x: float, y: float, text: str, fill: str | None = None, size: float = MICRO, weight: str = "Medium",
        anchor: str = "start", ls: float = 1.0, back: float = .86) -> str:
    """A label that sits on top of a plot: text on baseline y with a card-coloured backing."""
    f = font(weight)
    w = f.width(text, size, ls)
    x0 = x - (w / 2 if anchor == "middle" else w if anchor == "end" else 0)
    return (f'<rect x="{n(x0 - 4)}" y="{n(y - size * .78 - 2.5)}" width="{n(w + 8)}" height="{n(size * .78 + 5)}" rx="2" fill="{t["card"]}" opacity="{back}"/>'
            + f.text(text, size, x0, y, fill or t["mu"], "start", ls))


def subhead(t: dict, x: float, y: float, text: str, note: str = "") -> tuple[str, float]:
    """Section sub-head: cyan diamond + HEAD caps, optional quiet qualifier. Returns (svg, total width)."""
    f = font("Bold")
    o = f'<path d="M{n(x + 3)} {n(y - 9)}l5 5l-5 5l-5 -5z" fill="{t["cyan"]}"/>' + f.text(text, HEAD, x + 14, y, t["ink"], "start", LS_HEAD)
    w = 14 + f.width(text, HEAD, LS_HEAD)
    if note:
        fm = font("Medium")
        o += fm.text(note, MICRO, x + w + 8, y, t["mu"], "start", LS_MICRO)
        w += 8 + fm.width(note, MICRO, LS_MICRO)
    return o, w


def rim(t: dict, dark: bool, w: float, h: float, rx: float = 16) -> str:
    """Outer edge of a card; the light one is solid so the card holds on a white page."""
    if dark:
        return f'<rect x=".5" y=".5" width="{n(w - 1)}" height="{n(h - 1)}" rx="{n(rx - .5)}" fill="none" stroke="#9cc8ff" stroke-opacity=".16"/>'
    return (f'<rect x="1.5" y="1.5" width="{n(w - 3)}" height="{n(h - 3)}" rx="{n(rx - 1.5)}" fill="none" stroke="#ffffff" stroke-opacity=".9"/>'
            f'<rect x=".5" y=".5" width="{n(w - 1)}" height="{n(h - 1)}" rx="{n(rx - .5)}" fill="none" stroke="#b7c5e3"/>')


def ramp(t: dict, dark: bool) -> list[str]:
    """Colour per activity level 0..4: quiet -> cyan -> gold (marks only; level 0 is not a text colour)."""
    if dark:
        return [mix("#141b3a", "#5ec8ff", .30), mix("#141b3a", "#7fe0ff", .62), "#7fe0ff", "#f4d68c", "#ffe9b0"]
    return ["#c5d6ee", "#7fc0e6", "#1f8fc6", "#e6b54a", "#cf9620"]


_NUMERIC = set("0123456789/+.,")


def _stat(t: dict, right: str, x: float, y: float) -> tuple[str, float]:
    """Header stat, right-aligned: leading numeric tokens in ink, the unit/label in cyan."""
    toks = right.split(" ")
    k = 0
    while k < len(toks) and toks[k] and set(toks[k]) <= _NUMERIC and any(ch.isdigit() for ch in toks[k]):
        k += 1
    while k and not any(ch.isdigit() for ch in toks[k - 1]):       # do not end the number on a dangling "/"
        k -= 1
    num, rest = " ".join(toks[:k]), " ".join(toks[k:])
    sp = font("Demibold").width(" ", 10.5) + 1.6
    return run(x, y, [(num, "Demibold", 10.5, t["ink"], 1.6), (rest, "Demibold", 10.5, t["cyan"], 1.6)], "end", sp + 1.6)


def stage(dark: bool, h: int, title: str, sub: str, right: str, stars: bool = True, glow=None, w: int = W) -> dict:
    """Backdrop + header. `glow` = (cx, cy, rx, ry, "glow1" | "glow2"). Narrow stages (phones) drop what does not fit."""
    t = T[dark]
    pad = pad_of(w)
    wide = w >= 600
    R = rng(len(title) * 97 + h)
    f4, f7 = font("Medium"), font("Bold")
    fc, fo = (t["line"], t["la"] * 1.6) if dark else (t["edge"], .9)
    defs = [f'<clipPath id="clip"><rect width="{w}" height="{h}" rx="16"/></clipPath>',
            '<filter id="soft" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="5"/></filter>',
            '<filter id="soft3" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="2.5"/></filter>',
            '<filter id="big" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="30"/></filter>',
            f'<linearGradient id="bg" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{w}" y2="{h}"><stop offset="0" stop-color="{t["bg0"]}"/><stop offset="1" stop-color="{t["bg1"]}"/></linearGradient>',
            f'<linearGradient id="fade" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{fc}" stop-opacity="{n(fo, 3)}"/><stop offset="1" stop-color="{fc}" stop-opacity="0"/></linearGradient>']
    o = [f'<rect width="{w}" height="{h}" fill="url(#bg)"/>']
    if glow:
        gx, gy, grx, gry, key = glow
        defs.append(f'<radialGradient id="g1"><stop offset="0" stop-color="{t[key]}" stop-opacity="{.5 if dark else .42}"/>'
                    f'<stop offset=".55" stop-color="{t[key]}" stop-opacity="{.16 if dark else .13}"/><stop offset="1" stop-color="{t[key]}" stop-opacity="0"/></radialGradient>')
        o.append(f'<ellipse cx="{gx}" cy="{gy}" rx="{grx}" ry="{gry}" fill="url(#g1)"/>')
    if stars:
        count = round(44 * max(.5, w / W)) if dark else round(14 * max(.6, w / W))
        inner = (.30 if wide else .2) if dark else 0           # light: margins only, never inside the content box
        made = tries = 0
        while made < count and tries < 12 * count:
            tries += 1
            x, y, keep = R() * w, R() * h, R()
            if 30 <= y <= 72:                                   # header band stays clean
                continue
            outer = x < pad - 6 or x > w - pad + 6 or y < 26 or y > h - 22
            if not (outer or keep < inner):
                continue
            delay = f'class="tw" style="animation-delay:-{R() * 5:.1f}s"'
            if dark:
                r = .5 + R() * (.7 if wide else .5)
                o.append(f'<circle {delay} cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{t["star"]}" opacity="{n(.12 + R() * .38, 2)}"/>')
            else:
                x, y = min(max(x, 5), w - 5), min(max(y, 6), h - 6)
                col = t["gold"] if made % 4 == 3 else t["cyan"]
                o.append(f'<path {delay} d="M0 -2.6L.8 0L0 2.6L-.8 0Z" transform="translate({n(x)} {n(y)}) scale({n(.7 + R() * .4, 2)})" fill="{col}" opacity="{n(.16 + R() * .14, 2)}"/>')
            made += 1
    tw = f7.width(title, TITLE, 2.0)
    head = [f'<path d="M{pad} 44l5 5l-5 5l-5 -5z" fill="{t["gold"]}"/>' + f7.text(title, TITLE, pad + 14, 54.4, t["ink"], "start", 2.0)]
    stat, rw = _stat(t, right, w - pad, 53.6) if right else ("", 0)
    x0, sw = pad + 28 + tw, f4.width(sub, 10, 1.4)
    if wide and sub and x0 + sw + 48 + rw <= w - pad:               # the subtitle only when there is real room for it
        head.append(f4.text(sub, 10, x0, 53.6, t["mu"], "start", 1.4))
        x1, x2 = x0 + sw + 14, w - pad - rw - 16
        if x2 - x1 >= 40:
            head.append(f'<rect x="{x1:.0f}" y="49" width="{x2 - x1:.0f}" height="1" fill="url(#fade)"/>')
    head.append(stat)
    head += corners(t, h, w)
    return dict(t=t, dark=dark, h=h, w=w, o=o, defs=defs, head=head, ramp=ramp(t, dark), pad=pad, top=TOP, safe=safe_bottom(h, w),
                style=".tw{animation:tw 4s ease-in-out infinite}@keyframes tw{50%{opacity:.06}}")


def corners(t: dict, h: int, w: int = W, inset: int | None = None, arm: int | None = None) -> list[str]:
    """Square gold L brackets; phones push them out so they never share x with content."""
    wide = w >= 600
    inset = (20 if wide else 12) if inset is None else inset
    arm = (18 if wide else 12) if arm is None else arm
    col = t["gold"] if _dark(t) else t["gold2"]
    return [f'<path d="M{x} {y + sy * arm}V{y}H{x + sx * arm}" fill="none" stroke="{col}" stroke-width="1.5"/>'
            for (x, y, sx, sy) in [(inset, inset, 1, 1), (w - inset, inset, -1, 1), (inset, h - inset, 1, -1), (w - inset, h - inset, -1, -1)]]


def finish(s: dict) -> str:
    return svg(s["w"], s["h"], f'<g clip-path="url(#clip)">{"".join(s["o"])}{"".join(s["head"])}</g>{rim(s["t"], s["dark"], s["w"], s["h"])}', s["style"], "".join(s["defs"]))
