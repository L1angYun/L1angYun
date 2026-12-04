"""RHYTHM (when the work happens) and RECORDS (ranks, bests, what the year is made of).

Two dense panels instead of seven small ones, so the page gains data without gaining much length.
"""
from __future__ import annotations

import math

import config
import ui
from common import ACTIVE_DAYS, CAL, DAYS, HOURS, LANGS, MATRIX, MIX, PEAK_DAY, STATS, TOTAL, fit, font, n
from ui import CAP, LS_CAP, LS_MICRO, MICRO, NUM_M, NUM_S, NUM_XL, W, cham, finish, stage

DAY_NAMES = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
VAL = 24                    # the answer each RHYTHM section gives (WED / 13:00 / SAT 15:00)
CAPH = .72                  # cap height of the typeface, as a share of the size


def _heading(s: dict, x: float, y: float, text: str, note: str = "") -> float:
    """Section sub-head on baseline y (its diamond tops out at y - 9). Returns its width."""
    svg_, wd = ui.subhead(s["t"], x, y, text, note)
    s["o"].append(svg_)
    return wd


def _answer(t: dict, x: float, y: float, text: str, size: float = VAL, anchor: str = "start", max_w: float = 999) -> str:
    """A big ink value with the gold marker bar (cap height) 8px to its left; x = the value's own edge."""
    f = font("Bold")
    text, size = fit(f, text, size, max_w, 0, 16)
    x0 = x - f.width(text, size) if anchor == "end" else x
    return (f'<rect x="{x0 - 10.5:.1f}" y="{y - size * CAPH:.1f}" width="2.5" height="{size * CAPH:.1f}" rx="1" fill="{t["gold"]}"/>'
            + f.text(text, size, x0, y, t["ink"], "start", 0))


def _cap_gap(num: float, cap: float) -> float:
    """Baseline distance from a number to the caption under it."""
    return .45 * num + .55 * cap


# ------------------------------------------------------------------ RHYTHM
def _heat(t: dict, dark: bool) -> list:
    """(fill, opacity) for an empty slot and four clear steps of activity."""
    if dark:
        return [("#9cc2ff", .07), ("#7fe0ff", .28), ("#7fe0ff", .5), ("#7fe0ff", .78), ("#7fe0ff", 1)]
    return [("#ffffff", .55), ("#b7dcf2", 1), ("#7fc0e6", 1), ("#3fa0d4", 1), ("#1f7fb5", 1)]


