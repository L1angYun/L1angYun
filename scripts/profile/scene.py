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
from common import COMMITTED_TODAY, LOGIN, MOON, STREAK, TODAY, WEATHER, font, mix, moon_name, n, rng, season, svg, weather_kind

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
    weather, seas = weather_kind(), season()
    o: list[str] = []
    defs = [f'<linearGradient id="{pre}sky" x1="0" y1="0" x2="0" y2="1">' + "".join(f'<stop offset="{k}" stop-color="{c}"/>' for k, c in p["sky"]) + "</linearGradient>",
            f'<linearGradient id="{pre}lake" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{p["lake"][0]}"/><stop offset="1" stop-color="{p["lake"][1]}"/></linearGradient>',
            f'<radialGradient id="{pre}glow"><stop offset="0" stop-color="{p["glow"]}" stop-opacity="{.5 if dark else .9}"/><stop offset=".4" stop-color="{p["glow"]}" stop-opacity=".16"/><stop offset="1" stop-color="{p["glow"]}" stop-opacity="0"/></radialGradient>',
            f'<filter id="{pre}b8" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="9"/></filter>',
            f'<filter id="{pre}b3" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3"/></filter>',
            f'<clipPath id="{pre}lk"><rect x="0" y="{hz:.1f}" width="{w}" height="{h - hz:.1f}"/></clipPath>']
    o.append(f'<rect width="{w}" height="{hz + 2:.1f}" fill="url(#{pre}sky)"/>')

    # ---- stars, aurora, shooting star
    if dark:
        for _ in range(int((130 if skin == "anime" else 46) * w / 1000)):
            sx, sy = R() * w, R() * hz * .86
            if math.hypot(sx - mx, sy - my) < mr * 1.5:
                continue
            o.append(f'<circle class="{pre}tw" style="animation-delay:-{R() * 5:.1f}s" cx="{sx:.1f}" cy="{sy:.1f}" r="{.4 + R() * (1.2 if R() < .9 else 2):.1f}" fill="{p["star"]}" opacity="{.25 + R() * .7:.2f}"/>')
        for k, col in enumerate(p["aurora"]):
            top = [(x, h * (.14 + .075 * k) + h * .06 * math.sin(x * .0052 + k * 1.9) + h * .03 * math.sin(x * .013 + k)) for x in range(-40, int(w * .7) + 41, 40)]
            bot = [(x, y + h * (.2 + .04 * math.sin(x * .01 + k))) for x, y in reversed(top)]
            defs.append(f'<linearGradient id="{pre}au{k}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{col}" stop-opacity="0"/><stop offset=".35" stop-color="{col}" stop-opacity="{.5 if skin == "anime" else .28}"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></linearGradient>')
            o.append(f'<path class="{pre}au" style="animation-delay:-{k * 5}s" d="{_curve(top)}L{"L".join(f"{x:.1f} {y:.1f}" for x, y in bot)}Z" fill="url(#{pre}au{k})" filter="url(#{pre}b8)"/>')
        if skin == "anime":
            defs.append(f'<linearGradient id="{pre}mt" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>')
            o.append(f'<g class="{pre}met"><line x1="0" y1="0" x2="70" y2="24" stroke="url(#{pre}mt)" stroke-width="1.8" stroke-linecap="round"/></g>')

    # ---- sun / moon with the real phase
    o.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{mr * 3.4:.1f}" fill="url(#{pre}glow)"/>')
    if dark:
        c2 = math.cos(2 * math.pi * MOON)
        right = MOON < .5
        k = abs(c2) * mr
        inner = (0 if c2 > 0 else 1) if right else (1 if c2 > 0 else 0)
        o.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{mr:.1f}" fill="{p["orb"]}" opacity=".13"/>'
                 f'<path d="M{mx:.1f} {my - mr:.1f}A{mr:.1f} {mr:.1f} 0 0 {1 if right else 0} {mx:.1f} {my + mr:.1f}A{k:.1f} {mr:.1f} 0 0 {inner} {mx:.1f} {my - mr:.1f}Z" fill="{p["orb"]}"/>')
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
        o.append(f'<rect class="{pre}gl" style="animation-delay:-{R() * 4:.1f}s" x="{mx - ww / 2 + (R() - .5) * 10:.1f}" y="{yy:.1f}" width="{max(6, ww):.1f}" height="2" rx="1" fill="{p["orb"]}" opacity="{.75 - i * .04:.2f}"/>')
    for _ in range(int(30 * w / 1000)):
        o.append(f'<rect class="{pre}gl" style="animation-delay:-{R() * 4:.1f}s" x="{R() * w:.0f}" y="{hz + 8 + R() * (h - hz - 14):.0f}" width="{10 + R() * 30:.0f}" height="1.4" rx=".7" fill="{p["star"]}" opacity="{.14 if dark else .5}"/>')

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
        for i in range(3):
            o.append(f'<circle class="{pre}sm" style="animation-delay:-{i * 1.7:.1f}s" cx="{cab_x + 8:.1f}" cy="{cy_ - 29:.1f}" r="3" fill="{p["mu"]}" opacity="0"/>')
        o.append("".join(f'<rect class="{pre}gl" style="animation-delay:-{i * .8:.1f}s" x="{cab_x - 4 + i * 3:.1f}" y="{h - 14 + i * 4:.1f}" width="{14 - i * 3}" height="1.6" rx=".8" fill="{p["win"]}" opacity=".7"/>' for i in range(3)))
    if STREAK >= 2:
        bx, by = w * .5, hz + (h - hz) * .42
        o.append(f'<g class="{pre}bob"><path d="M{bx - 13:.1f} {by:.1f}h26l-5 5h-16z" fill="{p["fg"]}"/><path d="M{bx:.1f} {by - 1:.1f}v-20l12 17z" fill="{p["orb"]}" opacity=".92"/><path d="M{bx - 1.5:.1f} {by - 1:.1f}v-16l-8 14z" fill="{p["orb"]}" opacity=".6"/></g>')

    # ---- weather particles
    if weather == "rain":
        o.append("".join(f'<rect class="{pre}rn" style="animation-delay:-{R() * 1.2:.2f}s" x="{R() * (w + 80):.0f}" y="{R() * h - h:.0f}" width="1.2" height="12" fill="{p["mu"]}" opacity=".5" transform="skewX(-14)"/>' for _ in range(int(90 * w / 1000))))
    if weather == "snow":
        o.append("".join(f'<circle class="{pre}sn" style="animation-delay:-{R() * 9:.1f}s;animation-duration:{7 + R() * 5:.1f}s" cx="{R() * w:.0f}" cy="{R() * h - h:.0f}" r="{1 + R() * 1.6:.1f}" fill="#fff" opacity="{.5 + R() * .5:.2f}"/>' for _ in range(int(80 * w / 1000))))

    # ---- title (anime finish: a game's title screen)
    if title and skin == "anime":
        f7, f4 = font("Bold"), font("Medium")
        sz = min(h * .2, w * .112)
        o.append(f'<path d="{f7.d(LOGIN, sz, w * .062, h * .4, ls=1)}" fill="{p["fg"] if dark else "#ffffff"}" opacity=".35" transform="translate(0 3)"/>' + f7.text(LOGIN, sz, w * .062, h * .4, p["ink"], "start", 1))
        wname = {"clear": "CLEAR", "cloudy": "OVERCAST", "mist": "HAZE", "rain": "RAIN", "snow": "SNOW"}[weather]
        lit_pct = round((1 - math.cos(2 * math.pi * MOON)) / 2 * 100)
        sub = f"{config.CITY.upper()}  ·  {f'{moon_name().upper()} {lit_pct}%' if dark else 'DAWN'}" + (f"  ·  {wname} {WEATHER['temp']}°C" if WEATHER else "")
        o.append(f'<rect x="{w * .064:.1f}" y="{h * .455:.1f}" width="34" height="2" fill="{p["acc"]}"/>' + f4.text(sub, min(11, 11 * (w * .86) / max(1, f4.width(sub, 11, 2.6))), w * .064, h * .455 + 22, p["ink"], "start", 2.6 * min(1, w / 700), 'opacity=".85"'))
        for (x, y, sx, sy) in [(18, 18, 1, 1), (w - 18, 18, -1, 1), (18, h - 18, 1, -1), (w - 18, h - 18, -1, -1)]:
            o.append(f'<path d="M{x} {y + sy * 18}V{y}H{x + sx * 18}" fill="none" stroke="{p["acc"]}" stroke-width="1.6"/>')
        if w >= 600:
            o.append(f4.text(config.COORDS, 9.5, w - 44, 37, p["mu"], "end", 2.4))
            doy, ylen = TODAY.timetuple().tm_yday, TODAY.replace(month=12, day=31).timetuple().tm_yday
            o.append(f4.text(f"DAY {doy} / {ylen}", 9.5, w - 44, 53, p["mu"], "end", 2.4)
                     + f'<rect x="{w - 44 - 96}" y="60" width="96" height="2" rx="1" fill="{p["mu"]}" opacity=".35"/><rect x="{w - 44 - 96}" y="60" width="{96 * doy / ylen:.1f}" height="2" rx="1" fill="{p["acc"]}"/>')
            # the scene's own legend: what its moving parts stand for today
            notes = [("LIGHT ON" if COMMITTED_TODAY else "LIGHT OFF", "COMMITTED TODAY" if COMMITTED_TODAY else "NO COMMIT YET"),
                     ("BOAT OUT" if STREAK >= 2 else "BOAT IN", f"{STREAK}-DAY STREAK" if STREAK >= 2 else "NO STREAK")]
            x = 44
            for key, val in notes:
                o.append(f4.text(key, 8.8, x, h - 31, p["win"], "start", 1.8))
                x += f4.width(key, 8.8, 1.8) + 7
                o.append(f4.text(val, 8.8, x, h - 31, "#ffffff", "start", 1.8, 'opacity=".72"'))
                x += f4.width(val, 8.8, 1.8) + 22

    style = (f".{pre}tw{{animation:{pre}tw 4s ease-in-out infinite}}@keyframes {pre}tw{{50%{{opacity:.05}}}}"
             f".{pre}gl{{animation:{pre}gl 3.6s ease-in-out infinite}}@keyframes {pre}gl{{50%{{opacity:.08}}}}"
             f".{pre}au{{animation:{pre}au 16s ease-in-out infinite alternate}}@keyframes {pre}au{{0%{{transform:translateX(-18px) skewX(-4deg);opacity:.65}}100%{{transform:translateX(26px) skewX(5deg);opacity:1}}}}"
             f".{pre}dr{{animation:{pre}dr 90s linear infinite alternate}}@keyframes {pre}dr{{from{{transform:translateX(-30px)}}to{{transform:translateX(50px)}}}}"
             f".{pre}ms{{animation:{pre}ms 40s ease-in-out infinite alternate}}@keyframes {pre}ms{{from{{transform:translateX(-30px)}}to{{transform:translateX(40px)}}}}"
             f".{pre}wn{{animation:{pre}wn 3s ease-in-out infinite}}@keyframes {pre}wn{{50%{{opacity:.14}}}}"
             f".{pre}sm{{transform-box:fill-box;transform-origin:center;animation:{pre}sm 5s linear infinite}}@keyframes {pre}sm{{0%{{transform:translate(0,0) scale(.6);opacity:0}}15%{{opacity:.5}}100%{{transform:translate(-16px,-34px) scale(2.2);opacity:0}}}}"
             f".{pre}bob{{animation:{pre}bob 4.6s ease-in-out infinite}}@keyframes {pre}bob{{50%{{transform:translateY(2px)}}}}"
             f".{pre}met{{animation:{pre}met 11s linear infinite;opacity:0}}@keyframes {pre}met{{0%{{transform:translate({w * .3:.0f}px,{h * .06:.0f}px);opacity:0}}2%{{opacity:1}}7%{{transform:translate({w * .46:.0f}px,{h * .24:.0f}px);opacity:0}}100%{{opacity:0}}}}"
             f".{pre}rn{{animation:{pre}rn 1.1s linear infinite}}@keyframes {pre}rn{{to{{transform:translateY({h * 2:.0f}px) skewX(-14deg)}}}}"
             f".{pre}sn{{animation:{pre}sn 9s linear infinite}}@keyframes {pre}sn{{to{{transform:translate(-30px,{h * 2:.0f}px)}}}}")
    return "".join(defs), "".join(o), style


def banner(skin: str, dark: bool, w: int = 1000, h: int = 330) -> str:
    defs, body, style = paint(skin, dark, w, h)
    rx = 16 if skin == "anime" else 20
    rim = f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{rx - .5}" fill="none" stroke="{"#ffffff" if dark else "#18203c"}" stroke-opacity="{.16 if dark else .12}"/>'
    return svg(w, h, f'<g clip-path="url(#sclip)">{body}</g>{rim}', style, defs + f'<clipPath id="sclip"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>')
