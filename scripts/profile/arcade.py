"""ARCADE - a self-playing mini-game: a ship clears the calendar, one contribution day at a time.

GitHub READMEs cannot run scripts, so the whole run is simulated here and baked into SMIL keyframes.
"""
from __future__ import annotations

from common import CAL, TOTAL, font, level, n, rng, smil
from ui import W, finish, stage

ACTIVE = [(c, r, level(d["c"]), d["c"]) for c, col in enumerate(CAL) for r, d in enumerate(col) if not d["future"] and d["c"] > 0]
QUIET = [(c, r) for c, col in enumerate(CAL) for r, d in enumerate(col) if not d["future"] and d["c"] == 0]


def simulate(gx, gy, st, cs, py, w=W, move=260, bullet=620, rate=.14):
    """The ship always flies to the nearest column that still has targets and shoots it bottom-up."""
    cols: dict[int, list] = {}
    for c, r, lv, cnt in ACTIVE:
        cols.setdefault(c, []).append((r, lv, cnt))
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
        for r, lv, cnt in cols.pop(best):
            shots.append(dict(x=tx, fire=t, hit=t + (py - (gy + r * st + cs)) / bullet, c=best, r=r, lv=lv, n=cnt))
            t += rate
            ship.append((t, x))
    ship.append((t + 1.0, w / 2))
    return ship, shots, t + 1.0


def arcade(dark: bool, w: int = W) -> str:
    slim = w < 600
    h, cs, st, gy, py = (262, 5.4, 6.9, 78, 204) if slim else (350, 13, 17, 84, 286)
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
        ring = f'<path d="{dia(1.55)}" fill="none" stroke="{t["gold"]}" stroke-opacity=".6"/>' if sh["lv"] == 4 else ""
        o.append(f'<g>{smil("opacity", [(0, 1), (hit, 1), (hit, 0)], total)}{ring}<path d="{dia(1)}" fill="{t["gold"]}" opacity=".25" filter="url(#soft)"/>'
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

    # ---- HUD: the score bar fills as targets go down (each one is worth that day's contributions)
    f4, f6, f7 = font("Medium"), font("Semibold"), font("Bold")
    hy = h - (31 if slim else 36)
    order = sorted(shots, key=lambda sh: sh["hit"])
    bx0 = edge + f6.width("SCORE", 9.4, 2) + 12
    bx1 = w - edge - f7.width(f"{TOTAL:,}", 15 if slim else 17) - (12 if slim else 204)
    kf, acc = [(0, 0)], 0
    for sh in order:
        acc += sh["n"]
        kf += [(sh["hit"], kf[-1][1]), (sh["hit"] + .12, round((bx1 - bx0) * acc / max(1, TOTAL), 1))]
    o.append(f6.text("SCORE", 9.4, edge, hy + 3.4, t["mu"], "start", 2)
             + f'<rect x="{bx0:.1f}" y="{hy - 3}" width="{bx1 - bx0:.1f}" height="6" rx="3" fill="{t["track"]}" fill-opacity="{t["ta"]}"/>'
             f'<rect x="{bx0:.1f}" y="{hy - 3}" width="0" height="6" rx="3" fill="{t["cyan"]}">{smil("width", kf, total)}</rect>'
             + "".join(f'<rect x="{bx0 + (bx1 - bx0) * q / 4 - .5:.1f}" y="{hy - 3}" width="1" height="6" fill="{t["bg0"]}" opacity=".6"/>' for q in (1, 2, 3)))
    o.append(f7.text(f"{TOTAL:,}", 15 if slim else 17, bx1 + 10, hy + 5.6, t["ink"], "start", .2))
    if not slim:
        note = f"CLEARS IN {end:.0f}S"
        o.append(f4.text(note, 9.2, w - edge, hy + 3.4, t["mu"], "end", 1.6))
        for life in range(3):                                # three ships in reserve, never needed
            o.append(f'<path transform="translate({w - edge - f4.width(note, 9.2, 1.6) - 20 - life * 17:.1f} {hy + 1.5}) scale(.44)" d="{hull}" fill="{t["cyan"]}" fill-opacity="{.85 if life else 1}"/>')
    # the run ends with a banner, then starts over
    lab = "CALENDAR CLEAR"
    lw = f7.width(lab, 16 if slim else 22, 5)
    by = gy + 3 * st
    o.append(f'<g opacity="0">{smil("opacity", [(0, 0), (end - .3, 0), (end, 1), (total - .3, 1), (total, 0)], total)}'
             f'<rect x="{w / 2 - lw / 2 - 26:.1f}" y="{by - (17 if slim else 22):.1f}" width="{lw + 52:.1f}" height="{34 if slim else 44}" fill="{t["bg0"]}" fill-opacity=".85" stroke="{t["gold"]}"/>'
             + f7.text(lab, 16 if slim else 22, w / 2, by + (6 if slim else 8), t["gold"], "middle", 5) + "</g>")
    return finish(s)