def rhythm(dark: bool, w: int = W) -> str:
    slim = w < 600
    pad = ui.pad_of(w)
    grid = bool(MATRIX and sum(map(sum, MATRIX)))
    f4, f6, f7 = font("Medium"), font("Demibold"), font("Bold")
    hb = ui.TOP + 10                                                # sub-head baseline: its diamond tops out at TOP
    vb = hb + 32                                                    # the answer under it
    cb = vb + _cap_gap(VAL, CAP)                                    # and its caption
    lab_h = MICRO * CAPH                                            # height of a dial / axis label
    inst_top = cb + 10                                              # nothing of an instrument rises above this
    if slim:
        cols = [(pad, 180), (222, w - pad - 222)]                   # (x, width) of WEEK and DAY
        R_l = min(cols[1][1] / 2 - 7, 77)                           # radius the hour labels sit on
        cy = inst_top + lab_h / 2 + R_l
        inst_bot = cy + R_l + lab_h / 2
        c3 = (pad, w - 2 * pad, inst_bot + 28)                      # LAST 30 DAYS: x, width, head baseline
        nb = c3[2] + 40
        c3b = nb + _cap_gap(NUM_XL, CAP)
        bar_top, by = c3b + 18, c3b + 18 + 52
        div = None
        hot_hb = by + 18 + 28                                       # HOTTEST SLOT head baseline
        gy = hot_hb + 30
        ph, chh = 10.5, 8
        h = round(gy + 7 * ph + 12 + 34) if grid else round(by + 18 + 34)
    else:
        h0 = 352
        cols = [(pad, 300), (372, 308)]
        div = h0 - 20
        inst_bot = div - 8
        R_l = min(cols[1][1] / 2 - 7, (inst_bot - inst_top - lab_h) / 2)
        cy = (inst_top + inst_bot) / 2
        c3 = (700, w - pad - 700, hb)
        nb = hb + 40
        c3b = nb + _cap_gap(NUM_XL, CAP)
        by = div - 28
        bar_top = c3b + 18
        gy = div + 14
        ph, chh = 11, 8.5
        h = h0 + (110 if grid else 0)
    s = stage(dark, h, "RHYTHM", "WHEN THE WORK HAPPENS", f"UTC{config.UTC_OFFSET:+d}", glow=(w * .72, h * .35, w * .45, h * .6, "glow2"), w=w)
    t, o = s["t"], s["o"]
    line = f'stroke="{t["line"]}" stroke-opacity="{t["la"] * 1.4:.3f}"'
    gcol, g_in, g_out = (t["line"], .22, .35) if dark else (t["mu2"], .55, .9)      # instrument grids
    r_out = R_l - 11                                                # the longest ray of the dial
    if not slim:
        o.append(f'<path d="M350 {ui.TOP}V{div - 14}M680 {ui.TOP}V{div - 14}M{pad} {div}H{w - pad}" {line}/>')

    # ---- week: which days carry the year
    wd = STATS["weekdays"]
    wmax, wsum = max(wd) or 1, sum(wd) or 1
    best = wd.index(max(wd))
    x0, cw0 = cols[0]
    _heading(s, x0, hb, "WEEK")
    cap, csz = fit(f4, f"{round(wd[best] * 100 / wsum)}% OF THE YEAR", CAP, cw0 - 16, LS_CAP)
    o.append(_answer(t, x0 + 14, vb, DAY_NAMES[best]) + f4.text(cap, csz, x0 + 14, cb, t["mu"], "start", LS_CAP))
    rr = min(r_out + 3, cw0 / 2 - 22)
    rc = (x0 + cw0 / 2, cy + 3)                                     # a heptagon is shorter below its centre than above
    ang = [math.radians(-90 + 360 * i / 7) for i in range(7)]
    ring = lambda k: " ".join(f"{rc[0] + rr * k * math.cos(a):.1f},{rc[1] + rr * k * math.sin(a):.1f}" for a in ang)
    o.append("".join(f'<polygon points="{ring(k)}" fill="none" stroke="{gcol}" stroke-opacity="{g_out if k == 1 else g_in}"/>' for k in (.34, .67, 1)))
    o.append(f'<path d="' + "".join(f"M{rc[0]} {rc[1]}L{rc[0] + rr * math.cos(a):.1f} {rc[1] + rr * math.sin(a):.1f}" for a in ang) + f'" stroke="{gcol}" stroke-opacity="{g_in}"/>')
    kk = [.14 + .86 * v / wmax for v in wd]
    pts = [(rc[0] + rr * k * math.cos(a), rc[1] + rr * k * math.sin(a)) for k, a in zip(kk, ang)]
    o.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="{t["cyan"]}" fill-opacity=".16" stroke="{t["cyan"]}" stroke-width="1.8" stroke-linejoin="round"/>')
    for i, ((x, y), a) in enumerate(zip(pts, ang)):
        hot = i == best
        if hot:
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="none" stroke="{t["gold"]}" stroke-width="1.4"><animate attributeName="r" values="4;11" dur="2.2s" repeatCount="indefinite"/><animate attributeName="opacity" values=".9;0" dur="2.2s" repeatCount="indefinite"/></circle>')
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{3.4 if hot else 2.6}" fill="{t["gold"] if hot else t["cyan"]}"' + ("" if dark else ' stroke="#ffffff"') + "/>")
        lr = rr * kk[i] + 17 if hot else rr + 11                    # the active day sits just beyond its marker ring
        o.append((f6 if hot else f4).text(DAY_NAMES[i][0], 10, rc[0] + lr * math.cos(a), rc[1] + lr * math.sin(a) + 3.6, t["goldT"] if hot else t["mu"], "middle"))

    # ---- day: commits by local hour, midnight at the top
    x1, cw1 = cols[1]
    _heading(s, x1, hb, "DAY")
    if HOURS and sum(HOURS):
        hmax, hsum = max(HOURS), sum(HOURS)
        peak = HOURS.index(hmax)
        share = lambda hrs: sum(HOURS[x] for x in hrs) / hsum
        kinds = [("NIGHT OWL", share([22, 23, 0, 1, 2, 3, 4])), ("EARLY BIRD", share(range(5, 12))), ("AFTERNOON", share(range(12, 18))), ("EVENING", share(range(18, 22)))]
        kind, kshare = max(kinds, key=lambda kv: kv[1])
        cap, csz = fit(f4, f"{kind} · {round(kshare * 100)}%", CAP, cw1 - 16, LS_CAP)
        o.append(_answer(t, x1 + 14, vb, f"{peak:02d}:00") + f4.text(cap, csz, x1 + 14, cb, t["mu"], "start", LS_CAP))
        cc = (x1 + cw1 / 2, cy)
        r0 = round(r_out * .5)                                      # where the rays start
        ra = r0 - 5                                                 # the face; its rim says which half is night
        P = lambda r, hr: (cc[0] + r * math.sin(math.radians(hr * 15)), cc[1] - r * math.cos(math.radians(hr * 15)))
        if dark:
            o.append(f'<circle cx="{cc[0]}" cy="{cc[1]:.1f}" r="{ra}" fill="{t["cyan"]}" fill-opacity=".06" stroke="{t["line"]}" stroke-opacity="{t["la"]}"/>')
        else:
            o.append(f'<circle cx="{cc[0]}" cy="{cc[1]:.1f}" r="{ra}" fill="#eef3fc" stroke="{t["edge"]}"/>')
        arc = lambda a, b: f"M{P(ra, a)[0]:.1f} {P(ra, a)[1]:.1f}A{ra} {ra} 0 0 1 {P(ra, b)[0]:.1f} {P(ra, b)[1]:.1f}"
        o.append(f'<path d="{arc(22, 6)}" fill="none" stroke="{t["violet"]}" stroke-width="2" stroke-linecap="round"/>'
                 f'<path d="{arc(7, 12)}{arc(12, 17)}" fill="none" stroke="{t["gold"]}" stroke-width="1.4" stroke-linecap="round"/>')
        if ra >= 25:
            mx_, my_ = cc[0], cc[1] - ra + 10                    # a moon under midnight, a sun over noon
            o.append(f'<path d="M{mx_ + 1.5:.1f} {my_ - 4.2:.1f}a4.4 4.4 0 1 0 2.9 6.9a3.5 3.5 0 0 1 -2.9 -6.9z" fill="{t["violet"]}"/>')
            sx_, sy_ = cc[0], cc[1] + ra - 10
            o.append(f'<circle cx="{sx_}" cy="{sy_:.1f}" r="2.2" fill="{t["gold"]}"/><path d="' + "".join(f"M{sx_ + 3.8 * math.cos(a):.1f} {sy_ + 3.8 * math.sin(a):.1f}L{sx_ + 5.4 * math.cos(a):.1f} {sy_ + 5.4 * math.sin(a):.1f}" for a in (math.radians(k * 45) for k in range(8))) + f'" stroke="{t["gold"]}" stroke-linecap="round"/>')
        o.append(f'<circle cx="{cc[0]}" cy="{cc[1]:.1f}" r="{r_out:.1f}" fill="none" stroke="{gcol}" stroke-opacity="{g_out}"/>'      # full scale: the dial's outer edge, as the radar has
                 f'<path d="' + "".join(f"M{P(r_out - 3, hr)[0]:.1f} {P(r_out - 3, hr)[1]:.1f}L{P(r_out + 3, hr)[0]:.1f} {P(r_out + 3, hr)[1]:.1f}" for hr in (0, 6, 12, 18)) + f'" stroke="{gcol}" stroke-opacity="{g_out}"/>')
        bars = {t["cyan"]: [], t["gold"]: []}
        sw = round(min(5, 2 * math.pi * r0 / 24 * .52), 1)          # ray weight follows the spacing at the hub
        rs = r0 + sw / 2                                            # round caps add half the stroke at each end
        for hr, v in enumerate(HOURS):
            (xa, ya), (xb, yb) = P(rs, hr + .5), P(rs + 3 + (r_out - sw / 2 - rs - 3) * v / hmax, hr + .5)
            bars[t["gold"] if hr == peak else t["cyan"]].append(f"M{xa:.1f} {ya:.1f}L{xb:.1f} {yb:.1f}")
        for colr, ds in bars.items():
            o.append(f'<path d="{"".join(ds)}" stroke="{colr}" stroke-width="{sw}" stroke-linecap="round"/>')
        for hr in (0, 6, 12, 18):
            x, y = P(R_l, hr)
            o.append(f4.text(str(hr), MICRO, x, y + lab_h / 2, t["mu"], "middle"))
        o.append(f'<g><animateTransform attributeName="transform" type="rotate" from="0 {cc[0]} {cc[1]:.1f}" to="360 {cc[0]} {cc[1]:.1f}" dur="24s" repeatCount="indefinite"/>'
                 f'<path d="M{cc[0]} {cc[1]:.1f}V{cc[1] - r_out:.1f}" stroke="{t["ink"]}" stroke-opacity=".4" stroke-width="1"/></g><circle cx="{cc[0]}" cy="{cc[1]:.1f}" r="2.4" fill="{t["gold"]}"/>')
    else:
        o.append(f4.text("NO COMMIT TIMES YET", MICRO, x1 + 14, hb + 22, t["mu"], "start", LS_MICRO))

    # ---- the last 30 days
    last = DAYS[-30:]
    tot30, act30, pk30 = sum(c for _, c in last), sum(1 for _, c in last if c), max(c for _, c in last)
    bx0, bx1 = c3[0], c3[0] + c3[1]
    _heading(s, bx0, c3[2], "LAST 30 DAYS")
    num = f"{tot30:,}"
    o.append(f7.text(num, NUM_XL, bx0 - 1, nb, t["ink"], "start", -.5) + f4.text("CONTRIBUTIONS", CAP, bx0, c3b, t["mu"], "start", LS_CAP))
    chips = [f"PEAK {pk30}", f"{act30}/30 DAYS"]
    chips_w = sum(f6.width(c, MICRO, 1.2) + 20 for c in chips) + 6 * (len(chips) - 1)
    room, cap_w, num_w = bx1 - bx0, f4.width("CONTRIBUTIONS", CAP, LS_CAP), f7.width(num, NUM_XL, -.5)
    if cap_w + 14 + chips_w <= room:
        rows = [(c3b, chips)]                                       # beside the caption, on its baseline
    elif num_w + 14 + chips_w <= room:
        rows = [(nb, chips)]                                        # no room there: up beside the number
    else:
        rows = [(nb, chips[:1]), (c3b, chips[1:])]                  # a long number: one on each line
    for base, row in rows:
        cx = bx1
        top_ = base - .36 * MICRO - 10 if base == c3b else nb - NUM_XL * CAPH / 2 - 10      # on the caption's baseline, or centred on the number's caps
        for txt in row:
            ps, pw = ui.pill(t, cx, top_, txt, "gold", anchor="end")
            o.append(ps)
            cx -= pw + 6
    gap = 2.6
    step = (bx1 - bx0 + gap) / 30
    bw_ = step - gap
    span = by - bar_top - 6
    hot_i = next((i for i, (_, c) in enumerate(last) if c and c == pk30), None)     # one gold bar, even on a tie
    tops, bars = [], {t["cyan"]: [], t["gold"]: [], "0": []}
    for i, (d, c) in enumerate(last):
        bh = 2 if not c else 6 + span * math.sqrt(c / (pk30 or 1))
        tops.append(by - bh)
        bars["0" if not c else t["gold"] if i == hot_i else t["cyan"]].append(f'<rect x="{bx0 + i * step:.1f}" y="{by - bh:.1f}" width="{bw_:.1f}" height="{bh:.1f}" rx="1"/>')
    o.append(f'<g fill="{t["track"]}" fill-opacity="{t["ta"]}">{"".join(bars["0"])}</g><g fill="{t["cyan"]}">{"".join(bars[t["cyan"]])}</g><g fill="{t["gold"]}">{"".join(bars[t["gold"]])}</g>')
    if hot_i is not None:
        dx, dy = bx0 + hot_i * step + bw_ / 2, tops[hot_i] - 6
        o.append(f'<path d="M{dx:.1f} {dy - 2.8:.1f}l2.8 2.8l-2.8 2.8l-2.8 -2.8z" fill="{t["gold"]}"/>')
    if pk30:                                                 # the 30-day average, on the same square-root scale as the bars
        avg = tot30 / 30
        ay = by - (6 + span * math.sqrt(avg / pk30))
        lab = f"AVG {n(avg)}"
        lw_ = f6.width(lab, MICRO, 1) + 8
        k = min(30, math.ceil((lw_ + 2) / step))                    # the label wants a run of bars that stay under the line
        free = [i for i in range(30 - k, -1, -1) if min(tops[i:i + k]) >= ay - 1]
        lx = bx0 + (free[0] + k) * step - gap - 4 if free else bx1 - 4      # rightmost such run; else the right end, on its backing
        o.append(f'<path d="M{bx0} {ay:.1f}H{bx1}" stroke="{t["mu"]}" stroke-dasharray="2 4"/>'
                 + ui.tag(t, max(lx, bx0 + lw_), ay - 5, lab, t["mu"], MICRO, "Demibold", "end"))
    o.append(f'<path d="M{bx0} {by + 4.5}H{bx1}" {line}/>'
             + f4.text(last[0][0].strftime("%b %d").upper(), MICRO, bx0, by + 18, t["mu"], "start", LS_MICRO) + f6.text("TODAY", MICRO, bx1, by + 18, t["cyan"], "end", LS_MICRO))

    # ---- every weekday x hour slot: where the two dials above meet
    if grid:
        mmax = max(map(max, MATRIX))
        hot_d, hot_h = max(((d, hr) for d in range(7) for hr in range(24)), key=lambda dh: MATRIX[dh[0]][dh[1]])
        busy = sum(1 for row in MATRIX for v in row if v)
        slot, note = f"{DAY_NAMES[hot_d]} {hot_h:02d}:00", f"{mmax} COMMITS · {busy} OF 168 SLOTS USED"
        if slim:
            hw = _heading(s, pad, hot_hb, "HOTTEST SLOT")
            o.append(_answer(t, w - pad, hot_hb, slot, 18, "end", w - 2 * pad - hw - 28))
            cap, csz = fit(f4, note, MICRO, w - 2 * pad - 14, LS_MICRO)
            o.append(f4.text(cap, csz, pad + 14, hot_hb + 16, t["mu"], "start", LS_MICRO))
            gx0, gx1 = pad + 14, w - pad
        else:
            gx0, gx1 = cols[1][0], w - pad
            top = gy + (7 * ph - 2.5 - (ui.HEAD * CAPH + 34 + _cap_gap(VAL, MICRO))) / 2      # the text block centred on the grid
            hy = top + ui.HEAD * CAPH
            _heading(s, pad, hy, "HOTTEST SLOT")
            cap, csz = fit(f4, note, MICRO, gx0 - 24 - pad - 14, LS_MICRO)
            o.append(_answer(t, pad + 14, hy + 34, slot, VAL, "start", gx0 - 24 - pad - 14) + f4.text(cap, csz, pad + 14, hy + 34 + _cap_gap(VAL, MICRO), t["mu"], "start", LS_MICRO))
        gapc = 2.6 if not slim else 2.2
        cw = (gx1 - gx0 + gapc) / 24
        heat = _heat(t, dark)
        cells = {k: [] for k in range(5)}
        hot_cell = ""
        for d in range(7):
            hot = d == hot_d
            o.append((f6 if hot else f4).text(DAY_NAMES[d][0], MICRO, gx0 - 9, gy + d * ph + chh / 2 + lab_h / 2, t["goldT"] if hot else t["mu"], "middle"))
            for hr in range(24):
                v = MATRIX[d][hr]
                x, y = gx0 + hr * cw, gy + d * ph
                if (d, hr) == (hot_d, hot_h) and v:
                    hot_cell = (f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw - gapc:.1f}" height="{chh}" rx="2" fill="{t["gold"]}"/>'      # always the strongest cell; only its ring breathes
                                f'<rect x="{x - 1.5:.1f}" y="{y - 1.5:.1f}" width="{cw - gapc + 3:.1f}" height="{chh + 3}" rx="3" fill="none" stroke="{t["gold"] if dark else t["goldT"]}">'
                                f'<animate attributeName="stroke-opacity" values="1;.35;1" dur="2.2s" repeatCount="indefinite"/></rect>')
                else:
                    cells[0 if not v else 1 + min(3, int(4 * math.sqrt(v / mmax) - 1e-9))].append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw - gapc:.1f}" height="{chh}" rx="2"/>')
        rim0 = "" if dark else f' stroke="{t["edge"]}" stroke-width=".8"'      # light: an empty slot keeps its outline, so the matrix has no holes
        o.append("".join(f'<g fill="{heat[k][0]}"' + (f' fill-opacity="{heat[k][1]}"' if heat[k][1] < 1 else "") + (rim0 if k == 0 else "") + f'>{"".join(v)}</g>' for k, v in cells.items() if v))
        o.append(hot_cell)
        marks = [hr for hr in range(0, 24, 3) if abs(hr - hot_h) > 1] + [hot_h]      # the hot hour always gets its label
        for hr in marks:
            hot = hr == hot_h
            o.append((f6 if hot else f4).text(f"{hr:02d}", MICRO, gx0 + hr * cw + (cw - gapc) / 2, gy + 6 * ph + chh + 12, t["goldT"] if hot else t["mu"], "middle", .4))
    return finish(s)


