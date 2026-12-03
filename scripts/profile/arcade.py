"""ARCADE - a self-playing brick breaker: every contribution day is a brick, and the busiest days fight back.

GitHub READMEs cannot run scripts, so the whole round is simulated here (real bounces, a paddle that has to
get there in time, balls that can be lost) and baked into SMIL keyframes.

Rules: a day's level sets how many hits its brick takes; the top-level days are cores that release an extra
ball when they break; a brick is worth that day's contributions.
"""
from __future__ import annotations

import math

from common import CAL, TOTAL, font, level, n, rng, smil
from ui import W, cham, finish, stage

ACTIVE = [(c, r, level(d["c"]), d["c"]) for c, col in enumerate(CAL) for r, d in enumerate(col) if not d["future"] and d["c"] > 0]
QUIET = [(c, r) for c, col in enumerate(CAL) for r, d in enumerate(col) if not d["future"] and d["c"] == 0]
HP = {1: 1, 2: 1, 3: 2, 4: 3}
MAX_BALLS, MAX_TILT, CAP = 4, math.radians(58), 90.0      # tilt = how far from vertical the paddle can send a ball


def simulate(g: dict) -> dict:
    """Play one round. Returns ball paths, paddle path, per-brick hit times and the time the board is cleared."""
    R = rng(2077)
    st, cs, br, half, speed = g["st"], g["cs"], g["br"], g["half"], g["speed"]
    xl, xr, top, pt = g["xl"], g["xr"], g["top"], g["py"] - g["ph"] / 2          # pt = top face of the paddle
    bricks = {(c, r): dict(c=c, r=r, lv=lv, n=cnt, hp=HP[lv], hits=[], x=g["gx"] + c * st, y=g["gy"] + r * st) for c, r, lv, cnt in ACTIVE}
    done = list(bricks.values())
    t, dt = .7, .8 / speed                                                        # <1px per step: nothing tunnels
    x0 = (xl + xr) / 2
    balls = [dict(x=x0, y=pt - br, vx=0.0, vy=0.0, kf=[(0, x0, pt - br)], born=0.0, dead=None, missed=False, held=True)]
    pad = [(0.0, x0)]                                                             # (time, paddle centre) at every touch
    lost = 0

    def aim(b: dict) -> float:
        """Pick one of the nearest bricks and return the tilt that sends the ball at it."""
        near = sorted(bricks.values(), key=lambda k: (k["x"] - b["x"]) ** 2 + (k["y"] - b["y"]) ** 2)[:5]
        k = near[int(R() * len(near))]
        tilt = math.atan2(k["x"] + cs / 2 - b["x"], b["y"] - (k["y"] + cs / 2)) + (R() - .5) * .06
        return max(-MAX_TILT, min(MAX_TILT, tilt))

    def serve(b: dict, tilt: float) -> None:
        b["vx"], b["vy"], b["y"] = speed * math.sin(tilt), -speed * math.cos(tilt), pt - br
        b["kf"].append((t, b["x"], b["y"]))

    while bricks and t < CAP:
        live = [b for b in balls if b["dead"] is None]
        for b in live:
            if b["held"]:                                                         # the opening serve
                b["held"] = False
                serve(b, aim(b))
                pad.append((t, b["x"]))
                continue
            b["x"] += b["vx"] * dt
            b["y"] += b["vy"] * dt
            turn = False
            if b["x"] < xl + br and b["vx"] < 0 or b["x"] > xr - br and b["vx"] > 0:
                b["vx"], turn = -b["vx"], True
            if b["y"] < top + br and b["vy"] < 0:
                b["vy"], turn = -b["vy"], True
            c0, r0 = int((b["x"] - g["gx"]) // st), int((b["y"] - g["gy"]) // st)
            for key in ((c0 + i, r0 + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                k = bricks.get(key)
                if not k:
                    continue
                dx, dy = b["x"] - max(k["x"], min(b["x"], k["x"] + cs)), b["y"] - max(k["y"], min(b["y"], k["y"] + cs))
                if dx * dx + dy * dy >= br * br:
                    continue
                if abs(dx) > abs(dy):
                    b["vx"] = math.copysign(abs(b["vx"]), dx)
                else:
                    b["vy"] = math.copysign(abs(b["vy"]), dy if dy else -b["vy"])
                turn = True
                k["hp"] -= 1
                k["hits"].append(t)
                if k["hp"] == 0:
                    del bricks[key]
                    if k["lv"] == 4 and sum(1 for q in balls if q["dead"] is None) < MAX_BALLS:   # a core lets a ball loose
                        tilt = (R() - .5) * 1.2
                        cx, cy = k["x"] + cs / 2, k["y"] + cs / 2
                        balls.append(dict(x=cx, y=cy, vx=speed * math.sin(tilt), vy=speed * math.cos(tilt), kf=[(0, cx, cy), (t, cx, cy)],
                                          born=t, dead=None, missed=False, held=False))
                break
            if b["vy"] > 0 and not b["missed"] and b["y"] >= pt - br:              # down at the paddle: can it get there?
                tilt = aim(b) if bricks else 0.0
                lt, lx = pad[-1]
                reach = g["vmax"] * (t - lt)
                px = max(xl + half, min(xr - half, b["x"] - tilt / MAX_TILT * half * .9))
                px = max(lx - reach, min(lx + reach, px))
                if abs(b["x"] - px) > half:
                    if sum(1 for q in balls if q["dead"] is None and not q["missed"]) > 1:
                        b["missed"] = True                                        # too far: this one gets away
                    else:
                        px = max(xl + half, min(xr - half, b["x"]))               # the last ball is always saved
                if not b["missed"]:
                    pad.append((t, px))
                    serve(b, max(-MAX_TILT, min(MAX_TILT, (b["x"] - px) / (half * .9) * MAX_TILT)))
                    turn = False
            if b["missed"] and b["y"] > g["py"] + 26 * g["ks"]:
                b["dead"], lost = t, lost + 1
                b["kf"].append((t, b["x"], b["y"]))
            elif turn:
                b["kf"].append((t, b["x"], b["y"]))
        t += dt
    for b in balls:
        if b["dead"] is None:
            b["kf"].append((t, b["x"], b["y"]))
    return dict(balls=balls, pad=pad, bricks=done, end=t, cleared=not bricks, lost=lost)


def arcade(dark: bool, w: int = W) -> str:
    slim = w < 600
    h, cs, st, gy, py = (262, 5.4, 6.9, 78, 204) if slim else (350, 13, 17, 84, 286)
    edge = 30 if slim else 50
    ks = max(st / 17, .55)                                # the grid shrinks more than the moving parts do
    g = dict(st=st, cs=cs, gy=gy, py=py, gx=(w - 53 * st + (st - cs)) / 2, xl=edge, xr=w - edge, top=gy - 16 * ks, ks=ks,
             br=4.2 * ks, half=40 * ks, ph=7 * ks, speed=400 * ks, vmax=760 * ks)
    sim = simulate(g)
    end = sim["end"]
    total = end + 1.8
    cores = sum(1 for k in sim["bricks"] if k["lv"] == 4)
    s = stage(dark, h, "ARCADE", "BREAK THE CALENDAR", f"{len(sim['bricks'])} BRICKS", stars=False, glow=(w * .82, 40, w * .38, 230, "glow1"), w=w)
    t, o, R, ramp = s["t"], s["o"], rng(77), s["ramp"]
    for _ in range(round((46 if dark else 22) * max(.5, w / W))):   # drifting starfield
        y0 = R() * h
        o.append(f'<rect x="{n(R() * w)}" y="{n(y0)}" width="1.6" height="1.6" fill="{t["star"]}" opacity="{n(.15 + R() * .4, 2)}"><animate attributeName="y" values="{n(y0)};{n(y0 + h)}" dur="{6 + R() * 7:.1f}s" repeatCount="indefinite"/></rect>')
    # the court: side walls and a ceiling the ball can ride along
    o.append(f'<path d="M{g["xl"]} {py + 10 * ks:.1f}V{g["top"]:.1f}H{g["xr"]}V{py + 10 * ks:.1f}" fill="none" stroke="{t["line"]}" stroke-opacity="{t["la"]}"/>')
    q = max(.8, 1.5 * st / 17)
    o.append(f'<path d="{"".join(f"M{g["gx"] + c * st + cs / 2 - q:.1f} {gy + r * st + cs / 2:.1f}h{2 * q:.1f}" for c, r in QUIET)}" stroke="{t["line"]}" stroke-opacity="{t["la"]}" stroke-width="{2 * q:.1f}"/>')

    rx = n(cs * .2)
    for k in sim["bricks"]:
        x, y, hits, lv = n(k["x"]), n(k["y"]), k["hits"], k["lv"]
        col = ramp[lv]
        dead = hits[-1] if k["hp"] == 0 else None
        body = [(0, 1)]
        for i, ht in enumerate(hits):                               # each hit drains the brick a step
            left = HP[lv] - i - 1
            body += [(ht, body[-1][1]), (ht, n(left / HP[lv] * .75 + .12, 2) if left else 0)]
        mark = ""
        if lv == 3:
            mark = f'<rect x="{n(k["x"] + cs * .3)}" y="{n(k["y"] + cs * .3)}" width="{n(cs * .4)}" height="{n(cs * .4)}" fill="{t["bg0"]}" opacity=".55"/>'
        elif lv == 4:
            cx, cy, d = k["x"] + cs / 2, k["y"] + cs / 2, cs * .27
            mark = f'<path d="M{n(cx)} {n(cy - d)}l{n(d)} {n(d)}l{n(-d)} {n(d)}l{n(-d)} {n(-d)}z" fill="{t["bg0"]}" opacity=".7"/>'
        frame = f'<rect x="{x}" y="{y}" width="{cs}" height="{cs}" rx="{rx}" fill="none" stroke="{col}" stroke-width="{n(max(.6, 1.1 * st / 17))}"/>'
        fill = f'<rect x="{x}" y="{y}" width="{cs}" height="{cs}" rx="{rx}" fill="{col}" opacity="{.5 if lv == 1 else 1}"/>'
        if hits:
            life = smil("opacity", [(0, 1), (dead, 1), (dead, 0)], total) if dead is not None else ""
            o.append(f'<g>{life}{frame}<g>{smil("opacity", body, total)}{fill}{mark}</g></g>')
            flash = [(0, 0)]
            for ht in hits:
                flash += [(ht, 0), (ht, .9), (ht + .16, 0)]
            o.append(f'<rect x="{x}" y="{y}" width="{cs}" height="{cs}" rx="{rx}" fill="#ffffff" opacity="0">{smil("opacity", flash, total)}</rect>')
        else:                                                       # only if the round hit the time cap
            o.append(f'<g>{frame}{fill}{mark}</g>')
        if dead is not None:
            cx, cy = n(k["x"] + cs / 2), n(k["y"] + cs / 2)
            o.append(f'<circle cx="{cx}" cy="{cy}" r="2" fill="none" stroke="{col}" stroke-width="{n(1.6 * ks)}" opacity="0">{smil("opacity", [(0, 0), (dead, 0), (dead, 1), (dead + .45, 0)], total)}'
                     f'{smil("r", [(0, 2), (dead, 2), (dead + .45, n((13 + lv * 4) * ks))], total)}</circle>')

    # the paddle goes where the next ball will land, then waits for it
    pad, pk = sim["pad"], []
    for (t0, x0), (t1, x1) in zip(pad, pad[1:]):
        d = t1 - t0
        pk += [(t0, x0)] + ([(t0 + .12 * d, x0), (t0 + .78 * d, x1)] if d > .22 else [])
    pk += [pad[-1], (end + .4, pad[-1][1]), (total - .05, w / 2)]
    half, ph = g["half"], g["ph"]
    bar = cham(-half, -ph / 2, 2 * half, ph, ph * .45)
    o.append(f'<g>{smil("transform", [(tt, f"{n(x)} {py}") for tt, x in pk], total)}<path d="{bar}" fill="{t["cyan"]}" opacity=".3" filter="url(#soft)"/>'
             f'<path d="{bar}" fill="{t["bg0"]}" stroke="{t["cyan"]}" stroke-width="{n(1.5 * ks)}" stroke-linejoin="round"/>'
             f'<rect x="{n(-half * .34)}" y="{n(-ph * .14)}" width="{n(half * .68)}" height="{n(ph * .28)}" fill="{t["cyan"]}"/></g>')

    br = g["br"]
    for b in sim["balls"]:
        gone = b["dead"] if b["dead"] is not None else end + .1
        path = smil("transform", [(tt, f"{n(x)} {n(y)}") for tt, x, y in b["kf"]], total)
        seen = [(0, 0 if b["born"] else 1)] + ([(b["born"], 0), (b["born"], 1)] if b["born"] else []) + [(gone, 1), (gone + .25, 0), (total - .2, 0), (total, 0 if b["born"] else 1)]
        vis = smil("opacity", seen, total)
        lag = lambda a, sec: a.replace(" dur=", f' begin="{sec}s" dur=')      # the same flight, a moment later = a tail
        hide = 'transform="translate(-99 -99)" opacity="0"'
        o.append(f'<g {hide}>{lag(path, .07)}{lag(vis, .07)}<circle r="{n(br * .55)}" fill="{t["cyan"]}" opacity=".3"/></g>'
                 f'<g {hide}>{lag(path, .035)}{lag(vis, .035)}<circle r="{n(br * .78)}" fill="{t["cyan"]}" opacity=".45"/></g>'
                 f'<g>{path}{vis}<circle r="{n(br * 1.5)}" fill="{t["cyan"]}" opacity=".35" filter="url(#soft)"/>'
                 f'<circle r="{n(br)}" fill="{t["ink"] if dark else t["bg0"]}" stroke="{t["cyan"]}" stroke-width="{n(1.4 * ks)}"/></g>')

    # ---- HUD: the score bar fills as bricks break (each one is worth that day's contributions)
    f4, f6, f7 = font("Medium"), font("Semibold"), font("Bold")
    hy = h - (31 if slim else 36)
    note = f"CLEARS IN {end:.0f}S" if sim["cleared"] else f"{CAP:.0f}S ROUND"
    legend = f"{cores} {'CORE' if cores == 1 else 'CORES'} = +1 BALL EACH"
    side = 0 if slim else f4.width(note, 9.2, 1.6) + f4.width(legend, 9.2, 1.6) + 62
    order = sorted((k for k in sim["bricks"] if k["hp"] == 0), key=lambda k: k["hits"][-1])
    bx0 = edge + f6.width("SCORE", 9.4, 2) + 12
    bx1 = w - edge - f7.width(f"{TOTAL:,}", 15 if slim else 17) - 12 - side
    kf, acc = [(0, 0)], 0
    for k in order:
        acc += k["n"]
        kf += [(k["hits"][-1], kf[-1][1]), (k["hits"][-1] + .12, round((bx1 - bx0) * acc / max(1, TOTAL), 1))]
    o.append(f6.text("SCORE", 9.4, edge, hy + 3.4, t["mu"], "start", 2)
             + f'<rect x="{bx0:.1f}" y="{hy - 3}" width="{bx1 - bx0:.1f}" height="6" rx="3" fill="{t["track"]}" fill-opacity="{t["ta"]}"/>'
             f'<rect x="{bx0:.1f}" y="{hy - 3}" width="0" height="6" rx="3" fill="{t["cyan"]}">{smil("width", kf, total)}</rect>'
             + "".join(f'<rect x="{bx0 + (bx1 - bx0) * q / 4 - .5:.1f}" y="{hy - 3}" width="1" height="6" fill="{t["bg0"]}" opacity=".6"/>' for q in (1, 2, 3)))
    o.append(f7.text(f"{TOTAL:,}", 15 if slim else 17, bx1 + 10, hy + 5.6, t["ink"], "start", .2))
    if not slim:
        o.append(f4.text(note, 9.2, w - edge, hy + 3.4, t["mu"], "end", 1.6))
        lx = w - edge - f4.width(note, 9.2, 1.6) - 22
        o.append(f'<rect x="{lx + 8:.1f}" y="{hy - 4}" width="1" height="8" fill="{t["line"]}" opacity="{t["la"]}"/>' + f4.text(legend, 9.2, lx - 4, hy + 3.4, t["mu"], "end", 1.6))
        ix = lx - 4 - f4.width(legend, 9.2, 1.6) - 17                # a tiny core brick in front of the legend
        o.append(f'<rect x="{ix:.1f}" y="{hy - 4.5}" width="9" height="9" rx="1.8" fill="{ramp[4]}"/><path d="M{ix + 4.5:.1f} {hy - 2.4}l2.4 2.4l-2.4 2.4l-2.4 -2.4z" fill="{t["bg0"]}" opacity=".7"/>')
    # the round ends with a banner, then starts over
    lab = "CALENDAR CLEAR" if sim["cleared"] else "TIME UP"
    lw = f7.width(lab, 16 if slim else 22, 5)
    by = gy + 3 * st
    o.append(f'<g opacity="0">{smil("opacity", [(0, 0), (end + .1, 0), (end + .4, 1), (total - .3, 1), (total, 0)], total)}'
             f'<rect x="{w / 2 - lw / 2 - 26:.1f}" y="{by - (17 if slim else 22):.1f}" width="{lw + 52:.1f}" height="{34 if slim else 44}" fill="{t["bg0"]}" fill-opacity=".85" stroke="{t["gold"]}"/>'
             + f7.text(lab, 16 if slim else 22, w / 2, by + (6 if slim else 8), t["gold"], "middle", 5) + "</g>")
    return finish(s)
