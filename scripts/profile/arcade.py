"""ARCADE - a self-playing brick breaker: every contribution day is a brick, and the busiest days fight back.

GitHub READMEs cannot run scripts, so the whole round is simulated here (real bounces, a paddle that has to
get there in time, balls that can be lost) and baked into SMIL keyframes.

Rules: a day's level sets how many hits its brick takes; the top-level days are cores that release an extra
ball when they break; a brick is worth that day's contributions.
"""
from __future__ import annotations

import math

import ui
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
    c0 = g.get("c0", 0)                                                           # first week-column that is drawn
    bricks = {(c - c0, r): dict(c=c - c0, r=r, lv=lv, n=cnt, hp=HP[lv], hits=[], x=g["gx"] + (c - c0) * st, y=g["gy"] + r * st)
              for c, r, lv, cnt in ACTIVE if c >= c0}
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
            if b["missed"] and b["y"] > g["py"] + 16 * g["ks"]:
                b["dead"], lost = t, lost + 1
                b["kf"].append((t, b["x"], b["y"]))
            elif turn:
                b["kf"].append((t, b["x"], b["y"]))
        t += dt
    for b in balls:
        if b["dead"] is None:
            b["kf"].append((t, b["x"], b["y"]))
    return dict(balls=balls, pad=pad, bricks=done, end=t, cleared=not bricks, lost=lost)


def court(w: int) -> dict:
    """Geometry shared by the simulation and the drawing: the walls, and a brick grid that always fits between them.

    Narrow cards show only the most recent weeks (never fewer than hold every live brick), so a brick stays a brick.
    """
    slim = w < 600
    pad = ui.pad_of(w)
    h = 275 if slim else 350
    safe = ui.safe_bottom(h, w)
    cols = len(CAL)
    need = max(26, cols - min((c for c, *_ in ACTIVE), default=cols))            # weeks that still hold something to break
    room, st_max, k = w - 2 * pad - 8, (12 if slim else 17), 4 / 17               # k = gap between bricks, as a share of the pitch
    shown = min(cols, max(need, int(room / st_max + k))) if slim else cols
    st = min(st_max, room / (shown - k))
    cs = st * (1 - k)
    ks = max(st / 17, .55)                                                        # the grid shrinks more than the moving parts do
    hy = safe - 6                                                                 # HUD mid-line: its 16px numeral ends on the safe line
    py = hy - 16 - 10 * ks - (4 if slim else 6)
    return dict(slim=slim, pad=pad, h=h, safe=safe, hy=hy, c0=cols - shown, shown=shown, st=st, cs=cs, gy=ui.TOP, py=py, ks=ks,
                gx=pad + (w - 2 * pad - (shown * st - (st - cs))) / 2, xl=pad, xr=w - pad, top=ui.TOP - 14 * ks,
                br=4.2 * ks, half=40 * ks, ph=7 * ks, speed=400 * ks, vmax=760 * ks)