# ------------------------------------------------------------------ RECORDS
def _rank(val: float, tiers) -> tuple[str, float]:
    b, a, s_, cap = tiers
    if val >= s_:
        return "S", min(1.0, .35 + .65 * (val - s_) / max(1, cap - s_))
    if val >= a:
        return "A", (val - a) / max(1, s_ - a)
    if val >= b:
        return "B", (val - b) / max(1, a - b)
    return "C", val / max(1, b)


CHIP = 9.8


def _chip_w(text: str) -> float:
    return font("Demibold").width(text, CHIP, 1.2) + 31


def _chip(t: dict, x: float, y: float, text: str, key: str) -> str:
    """A STACK chip: the kit's pill with one neutral border and a diamond carrying the category colour."""
    d = cham(round(x, 1), round(y, 1), round(_chip_w(text), 1), 20, 5, tr=False, bl=False)
    o = f'<path d="{d}" transform="translate(0 1)" fill="{t["shade"]}" opacity=".05"/>' if t["shade"] else ""
    return (o + f'<path d="{d}" fill="{t["panel"]}" fill-opacity="{t["pa"]}" stroke="{t["edge"]}" stroke-opacity="{t["ea"]}"/>'
            f'<path d="M{x + 12:.1f} {y + 7.2:.1f}l2.8 2.8l-2.8 2.8l-2.8 -2.8z" fill="{t[key]}"/>'
            + font("Demibold").text(text, CHIP, x + 21, ui.mid(y + 10, CHIP), t["ink"], "start", 1.2))


