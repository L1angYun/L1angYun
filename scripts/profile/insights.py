"""RHYTHM (when the work happens) and RECORDS (ranks, bests, what the year is made of).

Two dense panels instead of seven small ones, so the page gains data without gaining much length.
"""
from __future__ import annotations

import math

import config
from common import ACTIVE_DAYS, CAL, DAYS, HOURS, LANGS, MATRIX, MIX, PEAK_DAY, STATS, TOTAL, fit, font, n
from ui import W, cham, finish, stage

DAY_NAMES = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]


def _heading(s: dict, x: float, y: float, text: str) -> None:
    t = s["t"]
    s["o"].append(f'<path d="M{x + 4} {y - 4}l4 4l-4 4l-4 -4z" fill="{t["cyan"]}"/>' + font("Semibold").text(text, 10.5, x + 15, y + 3.8, t["ink"], "start", 2.2))


# ------------------------------------------------------------------ RHYTHM
def rhythm(dark: bool, w: int = W) -> str:
    slim = w < 600
    h0 = 524 if slim else 344                                       # the three dials; the heat grid goes below
    grid = bool(MATRIX and sum(map(sum, MATRIX)))
    h = h0 + ((134 if slim else 108) if grid else 0)
    s = stage(dark, h, "RHYTHM", "WHEN THE WORK HAPPENS", f"UTC{config.UTC_OFFSET:+d}", w=w)
    t, o = s["t"], s["o"]
    f4, f7 = font("Medium"), font("Bold")
    line = f'stroke="{t["line"]}" stroke-opacity="{t["la"]}"'
    if slim:
        col = [(30, 96), (222, 96), (30, 338)]                      # heading anchors: week, day, 30 days
        rc, rr = (112, 232), 56
        cc, r0, rl = (316, 236), 30, 40
        bx0, bx1, by = 30, w - 30, h0 - 44
    else:
        col = [(50, 96), (372, 96), (700, 96)]
        rc, rr = (226, 224), 74
        cc, r0, rl = (552, 226), 38, 52
        bx0, bx1, by = 700, w - 50, h0 - 46
        o.append(f'<path d="M350 92V{h0 - 40}M680 92V{h0 - 40}" {line}/>')

    # ---- week: which days carry the year
    wd = STATS["weekdays"]
    wmax, wsum = max(wd) or 1, sum(wd) or 1
    best = wd.index(max(wd))
    _heading(s, *col[0], "WEEK")
    o.append(f7.text(DAY_NAMES[best], 22, col[0][0], col[0][1] + 36, t["gold"], "start", 1) + f4.text(f"{round(wd[best] * 100 / wsum)}% OF THE YEAR", 9.2, col[0][0] + 1, col[0][1] + 53, t["mu"], "start", 1.6))
    ang = [math.radians(-90 + 360 * i / 7) for i in range(7)]
    ring = lambda k: " ".join(f"{rc[0] + rr * k * math.cos(a):.1f},{rc[1] + rr * k * math.sin(a):.1f}" for a in ang)
    o.append("".join(f'<polygon points="{ring(k)}" fill="none" {line}/>' for k in (.34, .67, 1)))
    o.append("".join(f'<path d="M{rc[0]} {rc[1]}L{rc[0] + rr * math.cos(a):.1f} {rc[1] + rr * math.sin(a):.1f}" {line}/>' for a in ang))
    pts = [(rc[0] + rr * (.14 + .86 * v / wmax) * math.cos(a), rc[1] + rr * (.14 + .86 * v / wmax) * math.sin(a)) for v, a in zip(wd, ang)]
    o.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="{t["cyan"]}" fill-opacity=".16" stroke="{t["cyan"]}" stroke-width="1.8" stroke-linejoin="round"/>')
    for i, ((x, y), a) in enumerate(zip(pts, ang)):
        hot = i == best
        if hot:
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="none" stroke="{t["gold"]}" stroke-width="1.4"><animate attributeName="r" values="4;13" dur="2.2s" repeatCount="indefinite"/><animate attributeName="opacity" values=".9;0" dur="2.2s" repeatCount="indefinite"/></circle>')
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{3.4 if hot else 2.6}" fill="{t["gold"] if hot else t["cyan"]}"/>')
        o.append(f4.text(DAY_NAMES[i][0], 9.6, rc[0] + (rr + 14) * math.cos(a), rc[1] + (rr + 14) * math.sin(a) + 3.4, t["gold"] if hot else t["mu"], "middle"))

    # ---- day: commits by local hour, midnight at the top
    _heading(s, *col[1], "DAY")
    if HOURS and sum(HOURS):
        hmax, hsum = max(HOURS), sum(HOURS)
        peak = HOURS.index(hmax)
        share = lambda hrs: sum(HOURS[x] for x in hrs) / hsum
        kinds = [("NIGHT OWL", share([22, 23, 0, 1, 2, 3, 4])), ("EARLY BIRD", share(range(5, 12))), ("AFTERNOON", share(range(12, 18))), ("EVENING", share(range(18, 22)))]
        kind, kshare = max(kinds, key=lambda kv: kv[1])
        o.append(f7.text(f"{peak:02d}:00", 22, col[1][0], col[1][1] + 36, t["gold"], "start", .5) + f4.text(f"{kind} · {round(kshare * 100)}%", 9.2, col[1][0] + 1, col[1][1] + 53, t["mu"], "start", 1.6))
        P = lambda r, hr: (cc[0] + r * math.sin(math.radians(hr * 15)), cc[1] - r * math.cos(math.radians(hr * 15)))
        o.append(f'<circle cx="{cc[0]}" cy="{cc[1]}" r="{r0 - 5}" fill="{t["cyan"]}" fill-opacity=".06" {line}/>')
        ra = r0 - 5                                          # the dial's rim says which half is night
        arc = lambda a, b: f"M{P(ra, a)[0]:.1f} {P(ra, a)[1]:.1f}A{ra} {ra} 0 0 1 {P(ra, b)[0]:.1f} {P(ra, b)[1]:.1f}"
        o.append(f'<path d="{arc(22, 6)}" fill="none" stroke="{t["glow2"]}" stroke-width="2.4" stroke-linecap="round"/>'
                 f'<path d="{arc(7, 12)}{arc(12, 17)}" fill="none" stroke="{t["gold"]}" stroke-opacity=".75" stroke-width="1.4" stroke-linecap="round"/>')
        if not slim:
            mx_, my_ = cc[0], cc[1] - ra + 11                    # a moon under midnight, a sun over noon
            o.append(f'<path d="M{mx_ + 1.5:.1f} {my_ - 4.2:.1f}a4.4 4.4 0 1 0 2.9 6.9a3.5 3.5 0 0 1 -2.9 -6.9z" fill="{t["glow2"]}"/>')
            sx_, sy_ = cc[0], cc[1] + ra - 11
            o.append(f'<circle cx="{sx_}" cy="{sy_}" r="2.4" fill="{t["gold"]}"/><path d="' + "".join(f"M{sx_ + 4 * math.cos(a):.1f} {sy_ + 4 * math.sin(a):.1f}L{sx_ + 5.8 * math.cos(a):.1f} {sy_ + 5.8 * math.sin(a):.1f}" for a in (math.radians(k * 45) for k in range(8))) + f'" stroke="{t["gold"]}" stroke-linecap="round"/>')
        bars = {t["cyan"]: [], t["gold"]: []}
        for hr, v in enumerate(HOURS):
            (x0, y0), (x1, y1) = P(r0, hr + .5), P(r0 + 4 + rl * v / hmax, hr + .5)
            bars[t["gold"] if hr == peak else t["cyan"]].append(f"M{x0:.1f} {y0:.1f}L{x1:.1f} {y1:.1f}")
        for colr, ds in bars.items():
            o.append(f'<path d="{"".join(ds)}" stroke="{colr}" stroke-width="{4.4 if slim else 5.4}" stroke-linecap="round"/>')
        for hr in (0, 6, 12, 18):
            x, y = P(r0 + rl + 16, hr)
            o.append(f4.text(str(hr), 9.6, x, y + 3.4, t["mu"], "middle"))
        o.append(f'<g><animateTransform attributeName="transform" type="rotate" from="0 {cc[0]} {cc[1]}" to="360 {cc[0]} {cc[1]}" dur="24s" repeatCount="indefinite"/>'
                 f'<path d="M{cc[0]} {cc[1]}V{cc[1] - r0 - rl - 6}" stroke="{t["ink"]}" stroke-opacity=".35" stroke-width="1"/></g><circle cx="{cc[0]}" cy="{cc[1]}" r="2.4" fill="{t["gold"]}"/>')
    else:
        o.append(f4.text("NO COMMIT TIMES YET", 8, col[1][0] + 1, col[1][1] + 30, t["mu"], "start", 1.8))

    # ---- the last 30 days
    last = DAYS[-30:]
    tot30, act30, pk30 = sum(c for _, c in last), sum(1 for _, c in last if c), max(c for _, c in last)
    _heading(s, *col[2], "LAST 30 DAYS")
    o.append(f7.text(f"{tot30:,}", 40, col[2][0] - 1, col[2][1] + 52, t["ink"], "start", -1) + f4.text("CONTRIBUTIONS", 9.2, col[2][0] + 1, col[2][1] + 69, t["mu"], "start", 1.6))
    cx = bx1
    for txt in (f"PEAK {pk30}", f"{act30}/30 DAYS"):
        cw = f4.width(txt, 9.4, 1.2) + 20
        o.append(f'<path d="{cham(cx - cw, col[2][1] + 29, cw, 22, 5, tr=False, bl=False)}" fill="none" stroke="{t["gold"]}" stroke-opacity=".6"/>' + f4.text(txt, 9.4, cx - cw / 2, col[2][1] + 43.6, t["ink"], "middle", 1.2))
        cx -= cw + 6
    step = (bx1 - bx0) / 30
    top = col[2][1] + 88
    for i, (d, c) in enumerate(last):
        bh = 3 if not c else 6 + (by - top - 6) * math.sqrt(c / (pk30 or 1))
        hot = c and c == pk30
        o.append(f'<rect x="{bx0 + i * step:.1f}" y="{by - bh:.1f}" width="{step - 2.6:.1f}" height="{bh:.1f}" rx="1.5" fill="{t["gold"] if hot else t["cyan"]}" opacity="{1 if c else .3}"/>')
    if pk30:                                                 # the 30-day average, on the same square-root scale as the bars
        avg = tot30 / 30
        ay = by - (6 + (by - top - 6) * math.sqrt(avg / pk30))
        lab = f"AVG {n(avg)}"
        lw_ = f4.width(lab, 8.4, 1) + 10
        o.append(f'<path d="M{bx0} {ay:.1f}H{bx1 - 2.6:.1f}" stroke="{t["ink"]}" stroke-opacity=".55" stroke-dasharray="2 4"/>'
                 f'<rect x="{bx1 - 2.6 - lw_:.1f}" y="{ay - 15:.1f}" width="{lw_:.1f}" height="13" rx="3" fill="{t["bg0"]}" fill-opacity=".8"/>' + f4.text(lab, 8.4, bx1 - 2.6 - lw_ / 2, ay - 5.4, t["ink"], "middle", 1))
    o.append(f'<rect x="{bx0}" y="{by + 4}" width="{bx1 - bx0 - 2.6:.1f}" height="1" fill="{t["line"]}" opacity="{t["la"]}"/>'
             + f4.text(last[0][0].strftime("%b %d").upper(), 9.2, bx0, by + 19, t["mu"], "start", 1.4) + f4.text("TODAY", 9.2, bx1 - 2.6, by + 19, t["cyan"], "end", 1.4))

    # ---- every weekday x hour slot: where the two dials above meet
    if grid:
        mmax = max(map(max, MATRIX))
        hot_d, hot_h = max(((d, hr) for d in range(7) for hr in range(24)), key=lambda dh: MATRIX[dh[0]][dh[1]])
        busy = sum(1 for row in MATRIX for v in row if v)
        y0 = h0 - 6
        pad = 30 if slim else 50
        o.append(f'<path d="M{pad} {y0 - 14}H{w - pad}" {line}/>')
        _heading(s, pad, y0 + 6, "HOTTEST SLOT")
        if slim:
            o.append(f7.text(f"{DAY_NAMES[hot_d]} {hot_h:02d}:00", 15, w - pad, y0 + 11, t["gold"], "end", .5))
            gx0, gx1, gy, ph, chh = pad + 16, w - pad, y0 + 28, 10.5, 8
        else:
            o.append(f7.text(f"{DAY_NAMES[hot_d]} {hot_h:02d}:00", 22, pad, y0 + 42, t["gold"], "start", .5)
                     + f4.text(f"{mmax} COMMITS · {busy} OF 168 SLOTS USED", 9.2, pad + 1, y0 + 59, t["mu"], "start", 1.2))
            gx0, gx1, gy, ph, chh = 372, w - pad, y0 - 2, 11, 8.5
        cw = (gx1 - gx0) / 24
        cells = []
        for d in range(7):
            o.append(f4.text(DAY_NAMES[d][0], 8.6, gx0 - 9, gy + d * ph + chh - 1.2, t["gold"] if d == hot_d else t["mu"], "middle"))
            for hr in range(24):
                v = MATRIX[d][hr]
                x, y = gx0 + hr * cw, gy + d * ph
                if not v:
                    cells.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw - 2.6:.1f}" height="{chh}" rx="2" fill="{t["track"]}" fill-opacity="{t["ta"] * .8:.3f}"/>')
                elif (d, hr) == (hot_d, hot_h):
                    cells.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw - 2.6:.1f}" height="{chh}" rx="2" fill="{t["gold"]}"><animate attributeName="opacity" values="1;.45;1" dur="2.2s" repeatCount="indefinite"/></rect>')
                else:
                    cells.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw - 2.6:.1f}" height="{chh}" rx="2" fill="{t["cyan"]}" fill-opacity="{.22 + .78 * math.sqrt(v / mmax):.2f}"/>')
        o.append("".join(cells))
        for hr in range(0, 24, 3):
            o.append(f4.text(f"{hr:02d}", 8.6, gx0 + hr * cw + (cw - 2.6) / 2, gy + 7 * ph + 9.5, t["gold"] if hr == hot_h else t["mu"], "middle", .4))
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


