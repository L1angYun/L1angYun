"""A living vector landscape - the pixel lake's composition (lake, layered ranges, big moon on the right,
a lit cabin on the shore) redrawn in two finishes:

  "anime"   - an anime-background night: aurora, shooting star, glowing moon (game-UI design)
  "minimal" - soft gradient shapes with almost no detail (tech-minimal design)

Like the pixel banner it follows the real world: moon phase, Zhenjiang's weather, the season,
the cabin light on days with a commit, a boat while a streak is alive.
"""
from __future__ import annotations

import math

import config
import ui
from common import COMMITTED_TODAY, LOGIN, MOON, STREAK, TODAY, WEATHER, fit, font, mix, moon_name, n, rng, season, svg, weather_kind

PAL = {
    ("anime", True): dict(sky=[(0, "#050918"), (.42, "#171c52"), (.72, "#48388a"), (.9, "#ad5f90"), (1, "#eb9c8a")],
                          mt=["#7466b4", "#5450a0", "#383c7c", "#242958", "#131735"], haze="#c08cc0", lake=("#2c3170", "#090c22"),
                          orb="#fff3d6", glow="#ffcf9a", fg="#070a18", star="#ffffff", snow="#e8e6ff", win="#ffd58a",
                          aurora=["#5ef2c9", "#6ab8ff", "#b58cff"], ink="#ffffff", mu="#c9c4ee", acc="#f4d68c", cloud="#8a7fc0"),
    ("anime", False): dict(sky=[(0, "#86c2ee"), (.5, "#cbe5f6"), (.82, "#ffe6d0"), (1, "#ffc7a4")],
                           mt=["#c3d2ec", "#a3b8e2", "#7f99d0", "#5d7ab8", "#3d5a98"], haze="#ffe9da", lake=("#b5d8f0", "#6e9cd0"),
                           orb="#fffaf0", glow="#ffd69a", fg="#27406f", star="#ffffff", snow="#ffffff", win="#ffb45c",
                           aurora=[], ink="#1c2c56", mu="#4a628f", acc="#c08a22", cloud="#ffffff"),
    ("minimal", True): dict(sky=[(0, "#0b0b12"), (.6, "#1b1638"), (1, "#3d2b78")],
                            mt=["#2aa9c9", "#6b56e0", "#4a3aae", "#2c2470", "#15132f"], haze="#7c5cff", lake=("#1b1744", "#0b0b12"),
                            orb="#f5f5f7", glow="#8b5cf6", fg="#09090f", star="#ffffff", snow="#e6e0ff", win="#ffd58a",
                            aurora=["#22d3ee", "#8b5cf6"], ink="#f5f5f7", mu="#a6a2c4", acc="#22d3ee", cloud="#5a4fa0"),
    ("minimal", False): dict(sky=[(0, "#ffffff"), (.55, "#f1edff"), (1, "#ffd9ec")],
                             mt=["#9fe6f2", "#c1b2ff", "#a08df6", "#806be8", "#5c47cc"], haze="#ffffff", lake=("#ebe6ff", "#cbbfff"),
                             orb="#ffffff", glow="#ffb86b", fg="#3d2f96", star="#ffffff", snow="#ffffff", win="#ffb45c",
                             aurora=[], ink="#0b0b0f", mu="#6c6798", acc="#7c4dff", cloud="#ffffff"),
}


def _vnoise(seed: int):
    r = rng(seed)
    tb = [r() for _ in range(256)]

    def f(x: float) -> float:
        i = math.floor(x)
        t = x - i
        t = t * t * (3 - 2 * t)
        return tb[i % 256] * (1 - t) + tb[(i + 1) % 256] * t
    return f


def _curve(pts) -> str:
    """Smooth path through points (Catmull-Rom -> cubic)."""
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        d += (f"C{p1[0] + (p2[0] - p0[0]) / 6:.1f} {p1[1] + (p2[1] - p0[1]) / 6:.1f} "
              f"{p2[0] - (p3[0] - p1[0]) / 6:.1f} {p2[1] - (p3[1] - p1[1]) / 6:.1f} {p2[0]:.1f} {p2[1]:.1f}")
    return d