def _more(k: int) -> str:
    return f"+{k} MORE"


def _more_w(k: int) -> float:
    return font("Demibold").width(_more(k), MICRO, 1.2) + 20


def _flow(chips: list, extra: int, x0: float, x1: float, rows: int, gap: float = 8) -> tuple[list, int]:
    """Lay chips out in at most `rows` rows between x0 and x1, keeping room for '+N MORE' at the very end.

    Returns ([(text, key, x, row)], hidden) where hidden counts what the '+N MORE' pill stands for (0 = no pill).
    """
    for keep in range(len(chips), -1, -1):
        hidden = extra + len(chips) - keep
        x, row, laid = x0, 0, []
        for txt, key in chips[:keep]:
            cw = _chip_w(txt)
            if x + cw > x1 + .5 and x > x0:
                x, row = x0, row + 1
            laid.append((txt, key, x, row))
            x += cw + gap
        if hidden:
            if x + _more_w(hidden) > x1 + .5 and x > x0:
                x, row = x0, row + 1
            mates = [i for i, c in enumerate(laid) if c[3] == row]
            slack = x1 - _more_w(hidden) - x                        # the pill closes the row on the right pad ...
            if mates and 0 < slack <= 6 * len(mates):               # ... and a small leftover is shared out between its chips
                for j, i in enumerate(mates):
                    laid[i] = (*laid[i][:2], laid[i][2] + slack * (j + 1) / len(mates) - slack / len(mates), row)
                laid.append((_more(hidden), None, x1 - _more_w(hidden), row))
            else:
                laid.append((_more(hidden), None, x1 - _more_w(hidden) if mates and slack > 0 else x, row))      # alone on a row: it stays left
            x += _more_w(hidden)
        if row < rows and x <= x1 + .5 + gap:
            return laid, hidden
    return [], extra


