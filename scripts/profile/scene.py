"""A living vector landscape - the pixel lake's composition (lake, layered ranges, a big orb on the right,
a lit cabin on the shore) redrawn in two finishes:

  "anime"   - an anime background that follows the real time of day: one painting, one clock, two finishes
              (game-UI design). Hue follows the hour, value follows the page: the dark finish stays deep
              even at noon, the light finish stays luminous even at midnight.
  "minimal" - soft gradient shapes with almost no detail (tech-minimal design), two fixed palettes

Like the pixel banner it follows the real world: the sun's arc by day and the moon (with its phase) by night,
Zhenjiang's weather, the season, the cabin light on days with a commit, a boat while a streak is alive.
"""
from __future__ import annotations

import math

import config
import ui
from common import COMMITTED_TODAY, HOUR, LOGIN, MOON, STREAK, TODAY, WEATHER, fit, font, mix, moon_name, n, rng, season, svg, weather_kind

PAL = {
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


# ------------------------------------------------------------------ the anime finish's clock
# Ten key palettes per finish, interpolated along the day. One row per key:
#   dark : sky x5 | ranges x5 far..near | haze | lake top, bottom | orb | glow | fg | snow | rim | cloud | mu
#   light: sky x5 | ranges x5 far..near | haze | lake top, bottom | orb | glow | fg | snow | rim | cloud | ink | acc
_SKY_AT = (0, .42, .72, .9, 1)
_DARK = {
    "NIGHT": "#050918 #121848 #2c2f7a #6a4c9a #a070a8 | #7466b4 #5450a0 #383c7c #242958 #131735 | #9a7cc4 | #2c3170 #090c22 | #fff3d6 | #ffe2b0 | #070a18 | #e8e6ff | #f4f0ff | #8a7fc0 | #c9c4ee",
    "DEEP": "#03060f #07102c #0e2048 #173a64 #28587c | #566ea6 #405892 #2c4276 #1c2d56 #0f1934 | #5484ac | #16305a #050a1c | #f6f4e8 | #dfe8ff | #050916 | #d4e0f8 | #e8f2ff | #5a6ea8 | #c0cbee",
    "PREDAWN": "#060c24 #11265a #22508c #4a94a0 #f0a08c | #6a80bc #4e66a6 #364c84 #233260 #121a38 | #a8b4c8 | #2a4a80 #0a0f28 | #fff3d6 | #ffe6c0 | #070b1a | #dfe8ff | #ffc9c0 | #7a8ac0 | #c4cbee",
    "DAWN": "#0a1640 #1a3c86 #3870ae #d09890 #ffc27a | #88a0cc #6480b6 #446098 #2a426e #152440 | #f2c4a4 | #56709c #0c1432 | #fff0c8 | #ffb866 | #080d1e | #eaf0ff | #ffc8a0 | #c8a0b0 | #d0d0ee",
    "MORNING": "#0a1c5e #123a8e #1e60ba #3e8eda #86c6ec | #6aa0de #4f84c8 #3868aa #264c86 #17325c | #9cd0ee | #2058b0 #0a1e48 | #fff6da | #ffd27a | #0c2040 | #e4f0ff | #ffe9c8 | #a8c8f0 | #cfdcf6",
    "NOON": "#0c2470 #123c9a #1c5cc6 #2f80de #66b8ee | #6ea6e4 #5088d0 #386ab0 #264e8a #173462 | #8cccf0 | #1f5ebc #0a2252 | #fffbe6 | #ffdc7a | #0e2748 | #eef6ff | #ffffff | #b8d4f6 | #d4e4fc",
    "AFTERNOON": "#0c1e62 #163a8e #2a5cb6 #5c8cd0 #e4c498 | #7896d4 #5a7cc0 #4060a2 #2a467e #183058 | #c8c0c8 | #2a5aa8 #0a1e48 | #fff0c0 | #ffc860 | #0e2242 | #f4f0ff | #ffe2a8 | #c0c8e8 | #d4dcf6",
    "GOLDEN": "#0e1650 #2c3088 #70489a #cc6a58 #ffb24c | #b07aa8 #7a5a9e #4c4284 #2e2c5e #171838 | #ffa870 | #6a4a8c #100f30 | #ffe9a8 | #ff9a3c | #0a0a1e | #ffe6c8 | #ffc470 | #e08a70 | #e4cfe6",
    "SUNSET": "#10124a #3a2a80 #8a3f8c #d84f5a #ff9438 | #a85a94 #74468e #48367a #2a2556 #151432 | #ff8a6a | #7a3f80 #110e2e | #ffcf70 | #ff6a3a | #0a0918 | #ffc8b8 | #ff9a6a | #e86a6a | #e8c8e0",
    "DUSK": "#0a0e3a #221f6c #5a3a8c #b04c80 #f08a62 | #8a5aa0 #5e4894 #3c3878 #242654 #131530 | #d47a9a | #4a3478 #0b0c26 | #ffd9a0 | #ff7a5a | #080918 | #e8c4dc | #f0a0b0 | #b06a98 | #d8c4e6",
    "EVE": "#060b22 #101c50 #1f3a7c #2e6a98 #5aa8b4 | #5e72b4 #465a9e #30427c #1f2c58 #111834 | #6aa0c0 | #1e3a70 #080c22 | #fff3d6 | #ffcf9a | #060a18 | #dce8ff | #e8f0ff | #6a80b8 | #c4d0ee",
}
_LIGHT = {
    "NIGHT": "#8a8ee6 #a8a6f0 #c8c0f6 #e4d0f6 #f6daf0 | #d8d4fa #bab6f0 #9a98e2 #7a7ccc #5658ae | #ece0fa | #bcb8f2 #8486d8 | #fff8dc | #fff6d8 | #2c3078 | #ffffff | #ffffff | #e8e4fc | #18184c | #b07a18",
    "DEEP": "#7c98e2 #98b4ee #b4ccf4 #ccdff8 #e0ecfa | #cfe0fa #aac4f0 #88a6e2 #6788cc #4466ae | #e0ecfa | #a8c2f0 #7290d6 | #fff8dc | #f4f8ff | #263c78 | #ffffff | #ffffff | #e2ecfc | #14224e | #b07a18",
    "PREDAWN": "#8fa8e8 #b4c2f2 #e4cfee #ffc8cc #ffb090 | #e4d0ea #c0bce8 #98a6e0 #7088c8 #4c66aa | #ffd0cc | #dcc0e0 #8394d6 | #fff8dc | #fff0d8 | #2a3c76 | #ffe8ee | #ffb8b0 | #fcd4dc | #17224e | #b07a18",
    "DAWN": "#8cc0f0 #b8dcf6 #e0ecf6 #ffe2c8 #ffc88c | #d6e0f4 #b4c8ec #92aade #6c8ac6 #4866a2 | #ffe6d0 | #c8dcf0 #86a0d8 | #fff0c0 | #ffc070 | #2a3e74 | #fff8f2 | #ffd0a8 | #fff0e4 | #1a2852 | #c08a22",
    "MORNING": "#86c2ee #b4d8f4 #d6ebf8 #fdeadb #ffd4b4 | #c3d2ec #a3b8e2 #7f99d0 #5d7ab8 #3d5a98 | #ffe9da | #b5d8f0 #6e9cd0 | #ffe9a8 | #ffc866 | #27406f | #ffffff | #fff6e0 | #ffffff | #1c2c56 | #c08a22",
    "NOON": "#4aa8f4 #84c8f8 #b8e2fc #dcf2fe #f0fafe | #cce2f8 #a0c6f0 #76a6e0 #5084c8 #3462a6 | #f0f8ff | #8ccaf6 #4a90dc | #fffbe0 | #ffe890 | #214274 | #ffffff | #ffffff | #ffffff | #17294f | #b98418",
    "AFTERNOON": "#7ab0e8 #aecbee #dcdfee #fbe6c0 #ffd590 | #dcd8ee #b8b8e2 #9498d2 #7078ba #4a5a9a | #ffe8c4 | #c4d0ea #7092cc | #ffeeb0 | #ffc860 | #2a3c6e | #fff6e4 | #ffe0a0 | #fff4e0 | #1b2a54 | #be861c",
    "GOLDEN": "#8fb0e8 #c4c8ee #f4d4d0 #ffd0a0 #ffb866 | #ecc8c8 #c4acd4 #9a94cc #7078b4 #4a5894 | #ffdcb0 | #e6c8c4 #8a94cc | #fff0b0 | #ffb050 | #2c3a6c | #fff0d8 | #ffd080 | #ffe0c0 | #1e2850 | #b86f14",
    "SUNSET": "#9aa8e8 #d0bcec #fcc4c8 #ffb090 #ff9a58 | #eeb8c4 #c89ccc #9c88c6 #7270b0 #4c5290 | #ffc8a8 | #f0b8b8 #8f8ccc | #ffe08a | #ff8a4a | #2e386a | #ffdcd4 | #ffb088 | #ffc8b8 | #1e264e | #b0640f",
    "DUSK": "#98a4e8 #bcb4ee #e6c0e6 #fcc0c8 #ffb49a | #dcc0e0 #b8a8dc #9490d0 #7078b8 #4c5a9a | #f8d0dc | #d4bce4 #8a8ed0 | #fff4e0 | #ffa07a | #2c3a70 | #f8e0ee | #ffc4cc | #f0c8e0 | #1a234e | #b07018",
    "EVE": "#72b0e0 #94cceb #b8e2ee #d6f2e4 #f4f2cc | #c4e2f4 #a0c8ea #7eaadc #5e8cc6 #4068a8 | #dcf2ec | #a4d4ea #6c98d0 | #fff8dc | #fff0d0 | #223e72 | #f6fbff | #ffffff | #e0f2f6 | #162050 | #b07a18",
}
_FX = {"NIGHT": (1.0, .7), "DEEP": (.35, 1.0), "PREDAWN": (0.0, .42), "EVE": (.3, .45)}      # per key: aurora strength, star density (other keys: 0, .6)
_LAT = 32.2                                   # Zhenjiang


def _c01(v: float) -> float:
    return max(0.0, min(1.0, v))


def _sm(v: float) -> float:
    v = _c01(v)
    return v * v * (3 - 2 * v)


def _solar(hour: float):
    """(sunrise, sunset, e): local hours, and the signed hours to the nearest horizon crossing (+ by day, - at night)."""
    doy = TODAY.timetuple().tm_yday
    decl = math.radians(-23.44) * math.cos(2 * math.pi * (doy + 10) / 365)
    half = math.acos(max(-1.0, min(1.0, -math.tan(math.radians(_LAT)) * math.tan(decl)))) * 12 / math.pi + .08
    sr, ss = 12 - half, 12 + half
    e = min(hour - sr, ss - hour) if sr <= hour <= ss else -min((hour - ss) % 24, (sr - hour) % 24)
    return sr, ss, e


def _tod(dark: bool, hour: float) -> dict:
    """The anime palette for this hour, shaped like a PAL entry, plus the clock's scalars."""
    sr, ss, e = _solar(hour)
    hh = hour if hour >= 12 else hour + 24    # the timeline runs noon to noon, so the night is one piece
    keys = [(12.0, "NOON"), (ss - 2.6, "AFTERNOON"), (ss - 1.0, "GOLDEN"), (ss - .05, "SUNSET"), (ss + .55, "DUSK"), (ss + 2.6, "EVE"), (23.0, "NIGHT"),
            (26.2, "DEEP"), (max(26.3, 24 + sr - 2.4), "DEEP"), (24 + sr - 1.4, "PREDAWN"), (24 + sr - .1, "DAWN"), (24 + sr + 1.6, "MORNING"), (36.0, "NOON")]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if hh <= t1:
            break
    f = _c01((hh - t0) / max(1e-6, t1 - t0))
    tab = _DARK if dark else _LIGHT
    c = [mix(x, y, f) for x, y in zip(tab[a].replace("|", " ").split(), tab[b].replace("|", " ").split())]
    (au0, st0), (au1, st1) = _FX.get(a, (0.0, .6)), _FX.get(b, (0.0, .6))
    ng = _sm((.3 - e) / 1.3)
    d = dict(sky=list(zip(_SKY_AT, c[:5])), mt=c[5:10], haze=c[10], lake=(c[11], c[12]), orb=c[13], glow=c[14], fg=c[15], snow=c[16],
             rim=c[17], cloud=c[18], star="#ffffff", sr=sr, ss=ss, e=e, ng=ng, sv=_sm((-e - .15) / 1.1), av=_sm((-e - 1.6) / 1.2) * (au0 + (au1 - au0) * f),
             st=st0 + (st1 - st0) * f, tw=_sm(1 - abs(e) / 1.6), sun_op=_sm((e + .45) / .35), moon_op=_sm((-e - .7) / .7))
    if dark:
        d.update(mu=c[19], ink="#ffffff", acc="#f4d68c", win="#ffd58a", sail="#fff3d6", aurora=["#5ef2c9", "#6ab8ff", "#b58cff"])
    else:
        d.update(ink=c[19], acc=c[20], mu="#26386a", win=mix("#ffb45c", "#ffa838", ng), sail="#fffaf0", aurora=["#8ff0d6", "#9cc4ff", "#cbb0ff"])
    return d


def paint(skin: str, dark: bool, w: float, h: float, pre: str = "s", title: bool = True, hz_frac: float = .72, small_pines: bool = False):
    """Returns (defs, body, style) for a w x h scene; every id / class is prefixed with `pre`."""
    anime = skin == "anime"
    p = _tod(dark, HOUR) if anime else PAL[(skin, dark)]
    R = rng(20261203)
    hz = h * hz_frac
    sc = max(.55, min(1.0, w / 1000))         # size of clouds / trees relative to the canvas
    wide = w >= 600
    weather, seas = weather_kind(), season()
    # the clock's scalars; the minimal skin keeps its two fixed pictures
    ng, sv, av, tw = (p["ng"], p["sv"], p["av"], p["tw"]) if anime else ((1.0, 1.0, 1.0, 0.0) if dark else (0.0, 0.0, 0.0, 0.0))
    sun_op, moon_op = (p["sun_op"], p["moon_op"]) if anime else ((0.0, 1.0) if dark else (1.0, 0.0))
    mute = .75 if weather != "clear" else 1.0  # an overcast sky dims the orb's glow and the afterglow, nothing else
    o: list[str] = []

    # ---- the five ranges' ridge lines first (their own noise tables, not R): a low orb sets behind them
    step = 8 if anime else 36
    ridges, amps = [], []
    for i in range(5):
        nz = [_vnoise(31 + i * 7), _vnoise(57 + i * 5), _vnoise(83 + i * 3)]
        amp = h * (.5 - i * .085)
        f0 = (.0034 + i * .0012) * (1 if anime else .72)
        pts = []
        for x in range(-step, int(w) + step + 1, step):
            ridge = 1 - abs(2 * nz[0](x * f0 + i * 3.1) - 1)
            v = .62 * ridge ** 1.3 + .28 * nz[1](x * f0 * 2.3) + (.1 * nz[2](x * f0 * 9) if anime else .06)
            env = (.46 + .54 * _sm((x - w * .2) / (w * .4))) if i < 3 else 1.0
            pts.append((x, hz + 2 - amp * v * env - (4 - i) * h * .01))
        ridges.append(pts)
        amps.append(amp)

    def skyline(x: float) -> float:           # the highest ridge at x
        k = max(0.0, min(len(ridges[0]) - 1.001, (x + step) / step))
        j, t_ = int(k), k - int(k)
        return min(pts[j][1] * (1 - t_) + pts[j + 1][1] * t_ for pts in ridges)

    # ---- the orb: one arc for the sun (by day) and the moon (by night); rises right, sets left, always in the right 45%
    mx, my, mr = w * .775, h * .36, h * (.15 if anime else .17)
    if not wide:                              # phone: a smaller orb, up and to the right, clear of the name and its meta line
        mx, my, mr = w * .8, h * .3, h * .13
    is_sun, low = (not dark), 0.0
    agx = mx                                  # where the afterglow sits: over the sunrise before noon, over the sunset after
    orb_col = p["orb"]
    if anime:
        sr, ss, e = p["sr"], p["ss"], p["e"]
        X0, X1, YT = (w * .84, w * .62, h * .19) if wide else (w * .905, w * .82, h * .24)       # the phone's arc stays over its right-hand peak
        agx = X0 if HOUR < 12 else X1
        is_sun = e > -.7
        if is_sun:
            t_ = (HOUR - sr) / (ss - sr)
            tc = _c01(t_)
            r_end = h * (.150 if wide else .125)
            mr = h * ((.150 - .030 * math.sin(math.pi * tc)) if wide else (.125 - .015 * math.sin(math.pi * tc)))
        else:
            t_ = tc = _c01(((HOUR - ss) % 24) / (24 - (ss - sr)))
            mr = r_end = h * (.135 if wide else .12)
        y0, y1 = (min(skyline(X) - .30 * r_end, hz - .2 * r_end) for X in (X0, X1))        # two thirds clear of the ridge at the horizon instants
        mx = X0 + (X1 - X0) * tc
        my = y0 + (y1 - y0) * tc - max(h * .04, (y0 + y1) / 2 - YT) * math.sin(math.pi * tc)
        if is_sun and e < 0:                  # before sunrise / after sunset the sun stays whole and red, and sinks behind the ridge
            my += h * (.25 * -e + .1 * e * e)
            orb_col = mix(orb_col, "#ff7a3c", _sm(-e / .6))
        elif not is_sun:                      # the moon climbs out from behind the ridge after dusk and slips back before dawn
            my += (1 - moon_op) * 1.9 * mr
        low = 1 - math.sin(math.pi * tc)
    orb_op = (1.0 if is_sun else (1.0 if moon_op > .02 else 0.0)) if anime else 1.0             # is a disc in the sky at all
    hit = lambda x0, y0, x1, y1, bx: x0 < bx[2] and x1 > bx[0] and y0 < bx[3] and y1 > bx[1]
    disc_hit = lambda r, bx: math.hypot(mx - max(bx[0], min(mx, bx[2])), my - max(bx[1], min(my, bx[3]))) < r

    # ---- title layout: the stars, the glints and the boat have to keep clear of its text
    lay = None
    if title and anime:
        f7, f4 = font("Bold"), font("Medium")
        L = 56 if wide else 30                # one inner frame: name, meta line and caption start here, the right block ends at w - L
        sz = min(h * .2, w * .112)
        ny = h * .4
        name_w = f7.width(LOGIN, sz, 1)
        small = 9.8
        doy, ylen = TODAY.timetuple().tm_yday, TODAY.replace(month=12, day=31).timetuple().tm_yday
        day_s = f"DAY {doy} / {ylen}"
        cbox = (w - L - max(96, f4.width(config.COORDS, small, 2.0), f4.width(day_s, small, 2.0)) - 7, 40 - small * .75 - 6, w - L + 7, 73) if wide else None
        for _ in range(60):                   # the orb passes under the coords block ...
            if not (cbox and disc_hit(mr + 6, cbox)):
                break
            my += 2
        nbox = (L - 4, ny - .78 * sz, L + name_w + 10, ny + 8)
        while disc_hit(mr + 6, nbox) and mx < w - mr - 14:      # ... and never behind the name
            mx = min(w - mr - 14, mx + 2)
        wname = {"clear": "CLEAR", "cloudy": "OVERCAST", "mist": "HAZE", "rain": "RAIN", "snow": "SNOW"}[weather]
        lit_pct = round((1 - math.cos(2 * math.pi * MOON)) / 2 * 100)
        wseg = [f"{wname} {WEATHER['temp']}°C"] if WEATHER else []
        night = moon_op > .5
        # the hour is in the picture, not in words: the artwork is redrawn every few hours, so a clock would be stale
        tries = [[config.CITY.upper()] + ([f"{moon_name().upper()} {lit_pct}%"] if night else []) + wseg]
        if night:                             # the degrade ladder: drop the figure, then the moon, and only then wrap
            tries += [[config.CITY.upper(), moon_name().upper()] + wseg, [config.CITY.upper()] + wseg]
        sep = "  ·  "
        ty = ny + h * .055                    # accent tick under the name
        sy_ = ty + 22                         # meta baseline
        vis0, vis1 = my - mr, min(my + mr, skyline(mx))         # the orb's visible extent: the ridges hide the rest
        clear_orb = orb_op < .05 or sy_ - 14 > vis1 or sy_ + 6 < vis0
        room = min(w - 2 * L, max(1.15 * name_w, (w - 2 * L) if clear_orb else mx - mr - L - 12))
        for segs in tries:
            lines, msz = [sep.join(segs)], 11.0
            while msz > ui.MICRO and f4.width(lines[0], msz, 2.0) > room:      # tracking does not scale with the size, so step down instead of dividing
                msz = max(ui.MICRO, msz - .25)
            if f4.width(lines[0], msz, 2.0) <= room:
                break
        else:
            if len(segs) > 1:                 # would go under the floor: wrap the last segment
                lines = [sep.join(segs[:-1]), segs[-1]]
        lines = [fit(f4, ln, msz, room, 2.0) for ln in lines]
        meta_end = L + 2 + max(f4.width(ln, sz_, 2.0) for ln, sz_ in lines)
        keep = [(L - 4, sy_ - msz * .75 - 6, meta_end + 6, sy_ + 15 * (len(lines) - 1) + 9)]        # star-free boxes: (x0, y0, x1, y1)
        keep.append((nbox[0], nbox[1], nbox[2], keep[0][1]))       # ... and the name, down to the meta line
        if cbox:
            keep.append(cbox)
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
            f'<filter id="{pre}b8" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="9"/></filter>',
            f'<filter id="{pre}b3" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3"/></filter>',
            f'<clipPath id="{pre}lk"><rect x="0" y="{hz:.1f}" width="{w}" height="{h - hz:.1f}"/></clipPath>']
    if not anime:
        defs.insert(2, f'<radialGradient id="{pre}glow"><stop offset="0" stop-color="{p["glow"]}" stop-opacity="{.5 if dark else .9}"/><stop offset=".4" stop-color="{p["glow"]}" stop-opacity=".16"/><stop offset="1" stop-color="{p["glow"]}" stop-opacity="0"/></radialGradient>')
    o.append(f'<rect width="{w}" height="{hz + 2:.1f}" fill="url(#{pre}sky)"/>')

    # ---- afterglow: the light the sun leaves around the place it rose / set - a hot spot just behind the ridge, the far side of the sky cooled
    if anime and tw > .03:
        agy = min(skyline(agx) + h * .03, hz - h * .03)
        hot = _sm(1 - abs(p["e"]) / .9)       # strongest within the hour around the crossing
        ak = tw * mute
        defs.append(f'<radialGradient id="{pre}ag"><stop offset="0" stop-color="{p["glow"]}" stop-opacity="{ak * (.7 if dark else .75):.2f}"/><stop offset=".45" stop-color="{p["glow"]}" stop-opacity="{ak * (.28 if dark else .3):.2f}"/><stop offset="1" stop-color="{p["glow"]}" stop-opacity="0"/></radialGradient>'
                    f'<radialGradient id="{pre}ah"><stop offset="0" stop-color="{mix(p["glow"], p["orb"], .55)}" stop-opacity="{ak * hot * (.8 if dark else .85):.2f}"/><stop offset=".5" stop-color="{mix(p["glow"], p["orb"], .3)}" stop-opacity="{ak * hot * .3:.2f}"/><stop offset="1" stop-color="{p["glow"]}" stop-opacity="0"/></radialGradient>'
                    f'<linearGradient id="{pre}ac" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{agx:.0f}" y2="0"><stop offset="0" stop-color="{p["sky"][1][1]}" stop-opacity="{tw * (.6 if dark else .5):.2f}"/><stop offset=".55" stop-color="{p["sky"][1][1]}" stop-opacity="{tw * (.3 if dark else .22):.2f}"/><stop offset="1" stop-color="{p["sky"][1][1]}" stop-opacity="0"/></linearGradient>')
        o.append(f'<rect width="{agx:.0f}" height="{hz + 2:.1f}" fill="url(#{pre}ac)"/>'
                 f'<ellipse cx="{agx:.1f}" cy="{agy:.1f}" rx="{w * .32:.1f}" ry="{h * .36:.1f}" fill="url(#{pre}ag)"/>'
                 f'<ellipse cx="{agx:.1f}" cy="{agy:.1f}" rx="{w * (.13 if wide else .2):.1f}" ry="{h * .2:.1f}" fill="url(#{pre}ah)"/>')

    # ---- stars, aurora, shooting star: only when it is dark outside
    # every star reads the same six values from R whatever the hour or the finish, so clouds and pines never jump between refreshes
    if anime:
        RK = rng(20261203 + 7)                # each star's rank: the brightest come out first at dusk
        for _ in range(int(130 * w / 1000)):
            sx, sy, sd, ra, rb, so, rank = R() * w, R() * hz * .86, R() * 5, R(), R(), R(), RK()
            if sv <= .02 or rank >= sv * p["st"] or (not dark and (rank >= .62 or sy >= hz * .6)):
                continue
            if (orb_op > .05 and math.hypot(sx - mx, sy - my) < mr * 1.5) or (title and min(sx, w - sx) < 44 and sy < 44):      # not on the orb or the brackets
                continue
            if lay and any(hit(sx - 2, sy - 2, sx + 2, sy + 2, bx) for bx in keep):                                          # nor on the meta line / the coords block
                continue
            rad, op = .4 + ra * (1.2 if rb < .9 else 2) + (0 if dark else .2), ((.25 + so * .7) if dark else (.55 + so * .45)) * min(1.0, sv * 1.4)
            o.append(f'<circle class="{pre}tw" style="animation-delay:-{sd:.1f}s" cx="{sx:.1f}" cy="{sy:.1f}" r="{rad:.1f}" fill="{p["star"]}" opacity="{op:.2f}"/>')
    elif dark:
        for _ in range(int(46 * w / 1000)):
            sx, sy = R() * w, R() * hz * .86
            if math.hypot(sx - mx, sy - my) < mr * 1.5 or (title and min(sx, w - sx) < 44 and sy < 44):
                continue
            o.append(f'<circle class="{pre}tw" style="animation-delay:-{R() * 5:.1f}s" cx="{sx:.1f}" cy="{sy:.1f}" r="{.4 + R() * (1.2 if R() < .9 else 2):.1f}" fill="{p["star"]}" opacity="{.25 + R() * .7:.2f}"/>')
    aurora = p["aurora"] if (av > .05 if anime else dark) else []
    # the aurora spans the whole width and is eased out at both ends by a mask, so its blur never shows a vertical seam
    if aurora:
        defs.append(f'<linearGradient id="{pre}aue" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{w}" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".14" stop-color="#fff"/><stop offset=".42" stop-color="#fff"/>'
                    f'<stop offset=".62" stop-color="#fff" stop-opacity=".45"/><stop offset=".8" stop-color="#fff" stop-opacity=".1"/><stop offset=".94" stop-color="#fff" stop-opacity="0"/></linearGradient>'
                    f'<mask id="{pre}aum" maskUnits="userSpaceOnUse" x="-80" y="-80" width="{w + 160}" height="{h + 160}"><rect x="-80" y="-80" width="{w + 160}" height="{h + 160}" fill="url(#{pre}aue)"/></mask>'
                    f'<filter id="{pre}ba" filterUnits="userSpaceOnUse" x="-120" y="-80" width="{w + 240}" height="{h + 160}"><feGaussianBlur stdDeviation="9"/></filter>')
        o.append(f'<g mask="url(#{pre}aum)">')
    for k, col in enumerate(aurora):
        top = [(x, h * (.14 + .075 * k) + h * .06 * math.sin(x * .0052 + k * 1.9) + h * .03 * math.sin(x * .013 + k)) for x in range(-80, int(w) + 81, 40)]
        bot = [(x, y + h * (.2 + .04 * math.sin(x * .01 + k))) for x, y in reversed(top)]
        defs.append(f'<linearGradient id="{pre}au{k}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{col}" stop-opacity="0"/><stop offset=".35" stop-color="{col}" stop-opacity="{n((.5 if dark else .34) * av, 2) if anime else .28}"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></linearGradient>')
        o.append(f'<path class="{pre}au" style="animation-delay:-{k * 5}s" d="{_curve(top)}L{"L".join(f"{x:.1f} {y:.1f}" for x, y in bot)}Z" fill="url(#{pre}au{k})" filter="url(#{pre}ba)"/>')
    if aurora:
        o.append("</g>")
    if anime and sv > .85:
        defs.append(f'<linearGradient id="{pre}mt" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>')
        o.append(f'<g class="{pre}met"><line x1="0" y1="0" x2="70" y2="24" stroke="url(#{pre}mt)" stroke-width="1.8" stroke-linecap="round"/></g>')

    # ---- sun by day, moon with the real phase by night (the ranges are drawn after it, so they occlude a low orb)
    c2 = math.cos(2 * math.pi * MOON)
    right = MOON < .5
    k = abs(c2) * mr
    inner = (0 if c2 > 0 else 1) if right else (1 if c2 > 0 else 0)
    phase_d = f"M{mx:.1f} {my - mr:.1f}A{mr:.1f} {mr:.1f} 0 0 {1 if right else 0} {mx:.1f} {my + mr:.1f}A{k:.1f} {mr:.1f} 0 0 {inner} {mx:.1f} {my - mr:.1f}Z"
    if not anime:
        o.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{mr * 3.4:.1f}" fill="url(#{pre}glow)"/>')
        if dark:
            limb = mix(sky_at(my), p["sky"][0][1], .35)          # the unlit side: the sky at the moon's height, darkened so it sits under the halo, plus a thin earthshine rim
            o.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{mr:.1f}" fill="{limb}" opacity=".8"/><circle cx="{mx:.1f}" cy="{my:.1f}" r="{mr - .4:.1f}" fill="none" stroke="#f4e7b8" stroke-opacity=".35" stroke-width=".8"/>'
                     f'<path d="{phase_d}" fill="{p["orb"]}"/>')
        else:
            o.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{mr:.1f}" fill="{p["orb"]}"/>')
    elif is_sun:                              # a whole, opaque disc at every hour: the ridges hide it, never a fade
        gk = max(sun_op, .0) * mute
        gst = ((0, .85), (.2, .52), (.5, .2), (1, 0)) if dark else ((0, .62), (.42, .56), (.68, .2), (1, 0))
        defs.append(f'<radialGradient id="{pre}glow">' + "".join(f'<stop offset="{a}" stop-color="{mix(p["glow"], orb_col, .25) if not a else p["glow"]}" stop-opacity="{n(b * gk, 2)}"/>' for a, b in gst) + "</radialGradient>")
        gr = mr * (((3.3 if dark else 2.3) + 1.5 * low) if wide else ((2.5 if dark else 2.0) + 1.0 * low))       # a low sun spreads; on the phone the tail stays off the name
        rimc = mix(orb_col, p["glow"], .75 if dark else .6)
        if dark and gk > .05:                 # daylight: the sky itself brightens around the sun, so a deep finish still says "day"
            defs.append(f'<radialGradient id="{pre}dayl"><stop offset="0" stop-color="{mix(p["sky"][4][1], "#ffffff", .25)}" stop-opacity="{.42 * gk:.2f}"/><stop offset=".5" stop-color="{p["sky"][4][1]}" stop-opacity="{.16 * gk:.2f}"/><stop offset="1" stop-color="{p["sky"][4][1]}" stop-opacity="0"/></radialGradient>')
            o.append(f'<ellipse cx="{mx:.1f}" cy="{my:.1f}" rx="{w * (.42 if wide else .5):.0f}" ry="{h * .62:.0f}" fill="url(#{pre}dayl)"/>')
        o.append((f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{gr:.1f}" fill="url(#{pre}glow)"/>' if gk > .02 else "")
                 + (f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{mr + 3.5:.1f}" fill="{rimc}" opacity="{.45 * sun_op:.2f}"/>' if sun_op > .05 else "")
                 + f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{mr:.1f}" fill="{orb_col}" stroke="{rimc}" stroke-width="1.5"/>')
    elif moon_op > .02:
        gst = ((0, .5), (.4, .16), (1, 0)) if dark else ((0, .9), (.45, .34), (1, 0))
        defs.append(f'<radialGradient id="{pre}glow">' + "".join(f'<stop offset="{a}" stop-color="{p["glow"]}" stop-opacity="{n(b * mute * moon_op, 2)}"/>' for a, b in gst) + "</radialGradient>")
        if dark:                              # the unlit side: the sky at the moon's height, darkened so it sits under the halo, plus a thin earthshine rim
            disc = (f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{mr:.1f}" fill="{mix(sky_at(my), p["sky"][0][1], .35)}"/><circle cx="{mx:.1f}" cy="{my:.1f}" r="{mr - .4:.1f}" fill="none" stroke="#f4e7b8" stroke-opacity=".35" stroke-width=".8"/>'
                    f'<path d="{phase_d}" fill="{p["orb"]}"/>')
        else:                                 # day-for-night: a deeper periwinkle shadow side and a drawn rim, so the disc holds against pale sky and snow
            edge = mix(p["mt"][3], "#5a6ac8", .5)
            disc = (f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{mr:.1f}" fill="{mix(sky_at(my), edge, .34)}" stroke="{edge}" stroke-opacity=".6" stroke-width="1"/>'
                    f'<path d="{phase_d}" fill="{p["orb"]}" stroke="#e9c87a" stroke-opacity=".8" stroke-width=".9" stroke-linejoin="round"/>')
        o.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{mr * (3.4 if dark else 2.4):.1f}" fill="url(#{pre}glow)"/>{disc}')

    # ---- clouds: the weather's, plus two fair-weather ones that dissolve at night
    n_w = {"clear": 2, "cloudy": 6, "mist": 4, "rain": 6, "snow": 5}[weather]
    shun, placed = [], []                     # what a drifting cloud never crosses: the name, the meta line, the coords, the brackets, the orb
    if anime:
        if lay:
            shun += [(nbox[0] - 12, nbox[1] - 10, nbox[2] + 12, nbox[3] + 4), keep[0], (0, 0, 48, 48), (w - 48, 0, w, 48)] + ([cbox] if cbox else [])
        if orb_op > .05 and my - mr < skyline(mx):
            shun.append((mx - mr - 8, my - mr - 6, mx + mr + 8, min(my + mr, skyline(mx)) + 6))
    for i in range(n_w + (2 if anime or not dark else 0)):
        cx_, cy_, cw_, cd_, cr_ = R() * w, h * (.08 + R() * .3), (60 + R() * 110) * sc, R() * 60, R()
        if anime:                             # the same spot at every hour unless something is in the way: then the nearest free height (the drift's travel counts)
            cbx = lambda y: (cx_ - 34, y - 9, cx_ + cw_ + 54, y + 10)
            ys = [cy_] + [cy_ + sg * j * 6 for j in range(1, 40) for sg in (-1, 1) if h * .065 <= cy_ + sg * j * 6 <= h * .43]
            cy_ = next((y for y in ys if not any(hit(*cbx(y), bx) for bx in shun + placed)), None)
            if cy_ is None:                   # no free row: this one stays home rather than pile onto another
                continue
            placed.append((cx_ - 20, cy_ - 13, cx_ + cw_ + 20, cy_ + 14))
            cop = ((.34 + (.10 - .34) * ng + cr_ * .08) if dark else (.55 + (.42 - .55) * ng + cr_ * .2)) * (1 if i < n_w else 1 - ng)
            if cop < .03:
                continue
        else:
            cop = (.5 if not dark else .1) + cr_ * (.2 if not dark else .08)
        o.append(f'<g class="{pre}dr" style="animation-delay:-{cd_:.0f}s" opacity="{cop:.2f}">'
                 f'<rect x="{cx_:.0f}" y="{cy_:.0f}" width="{cw_:.0f}" height="{9 if skin == "minimal" else 7}" rx="4.5" fill="{p["cloud"]}"/>'
                 f'<rect x="{cx_ + cw_ * .18:.0f}" y="{cy_ - 6:.0f}" width="{cw_ * .5:.0f}" height="8" rx="4" fill="{p["cloud"]}"/>'
                 + (f'<rect x="{cx_ + cw_ * .08:.0f}" y="{cy_ + 5:.0f}" width="{cw_ * .84:.0f}" height="2.5" rx="1.25" fill="{p["rim"]}" opacity="{.75 * tw:.2f}"/>' if anime and tw > .1 else "") + "</g>")

    # ---- layered ranges with haze at their feet
    layers = []
    lx = mx if orb_op > .15 else agx          # where the light comes from
    rk = _c01(sun_op * (.35 + .65 * low) + moon_op * .45 * (1 - math.cos(2 * math.pi * MOON)) / 2 + tw * .5) if anime else 0
    if rk >= .05:                             # rim light: the two far ridges catch the sun / moon / afterglow near it
        defs.append(f'<linearGradient id="{pre}rim" gradientUnits="userSpaceOnUse" x1="{lx - w * .3:.0f}" y1="0" x2="{lx + w * .3:.0f}" y2="0"><stop offset="0" stop-color="{p["rim"]}" stop-opacity="0"/><stop offset=".5" stop-color="{p["rim"]}"/><stop offset="1" stop-color="{p["rim"]}" stop-opacity="0"/></linearGradient>')
    for i in range(5):
        pts, amp = ridges[i], amps[i]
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
        if rk >= .05 and (i == 0 or (i == 1 and seas == "winter")):
            near = [(x, y) for x, y in pts if abs(x - lx) <= w * .3 + step]
            o.append(f'<path d="M{"L".join(f"{x:.1f} {y + .6:.1f}" for x, y in near)}" fill="none" stroke="url(#{pre}rim)" stroke-width="{1.2 if i else 1.8}" stroke-linejoin="round" stroke-linecap="round" opacity="{rk * (1 if seas == "winter" else .6):.2f}"/>')
        layers.append((path, col, i))
        if weather in ("mist", "cloudy") and i in (1, 3):
            for _ in range(2):
                o.append(f'<ellipse class="{pre}ms" style="animation-delay:-{R() * 30:.0f}s" cx="{R() * w:.0f}" cy="{hz - 10 - R() * 30:.0f}" rx="{160 + R() * 140:.0f}" ry="{9 + R() * 7:.0f}" fill="{p["haze"]}" opacity="{.3 if dark else .6}" filter="url(#{pre}b8)"/>')

    # ---- lake: gradient, the sky's mirror at the far shore, mirrored ranges, the orb's reflection, glints
    o.append(f'<rect x="0" y="{hz:.1f}" width="{w}" height="{h - hz:.1f}" fill="url(#{pre}lake)"/>')
    if anime:
        # the horizon's colour laid on the water, pulled toward the lake so it never greys: warm and strong in twilight, a faint blue by day
        mcol = mix(mix(p["sky"][3][1], p["sky"][4][1], .25), p["lake"][0], .35 + .4 * (1 - tw))
        defs.append(f'<linearGradient id="{pre}mir" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{mcol}" stop-opacity="{.25 + ((.6 if dark else .7) - .25) * tw:.2f}"/><stop offset="1" stop-color="{mcol}" stop-opacity="0"/></linearGradient>')
        o.append(f'<rect x="0" y="{hz:.1f}" width="{w}" height="{(h - hz) * .3:.1f}" fill="url(#{pre}mir)"/>')
    refl = "".join(f'<path d="{path}" fill="{col}"/>' for path, col, i in layers if i >= 2)
    o.append(f'<g clip-path="url(#{pre}lk)" opacity="{.3 if dark else .26}"><g transform="translate(0 {2 * hz + 4:.1f}) scale(1 -1)">{refl}</g></g>')
    # the light's column on the water: under the orb, or under the afterglow in an orbless twilight
    gcx, gfill, gk, gwide = mx, p["orb"], 1.0, 1.0
    shore = lambda y: w                       # the right shore's waterline at height y: the column stops short of it
    if anime:
        gfill, gk = (mix(orb_col, p["glow"], .35 + .3 * low) if is_sun else p["orb"]), (max(sun_op, .6 * tw) if is_sun else moon_op)
        if not is_sun and moon_op < .3 and tw > .2:
            gcx, gfill, gk, gwide = agx, p["glow"], .5 * tw, 1.4
        gcx = min(gcx, w * .76 - mr * .5)     # open water: an orb far to the right is mirrored beside the pines, not behind them
        hr_ = lambda x: hz - 10 - 34 * max(0, (x - w * .76) / (w * .24)) ** 1.2 + (h - hz) * max(0, 1 - (x - w * .76) / (w * .24)) ** 2.4
        shore = lambda y: next((x for x in range(int(w * .76), int(w), 4) if hr_(x) <= y + 4), w) - 20 * sc
    for i in range(int(13 * (h - hz) / 90)):
        yy = hz + 6 + i * 6.5
        ww = max(6, mr * (1.9 - i * .11) * (.6 + R() * .5) * gwide)
        gx = gcx - ww / 2 + (R() - .5) * 10
        gd = R() * 4
        ww = min(ww, shore(yy) - gx)
        if gk >= .03 and ww >= 8 and not (wet and hit(gx, yy, gx + ww, yy + 2, wet)):          # glints stay out of the legend
            o.append(f'<rect class="{pre}gl" style="animation-delay:-{gd:.1f}s" x="{gx:.1f}" y="{yy:.1f}" width="{ww:.1f}" height="2" rx="1" fill="{gfill}" opacity="{(.75 - i * .04) * gk:.2f}"/>')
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
    cabin = (f'<path d="M{cab_x - 15:.1f} {cy_ - 12:.1f}L{cab_x:.1f} {cy_ - 25:.1f}L{cab_x + 15:.1f} {cy_ - 12:.1f}Z" fill="{p["fg"]}"/><rect x="{cab_x - 12:.1f}" y="{cy_ - 13:.1f}" width="24" height="14" fill="{p["fg"]}"/>'
             f'<rect x="{cab_x + 6:.1f}" y="{cy_ - 27:.1f}" width="4" height="9" fill="{p["fg"]}"/>')
    wn_r, wn_op, wn_lo = (12 + 10 * ng, .16 + .34 * ng, (.16 + .34 * ng) * .45) if anime else (16, .3, .14)
    fx = lambda v: (n(v, 2) if anime else str(v).lstrip("0"))
    smoke = lambda: f'<g class="{pre}sm">' + "".join(f'<circle cx="{cab_x + 8 - i * 2.6 - i * i * .7:.1f}" cy="{cy_ - 31 - i * 7.5:.1f}" r="{3.2 - i * .7:.1f}" fill="{p["cloud"] if anime and not dark else p["mu"]}" opacity="{(.25, .18, .1)[i]}"/>' for i in range(3)) + "</g>"
    if anime:                                 # by day a small warm square; at night the brightest warm point in a cold picture
        if lit:                               # the halo is a soft radial glow under the cabin, so the house keeps its outline and no disc edge shows
            wn_op, wn_lo = .5 + .5 * ng, (.5 + .5 * ng) * .6
            wn_r = (18 + 22 * ng) * max(.8, min(1.0, h / 330))
            if lay and plate:
                wn_r = max(10.0, min(wn_r, plate[1] - (cy_ - 6) - 3))        # it ends above the caption strip
            hcol = p["win"] if dark else mix("#ffd9a0", "#ffc878", ng)
            defs.append(f'<radialGradient id="{pre}wng"><stop offset="0" stop-color="{hcol}" stop-opacity="{.75 if dark else .85}"/><stop offset=".25" stop-color="{hcol}" stop-opacity="{.42 if dark else .5}"/><stop offset=".6" stop-color="{hcol}" stop-opacity=".15"/><stop offset="1" stop-color="{hcol}" stop-opacity="0"/></radialGradient>')
            o.append(f'<circle class="{pre}wn" cx="{cab_x + 3:.1f}" cy="{cy_ - 6:.1f}" r="{wn_r:.1f}" fill="url(#{pre}wng)" opacity="{fx(wn_op)}"/>')
        o.append(cabin)
        if lit:
            o.append(f'<rect x="{cab_x:.1f}" y="{cy_ - 9:.1f}" width="6" height="6" fill="{p["win"]}"/>' + (smoke() if wide else ""))
    else:
        o.append(cabin)
        if lit:
            o.append(f'<circle class="{pre}wn" cx="{cab_x + 3:.1f}" cy="{cy_ - 6:.1f}" r="{fx(wn_r)}" fill="{p["win"]}" opacity="{fx(wn_op)}" filter="url(#{pre}b3)"/><rect x="{cab_x:.1f}" y="{cy_ - 9:.1f}" width="6" height="6" fill="{p["win"]}"/>')
            if w >= 600:                         # chimney smoke: three shrinking puffs that drift a little
                o.append(smoke())
    if STREAK >= 2:
        bx, by = w * .5, hz + (h - hz) * .42
        if wet and plate[0] - 16 < bx < plate[0] + plate[2] + 16:             # the hull rides 8px+ above the legend's plate
            by = max(hz + 8, min(by, plate[1] - 13))
        sail = p["sail"] if anime else p["orb"]                               # cream at every hour, sunset included
        o.append(f'<g class="{pre}bob"><path d="M{bx - 13:.1f} {by:.1f}h26l-5 5h-16z" fill="{p["fg"]}"/><path d="M{bx:.1f} {by - 1:.1f}v-20l12 17z" fill="{sail}" opacity=".92"/><path d="M{bx - 1.5:.1f} {by - 1:.1f}v-16l-8 14z" fill="{sail}" opacity=".6"/></g>')

    # ---- weather particles
    if weather == "rain":
        o.append("".join(f'<rect class="{pre}rn" style="animation-delay:-{R() * 1.2:.2f}s" x="{R() * (w + 80):.0f}" y="{R() * h - h:.0f}" width="1.2" height="12" fill="{p["mu"]}" opacity=".5" transform="skewX(-14)"/>' for _ in range(int(90 * w / 1000))))
    if weather == "snow":
        o.append("".join(f'<circle class="{pre}sn" style="animation-delay:-{R() * 9:.1f}s;animation-duration:{7 + R() * 5:.1f}s" cx="{R() * w:.0f}" cy="{R() * h - h:.0f}" r="{1 + R() * 1.6:.1f}" fill="#fff" opacity="{.5 + R() * .5:.2f}"/>' for _ in range(int(80 * w / 1000))))

    # ---- title (anime finish: a game's title screen)
    if lay:
        t = ui.T[dark]
        # a sky-coloured scrim so the name's tail and the meta line keep their contrast over snow / the orb
        # it fades on both axes by construction (a horizontal gradient under a vertical mask, no blur), so no edge or end cap can show on snow
        scol = mix(p["sky"][0][1], p["sky"][1][1], .4) if dark else mix(p["sky"][2][1], "#ffffff", .55)
        pk = (.3 + .22 * ng) if dark else .52                    # white on a day sky needs less backing than white on moonlit snow
        qx0, qx1 = L - 26, meta_end + 96
        qy0, qy1 = sy_ - 32, sy_ + 22 + 15 * (len(lines) - 1)
        qk = lambda x: (x - qx0) / (qx1 - qx0)
        defs.append(f'<linearGradient id="{pre}scr" gradientUnits="userSpaceOnUse" x1="{qx0}" y1="0" x2="{qx1:.0f}" y2="0">'
                    + "".join(f'<stop offset="{qk(x):.3f}" stop-color="{scol}" stop-opacity="{pk * v:.2f}"/>' for x, v in ((qx0, 0), (qx0 + 14, .5), (qx0 + 30, 1), (meta_end - 8, 1), (meta_end + 22, .62), (meta_end + 56, .22), (qx1, 0))) + "</linearGradient>"
                    f'<linearGradient id="{pre}scv" x1="0" y1="0" x2="0" y2="1">' + "".join(f'<stop offset="{a}" stop-color="#fff" stop-opacity="{b}"/>' for a, b in ((0, 0), (.14, .12), (.28, .55), (.4, 1), (.6, 1), (.72, .55), (.86, .12), (1, 0))) + "</linearGradient>"
                    f'<mask id="{pre}scm" maskUnits="userSpaceOnUse" x="{qx0}" y="{qy0:.0f}" width="{qx1 - qx0:.0f}" height="{qy1 - qy0:.0f}"><rect x="{qx0}" y="{qy0:.0f}" width="{qx1 - qx0:.0f}" height="{qy1 - qy0:.0f}" fill="url(#{pre}scv)"/></mask>')
        o.append(f'<rect x="{qx0}" y="{qy0:.0f}" width="{qx1 - qx0:.0f}" height="{qy1 - qy0:.0f}" fill="url(#{pre}scr)" mask="url(#{pre}scm)"/>')
        o.append(f'<path d="{f7.d(LOGIN, sz, L, ny, ls=1)}" fill="{p["fg"] if dark else "#ffffff"}" opacity="{.4 if dark else .45}" transform="translate(0 3)"/>' + f7.text(LOGIN, sz, L, ny, p["ink"], "start", 1))
        o.append(f'<rect x="{L + 2}" y="{ty:.1f}" width="34" height="2" fill="{p["acc"]}"/>')
        for j, (ln, _) in enumerate(lines):
            o.append(f4.text(ln, msz, L + 2, sy_ + j * 15, p["ink"], "start", 2.0))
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
             f".{pre}wn{{animation:{pre}wn 3s ease-in-out infinite}}@keyframes {pre}wn{{50%{{opacity:{fx(wn_lo)}}}}}"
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