def arcade(dark: bool, w: int = W) -> str:
    g = court(w)
    slim, h, cs, st, gy, py, ks, edge, hy = g["slim"], g["h"], g["cs"], g["st"], g["gy"], g["py"], g["ks"], g["pad"], g["hy"]
    sim = simulate(g)
    end = sim["end"]
    total = end + 1.8
    cores = sum(1 for k in sim["bricks"] if k["lv"] == 4)
    glow = (w * .78, 24, w * .62, 250, "glow1") if slim else (w * .8, 20, w * .5, 300, "glow1")
    s = stage(dark, h, "ARCADE", "BREAK THE CALENDAR", f"{len(sim['bricks'])} BRICKS", stars=False, glow=glow, w=w)
    t, o, R, ramp = s["t"], s["o"], rng(77), s["ramp"]
    for _ in range(round((40 if dark else 16) * max(.5, w / W))):   # drifting starfield
        y0, x0 = R() * h, R() * w
        a = (.12 + R() * .36) if dark else (.14 + R() * .16)
        o.append(f'<rect x="{n(x0)}" y="{n(y0)}" width="1.4" height="1.4" fill="{t["star"]}" opacity="{n(a, 2)}"><animate attributeName="y" values="{n(y0)};{n(y0 + h)}" dur="{6 + R() * 7:.1f}s" repeatCount="indefinite"/></rect>')
    # the court: side walls that fade out toward the header (the ceiling is there, but the header rule already draws it)
    yb = py + 10 * ks
    wc, wa = (t["line"], t["la"] * 1.25) if dark else (t["edge"], 1)
    s["defs"].append(f'<linearGradient id="wall" gradientUnits="userSpaceOnUse" x1="0" y1="{n(g["top"])}" x2="0" y2="{n(yb)}"><stop offset="0" stop-color="{wc}" stop-opacity="0"/>'
                     f'<stop offset=".45" stop-color="{wc}" stop-opacity="{n(wa, 2)}"/><stop offset="1" stop-color="{wc}" stop-opacity="{n(wa, 2)}"/></linearGradient>')
    o.append(f'<rect x="{g["xl"] - .5}" y="{n(g["top"])}" width="1" height="{n(yb - g["top"])}" fill="url(#wall)"/>'
             f'<rect x="{g["xr"] - .5}" y="{n(g["top"])}" width="1" height="{n(yb - g["top"])}" fill="url(#wall)"/>'
             f'<path d="M{g["xl"] - .5} {n(yb)}h5M{g["xr"] + .5} {n(yb)}h-5" stroke="{wc}" stroke-opacity="{n(wa, 2)}"/>')
    q = 2 if st >= 14 else 1.6                                      # quiet days: a faint diamond where a brick could have been
    qa = .5 if dark else .6
    dia = lambda cx, cy: f"M{n(cx)} {n(cy - q)}l{q} {q}l-{q} {q}l-{q} -{q}z"
    o.append(f'<path d="{"".join(dia(g["gx"] + (c - g["c0"]) * st + cs / 2, gy + r * st + cs / 2) for c, r in QUIET if c >= g["c0"])}" '
             f'fill="{t["mu2"]}" opacity="{qa}"/>')

    rx = n(cs * .2)
    glyph = cs >= 10                                                # smaller than that, colour alone tells the levels apart
    sw = n(max(.8, 1.1 * st / 17))
    for k in sim["bricks"]:
        x, y, hits, lv = n(k["x"]), n(k["y"]), k["hits"], k["lv"]
        col = ramp[lv]
        dead = hits[-1] if k["hp"] == 0 else None
        body = [(0, 1)]
        for i, ht in enumerate(hits):                               # each hit drains the brick a step
            left = HP[lv] - i - 1
            body += [(ht, body[-1][1]), (ht, n(left / HP[lv] * .75 + .12, 2) if left else 0)]
        mark = ""
        if glyph and lv == 3:
            mark = f'<rect x="{n(k["x"] + cs * .3)}" y="{n(k["y"] + cs * .3)}" width="{n(cs * .4)}" height="{n(cs * .4)}" fill="{t["bg0"]}" opacity="{.55 if dark else .8}"/>'
        elif glyph and lv == 4:
            cx, cy, d = k["x"] + cs / 2, k["y"] + cs / 2, cs * .27
            mark = f'<path d="M{n(cx)} {n(cy - d)}l{n(d)} {n(d)}l{n(-d)} {n(d)}l{n(-d)} {n(-d)}z" fill="{t["bg0"]}" opacity="{.7 if dark else .9}"/>'
        frame = f'<rect x="{x}" y="{y}" width="{n(cs)}" height="{n(cs)}" rx="{rx}" fill="none" stroke="{col}" stroke-width="{sw}"/>'
        fill = f'<rect x="{x}" y="{y}" width="{n(cs)}" height="{n(cs)}" rx="{rx}" fill="{col}" opacity="{(.55 if dark else .5) if lv == 1 else 1}"/>'
        if hits:
            life = smil("opacity", [(0, 1), (dead, 1), (dead, 0)], total) if dead is not None else ""
            o.append(f'<g>{life}{frame}<g>{smil("opacity", body, total)}{fill}{mark}</g></g>')
            flash = [(0, 0)]
            for ht in hits:
                flash += [(ht, 0), (ht, .9), (ht + .16, 0)]
            o.append(f'<rect x="{x}" y="{y}" width="{n(cs)}" height="{n(cs)}" rx="{rx}" fill="#ffffff" opacity="0">{smil("opacity", flash, total)}</rect>')
        else:                                                       # only if the round hit the time cap
            o.append(f'<g>{frame}{fill}{mark}</g>')
        if dead is not None:                                        # a broken brick leaves the same diamond: the cleared board is one even grid
            o.append(f'<path d="{dia(k["x"] + cs / 2, k["y"] + cs / 2)}" fill="{t["mu2"]}" opacity="0">{smil("opacity", [(0, 0), (dead, 0), (dead + .35, qa)], total)}</path>')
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
    bar = cham(*(round(v, 1) for v in (-half, -ph / 2, 2 * half, ph, ph * .45)))
    under = (f'<path d="{bar}" fill="{t["cyan"]}" opacity=".3" filter="url(#soft3)"/>' if dark
             else f'<path d="{bar}" transform="translate(0 1.5)" fill="{t["shade"]}" opacity=".1"/>')
    o.append(f'<g>{smil("transform", [(tt, f"{n(x)} {n(py)}") for tt, x in pk], total)}{under}'
             f'<path d="{bar}" fill="{t["bg0"] if dark else "#ffffff"}" stroke="{t["cyan"]}" stroke-width="{n(1.5 * ks)}" stroke-linejoin="round"/>'
             f'<rect x="{n(-half * .34)}" y="{n(-ph * .14)}" width="{n(half * .68)}" height="{n(ph * .28)}" fill="{t["cyan"]}"/></g>')

    br = g["br"]
    for b in sim["balls"]:
        gone = b["dead"] if b["dead"] is not None else end + .1
        path = smil("transform", [(tt, f"{n(x)} {n(y)}") for tt, x, y in b["kf"]], total)
        seen = [(0, 0 if b["born"] else 1)] + ([(b["born"], 0), (b["born"], 1)] if b["born"] else []) + [(gone, 1), (gone + .25, 0), (total - .2, 0), (total, 0 if b["born"] else 1)]
        vis = smil("opacity", seen, total)
        lag = lambda a, sec: a.replace(" dur=", f' begin="{sec}s" dur=')      # the same flight, a moment later = a tail
        hide = 'transform="translate(-99 -99)" opacity="0"'
        core = (f'<circle r="{n(br * 1.5)}" fill="{t["cyan"]}" opacity=".45" filter="url(#soft3)"/><circle r="{n(br)}" fill="{t["ink"]}" stroke="{t["cyan"]}" stroke-width="{n(1.4 * ks)}"/>' if dark
                else f'<circle r="{n(br + .5)}" fill="{t["cyan"]}" stroke="#ffffff"/>')
        o.append(f'<g {hide}>{lag(path, .07)}{lag(vis, .07)}<circle r="{n(br * .55)}" fill="{t["cyan"]}" opacity="{.3 if dark else .25}"/></g>'
                 f'<g {hide}>{lag(path, .035)}{lag(vis, .035)}<circle r="{n(br * .78)}" fill="{t["cyan"]}" opacity="{.45 if dark else .5}"/></g>'
                 f'<g>{path}{vis}{core}</g>')

    # ---- HUD: the score gauge fills as bricks break (each one is worth that day's contributions)
    f6, f7 = font("Demibold"), font("Bold")
    M, LM = ui.MICRO, ui.LS_MICRO
    score = f"{TOTAL:,}"
    vw = f7.width(score, ui.NUM_S)
    note = [("CLEARS IN", "Medium", M, t["mu"], LM), (f"{end:.0f}S", "Demibold", M, t["ink"], LM)] if sim["cleared"] else [(f"{CAP:.0f}S", "Demibold", M, t["ink"], LM), ("ROUND", "Medium", M, t["mu"], LM)]
    legend = [(str(cores), "Demibold", M, t["ink"], LM), (f"{'CORE' if cores == 1 else 'CORES'} = +1 BALL EACH", "Medium", M, t["mu"], LM)]
    nw, lw_ = ui.run(0, 0, note, gap=4)[1], ui.run(0, 0, legend, gap=4)[1]
    side = 0 if slim else 22 + 9 + 7 + lw_ + 25 + nw           # gap, core icon, legend, separator, note
    order = sorted((k for k in sim["bricks"] if k["hp"] == 0), key=lambda k: k["hits"][-1])
    bx0 = edge + f6.width("SCORE", ui.CAP, 1.8) + 12
    bx1 = w - edge - vw - 12 - side
    span, low = bx1 - bx0, 6                                    # the gauge never reads as dead: 6px of fill even at zero
    kf, acc = [(0, low)], 0
    for k in order:
        acc += k["n"]
        kf += [(k["hits"][-1], kf[-1][1]), (k["hits"][-1] + .12, round(low + (span - low) * acc / max(1, TOTAL), 1))]
    head = next((tt for tt, v in kf if v >= 12), total)           # the gold head only appears once there is fill to lead
    o.append(f6.text("SCORE", ui.CAP, edge, ui.mid(hy, ui.CAP), t["mu"], "start", 1.8)
             + f'<rect x="{bx0:.1f}" y="{hy - 2}" width="{span:.1f}" height="4" rx="1.5" fill="{t["track"]}" fill-opacity="{t["ta"]}"/>'
             + "".join(f'<rect x="{bx0 + span * i / 5 - .5:.1f}" y="{hy - 5}" width="1" height="10" fill="{t["mu2"]}" opacity="{.7 if dark else .9}"/>' for i in (1, 2, 3, 4))
             + f'<rect x="{bx0:.1f}" y="{hy - 2}" width="{low}" height="4" rx="1.5" fill="{t["cyan"]}">{smil("width", kf, total)}</rect>'
             f'<rect x="{bx0 + low - 3:.1f}" y="{hy - 4}" width="3" height="8" rx="1" fill="{t["gold"]}" opacity="0">{smil("x", [(tt, round(bx0 + v - 3, 1)) for tt, v in kf], total)}'
             f'{smil("opacity", [(0, 0), (head, 0), (head + .12, 1)], total)}</rect>')
    o.append(f7.text(score, ui.NUM_S, bx1 + 12, ui.mid(hy, ui.NUM_S), t["ink"], "start", 0))
    if not slim:
        by = ui.mid(hy, M)
        o.append(ui.run(w - edge, by, note, "end", 4)[0])
        sx = w - edge - nw - 12.5
        lx = sx - 12.5 - lw_
        o.append(f'<rect x="{sx - .5:.1f}" y="{hy - 5}" width="1" height="10" fill="{t["mu2"]}"/>' + ui.run(lx, by, legend, gap=4)[0])
        ix = lx - 16                                                # a tiny core brick in front of the legend
        o.append(f'<rect x="{ix:.1f}" y="{hy - 4.5}" width="9" height="9" rx="1.8" fill="{ramp[4]}"/><path d="M{ix + 4.5:.1f} {hy - 2.4}l2.4 2.4l-2.4 2.4l-2.4 -2.4z" fill="{t["bg0"]}" opacity="{.7 if dark else .9}"/>')
    # the round ends with a banner, then starts over
    lab = "CALENDAR CLEAR" if sim["cleared"] else "TIME UP"
    bs = 16 if slim else 22
    lw = f7.width(lab, bs, 5 if not slim else 4)
    bh, bm = (34 if slim else 44), gy + 3.5 * st - (st - cs) / 2
    o.append(f'<g opacity="0">{smil("opacity", [(0, 0), (end + .1, 0), (end + .4, 1), (total - .3, 1), (total, 0)], total)}'
             f'<path d="{cham(round(w / 2 - lw / 2 - 26, 1), round(bm - bh / 2, 1), round(lw + 52, 1), bh, 8, tr=False, bl=False)}" fill="{t["card"]}" fill-opacity=".92" stroke="{t["gold"] if dark else t["gold2"]}"/>'
             + f7.text(lab, bs, w / 2, ui.mid(bm, bs), t["goldT"], "middle", 5 if not slim else 4) + "</g>")
    return finish(s)