def records(dark: bool, w: int = W) -> str:
    slim = w < 600
    pad = ui.pad_of(w)
    f4, f6, f7 = font("Medium"), font("Demibold"), font("Bold")
    ranks = [("EXPERIENCE", f"{STATS['years_active']}+", "YRS", STATS["years_active"], (1, 3, 5, 8)),
             ("CONTRIBUTIONS", f"{TOTAL:,}", "", TOTAL, (50, 200, 500, 1000)),
             ("DOWNLOADS", f"{STATS['downloads']:,}", "", STATS["downloads"], (50, 250, 1000, 3000)),
             ("RELEASES", str(STATS["releases"]), "", STATS["releases"], (1, 5, 15, 30)),
             ("LANGUAGES", str(STATS["lang_count"]), "", STATS["lang_count"], (2, 4, 8, 16))]
    cal_w = [sum(d["c"] for d in col if not d["future"]) for col in CAL]      # calendar weeks, as RIDGES and SKYLINE count them
    wi = max(range(53), key=lambda i: cal_w[i])
    months: dict = {}
    for d, c in DAYS:
        months[(d.year, d.month)] = months.get((d.year, d.month), 0) + c
    (my, mm), mv = max(months.items(), key=lambda kv: kv[1])
    weekend = sum(c for d, c in DAYS if d.weekday() >= 5)
    w0, w1 = CAL[wi][0]["d"], CAL[wi][6]["d"]
    m1 = DAYS[0][0].replace(year=my, month=mm, day=1)
    wk = [f"{w0.strftime('%b %d')} – {w1.strftime('%b %d')}"] + ([f"{w0.strftime('%b %d')} – {w1.strftime('%d')}"] if w0.month == w1.month else [])
    # each best: label, value, the detail from its fullest wording to its shortest, accent
    bests = [("BUSIEST DAY", str(PEAK_DAY[1]), [PEAK_DAY[0].strftime("%b %d")], "gold"),
             ("BUSIEST WEEK", str(cal_w[wi]), wk, "cyan"),
             ("BUSIEST MONTH", str(mv), [m1.strftime("%B %Y"), m1.strftime("%b %Y")], "cyan"),
             ("PER ACTIVE DAY", n(TOTAL / max(1, ACTIVE_DAYS)), [f"WEEKENDS {round(weekend * 100 / max(1, TOTAL))}%"], "cyan")]
    chips = [(x.upper(), "gold") for x in config.TOOLS] + [(nm.upper(), "cyan") for nm, _ in LANGS[4:]]
    extra = 0                                                       # _flow folds whatever does not fit into '+N MORE'

    # layout, top to bottom: ranks, bests, (the year's mix), stack
    gut = 8 if slim else 10
    y = ui.TOP
    if slim:
        rw, rh = (w - 2 * pad - gut) / 2, 58
        rank_at = [(pad, y, w - 2 * pad)] + [(pad + (i % 2) * (rw + gut), y + (1 + i // 2) * (rh + gut), rw) for i in range(4)]
        y += 3 * rh + 2 * gut
        bcols, bh = 2, 56
    else:
        rw, rh = (w - 2 * pad - 4 * gut) / 5, 76
        rank_at = [(pad + i * (rw + gut), y, rw) for i in range(5)]
        y += rh
        bcols, bh = 4, 56
    bw = (w - 2 * pad - (bcols - 1) * gut) / bcols
    best_hb = y + 28
    best_y = best_hb + 17
    y = best_y + (4 // bcols) * bh + (4 // bcols - 1) * gut
    mix_hb = None
    if MIX:
        mix_hb = y + 28
        y = mix_hb + 16 + 6 + 20 + _cap_gap(NUM_S, MICRO)
    stack_hb = y + (28 if slim else 34)                             # desktop: the chips share the head's line, so the gap is to them
    if slim:
        laid, hidden = _flow(chips, extra, pad, w - pad, 2)
        chip_y = stack_hb + 16
    else:
        head_w = 14 + f7.width("STACK", ui.HEAD, ui.LS_HEAD) + 18
        laid, hidden = _flow(chips, extra, pad + head_w, w - pad, 1)
        chip_y = stack_hb - .36 * ui.HEAD - 10                      # the head sits on the chips' own centre line
    bottom = chip_y + 20 + 28 * max((r for *_, r in laid), default=0)
    h = math.ceil(bottom + (34 if slim else 40))                     # desktop: the chip row ends above the bracket legs
    s = stage(dark, h, "RECORDS", "RANKS, BESTS AND THE STACK", f"SINCE {STATS['since']}", glow=(w * .75, h * .3, w * .45, h * .6, "glow1"), w=w)
    t, o = s["t"], s["o"]

    # ---- ranks
    for (lab, val, unit, raw, tiers), (x, y, tw) in zip(ranks, rank_at):
        r, pct = _rank(raw, tiers)
        top = r == "S"
        er = 19
        ex, ey = x + 12 + er, y + rh / 2 - 2
        hexp = " ".join(f"{ex + er * math.sin(math.radians(a)):.1f},{ey - er * math.cos(math.radians(a)):.1f}" for a in range(0, 360, 60))
        o.append(ui.tile(t, x, y, tw, rh, c=10)
                 + f'<polygon points="{hexp}" fill="{t["gold"] if top else t["cyan"]}" fill-opacity=".1" stroke="{t["gold"] if top else t["cyan"]}" stroke-width="1.6" stroke-linejoin="round"/>'
                 + f7.text(r, 18, ex, ui.mid(ey, 18) + .3, t["goldT"] if top else t["cyan"], "middle"))
        tx = ex + er + 11
        room = x + tw - 12 - tx
        uw = (f6.width(unit, 12, 1) + 5) if unit else 0
        vt, vs = fit(f7, val, NUM_M, room - uw, 0, 14)
        o.append(ui.run(tx - 1, ey + 2, [(vt, "Bold", vs, t["ink"], 0), (unit, "Demibold", 12, t["mu"], 1)])[0])
        since = f"SINCE {STATS['since']}"
        if slim and tw > rw + gut and lab == "EXPERIENCE" and f4.width(since, MICRO, LS_MICRO) + 16 <= room - uw - f7.width(vt, vs):
            o.append(f4.text(since, MICRO, x + tw - 14, ey + 2, t["mu"], "end", LS_MICRO))      # the wide tile's other half: where the count starts
        ct, cs = fit(f4, lab, 9.8, room, 1.4)
        o.append(f4.text(ct, cs, tx, ey + 16, t["mu"], "start", 1.4))
        o.append(f'<rect x="{x + 12:.1f}" y="{y + rh - 8}" width="{tw - 24:.1f}" height="2" rx="1" fill="{t["track"]}" fill-opacity="{t["ta"]}"/>'
                 f'<rect x="{x + 12:.1f}" y="{y + rh - 8}" width="{(tw - 24) * max(.08, min(1, pct)):.1f}" height="2" rx="1" fill="{t["gold"] if top else t["cyan"]}"/>')

    # ---- bests
    _heading(s, pad, best_hb, "BESTS")
    for i, (lab, val, dets, accent) in enumerate(bests):
        x, y = pad + (i % bcols) * (bw + gut), best_y + (i // bcols) * (bh + gut)
        o.append(ui.tile(t, x, y, bw, bh, accent=accent))
        o.append(f7.text(val, NUM_M, x + 13, y + 44, t["ink"], "start", 0))
        room = bw - 14 - 12 - f7.width(val, NUM_M) - 12
        det = next((dd.upper() for dd in dets if f4.width(dd.upper(), MICRO, .8) <= room), None)
        lab_room = bw - 26
        if det:                                                     # beside the value, on its baseline
            o.append(f4.text(det, min(10, fit(f4, det, 10, room, .8)[1]), x + bw - 12, y + 44, t["mu"], "end", .8))
        else:                                                       # no room there: up on the label line
            det = dets[-1].upper()
            dw = f4.width(det, MICRO, .8)
            if f4.width(lab, 9.8, 1.4) + 12 + dw <= bw - 26:
                o.append(f4.text(det, MICRO, x + bw - 12, y + 20, t["mu"], "end", .8))
                lab_room -= dw + 12
        lt, ls_ = fit(f4, lab, 9.8, lab_room, 1.4)
        o.append(f4.text(lt, ls_, x + 14, y + 20, t["mu"], "start", 1.4))

    # ---- what the year is made of
    if MIX:
        _heading(s, pad, mix_hb, "THIS YEAR")
        parts = [("COMMITS", "COMMITS", MIX["commits"], t["cyan"]), ("PULL REQUESTS", "PRS", MIX["prs"], t["gold"]), ("ISSUES", "ISSUES", MIX["issues"], t["violet"])]
        tot = sum(v for *_, v, _ in parts) or 1
        x0, x1, yb = pad, w - pad, mix_hb + 16
        o.append(f'<rect x="{x0}" y="{yb + 1}" width="{x1 - x0}" height="4" rx="1.5" fill="{t["track"]}" fill-opacity="{t["ta"]}"/>')
        x = x0
        for *_, v, colr in parts:
            seg = max(6, (x1 - x0) * v / tot) if v else 0
            if seg:
                o.append(f'<rect x="{x:.1f}" y="{yb}" width="{max(3, min(seg, x1 - x) - 3):.1f}" height="6" rx="1.5" fill="{colr}"/>')
            x += seg
        colw = (x1 - x0) / 3
        for k, (lab, short, v, colr) in enumerate(parts):
            x = x0 + k * colw
            nbase = yb + 6 + 20
            o.append(f'<rect x="{x:.1f}" y="{nbase - 10}" width="8" height="8" rx="2" fill="{colr}"/>' + f7.text(f"{v:,}", NUM_S, x + 14, nbase, t["ink"]))
            lt = lab if f4.width(lab, MICRO, LS_MICRO) <= colw - 20 else short
            o.append(f4.text(lt, MICRO, x + 14, nbase + _cap_gap(NUM_S, MICRO), t["mu"], "start", LS_MICRO))

    # ---- the stack
    _heading(s, pad, stack_hb, "STACK")
    for txt, key, x, row in laid:
        yy = chip_y + row * 28
        o.append(_chip(t, x, yy, txt, key) if key else ui.pill(t, x, yy, txt, "mu")[0])
    return finish(s)
