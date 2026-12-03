"""ARCADE - a self-playing mini-game: a ship clears the calendar, one contribution day at a time.

GitHub READMEs cannot run scripts, so the whole run is simulated here and baked into SMIL keyframes.
"""
from __future__ import annotations

from common import CAL, font, level, n, rng, smil
from ui import W, finish, stage

ACTIVE = [(c, r, level(d["c"])) for c, col in enumerate(CAL) for r, d in enumerate(col) if not d["future"] and d["c"] > 0]
QUIET = [(c, r) for c, col in enumerate(CAL) for r, d in enumerate(col) if not d["future"] and d["c"] == 0]


def simulate(gx, gy, st, cs, py, w=W, move=260, bullet=620, rate=.14):
    """The ship always flies to the nearest column that still has targets and shoots it bottom-up."""
    cols: dict[int, list] = {}
    for c, r, lv in ACTIVE:
        cols.setdefault(c, []).append((r, lv))
    for v in cols.values():
        v.sort(reverse=True)
    x, t = w / 2, .6
    ship, shots = [(0, x), (t, x)], []
    while cols:
        best = min(cols, key=lambda c: abs(gx + c * st + cs / 2 - x))
        tx = gx + best * st + cs / 2
        t += abs(tx - x) / move
        x = tx
        ship.append((t, x))
        for r, lv in cols.pop(best):
            shots.append(dict(x=tx, fire=t, hit=t + (py - (gy + r * st + cs)) / bullet, c=best, r=r, lv=lv))
            t += rate
            ship.append((t, x))
    ship.append((t + 1.0, w / 2))
    return ship, shots, t + 1.0


def arcade(dark: bool, w: int = W) -> str:
    slim = w < 600
    h, cs, st, gy, py = (236, 5.4, 6.9, 78, 204) if slim else (320, 13, 17, 84, 286)
    gx = (w - 53 * st + (st - cs)) / 2
    k = st / 17                                           # everything on the board scales with the grid
    ship, shots, end = simulate(gx, gy, st, cs, py, w, move=260 * max(k, .55), bullet=620 * max(k, .55))
    total = end + 1.4
    s = stage(dark, h, "ARCADE", "CLEAR THE CALENDAR", f"{len(shots)} TARGETS", stars=False, glow=(w * .82, 40, w * .38, 230, "glow1"), w=w)
    t, o, R = s["t"], s["o"], rng(77)
    for _ in range(round((46 if dark else 22) * max(.5, w / W))):   # drifting starfield
        y0 = R() * h
        o.append(f'<rect x="{n(R() * w)}" y="{n(y0)}" width="1.6" height="1.6" fill="{t["star"]}" opacity="{n(.15 + R() * .4, 2)}"><animate attributeName="y" values="{n(y0)};{n(y0 + h)}" dur="{6 + R() * 7:.1f}s" repeatCount="indefinite"/></rect>')
    for c, r in QUIET:
        x, y = gx + c * st + cs / 2, gy + r * st + cs / 2
        q = max(1.0, 2 * k)
        o.append(f'<path d="M{x:.1f} {y - q:.1f}l{q:.1f} {q:.1f}l{-q:.1f} {q:.1f}l{-q:.1f} {-q:.1f}z" fill="none" stroke="{t["line"]}" stroke-opacity="{t["la"]}"/>')
    for sh in shots:
        x, y, hit = gx + sh["c"] * st + cs / 2, gy + sh["r"] * st + cs / 2, sh["hit"]
        rr = (3.2 + sh["lv"] * 1.1) * max(k, .5)
        dia = lambda k: f"M{x} {y - rr * k:.1f}l{rr * k:.1f} {rr * k:.1f}l{-rr * k:.1f} {rr * k:.1f}l{-rr * k:.1f} {-rr * k:.1f}z"
        o.append(f'<g>{smil("opacity", [(0, 1), (hit, 1), (hit, 0)], total)}<path d="{dia(1)}" fill="{t["gold"]}" opacity=".25" filter="url(#soft)"/>'
                 f'<path d="{dia(1)}" fill="{t["bg0"]}" stroke="{t["gold"]}" stroke-width="1.5"/><path d="{dia(.4)}" fill="{t["gold"]}"/></g>')
        o.append(f'<circle cx="{x}" cy="{y}" r="3" fill="none" stroke="{t["cyan"]}" stroke-width="1.6" opacity="0">{smil("opacity", [(0, 0), (hit, 0), (hit, 1), (hit + .4, 0)], total)}{smil("r", [(0, 3), (hit, 3), (hit + .4, 17 * max(k, .55))], total)}</circle>')
        o.append(f'<rect x="{sh["x"] - 1.2}" y="{py}" width="2.4" height="{15 * max(k, .55):.1f}" rx="1.2" fill="{t["cyan"]}" opacity="0">{smil("y", [(0, py - 12), (sh["fire"], py - 12), (hit, y - 4)], total)}'
                 f'{smil("opacity", [(0, 0), (sh["fire"], 0), (sh["fire"], 1), (hit, 1), (hit, 0)], total)}</rect>')
    hull = "M0 -15L7 3L13 9L4 6L0 11L-4 6L-13 9L-7 3Z"
    sc = .72 if slim else 1
    o.append(f'<g>{smil("transform", [(tt, f"{n(x)} {py}") for tt, x in ship], total)}<g transform="scale({sc})"><path d="{hull}" fill="{t["cyan"]}" opacity=".28" filter="url(#soft)"/>'
             f'<path d="{hull}" fill="{t["bg0"]}" stroke="{t["cyan"]}" stroke-width="1.6" stroke-linejoin="round"/><path d="M0 -8L3 3L0 6L-3 3Z" fill="{t["cyan"]}"/></g></g>')
    edge = 30 if slim else 50
    o.append(f'<rect x="{edge}" y="{py + 16 * sc:.0f}" width="{w - 2 * edge}" height="1" fill="{t["line"]}" opacity="{t["la"]}"/>')
    return finish(s)
