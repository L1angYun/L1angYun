"""Two showpieces: GALAXY (365 stars on slowly turning spiral arms) and RIDGES (one breathing line per week)."""
from __future__ import annotations

import datetime as dt
import math

import terrain
import ui
from common import ACTIVE_DAYS, CAL, CMAX, DAYS, PEAK_DAY, STATS, TOTAL, curve, fit, font, level, mix, rng
from ui import W, cham, finish, stage


def _hit(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def galaxy(dark: bool, w: int = W) -> str:
    slim = w < 600
    h = 430 if slim else 440
    s = stage(dark, h, "GALAXY", "365 STARS, ONE PER DAY", f"{ACTIVE_DAYS} LIT", w=w)
    t, o, R = s["t"], s["o"], rng(42)
    pad, safe = s["pad"], s["safe"]
    f4, f6, f7 = font("Medium"), font("Demibold"), font("Bold")
    cx, cy, rmax, arms = (w / 2, 196, 200, 3) if slim else (round(w * .56), 232, 386, 3)
    size = (lambda c: 2.6 + 3.4 * math.sqrt(c / CMAX)) if slim else (lambda c: 2.2 + 5.4 * math.sqrt(c / CMAX))

    # ---- the hero block and the size legend come first: everything else keeps out of their boxes
    num, NUM = f"{TOTAL:,}", (40 if slim else 48)
    line2, s2 = fit(f4, "TODAY AT THE CORE, A YEAR AGO ON THE RIM", 9.8, w - 2 * pad, ui.LS_MICRO)
    low = safe if slim else safe - 4                       # the lowest baseline (desktop: the biggest legend star hangs 4px under it)
    head_y = low - 15 if slim else low
    num_y = head_y - (.45 * NUM + ui.HEAD * .55)
    nw, hw = f7.width(num, NUM, -1), f6.width("CONTRIBUTIONS", ui.HEAD, 1.8)
    hero = [f7.text(num, NUM, pad - 2, num_y, t["ink"], "start", -1), f6.text("CONTRIBUTIONS", ui.HEAD, pad, head_y, t["ink"], "start", 1.8)]
    if slim:
        hero.append(f4.text(line2, s2, pad, low, t["mu"], "start", ui.LS_MICRO))
        keep = [(pad - 8, num_y - NUM * .78, pad + max(nw, hw) + 10, head_y + 5), (pad - 8, low - 12, pad + f4.width(line2, s2, ui.LS_MICRO) + 8, low + 5)]
    else:
        line2, s2 = fit(f4, line2, 9.8, w - 2 * pad - hw - 10 - 230, ui.LS_MICRO)
        hero.append(f4.text(line2, s2, pad + hw + 10, low, t["mu"], "start", ui.LS_MICRO))
        keep = [(pad - 8, num_y - NUM * .78, pad + nw + 12, num_y + 6), (pad - 8, low - 12, pad + hw + 10 + f4.width(line2, s2, ui.LS_MICRO) + 8, low + 5)]

    def star(x: float, y: float, rr: float, col: str, extra: str = "") -> str:
        if dark:
            return f'<circle {extra}cx="{x:.1f}" cy="{y:.1f}" r="{rr:.1f}" fill="{col}"/><circle cx="{x:.1f}" cy="{y:.1f}" r="{rr * .42:.1f}" fill="#ffffff" opacity=".85"/>'
        return f'<circle {extra}cx="{x:.1f}" cy="{y:.1f}" r="{rr:.1f}" fill="{col}" stroke="#ffffff"/>'      # light: solid, with a white rim

    s["style"] += ".tk{animation:tk 4s ease-in-out infinite}@keyframes tk{50%{opacity:.6}}"      # light twinkle: a dip, never a ghost disc
    tone = lambda c: s["ramp"][level(c) if dark else max(2, level(c))]      # light: no pale tint on a pale card, size tells the rest

    # legend: how big a star is for how busy a day -- PER DAY, then dot + number pairs, right-aligned
    vals = sorted({1, 10, CMAX} if CMAX > 10 else {1, CMAX})
    leg_y = low if not slim else num_y
    lw_ = f4.width("PER DAY", ui.MICRO, ui.LS_MICRO) + sum(14 + 2 * size(v) + 6 + f4.width(str(v), ui.MICRO, .4) for v in vals)
    lbox = (w - pad - lw_ - 8, leg_y - 14, w - pad + 4, leg_y + 8)
    legend = []
    if not any(_hit(lbox, k) for k in keep):
        x = w - pad - lw_
        legend.append(f4.text("PER DAY", ui.MICRO, x, leg_y, t["mu"], "start", ui.LS_MICRO))
        x += f4.width("PER DAY", ui.MICRO, ui.LS_MICRO)
        for v in vals:
            rr = size(v)
            legend.append(star(x + 14 + rr, leg_y - 3.4, rr, tone(v)) + f4.text(str(v), ui.MICRO, x + 14 + 2 * rr + 6, leg_y, t["mu"], "start", .4))
            x += 14 + 2 * rr + 6 + f4.width(str(v), ui.MICRO, .4)
        keep.append(lbox)

    # ---- everything that turns is seen through one static mask: it fades out radially (no straight haze edge)
    # and is knocked out softly behind the header, the hero block and the legend
    mr = w * (.75 if slim else .62)
    s["defs"].append(f'<radialGradient id="gm" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{mr:.0f}"><stop offset="0" stop-color="#fff"/><stop offset=".55" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
                     f'<filter id="mb" filterUnits="userSpaceOnUse" x="-40" y="-40" width="{w + 80}" height="{h + 80}"><feGaussianBlur stdDeviation="16"/></filter>'
                     f'<mask id="gk" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}"><rect width="{w}" height="{h}" fill="url(#gm)"/><g filter="url(#mb)" fill="#000">'
                     f'<rect x="-40" y="-40" width="{w + 80}" height="{40 + 58}"/>' + "".join(f'<rect x="{a:.0f}" y="{b:.0f}" width="{c - a:.0f}" height="{d - b:.0f}"/>' for a, b, c, d in keep) + '</g></mask>'
                     # the points of light (dust, stars) get a crisp pass on top, so none drifts into the header strip or the static text
                     f'<mask id="gp" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}"><rect width="{w}" height="{h}" fill="#fff" mask="url(#gk)"/><g filter="url(#mc)" fill="#000"><rect x="-40" y="-40" width="{w + 80}" height="{40 + 66}"/>' + "".join(f'<rect x="{a - 10:.0f}" y="{b - 4:.0f}" width="{c - a + 22:.0f}" height="{d - b + 8:.0f}"/>' for a, b, c, d in keep) + '</g></mask>'
                     f'<filter id="mc" filterUnits="userSpaceOnUse" x="-40" y="-40" width="{w + 80}" height="{h + 80}"><feGaussianBlur stdDeviation="3"/></filter>')
    if not dark:                                           # light: the wash is a round glow that dies before the header and the card edges
        hrx, hry = w * (.52 if slim else .45), cy - 62
        s["defs"].append('<radialGradient id="hg"><stop offset="0" stop-color="#fff"/><stop offset=".4" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
                         f'<mask id="hk" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}"><ellipse cx="{cx}" cy="{cy}" rx="{hrx:.0f}" ry="{hry:.0f}" fill="url(#hg)"/></mask>')
    D = rmax + 160
    s["defs"].append(f'<filter id="hz" filterUnits="userSpaceOnUse" x="{-D}" y="{-D}" width="{2 * D}" height="{2 * D}"><feGaussianBlur stdDeviation="{22 if slim else 30}"/></filter>')
    if dark:
        s["defs"].append(f'<radialGradient id="core"><stop offset="0" stop-color="#ffffff" stop-opacity=".95"/><stop offset=".18" stop-color="{t["gold"]}" stop-opacity=".7"/>'
                         f'<stop offset=".55" stop-color="{t["cyan"]}" stop-opacity=".18"/><stop offset="1" stop-color="{t["cyan"]}" stop-opacity="0"/></radialGradient>')
    else:
        s["defs"].append('<radialGradient id="core"><stop offset="0" stop-color="#ffffff" stop-opacity=".95"/><stop offset=".16" stop-color="#ffcf6e" stop-opacity=".8"/>'
                         '<stop offset=".5" stop-color="#ffd98a" stop-opacity=".27"/><stop offset="1" stop-color="#ffd98a" stop-opacity="0"/></radialGradient>')
    spot = lambda arm, f, da=0.0, dr=0.0: ((arm % arms) * 2 * math.pi / arms + f * 1.75 * 2 * math.pi + da, rmax * f ** .78 + dr)
    back: list[str] = []                                 # dust + empty days: turns behind the ring labels
    spin: list[str] = []                                 # lit stars and their names: turns in front of them
    haze = []
    for a in range(arms):                                # soft haze along each arm
        pts = [(rad * math.cos(ang), rad * math.sin(ang)) for ang, rad in (spot(a, k / 59, 0, 18) for k in range(60))]
        col, op = ((t["cyan"] if a % 2 else t["gold"]), .11) if dark else ("#bfe3fa", .6)
        haze.append(f'<path d="{curve(pts)}" fill="none" stroke="{col}" stroke-width="{30 if slim else 46}" stroke-linecap="round" opacity="{op}"/>')
    haze_g = f'<g filter="url(#hz)">{"".join(haze)}</g>'
    dust = [[] for _ in range(arms)]
    for _ in range(200 if slim else 360):
        f, arm = R() ** .8, int(R() * arms) % arms
        ang, rad = spot(arm, f, (R() - .5) * (.9 - .5 * f), 14 + (R() - .5) * 34)
        op = .10 + R() * (.25 if dark else .15)
        dust[arm].append(f'<circle cx="{rad * math.cos(ang):.1f}" cy="{rad * math.sin(ang):.1f}" r="{.4 + R() * .5:.1f}" opacity="{op:.2f}"/>')
    for a in range(arms):
        back.append(f'<g fill="{"#ffffff" if dark else (t["cyan"] if a % 2 else t["gold"])}">{"".join(dust[a])}</g>')
    glow, stars, here, pos = [], [], (0.0, 0.0), {}
    for i, (d, c) in enumerate(DAYS):
        ang, rad = spot(i, 1 - i / 364, (R() - .5) * .16, 30 + (R() - .5) * 10)     # today at the core, a year ago on the rim
        x, y = rad * math.cos(ang), rad * math.sin(ang)
        here = (x, y)
        pos[d] = (x, y)
        if not c:
            back.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.1" fill="{t["mu2"] if dark else mix(t["cyan"], t["bg0"], .5)}"/>')
            continue
        col, rr = tone(c), size(c)
        if dark:
            glow.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rr * 2.1:.1f}" fill="{col}" opacity=".34"/>')
        tw = f'class="{"tw" if dark else "tk"}" style="animation-delay:-{R() * 4:.1f}s" ' if i % 4 == 0 else ""
        stars.append(star(x, y, rr, col, tw))

    TURN = lambda a, b: f'<animateTransform attributeName="transform" type="rotate" from="{a}" to="{b}" dur="150s" repeatCount="indefinite"/>'

    def orbit(x: float, y: float, ring: float, a: float, b: float, inner: str, stroke: str) -> str:
        """A level label that always sits on the outward side of its star while the galaxy turns: its centre rides an
        ellipse (a wide, b tall) round the star, so the box clears the star at the sides as well as above and below."""
        th = math.atan2(y, x)
        ux, uy = math.cos(th), math.sin(th)
        return (f'<path d="M{x + ux * ring:.1f} {y + uy * ring:.1f}L{x + ux * b:.1f} {y + uy * b:.1f}" stroke="{stroke}" stroke-width="1.2"/>'
                f'<g transform="translate({x + ux * (a + b) / 2:.1f} {y + uy * (a + b) / 2:.1f})"><g>{TURN(0, -720)}'
                f'<g transform="translate({ux * (a - b) / 2:.1f} {-uy * (a - b) / 2:.1f})"><g>{TURN(0, 360)}{inner}</g></g></g></g>')

    def sweep(x: float, y: float, a: float, b: float, hw_: float, hh: float) -> list:
        """The label's box at 24 moments of one turn, relative to the core."""
        th, rho, out = math.atan2(y, x), math.hypot(x, y), []
        for k in range(24):
            q = th + k * math.pi / 12
            px, py = (rho + 0) * math.cos(q) + a * math.cos(q), rho * math.sin(q) + b * math.sin(q)
            out.append((px - hw_, py - hh, px + hw_, py + hh))
        return out

    room = min(cx - pad - 4, w - pad - 4 - cx)               # a label turns with its star, so it must fit all the way round;
    vroom = min(cy - 72, h - 16 - cy)                        # one that cannot (a star far out on the rim) goes unnamed
    gline = t["gold"] if dark else t["gold2"]
    lines, labels, taken = [], [], []
    if PEAK_DAY[1] and PEAK_DAY[0] in pos:                     # the brightest star gets a name: chamfered tag (as on SKYLINE)
        bx, by = pos[PEAK_DAY[0]]
        ring, rho = size(CMAX) + 5, math.hypot(*pos[PEAK_DAY[0]])
        date = PEAK_DAY[0].strftime("%b %d").upper()
        cands = [((date, "·", str(PEAK_DAY[1])), 10, 10), ((date, "·", str(PEAK_DAY[1])), ui.MICRO, 7), ((str(PEAK_DAY[1]),), 10, 9)]
        mk = lambda c_: ui.run(0, 0, [(p_, "Demibold", c_[1], t["ink"], 1.2 if len(p_) > 2 else .4) for p_ in c_[0]])
        cand = next((c_ for c_ in cands if rho + ring + 12 + mk(c_)[1] + 2 * c_[2] <= room), None)
        lines.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{ring:.1f}" fill="none" stroke="{gline}" stroke-width="1.2" stroke-dasharray="3 3"/>')
        if cand and rho + ring + 32 <= vroom:
            body, bw = mk(cand)
            bw += 2 * cand[2]
            a_, b_ = ring + 12 + bw / 2, ring + 12 + 10
            labels.append(orbit(bx, by, ring, a_, b_, f'<path d="{cham(round(-bw / 2, 1), -10, round(bw, 1), 20, 5, tr=False, bl=False)}" fill="{t["card"]}" fill-opacity=".92" stroke="{gline}"/>'
                                                      f'<g transform="translate({-bw / 2 + cand[2]:.1f} {ui.mid(0, cand[1]):.1f})">{body}</g>', gline))
            taken = sweep(bx, by, a_, b_, bw / 2 + 4, 14)

    # the longest streak, joined up into a constellation
    try:
        a, b = (dt.date.fromisoformat(x) for x in STATS["longest_range"])
        run = [pos[a + dt.timedelta(days=k)] for k in range((b - a).days + 1) if a + dt.timedelta(days=k) in pos]
    except Exception:  # noqa: BLE001
        run = []
    if len(run) >= 3:
        # consecutive days sit on different arms, so join each arm's stars: three strands of one constellation
        for arm in range(arms):
            pts = run[arm::arms]
            if len(pts) >= 2:
                lines.append(f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in pts)}" fill="none" stroke="{gline}" stroke-opacity=".8" stroke-width="1" stroke-dasharray="1 3" stroke-linecap="round"/>')
        mx, my_ = max(run, key=lambda q: q[0] ** 2 + q[1] ** 2)
        n_, ring, rho = STATS["longest_streak"], size(CMAX) * .6 + 3, math.hypot(mx, my_)
        for lab in (f"LONGEST STREAK · {n_}D", f"STREAK · {n_}D", f"{n_}D"):      # the longest wording that fits and stays clear of the peak tag
            lw2 = f6.width(lab, ui.MICRO, 1.2) + 8
            a_, b_ = ring + 12 + lw2 / 2, ring + 12 + 7
            if rho + ring + 12 + lw2 <= room and rho + ring + 28 <= vroom and not any(_hit(p_, q_) for p_, q_ in zip(sweep(mx, my_, a_, b_, lw2 / 2, 8), taken or [])):
                labels.append(orbit(mx, my_, ring, a_, b_, ui.tag(t, 0, ui.mid(0, ui.MICRO), lab, t["goldT"], ui.MICRO, "Demibold", "middle", 1.2), gline))
                break
    spin.append("".join(lines))
    spin.append((f'<g filter="url(#soft3)">{"".join(glow)}</g>' if glow else "") + "".join(stars))
    spin.append(f'<circle cx="{here[0]:.1f}" cy="{here[1]:.1f}" r="6" fill="none" stroke="{t["cyan"]}" stroke-width="1.6"><animate attributeName="r" values="5;18" dur="2.2s" repeatCount="indefinite"/><animate attributeName="opacity" values=".9;0" dur="2.2s" repeatCount="indefinite"/></circle>')
    spin.append("".join(labels))
    turning = lambda inner, mk="gp": f'<g mask="url(#{mk})"><g transform="translate({cx} {cy})"><g>{TURN(0, 360)}{inner}</g></g></g>'
    core_r = (100 if slim else 150) if dark else (76 if slim else 120)
    if dark:
        o.append(f'<circle cx="{cx}" cy="{cy}" r="{core_r}" fill="url(#core)"/>')
    ring_labels = []
    for months in (3, 6, 9):                                 # how far out is how long ago
        rr_ = rmax * (months / 12) ** .78 + 30
        if slim and cy - rr_ < ui.TOP - 8:                   # phone: a ring that would run through the header strip is not drawn
            continue
        o.append(f'<circle mask="url(#gk)" cx="{cx}" cy="{cy}" r="{rr_:.1f}" fill="none" stroke="{t["line"]}" stroke-opacity="{t["la"] * .9:.3f}" stroke-dasharray="2 7"/>')      # masked: fades out, stays off the header and the hero
        lab = f"{months} MONTHS AGO"
        lw3 = f4.width(lab, ui.MICRO, ui.LS_MICRO) + 16       # 10px tick + 6px gap + text
        ang = math.radians(90 if slim else 24)
        lx = min(max(cx - rr_ * math.cos(ang) - lw3 / 2, pad + 4), w - pad - 4 - lw3)
        ly = cy + rr_ * math.sin(ang) + 3.4
        box = (lx - 6, ly - 12, lx + lw3 + 6, ly + 6)
        if ly > safe - 2 or any(_hit(box, k) for k in keep):
            continue
        ring_labels.append(f'<path d="M{lx:.1f} {ly - 3.4:.1f}h10" stroke="{t["mu"]}"/>' + ui.tag(t, lx + 16, ly, lab, t["mu"], ui.MICRO, "Medium", "start", ui.LS_MICRO))
    if dark:
        o.append(turning(haze_g, "gk"))
    else:                                                    # light: wash first (inside its own round mask), then the core on top of it
        o.append(f'<g mask="url(#hk)">{turning(haze_g, "gk")}</g><circle cx="{cx}" cy="{cy}" r="{core_r}" fill="url(#core)"/>')
    o.append(turning("".join(back)))
    o += ring_labels                                         # static plates: dust passes behind them, lit stars over them
    o.append(turning("".join(spin)))
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{20 if dark else (14 if slim else 18)}" fill="url(#core)" opacity="{.7 if dark else .9}"/>')
    if not dark:
        o.append(f'<circle cx="{cx}" cy="{cy}" r="3" fill="{t["gold"]}" stroke="#ffffff"/>')
    cc = t["ink"] if dark else t["cyan"]
    s["defs"].append(f'<linearGradient id="comet" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{cc}" stop-opacity="0"/><stop offset="1" stop-color="{cc}"/></linearGradient>')
    o.append(f'<g opacity="0"><animateMotion dur="13s" repeatCount="indefinite" keyPoints="0;0;1;1" keyTimes="0;.74;.84;1" calcMode="linear" path="M{w * .12:.0f} 92L{w * .5:.0f} {h * .62:.0f}" rotate="auto"/>'
             f'<animate attributeName="opacity" values="0;0;.9;0;0" keyTimes="0;.74;.78;.84;1" dur="13s" repeatCount="indefinite"/><rect x="-70" y="-.8" width="70" height="1.6" rx=".8" fill="url(#comet)"/></g>')
    o += legend + hero
    return finish(s)


def ridges(dark: bool, w: int = W) -> str:
    slim = w < 600
    c0, ncol, h = terrain.C0, terrain.NCOL, (410 if slim else 470)
    s = stage(dark, h, "RIDGES", f"ONE LINE PER WEEK · {terrain.SPAN}", f"{TOTAL} CONTRIBUTIONS", glow=(w * .7, h * .45, w * .5, h * .6, "glow1"), stars=dark, w=w)      # ridges() repeats this glow in its occlusion pattern
    t, o, R = s["t"], s["o"], rng(7)
    pad, safe = s["pad"], s["safe"]
    f4, f6, f7 = font("Medium"), font("Demibold"), font("Bold")
    rows = [[0 if CAL[c0 + j][r]["future"] else CAL[c0 + j][r]["c"] for r in range(7)] for j in range(ncol)]
    sums = [sum(v) for v in rows]
    best = max(sums) if any(sums) else 0

    # ---- columns: month labels | the plot (7 weekdays, half a column of flat run each side) | week totals (desktop)
    mw = max(f4.width(CAL[c0 + j][0]["d"].strftime("%b").upper(), 10, 1.4) for j in range(ncol))
    lab_x = pad + mw
    xs = lab_x + 12
    BAR = 24
    val_x = w - pad - BAR - 6                               # totals are right-aligned here, their bars run to w-pad
    xe = w - pad if slim else val_x - max(f6.width(str(v), ui.MICRO, .3) for v in sums) - 14
    dx = (xe - xs) / 7
    X = lambda r: xs + dx * (r + .5)

    # ---- rows: first line near the top line; a peak in an early week pushes the block down instead of leaving the card
    bot, top, amp = safe - 20, ui.TOP + 20, (112 if slim else 150)
    hgt = lambda j, v: math.sqrt(v / CMAX) * amp
    for _ in range(4):
        pitch = (bot - top) / max(1, ncol - 1)
        over = max((hgt(j, v) - j * pitch for j in range(ncol) for v in rows[j] if v), default=0)
        want = ui.TOP + 26 + max(0, over)
        if want > ui.TOP + 120:                             # too much: flatten the ridges rather than squash the rows
            amp *= .85
            continue
        top = max(ui.TOP + 20, want)
    pitch = (bot - top) / max(1, ncol - 1)

    mid_c = "#a9b6ff" if dark else "#5b7fd0"                # gold -> periwinkle -> cyan, never through khaki
    s["defs"].append(f'<linearGradient id="rg" gradientUnits="userSpaceOnUse" x1="{xs:.0f}" y1="0" x2="{xe:.0f}" y2="0"><stop offset="0" stop-color="{t["gold"]}"/><stop offset="{.28 if dark else .38}" stop-color="{t["gold"]}"/>'
                     f'<stop offset="{.52 if dark else .5}" stop-color="{mid_c}"/><stop offset="{.76 if dark else .7}" stop-color="{t["cyan"]}"/><stop offset="1" stop-color="{t["cyan"]}"/></linearGradient>')
    # each ridge hides what lies behind it with an exact copy of the backdrop (gradient + glow), so overlaps stay clean
    gx, gy, grx, gry = w * .7, h * .45, w * .5, h * .6
    s["defs"].append(f'<pattern id="bk" patternUnits="userSpaceOnUse" width="{w}" height="{h}"><rect width="{w}" height="{h}" fill="url(#bg)"/><ellipse cx="{gx}" cy="{gy}" rx="{grx}" ry="{gry}" fill="url(#g1)"/></pattern>')

    def ridge(pts: list, floor: float) -> str:
        """Monotone cubic through the points: the tangent is level at every local high or low, so a summit of the curve
        is exactly its data point (no overshoot beside it), and nothing sinks under the row's own baseline."""
        k = len(pts)
        sl = [(pts[i + 1][1] - pts[i][1]) / (pts[i + 1][0] - pts[i][0]) for i in range(k - 1)]
        m = [0.0] * k
        for i in range(1, k - 1):
            a, b = sl[i - 1], sl[i]
            if a * b > 0:
                cr = (pts[i + 1][1] - pts[i - 1][1]) / (pts[i + 1][0] - pts[i - 1][0])
                m[i] = math.copysign(min(abs(cr), 3 * abs(a), 3 * abs(b)), a)
        d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
        for i in range(k - 1):
            (x1, y1), (x2, y2) = pts[i], pts[i + 1]
            g = (x2 - x1) / 3
            d += f"C{x1 + g:.1f} {min(floor, y1 + m[i] * g):.1f} {x2 - g:.1f} {min(floor, y2 - m[i + 1] * g):.1f} {x2:.1f} {y2:.1f}"
        return d
    quiet = f'stroke="{t["cyan"]}" stroke-opacity=".3"' if dark else f'stroke="{mix(t["cyan"], t["bg1"], .55)}"'
    lw = 1.7 if dark else 1.8
    s["defs"].append(f'<clipPath id="rc"><rect x="{xs:.1f}" y="0" width="{xe - xs:.1f}" height="{h}"/></clipPath>')      # trims the outlines' closing sides
    seen, months, summit, body = None, [], None, []
    for j in range(ncol):
        c = c0 + j
        base = top + j * pitch
        vals = rows[j]

        def pts_of(k: float, wob: float) -> list:
            return ([(xs, base)] + [(X(r) + wob * 4 * math.sin(j + r), base - hgt(j, v) * k - (0 if v else 1.2 * math.sin(j * 1.7 + r * 2.1))) for r, v in enumerate(vals)] + [(xe, base)])
        p0 = pts_of(1.0, 0)
        d0 = ridge(p0, base + 1.3)
        close = f"H{xe + 8:.1f}V{h + 12}H{xs - 8:.1f}V{base:.1f}Z"      # the closing sides run outside the clip (both drop straight down)
        if any(vals):                                     # active weeks breathe; each hides what lies behind it
            p1, dur, beg = pts_of(.86 + R() * .08, 1), 4.5 + R() * 3, R() * 4
            d1 = ridge(p1, base + 1.3)
            tm = f'dur="{dur:.1f}s" begin="-{beg:.1f}s" repeatCount="indefinite"'
            an = lambda tail="": f'<animate attributeName="d" values="{d0}{tail};{d1}{tail};{d0}{tail}" {tm}/>'
            # one animated outline per week, drawn twice: backdrop fill (+ soft halo in dark), then the line itself
            s["defs"].append(f'<path id="w{j}" d="{d0}{close}">{an(close)}</path>')
            body.append((f'<use href="#w{j}" fill="url(#bk)" stroke="url(#rg)" stroke-width="4" stroke-opacity=".22"/><use href="#w{j}" fill="none" stroke="url(#rg)" stroke-width="{lw}"/>' if dark
                         else f'<use href="#w{j}" fill="url(#bk)" stroke="url(#rg)" stroke-width="{lw}"/>'))
            for r in range(7):
                if CAL[c][r]["d"] == PEAK_DAY[0] and PEAK_DAY[1] and summit is None:
                    summit = (p0[r + 1], p1[r + 1], tm)
        else:
            body.append(f'<path d="{d0}{close}" fill="url(#bk)" {quiet}/>')
        m = CAL[c][0]["d"].month
        if m != seen:
            months.append((base, CAL[c][0]["d"].strftime("%b").upper()))
        seen = m
    o.append(f'<g clip-path="url(#rc)" stroke-linejoin="round">{"".join(body)}</g>')
    last = None
    for base, lab in reversed(months):                       # a month is named on the row it starts; cramped ones give way to the newer
        if last is not None and last - base < 13:
            continue
        last = base
        o.append(f4.text(lab, 10, lab_x, base + 3.6, t["mu"], "end", 1.4))

    # weekday ticks + letters under the last line
    ty = bot + 5
    for r, lab in enumerate("SMTWTFS"):
        o.append(f'<path d="M{X(r):.1f} {ty:.1f}v4" stroke="{t["mu2"]}"/>' + f4.text(lab, 10, X(r), bot + 20, t["mu"], "middle", 1))

    if summit:                                               # the year's highest point gets a flag (it rides the breathing line)
        (px, py), (qx, qy), tm = summit
        parts = [(str(PEAK_DAY[1]), "Bold", 12, t["goldT"], 0), (PEAK_DAY[0].strftime("%b %d").upper(), "Medium", ui.MICRO, t["mu"], ui.LS_MICRO)]
        bw = ui.run(0, 0, parts, gap=6)[1]
        lx = min(max(px - bw / 2, pad + 4), w - pad - 4 - bw)
        by = max(ui.TOP + 2, py - 24)
        o.append(f'<path d="M{px:.1f} {py - 6:.1f}V{by + 5:.1f}" stroke="{t["gold"]}" stroke-dasharray="2 3"><animate attributeName="d" values="M{px:.1f} {py - 6:.1f}V{by + 5:.1f};M{qx:.1f} {qy - 6:.1f}V{by + 5:.1f};M{px:.1f} {py - 6:.1f}V{by + 5:.1f}" {tm}/></path>'
                 f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.2" fill="{t["gold"]}" stroke="{t["card"]}"><animate attributeName="cx" values="{px:.1f};{qx:.1f};{px:.1f}" {tm}/><animate attributeName="cy" values="{py:.1f};{qy:.1f};{py:.1f}" {tm}/></circle>'
                 f'<rect x="{lx - 5:.1f}" y="{by - 12:.1f}" width="{bw + 10:.1f}" height="17" rx="2" fill="{t["card"]}" opacity=".86"/>' + ui.run(lx, by, parts, gap=6)[0])

    if best and not slim:                                    # each active week's total, the best one in gold
        order = sorted((j for j in range(ncol) if sums[j]), key=lambda j: (sums[j] != best, j))
        printed: list[float] = []
        for j in order:
            base, v = top + j * pitch, sums[j]
            hot = v == best and j == order[0]                # one gold highlight only
            o.append(f'<rect x="{val_x + 6}" y="{base - 1.5:.1f}" width="{3 + (BAR - 3) * v / best:.1f}" height="3" rx="1.5" fill="{t["gold"] if hot else t["cyan"]}"/>')
            if not hot and ((pitch < 11 and v < 10) or any(abs(base - p) < 10.5 for p in printed)):
                continue
            printed.append(base)
            o.append((f6 if hot else f4).text(str(v), ui.MICRO, val_x, base + 3.4, t["goldT"] if hot else t["mu"], "end", .3))
        # the column heading sits midway between two row lines above the first number, never on a line
        o.append(f4.text("PER WEEK", ui.MICRO, w - pad, max(ui.TOP + 8, min(printed) - 1.5 * pitch + 3.4), t["mu"], "end", ui.LS_MICRO))
    return finish(s)