def paint(skin: str, dark: bool, w: float, h: float, pre: str = "s", title: bool = True, hz_frac: float = .72, small_pines: bool = False):
    """Returns (defs, body, style) for a w x h scene; every id / class is prefixed with `pre`."""
    p = PAL[(skin, dark)]
    R = rng(20261203)
    hz = h * hz_frac
    sc = max(.55, min(1.0, w / 1000))         # size of clouds / trees relative to the canvas
    mx, my, mr = w * .775, h * .36, h * (.15 if skin == "anime" else .17)
    if w < 600:                               # phone: a smaller orb, up and to the right, clear of the name and its meta line
        mx, my, mr = w * .8, h * .3, h * .13
    anime_day = skin == "anime" and not dark
    weather, seas = weather_kind(), season()
    o: list[str] = []
    # ---- title layout first: the stars, the glints and the boat have to keep clear of its text
    lay = None
    if title and skin == "anime":
        f7, f4 = font("Bold"), font("Medium")
        wide = w >= 600
        L = 56 if wide else 30                # one inner frame: name, meta line and caption start here, the right block ends at w - L
        sz = min(h * .2, w * .112)
        ny = h * .4
        name_w = f7.width(LOGIN, sz, 1)
        wname = {"clear": "CLEAR", "cloudy": "OVERCAST", "mist": "HAZE", "rain": "RAIN", "snow": "SNOW"}[weather]
        lit_pct = round((1 - math.cos(2 * math.pi * MOON)) / 2 * 100)
        segs = [config.CITY.upper(), f"{moon_name().upper()} {lit_pct}%" if dark else "DAWN"] + ([f"{wname} {WEATHER['temp']}°C"] if WEATHER else [])
        sep = "  ·  "
        ty = ny + h * .055                    # accent tick under the name
        sy_ = ty + 22                         # meta baseline
        clear_orb = sy_ - 14 > my + mr or sy_ + 6 < my - mr
        room = min(w - 2 * L, max(1.15 * name_w, (w - 2 * L) if clear_orb else mx - mr - L - 12))
        lines = [sep.join(segs)]
        if f4.width(lines[0], ui.MICRO, 2.0) > room and len(segs) > 1:      # would go under the floor: wrap the last segment
            lines = [sep.join(segs[:-1]), segs[-1]]
        msz = 11.0                            # tracking does not scale with the size, so step down instead of dividing
        while msz > ui.MICRO and max(f4.width(ln, msz, 2.0) for ln in lines) > room:
            msz = max(ui.MICRO, msz - .25)
        lines = [fit(f4, ln, msz, room, 2.0) for ln in lines]
        meta_end = L + 2 + max(f4.width(ln, sz_, 2.0) for ln, sz_ in lines)
        small = 9.8
        doy, ylen = TODAY.timetuple().tm_yday, TODAY.replace(month=12, day=31).timetuple().tm_yday
        day_s = f"DAY {doy} / {ylen}"
        keep = [(L - 4, sy_ - msz * .75 - 6, meta_end + 6, sy_ + 15 * (len(lines) - 1) + 9)]        # star-free boxes: (x0, y0, x1, y1)
        if wide:
            keep.append((w - L - max(96, f4.width(config.COORDS, small, 2.0), f4.width(day_s, small, 2.0)) - 7, 40 - small * .75 - 6, w - L + 7, 73))
        # the scene's own legend: what its moving parts stand for today
        notes = [("LIGHT ON" if COMMITTED_TODAY else "LIGHT OFF", "COMMITTED TODAY" if COMMITTED_TODAY else "NO COMMIT YET"),
                 ("BOAT OUT" if STREAK >= 2 else "BOAT IN", f"{STREAK}-DAY STREAK" if STREAK >= 2 else "NO STREAK")]
        csz, cls = (small, 1.6) if wide else (ui.MICRO, 1.1)
        note_w = lambda nt: f4.width(nt[0], csz, cls) + 7 + f4.width(nt[1], csz, cls)
        gap = 22 if wide else 14
        rows = [notes] if sum(map(note_w, notes)) + gap <= w - 2 * L else [[nt] for nt in notes]
        plate = None                          # (x, y, w, h) of the legend's plate; None when the legend is left out
        if all(note_w(nt) <= w - 2 * L for nt in notes):
            base = h - 36                     # last baseline: the plate's bottom stays 6px+ above the bottom bracket arms
            by0 = base - 14 * (len(rows) - 1)
            rw = max(sum(map(note_w, r)) + gap * (len(r) - 1) for r in rows)
            plate = (L - 8, by0 - csz * .72 - 5, rw + 16, 14 * (len(rows) - 1) + csz * .72 + 10)
        lay = True
    hit = lambda x0, y0, x1, y1, bx: x0 < bx[2] and x1 > bx[0] and y0 < bx[3] and y1 > bx[1]
    wet = (plate[0] - 4, plate[1] - 3, plate[0] + plate[2] + 4, plate[1] + plate[3] + 3) if lay and plate else None

    def sky_at(y: float) -> str:              # the sky gradient's colour at height y
        k = max(0.0, min(1.0, y / (hz + 2)))
        st = p["sky"]
        for (k0, c0), (k1, c1) in zip(st, st[1:]):
            if k <= k1:
                return mix(c0, c1, (k - k0) / (k1 - k0))
        return st[-1][1]
    defs = [f'<linearGradient id="{pre}sky" x1="0" y1="0" x2="0" y2="1">' + "".join(f'<stop offset="{k}" stop-color="{c}"/>' for k, c in p["sky"]) + "</linearGradient>",
            f'<linearGradient id="{pre}lake" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{p["lake"][0]}"/><stop offset="1" stop-color="{p["lake"][1]}"/></linearGradient>',
            (f'<radialGradient id="{pre}glow"><stop offset="0" stop-color="#ffd27a" stop-opacity=".5"/><stop offset=".45" stop-color="#ffd27a" stop-opacity=".5"/><stop offset=".7" stop-color="#ffd27a" stop-opacity=".17"/><stop offset="1" stop-color="#ffd27a" stop-opacity="0"/></radialGradient>' if anime_day else
             f'<radialGradient id="{pre}glow"><stop offset="0" stop-color="{p["glow"]}" stop-opacity="{.5 if dark else .9}"/><stop offset=".4" stop-color="{p["glow"]}" stop-opacity=".16"/><stop offset="1" stop-color="{p["glow"]}" stop-opacity="0"/></radialGradient>'),
            f'<filter id="{pre}b8" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="9"/></filter>',
            f'<filter id="{pre}b3" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3"/></filter>',
            f'<clipPath id="{pre}lk"><rect x="0" y="{hz:.1f}" width="{w}" height="{h - hz:.1f}"/></clipPath>']
    o.append(f'<rect width="{w}" height="{hz + 2:.1f}" fill="url(#{pre}sky)"/>')

    # ---- stars, aurora, shooting star
    if dark:
        for _ in range(int((130 if skin == "anime" else 46) * w / 1000)):
            sx, sy = R() * w, R() * hz * .86
            if math.hypot(sx - mx, sy - my) < mr * 1.5 or (title and min(sx, w - sx) < 44 and sy < 44):      # not on the orb or the brackets
                continue
            star = f'<circle class="{pre}tw" style="animation-delay:-{R() * 5:.1f}s" cx="{sx:.1f}" cy="{sy:.1f}" r="{.4 + R() * (1.2 if R() < .9 else 2):.1f}" fill="{p["star"]}" opacity="{.25 + R() * .7:.2f}"/>'
            if not (lay and any(hit(sx - 2, sy - 2, sx + 2, sy + 2, bx) for bx in keep)):                    # nor on the meta line / the coords block
                o.append(star)
        # the aurora spans the whole width and is eased out at both ends by a mask, so its blur never shows a vertical seam
        if p["aurora"]:
            defs.append(f'<linearGradient id="{pre}aue" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{w}" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".14" stop-color="#fff"/><stop offset=".42" stop-color="#fff"/>'
                        f'<stop offset=".62" stop-color="#fff" stop-opacity=".45"/><stop offset=".8" stop-color="#fff" stop-opacity=".1"/><stop offset=".94" stop-color="#fff" stop-opacity="0"/></linearGradient>'
                        f'<mask id="{pre}aum" maskUnits="userSpaceOnUse" x="-80" y="-80" width="{w + 160}" height="{h + 160}"><rect x="-80" y="-80" width="{w + 160}" height="{h + 160}" fill="url(#{pre}aue)"/></mask>'
                        f'<filter id="{pre}ba" filterUnits="userSpaceOnUse" x="-120" y="-80" width="{w + 240}" height="{h + 160}"><feGaussianBlur stdDeviation="9"/></filter>')
            o.append(f'<g mask="url(#{pre}aum)">')
        for k, col in enumerate(p["aurora"]):
            top = [(x, h * (.14 + .075 * k) + h * .06 * math.sin(x * .0052 + k * 1.9) + h * .03 * math.sin(x * .013 + k)) for x in range(-80, int(w) + 81, 40)]
            bot = [(x, y + h * (.2 + .04 * math.sin(x * .01 + k))) for x, y in reversed(top)]
            defs.append(f'<linearGradient id="{pre}au{k}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{col}" stop-opacity="0"/><stop offset=".35" stop-color="{col}" stop-opacity="{.5 if skin == "anime" else .28}"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></linearGradient>')
            o.append(f'<path class="{pre}au" style="animation-delay:-{k * 5}s" d="{_curve(top)}L{"L".join(f"{x:.1f} {y:.1f}" for x, y in bot)}Z" fill="url(#{pre}au{k})" filter="url(#{pre}ba)"/>')
        if p["aurora"]:
            o.append("</g>")
        if skin == "anime":
            defs.append(f'<linearGradient id="{pre}mt" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>')
            o.append(f'<g class="{pre}met"><line x1="0" y1="0" x2="70" y2="24" stroke="url(#{pre}mt)" stroke-width="1.8" stroke-linecap="round"/></g>')

    # ---- sun / moon with the real phase
    o.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{mr * (2.2 if anime_day else 3.4):.1f}" fill="url(#{pre}glow)"/>')
    if dark:
        c2 = math.cos(2 * math.pi * MOON)
        right = MOON < .5
        k = abs(c2) * mr
        inner = (0 if c2 > 0 else 1) if right else (1 if c2 > 0 else 0)
        limb = mix(sky_at(my), p["sky"][0][1], .35)          # the unlit side: the sky at the moon's height, darkened so it sits under the halo, plus a thin earthshine rim
        o.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{mr:.1f}" fill="{limb}" opacity=".8"/><circle cx="{mx:.1f}" cy="{my:.1f}" r="{mr - .4:.1f}" fill="none" stroke="#f4e7b8" stroke-opacity=".35" stroke-width=".8"/>'
                 f'<path d="M{mx:.1f} {my - mr:.1f}A{mr:.1f} {mr:.1f} 0 0 {1 if right else 0} {mx:.1f} {my + mr:.1f}A{k:.1f} {mr:.1f} 0 0 {inner} {mx:.1f} {my - mr:.1f}Z" fill="{p["orb"]}"/>')
    elif anime_day:
        o.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{mr:.1f}" fill="#fff3c9" stroke="#ffe3a0"/>')
    else:
        o.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{mr:.1f}" fill="{p["orb"]}"/>')

    # ---- clouds (light) / weather clouds
    n_cl = {"clear": 2, "cloudy": 6, "mist": 4, "rain": 6, "snow": 5}[weather] + (2 if not dark else 0)
    for i in range(n_cl):
        cx_, cy_, cw_ = R() * w, h * (.08 + R() * .3), (60 + R() * 110) * sc
        o.append(f'<g class="{pre}dr" style="animation-delay:-{R() * 60:.0f}s" opacity="{(.5 if not dark else .1) + R() * (.2 if not dark else .08):.2f}">'
                 f'<rect x="{cx_:.0f}" y="{cy_:.0f}" width="{cw_:.0f}" height="{9 if skin == "minimal" else 7}" rx="4.5" fill="{p["cloud"]}"/>'
                 f'<rect x="{cx_ + cw_ * .18:.0f}" y="{cy_ - 6:.0f}" width="{cw_ * .5:.0f}" height="8" rx="4" fill="{p["cloud"]}"/></g>')

    # ---- layered ranges with haze at their feet
    layers = []
    sm = lambda v: max(0.0, min(1.0, v)) ** 2 * (3 - 2 * max(0.0, min(1.0, v)))
    for i in range(5):
        nz = [_vnoise(31 + i * 7), _vnoise(57 + i * 5), _vnoise(83 + i * 3)]
        amp = h * (.5 - i * .085)
        f0 = (.0034 + i * .0012) * (1 if skin == "anime" else .72)
        step = 8 if skin == "anime" else 36
        pts = []
        for x in range(-step, int(w) + step + 1, step):
            ridge = 1 - abs(2 * nz[0](x * f0 + i * 3.1) - 1)
            v = .62 * ridge ** 1.3 + .28 * nz[1](x * f0 * 2.3) + (.1 * nz[2](x * f0 * 9) if skin == "anime" else .06)
            env = (.46 + .54 * sm((x - w * .2) / (w * .4))) if i < 3 else 1.0
            pts.append((x, hz + 2 - amp * v * env - (4 - i) * h * .01))
        path = (_curve(pts) if skin == "minimal" else "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)) + f"L{w + 20:.0f} {h:.0f}L-20 {h:.0f}Z"
        col = p["mt"][i]
        defs.append(f'<linearGradient id="{pre}m{i}" gradientUnits="userSpaceOnUse" x1="0" y1="{hz - amp * .8:.0f}" x2="0" y2="{hz:.0f}"><stop offset="0" stop-color="{col}"/><stop offset="1" stop-color="{mix(col, p["haze"], .5 - i * .1)}"/></linearGradient>')
        if seas == "winter" and i < 2:
            line_y = hz - amp * (.5 - i * .06)
            edge = [(x, line_y + (7 * math.sin(x * .05 + i) + (6 if (x // 12) % 2 else -5) if skin == "anime" else 9 * math.sin(x * .018 + i))) for x in range(-24, int(w) + 37, 12)]
            defs.append(f'<clipPath id="{pre}sc{i}"><path d="M-24 0L{"L".join(f"{x:.0f} {y:.1f}" for x, y in edge)}L{w + 24:.0f} 0Z"/></clipPath>')
            o.append(f'<path d="{path}" fill="url(#{pre}m{i})"/><g clip-path="url(#{pre}sc{i})"><path d="{path}" fill="{p["snow"]}" opacity="{.92 - i * .25}"/></g>')
        else:
            o.append(f'<path d="{path}" fill="url(#{pre}m{i})"/>')
        layers.append((path, col, i))
        if weather in ("mist", "cloudy") and i in (1, 3):
            for _ in range(2):
                o.append(f'<ellipse class="{pre}ms" style="animation-delay:-{R() * 30:.0f}s" cx="{R() * w:.0f}" cy="{hz - 10 - R() * 30:.0f}" rx="{160 + R() * 140:.0f}" ry="{9 + R() * 7:.0f}" fill="{p["haze"]}" opacity="{.3 if dark else .6}" filter="url(#{pre}b8)"/>')

    # ---- lake: gradient, mirrored ranges, the orb's reflection, glints
    o.append(f'<rect x="0" y="{hz:.1f}" width="{w}" height="{h - hz:.1f}" fill="url(#{pre}lake)"/>')
    refl = "".join(f'<path d="{path}" fill="{col}"/>' for path, col, i in layers if i >= 2)
    o.append(f'<g clip-path="url(#{pre}lk)" opacity="{.3 if dark else .26}"><g transform="translate(0 {2 * hz + 4:.1f}) scale(1 -1)">{refl}</g></g>')
    for i in range(int(13 * (h - hz) / 90)):
        yy = hz + 6 + i * 6.5
        ww = mr * (1.9 - i * .11) * (.6 + R() * .5)
        gx = mx - ww / 2 + (R() - .5) * 10
        gd = R() * 4
        if not (wet and hit(gx, yy, gx + max(6, ww), yy + 2, wet)):          # glints stay out of the legend
            o.append(f'<rect class="{pre}gl" style="animation-delay:-{gd:.1f}s" x="{gx:.1f}" y="{yy:.1f}" width="{max(6, ww):.1f}" height="2" rx="1" fill="{p["orb"]}" opacity="{.75 - i * .04:.2f}"/>')
    for _ in range(int(30 * w / 1000)):
        gd, gx, gy, gw = R() * 4, R() * w, hz + 8 + R() * (h - hz - 14), 10 + R() * 30
        if not (wet and hit(gx, gy, gx + gw, gy + 1.4, wet)):
            o.append(f'<rect class="{pre}gl" style="animation-delay:-{gd:.1f}s" x="{gx:.0f}" y="{gy:.0f}" width="{gw:.0f}" height="1.4" rx=".7" fill="{p["star"]}" opacity="{.14 if dark else .5}"/>')

    # ---- foreground shores, pines, cabin, boat
    lw_, rw_ = w * .36, w * .24
    hill_l = lambda x: hz - 6 - 26 * max(0, 1 - x / lw_) ** 1.4 + (h - hz) * 1.05 * (x / lw_) ** 2.2
    hill_r = lambda x: hz - 10 - 34 * max(0, (x - (w - rw_)) / rw_) ** 1.2 + (h - hz) * 1.0 * max(0, 1 - (x - (w - rw_)) / rw_) ** 2.4
    lp = [(x, hill_l(x)) for x in range(0, int(lw_) + 1, 12)]
    rp = [(x, hill_r(x)) for x in range(int(w - rw_), int(w) + 1, 12)]
    o.append(f'<path d="M0 {h}L{"L".join(f"{x:.0f} {y:.1f}" for x, y in lp)}L{lw_:.0f} {h}Z" fill="{p["fg"]}"/><path d="M{w - rw_:.0f} {h}L{"L".join(f"{x:.0f} {y:.1f}" for x, y in rp)}L{w} {h}Z" fill="{p["fg"]}"/>')

    def pine(x: float, y: float, s: float) -> str:
        if skin == "minimal":
            return f'<path d="M{x:.1f} {y - s:.1f}L{x + s * .3:.1f} {y + 2:.1f}H{x - s * .3:.1f}Z" fill="{p["fg"]}"/>'
        return "".join(f'<path d="M{x:.1f} {y - s * (1 - k * .22):.1f}L{x + s * (.16 + k * .08):.1f} {y - s * (.62 - k * .26):.1f}H{x - s * (.16 + k * .08):.1f}Z" fill="{p["fg"]}"/>' for k in range(3)) + f'<rect x="{x - .8:.1f}" y="{y - s * .2:.1f}" width="1.6" height="{s * .25:.1f}" fill="{p["fg"]}"/>'
    cab_x = w * .2
    for x in range(4, int(lw_ * .72), 11):
        if abs(x - cab_x) > 26:
            o.append(pine(x + R() * 5, hill_l(x) + 3, (12 + R() * 12) if small_pines else (20 + R() * 22) * sc))
    for x in range(int(w - rw_ * .86), int(w), 11):
        o.append(pine(x + R() * 5, hill_r(x) + 3, (20 + R() * 24) * sc))
    cy_ = hill_l(cab_x) + 2
    lit = COMMITTED_TODAY
    o.append(f'<path d="M{cab_x - 15:.1f} {cy_ - 12:.1f}L{cab_x:.1f} {cy_ - 25:.1f}L{cab_x + 15:.1f} {cy_ - 12:.1f}Z" fill="{p["fg"]}"/><rect x="{cab_x - 12:.1f}" y="{cy_ - 13:.1f}" width="24" height="14" fill="{p["fg"]}"/>'
             f'<rect x="{cab_x + 6:.1f}" y="{cy_ - 27:.1f}" width="4" height="9" fill="{p["fg"]}"/>')
    if lit:
        o.append(f'<circle class="{pre}wn" cx="{cab_x + 3:.1f}" cy="{cy_ - 6:.1f}" r="16" fill="{p["win"]}" opacity=".3" filter="url(#{pre}b3)"/><rect x="{cab_x:.1f}" y="{cy_ - 9:.1f}" width="6" height="6" fill="{p["win"]}"/>')
        if w >= 600:                         # chimney smoke: three shrinking puffs that drift a little
            o.append(f'<g class="{pre}sm">' + "".join(f'<circle cx="{cab_x + 8 - i * 2.6 - i * i * .7:.1f}" cy="{cy_ - 31 - i * 7.5:.1f}" r="{3.2 - i * .7:.1f}" fill="{p["mu"]}" opacity="{(.25, .18, .1)[i]}"/>' for i in range(3)) + "</g>")
    if STREAK >= 2:
        bx, by = w * .5, hz + (h - hz) * .42
        if wet and plate[0] - 16 < bx < plate[0] + plate[2] + 16:             # the hull rides 8px+ above the legend's plate
            by = max(hz + 8, min(by, plate[1] - 13))
        o.append(f'<g class="{pre}bob"><path d="M{bx - 13:.1f} {by:.1f}h26l-5 5h-16z" fill="{p["fg"]}"/><path d="M{bx:.1f} {by - 1:.1f}v-20l12 17z" fill="{p["orb"]}" opacity=".92"/><path d="M{bx - 1.5:.1f} {by - 1:.1f}v-16l-8 14z" fill="{p["orb"]}" opacity=".6"/></g>')

    # ---- weather particles
    if weather == "rain":
        o.append("".join(f'<rect class="{pre}rn" style="animation-delay:-{R() * 1.2:.2f}s" x="{R() * (w + 80):.0f}" y="{R() * h - h:.0f}" width="1.2" height="12" fill="{p["mu"]}" opacity=".5" transform="skewX(-14)"/>' for _ in range(int(90 * w / 1000))))
    if weather == "snow":
        o.append("".join(f'<circle class="{pre}sn" style="animation-delay:-{R() * 9:.1f}s;animation-duration:{7 + R() * 5:.1f}s" cx="{R() * w:.0f}" cy="{R() * h - h:.0f}" r="{1 + R() * 1.6:.1f}" fill="#fff" opacity="{.5 + R() * .5:.2f}"/>' for _ in range(int(80 * w / 1000))))

    # ---- title (anime finish: a game's title screen)
    if lay:
        t = ui.T[dark]
        # a soft sky-coloured scrim so the name's tail and the meta line keep their contrast over snow / the orb
        scol = p["sky"][0][1] if dark else mix(p["sky"][1][1], "#ffffff", .35)
        sx1 = meta_end + 44                  # full strength to the measured end of the line, then eased out
        sk = (meta_end + 6 - (L - 20)) / (sx1 - (L - 20))
        defs.append(f'<linearGradient id="{pre}scr" gradientUnits="userSpaceOnUse" x1="{L - 20}" y1="0" x2="{sx1:.0f}" y2="0"><stop offset="0" stop-color="{scol}" stop-opacity="{.42 if dark else .5}"/><stop offset="{sk:.2f}" stop-color="{scol}" stop-opacity="{.36 if dark else .3}"/><stop offset="1" stop-color="{scol}" stop-opacity="0"/></linearGradient>'
                    f'<filter id="{pre}scb" filterUnits="userSpaceOnUse" x="{L - 60}" y="{sy_ - 50:.0f}" width="{sx1 - L + 100:.0f}" height="{100 + 15 * len(lines)}"><feGaussianBlur stdDeviation="7"/></filter>')
        o.append(f'<rect x="{L - 20}" y="{sy_ - 19:.1f}" width="{sx1 - L + 20:.0f}" height="{28 + 15 * (len(lines) - 1)}" rx="10" fill="url(#{pre}scr)" filter="url(#{pre}scb)"/>')
        o.append(f'<path d="{f7.d(LOGIN, sz, L, ny, ls=1)}" fill="{p["fg"] if dark else "#ffffff"}" opacity=".35" transform="translate(0 3)"/>' + f7.text(LOGIN, sz, L, ny, p["ink"], "start", 1))
        o.append(f'<rect x="{L + 2}" y="{ty:.1f}" width="34" height="2" fill="{p["acc"]}"/>')
        for j, (ln, _) in enumerate(lines):
            o.append(f4.text(ln, msz, L + 2, sy_ + j * 15, p["ink"], "start", 2.0, 'opacity=".9"'))
        o += ui.corners(t, h, w)
        if wide:
            R_ = w - L
            o.append(f4.text(config.COORDS, small, R_, 40, p["mu"], "end", 2.0))
            o.append(f4.text(day_s, small, R_, 57, p["mu"], "end", 2.0)
                     + f'<rect x="{R_ - 96}" y="65" width="96" height="2" rx="1" fill="{p["mu"]}" opacity=".35"/><rect x="{R_ - 96}" y="65" width="{96 * doy / ylen:.1f}" height="2" rx="1" fill="{p["acc"]}"/>')
        if plate:                             # one UI plate under the legend, the same on shore and on water, with a gold hairline on top
            px, py, pw, ph = plate
            o.append(f'<path d="{ui.cham(px, py, pw, ph, 5, tr=False, bl=False)}" fill="{"#060918" if dark else "#1b2a55"}" opacity="{.5 if dark else .72}"/>'
                     f'<rect x="{px + 5:.1f}" y="{py:.1f}" width="{pw - 5:.1f}" height="1" fill="{p["win"] if dark else "#ffd58a"}" opacity="{.4 if dark else .6}"/>')
            for j, row in enumerate(rows):
                x = L
                for key, val in row:
                    o.append(f4.text(key, csz, x, by0 + j * 14, p["win"] if dark else "#ffd58a", "start", cls))
                    x += f4.width(key, csz, cls) + 7
                    o.append(f4.text(val, csz, x, by0 + j * 14, "#ffffff", "start", cls, 'opacity=".9"'))
                    x += f4.width(val, csz, cls) + gap

    style = (f".{pre}tw{{animation:{pre}tw 4s ease-in-out infinite}}@keyframes {pre}tw{{50%{{opacity:.05}}}}"
             f".{pre}gl{{animation:{pre}gl 3.6s ease-in-out infinite}}@keyframes {pre}gl{{50%{{opacity:.08}}}}"
             f".{pre}au{{animation:{pre}au 16s ease-in-out infinite alternate}}@keyframes {pre}au{{0%{{transform:translateX(-18px) skewX(-4deg);opacity:.65}}100%{{transform:translateX(26px) skewX(5deg);opacity:1}}}}"
             f".{pre}dr{{animation:{pre}dr 90s linear infinite alternate}}@keyframes {pre}dr{{from{{transform:translateX(-30px)}}to{{transform:translateX(50px)}}}}"
             f".{pre}ms{{animation:{pre}ms 40s ease-in-out infinite alternate}}@keyframes {pre}ms{{from{{transform:translateX(-30px)}}to{{transform:translateX(40px)}}}}"
             f".{pre}wn{{animation:{pre}wn 3s ease-in-out infinite}}@keyframes {pre}wn{{50%{{opacity:.14}}}}"
             f".{pre}sm{{animation:{pre}sm 7s ease-in-out infinite alternate}}@keyframes {pre}sm{{from{{transform:translate(1px,1px)}}to{{transform:translate(-2.5px,-2px)}}}}"
             f".{pre}bob{{animation:{pre}bob 4.6s ease-in-out infinite}}@keyframes {pre}bob{{50%{{transform:translateY(2px)}}}}"
             f".{pre}met{{animation:{pre}met 11s linear infinite;opacity:0}}@keyframes {pre}met{{0%{{transform:translate({w * .3:.0f}px,{h * .06:.0f}px);opacity:0}}2%{{opacity:1}}7%{{transform:translate({w * .46:.0f}px,{h * .24:.0f}px);opacity:0}}100%{{opacity:0}}}}"
             f".{pre}rn{{animation:{pre}rn 1.1s linear infinite}}@keyframes {pre}rn{{to{{transform:translateY({h * 2:.0f}px) skewX(-14deg)}}}}"
             f".{pre}sn{{animation:{pre}sn 9s linear infinite}}@keyframes {pre}sn{{to{{transform:translate(-30px,{h * 2:.0f}px)}}}}")
    return "".join(defs), "".join(o), style


def banner(skin: str, dark: bool, w: int = 1000, h: int = 330) -> str:
    defs, body, style = paint(skin, dark, w, h)
    rx = 16 if skin == "anime" else 20
    rim = ui.rim(ui.T[dark], dark, w, h, rx)
    return svg(w, h, f'<g clip-path="url(#sclip)">{body}</g>{rim}', style, defs + f'<clipPath id="sclip"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>')
