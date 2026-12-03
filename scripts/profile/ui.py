"""The game-UI look: palette, chamfered shapes, and the backdrop + header every panel shares."""
from __future__ import annotations

from common import font, mix, n, rng, svg

W = 1000
T = {
    True: dict(bg0="#070b1a", bg1="#141b3a", glow1="#5ec8ff", glow2="#7f6bff", gold="#f4d68c", gold2="#c99a45",
               ink="#eef2fb", mu="#8d99bb", panel="#ffffff", pa=.055, line="#ffffff", la=.17, cyan="#7fe0ff",
               lang=["#ff9a62", "#62b0ff", "#b693ff", "#5fe0b0"], track="#ffffff", ta=.1, star="#ffffff"),
    False: dict(bg0="#f6f8fd", bg1="#dfe7f6", glow1="#9bd3ff", glow2="#c8c0ff", gold="#c08a22", gold2="#e2b85a",
                ink="#18203c", mu="#6a7798", panel="#ffffff", pa=.74, line="#18203c", la=.13, cyan="#1f8fc6",
                lang=["#e8703a", "#2f7fe0", "#7d58d6", "#1fa37a"], track="#18203c", ta=.09, star="#18203c"),
}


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


def ramp(t: dict, dark: bool) -> list[str]:
    """Colour per activity level 0..4: quiet -> cyan -> gold."""
    return [t["mu"], t["cyan"], t["cyan"], t["gold"], mix(t["gold"], "#ffffff", .5 if dark else 0)]


def stage(dark: bool, h: int, title: str, sub: str, right: str, stars: bool = True, glow=None, w: int = W) -> dict:
    """Backdrop + header. `glow` = (cx, cy, rx, ry, "glow1" | "glow2"). Narrow stages (phones) drop what does not fit."""
    t = T[dark]
    pad = 50 if w >= 600 else 30
    R = rng(len(title) * 97 + h)
    f4, f7 = font("Medium"), font("Bold")
    defs = [f'<clipPath id="clip"><rect width="{w}" height="{h}" rx="16"/></clipPath>',
            '<filter id="soft" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="5"/></filter>',
            '<filter id="big" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="30"/></filter>',
            f'<linearGradient id="bg" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{w}" y2="{h}"><stop offset="0" stop-color="{t["bg0"]}"/><stop offset="1" stop-color="{t["bg1"]}"/></linearGradient>',
            f'<linearGradient id="fade" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{t["line"]}" stop-opacity="{t["la"] * 1.6}"/><stop offset="1" stop-color="{t["line"]}" stop-opacity="0"/></linearGradient>']
    o = [f'<rect width="{w}" height="{h}" fill="url(#bg)"/>']
    if glow:
        gx, gy, grx, gry, key = glow
        defs.append(f'<radialGradient id="g1"><stop offset="0" stop-color="{t[key]}" stop-opacity="{.5 if dark else .7}"/><stop offset="1" stop-color="{t[key]}" stop-opacity="0"/></radialGradient>')
        o.append(f'<ellipse cx="{gx}" cy="{gy}" rx="{grx}" ry="{gry}" fill="url(#g1)"/>')
    if stars:
        for _ in range(round((70 if dark else 28) * max(.5, w / W))):
            o.append(f'<circle class="tw" style="animation-delay:-{R() * 5:.1f}s" cx="{n(R() * w)}" cy="{n(R() * h)}" r="{n(.5 + R())}" fill="{t["star"]}" opacity="{n(.12 + R() * (.5 if dark else .2), 2)}"/>')
    tw = f7.width(title, 15, 2.2)
    head = [f'<path d="M{pad} 44l5 5l-5 5l-5 -5z" fill="{t["gold"]}"/>' + f7.text(title, 15, pad + 14, 54.4, t["ink"], "start", 2.2)]
    x0, rw = pad + 28 + tw, f4.width(right, 10, 2.2)
    if x0 + f4.width(sub, 9.5, 2.4) + 24 + rw <= w - pad:           # the subtitle only when there is room for it
        head.append(f4.text(sub, 9.5, x0, 53.4, t["mu"], "start", 2.4))
        x0 += f4.width(sub, 9.5, 2.4) + 14
        head.append(f'<rect x="{x0:.0f}" y="48.5" width="{max(0, w - pad - 30 - rw - x0):.0f}" height="1" fill="url(#fade)"/>')
    head.append(f4.text(right, 10, w - pad, 53.4, t["cyan"], "end", 2.2))
    head += corners(t, h, w)
    return dict(t=t, dark=dark, h=h, w=w, o=o, defs=defs, head=head, ramp=ramp(t, dark),
                style=".tw{animation:tw 4s ease-in-out infinite}@keyframes tw{50%{opacity:.06}}")


def corners(t: dict, h: int, w: int = W, inset: int = 20) -> list[str]:
    return [f'<path d="M{x} {y + sy * 18}V{y}H{x + sx * 18}" fill="none" stroke="{t["gold"]}" stroke-width="1.6"/>'
            for (x, y, sx, sy) in [(inset, inset, 1, 1), (w - inset, inset, -1, 1), (inset, h - inset, 1, -1), (w - inset, h - inset, -1, -1)]]


def finish(s: dict) -> str:
    rim = f'<rect x=".5" y=".5" width="{s["w"] - 1}" height="{s["h"] - 1}" rx="15.5" fill="none" stroke="{s["t"]["line"]}" stroke-opacity="{s["t"]["la"] * .9}"/>'
    return svg(s["w"], s["h"], f'<g clip-path="url(#clip)">{"".join(s["o"])}{"".join(s["head"])}</g>{rim}', s["style"], "".join(s["defs"]))