def records(dark: bool, w: int = W) -> str:
    slim = w < 600
    t0 = None
    f4, f6, f7 = font("Medium"), font("Semibold"), font("Bold")
    ranks = [("EXPERIENCE", f"{STATS['years_active']}+ YRS", STATS["years_active"], (1, 3, 5, 8)),
             ("CONTRIBUTIONS", f"{TOTAL:,}", TOTAL, (50, 200, 500, 1000)),
             ("DOWNLOADS", f"{STATS['downloads']:,}", STATS["downloads"], (50, 250, 1000, 3000)),
             ("RELEASES", str(STATS["releases"]), STATS["releases"], (1, 5, 15, 30)),
             ("LANGUAGES", str(STATS["lang_count"]), STATS["lang_count"], (2, 4, 8, 16))]
    cal_w = [sum(d["c"] for d in col if not d["future"]) for col in CAL]      # calendar weeks, as RIDGES and SKYLINE count them
    wi = max(range(53), key=lambda i: cal_w[i])
    months: dict = {}
    for d, c in DAYS:
        months[(d.year, d.month)] = months.get((d.year, d.month), 0) + c
    (my, mm), mv = max(months.items(), key=lambda kv: kv[1])
    weekend = sum(c for d, c in DAYS if d.weekday() >= 5)
    w0, w1 = CAL[wi][0]["d"], CAL[wi][6]["d"]
    bests = [("BUSIEST DAY", str(PEAK_DAY[1]), PEAK_DAY[0].strftime("%b %d").upper()),
             ("BUSIEST WEEK", str(cal_w[wi]), f"{w0.strftime('%b %d')} – {w1.strftime('%b %d')}".upper()),
             ("BUSIEST MONTH", str(mv), f"{DAYS[0][0].replace(year=my, month=mm, day=1).strftime('%B %Y')}".upper()),
             ("PER ACTIVE DAY", n(TOTAL / max(1, ACTIVE_DAYS)), f"WEEKENDS {round(weekend * 100 / max(1, TOTAL))}%")]
    chips = [(x, "gold") for x in config.TOOLS] + [(nm, "cyan") for nm, _ in LANGS[4:7]]
    if len(LANGS) > 7:
        chips.append((f"+{len(LANGS) - 7} more", "mu"))

    # layout
    if slim:
        pad, cols, rw, rh, rstep = 30, 2, 176, 58, 66
        by0 = 84 + 3 * rstep + 14
        bw, bh, bcols = 176, 56, 2
        mx0, mx1, my0 = pad, w - pad, by0 + 16 + 2 * 64 + 14
    else:
        pad, cols, rw, rh, rstep = 50, 5, 172, 84, 0
        by0 = 198
        bw, bh, bcols = 222, 56, 2
        mx0, mx1, my0 = 540, w - 50, by0
    chip_y = my0 + (94 if MIX else 16)
    # measure the chip rows first: the panel grows to fit them
    cx, cy, laid = mx0, chip_y + 14, []
    for txt, key in chips:
        cw = f6.width(txt.upper(), 10, 1.3) + 31
        if cx + cw > mx1 + 1:
            cx, cy = mx0, cy + 30
        laid.append((txt, key, cx, cy, cw))
        cx += cw + 8
    h = max(cy + 24 + 40, (by0 + 16 + 2 * 64 + 34) if not slim else 0)
    s = stage(dark, h, "RECORDS", "RANKS, BESTS AND THE STACK", f"SINCE {STATS['since']}", w=w)
    t, o = s["t"], s["o"]
    line = f'stroke="{t["line"]}" stroke-opacity="{t["la"]}"'
    rank_col = {"S": t["gold"], "A": t["cyan"], "B": t["ink"], "C": t["mu"]}

    # ---- ranks
    for i, (lab, disp, val, tiers) in enumerate(ranks):
        x = pad + (i % cols) * (rw + 10)
        y = 84 + (i // cols) * rstep
        r, pct = _rank(val, tiers)
        colr = rank_col[r]
        ex, ey, er = x + 32, y + rh / 2, (19 if slim else 22)
        hexp = " ".join(f"{ex + er * math.sin(math.radians(a)):.1f},{ey - er * math.cos(math.radians(a)):.1f}" for a in range(0, 360, 60))
        o.append(f'<path d="{cham(x, y, rw, rh, 12, tr=False, bl=False)}" fill="{t["panel"]}" fill-opacity="{t["pa"]}" {line}/>'
                 f'<polygon points="{hexp}" fill="{t["bg0"]}" stroke="{colr}" stroke-width="1.8"/>' + f7.text(r, 18 if slim else 20, ex, ey + (6.4 if slim else 7), colr, "middle"))
        txt, sz = fit(f7, disp, 20 if slim else 22, rw - 72, .3)
        o.append(f7.text(txt, sz, x + 62, y + rh / 2 + (1 if slim else 0), t["ink"], "start", .3) + f4.text(lab, 8.8, x + 63, y + rh / 2 + (14.5 if slim else 16), t["mu"], "start", 1.3))
        o.append(f'<rect x="{x + 62}" y="{y + rh - (9 if slim else 14)}" width="{rw - 76}" height="3" rx="1.5" fill="{t["track"]}" fill-opacity="{t["ta"]}"/>'
                 f'<rect x="{x + 62}" y="{y + rh - (9 if slim else 14)}" width="{(rw - 76) * max(.08, min(1, pct)):.1f}" height="3" rx="1.5" fill="{colr}"/>')

    # ---- bests
    _heading(s, pad, by0, "BESTS")
    for i, (lab, val, det) in enumerate(bests):
        x, y = pad + (i % bcols) * (bw + 10), by0 + 16 + (i // bcols) * 64
        o.append(f'<path d="{cham(x, y, bw, bh, 10, tr=False, bl=False)}" fill="{t["panel"]}" fill-opacity="{t["pa"]}" {line}/><rect x="{x}" y="{y + 12}" width="3" height="{bh - 24}" fill="{t["gold"]}"/>')
        o.append(f4.text(lab, 8.8, x + 14, y + 20, t["mu"], "start", 1.3) + f7.text(val, 21, x + 13, y + 45, t["ink"], "start", .2))
        dt_, dsz = fit(f4, det, 9.4, bw - 32 - f7.width(val, 21, .2), 1, 7)
        o.append(f4.text(dt_, dsz, x + bw - 12, y + 44, t["cyan"], "end", 1))

    # ---- what the year is made of + the stack
    if MIX:
        _heading(s, mx0, my0, "THIS YEAR")
        parts = [("COMMITS", MIX["commits"], t["cyan"]), ("PULL REQUESTS", MIX["prs"], t["gold"]), ("ISSUES", MIX["issues"], t["lang"][2])]
        tot = sum(v for _, v, _ in parts) or 1
        x = mx0
        for lab, v, colr in parts:
            seg = max(4, (mx1 - mx0) * v / tot) if v else 0
            if seg:
                o.append(f'<rect x="{x:.1f}" y="{my0 + 18}" width="{max(2, seg - 3):.1f}" height="8" rx="2" fill="{colr}"/>')
            x += seg
        x = mx0
        for lab, v, colr in parts:
            o.append(f'<rect x="{x}" y="{my0 + 40}" width="8" height="8" rx="2" fill="{colr}"/>' + f7.text(f"{v:,}", 17, x + 14, my0 + 50, t["ink"]) + f4.text(lab, 8.8, x + 14, my0 + 65, t["mu"], "start", 1.3))
            x += (mx1 - mx0) / 3
    _heading(s, mx0, chip_y, "STACK")
    for txt, key, x, y, cw in laid:
        o.append(f'<path d="{cham(x, y, cw, 22, 6, tr=False, bl=False)}" fill="none" stroke="{t[key]}" stroke-opacity=".6"/><rect x="{x + 9}" y="{y + 8.5}" width="5" height="5" fill="{t[key]}" transform="rotate(45 {x + 11.5} {y + 11})"/>'
                 + f6.text(txt.upper(), 10, x + 21, y + 14.9, t["ink"], "start", 1.3))
    return finish(s)
