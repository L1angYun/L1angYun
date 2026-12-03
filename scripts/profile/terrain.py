"""SKYLINE - the contribution calendar as a hologram of columns on a receding platform."""
from __future__ import annotations

import math

from common import CAL, CMAX, PEAK_DAY, TOTAL, font, level, mix
from ui import W, cham, finish, stage

S = .8
# auto-zoom: start a few weeks before the first active week (at least 20 weeks) so a young calendar
# fills the stage; it widens to the full year by itself as the year fills up.
_first = next((c for c in range(53) if any(d["c"] for d in CAL[c])), 33)
C0 = max(0, min(_first - 3, 53 - 20))
NCOL = 53 - C0
SPAN = "365 DAYS" if C0 == 0 else f"LAST {NCOL} WEEKS"


def pg(pts) -> str:
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)


def terrain(dark: bool, w: int = W) -> str:
    slim = w < 600
    unit = min(32.0, (w - (190 if not slim else 74)) / (NCOL + 3.5))
    AX, AY = unit, unit * .17             # one week along the platform
    BX, BY = -unit * .5, unit * .52       # one day across it (steep enough that rows do not hide each other)
    HMAX = min(126.0, 24 + unit * 3.4)
    OX = (w - (NCOL * AX - 7 * BX)) / 2 - 7 * BX + (14 if not slim else 10)
    OY = 78 + HMAX
    H = round(OY + NCOL * AY + 7 * BY + 64)
    TH = 7                                # the platform is a slab this thick

    def P(c: float, r: float, z: float = 0.0):
        c -= C0
        return OX + c * AX + r * BX, OY + c * AY + r * BY - z

    height = lambda v: 8 + math.sqrt(v / CMAX) * (HMAX - 8)
    s = stage(dark, H, "SKYLINE", SPAN, f"{TOTAL} CONTRIBUTIONS", glow=(w * .68, H * .55, w * .46, H * .5, "glow2"), w=w)
    t, o = s["t"], s["o"]
    f4, f6 = font("Medium"), font("Semibold")
    # four clearly separated steps, cool to warm; faces are opaque so near columns hide far ones
    cols = ([None, "#2c6fa8", "#58c4f6", "#f0c56a", "#fff0c2"] if dark else [None, "#9ccbe8", "#2f95cf", "#e3b455", "#bd8518"])
    shade = t["bg0"] if dark else "#1b2a55"
    k_front, k_side = (.3, .55) if dark else (.14, .3)

    # platform, grid, empty days
    pl = [P(C0 - .5, -.5), P(53.5, -.5), P(53.5, 7.5), P(C0 - .5, 7.5)]
    down = lambda q: (q[0], q[1] + TH)
    o.append(f'<polygon points="{pg([pl[3], pl[2], down(pl[2]), down(pl[3])])}" fill="{t["cyan"]}" fill-opacity="{.2 if dark else .24}" stroke="{t["cyan"]}" stroke-opacity=".5"/>'
             f'<polygon points="{pg([pl[1], pl[2], down(pl[2]), down(pl[1])])}" fill="{t["cyan"]}" fill-opacity="{.1 if dark else .13}" stroke="{t["cyan"]}" stroke-opacity=".5"/>')
    o.append(f'<polygon points="{pg(pl)}" fill="{t["cyan"]}" fill-opacity="{.06 if dark else .08}" stroke="{t["cyan"]}" stroke-opacity=".6"/>')
    grid = "".join(f"M{P(c, 0)[0]:.1f} {P(c, 0)[1]:.1f}L{P(c, 7)[0]:.1f} {P(c, 7)[1]:.1f}" for c in range(C0, 54))
    grid += "".join(f"M{P(C0, r)[0]:.1f} {P(C0, r)[1]:.1f}L{P(53, r)[0]:.1f} {P(53, r)[1]:.1f}" for r in range(8))
    o.append(f'<path d="{grid}" fill="none" stroke="{t["cyan"]}" stroke-opacity=".14" stroke-width=".7"/>')

    # the back wall carries each week's total, like the shadow the columns would cast
    wk = [sum(d["c"] for d in CAL[c] if not d["future"]) for c in range(53)]
    wmax = max(wk[C0:]) or 1
    wall = [P(c + .5, -.5, wk[c] / wmax * HMAX * .82) for c in range(C0, 53)]
    o.append(f'<polygon points="{pg([P(C0 + .5, -.5)] + wall + [P(52.5, -.5)])}" fill="{t["cyan"]}" fill-opacity="{.1 if dark else .13}"/>'
             f'<polyline points="{pg(wall)}" fill="none" stroke="{t["cyan"]}" stroke-opacity=".7" stroke-width="1.2" stroke-linejoin="round"/>')

    # a height scale on the back-left corner, so the columns can be read
    sx, sy = P(C0 - .5, -.5)
    marks = sorted({v for v in (10, 25, 50, CMAX) if v <= CMAX and (v == CMAX or CMAX - v >= CMAX * .18)})
    o.append(f'<path d="M{sx:.1f} {sy:.1f}V{sy - HMAX - 6:.1f}" stroke="{t["mu"]}" stroke-width="1"/>')
    for v in marks:
        y = sy - height(v)
        o.append(f'<path d="M{sx - 5:.1f} {y:.1f}H{sx + 5:.1f}" stroke="{t["gold"] if v == CMAX else t["mu"]}" stroke-width="1"/>'
                 + f4.text(str(v), 9, sx - 9, y + 3.2, t["gold"] if v == CMAX else t["mu"], "end", .4))
    # weekdays down the left edge, months along the near edge
    for r, lab in enumerate("SMTWTFS"):
        x, y = P(C0 - 1.25, r + .5)
        o.append(f4.text(lab, 8.6 if slim else 9.5, x, y + 3.2, t["mu"], "middle"))
    seen, ang = None, math.degrees(math.atan2(AY, AX))
    for c in range(C0, 53):
        m = CAL[c][0]["d"].month
        if m != seen and c > C0:
            x, y = P(c, 8.05)
            y += TH
            mon = CAL[c][0]["d"].strftime("%b").upper()
            msum = sum(d["c"] for col_ in CAL for d in col_ if not d["future"] and (d["d"].year, d["d"].month) == (CAL[c][0]["d"].year, m))
            fs = 9 if slim else 10
            o.append(f'<g transform="rotate({ang:.1f} {x:.1f} {y:.1f})">' + f4.text(mon, fs, x, y + 9, t["mu"], "start", 1.4)
                     + (f6.text(str(msum), fs, x + f4.width(mon, fs, 1.4) + 6, y + 9, t["ink"], "start", .4) if msum and not slim else "") + "</g>")
            t0, t1 = down(P(c, 7.5)), down(P(c, 7.9))
            o.append(f'<path d="M{t0[0]:.1f} {t0[1]:.1f}L{t1[0]:.1f} {t1[1]:.1f}" stroke="{t["mu"]}" opacity=".7"/>')
        seen = m

    # columns, back to front
    peak, tops, today = None, [], None
    a0, a1 = (1 - S) / 2, (1 + S) / 2
    for r in range(7):
        for c in range(C0, 53):
            d = CAL[c][r]
            if d["future"] or not d["c"]:
                continue
            b = [P(c + a0, r + a0), P(c + a1, r + a0), P(c + a1, r + a1), P(c + a0, r + a1)]
            lv = level(d["c"])
            top = [(x, y - height(d["c"])) for x, y in b]
            col = cols[lv]
            edge = mix(col, "#ffffff", .55) if dark else mix(col, "#ffffff", .35)
            o.append(f'<polygon points="{pg([b[3], b[2], top[2], top[3]])}" fill="{mix(col, shade, k_front)}"/>'
                     f'<polygon points="{pg([b[1], b[2], top[2], top[1]])}" fill="{mix(col, shade, k_side)}"/>'
                     f'<polygon points="{pg(top)}" fill="{col}" stroke="{edge}" stroke-width=".8" stroke-linejoin="round"/>'
                     f'<path d="M{top[2][0]:.1f} {top[2][1]:.1f}L{b[2][0]:.1f} {b[2][1]:.1f}" stroke="{mix(col, shade, .7)}" stroke-width=".7"/>')
            tops.append(f'<polygon points="{pg(top)}"/>')
            mid = ((top[0][0] + top[2][0]) / 2, (top[0][1] + top[2][1]) / 2)
            if d["d"] == PEAK_DAY[0]:
                peak = (*mid, d)
            if d["today"]:
                today = mid
    o.append(f'<g class="sweep" fill="#fff" opacity="0">{"".join(tops)}</g>')
    if today:
        o.append(f'<circle cx="{today[0]:.1f}" cy="{today[1]:.1f}" r="5" fill="none" stroke="{t["ink"]}" stroke-width="1.5"><animate attributeName="r" values="4;16" dur="2.2s" repeatCount="indefinite"/><animate attributeName="opacity" values=".9;0" dur="2.2s" repeatCount="indefinite"/></circle>')
    if today:
        tw_ = f4.width("TODAY", 8.6, 1.4)
        o.append(f'<path d="M{today[0]:.1f} {today[1] - 7:.1f}V{today[1] - 20:.1f}" stroke="{t["ink"]}" stroke-opacity=".7"/><rect x="{today[0] - tw_ / 2 - 6:.1f}" y="{today[1] - 35:.1f}" width="{tw_ + 12:.1f}" height="15" rx="3" fill="{t["bg0"]}" fill-opacity=".85" stroke="{t["ink"]}" stroke-opacity=".5"/>'
                 + f4.text("TODAY", 8.6, today[0], today[1] - 24.4, t["ink"], "middle", 1.4))
    o.append(f'<path d="M{(30 if slim else 50)} {H - 34}h14" stroke="{t["cyan"]}" stroke-opacity=".8" stroke-width="1.2"/>'
             + f4.text(f"BACK WALL · WEEKLY TOTALS · BEST {wmax}" if not slim else f"WEEKLY TOTALS · BEST {wmax}", 8.6, (30 if slim else 50) + 20, H - 30.8, t["mu"], "start", 1.4))
    if peak:
        px, py, d = peak
        lab = f"PEAK {d['c']} · {d['d'].strftime('%b %d').upper()}"
        lw = f6.width(lab, 10, 1.6) + 24
        lx = max(24, min(w - lw - 24, px - lw / 2))
        o.append(f'<path d="M{px:.1f} {py - 4:.1f}V{py - 26:.1f}" stroke="{t["gold"]}" stroke-width="1.2" stroke-dasharray="2 3"/>'
                 f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3" fill="{t["gold"]}"><animate attributeName="opacity" values="1;.35;1" dur="2s" repeatCount="indefinite"/></circle>'
                 f'<path d="{cham(lx, py - 50, lw, 24, 6, tr=False, bl=False)}" fill="{t["bg0"]}" stroke="{t["gold"]}"/>' + f6.text(lab, 10, lx + 12, py - 34, t["gold"], "start", 1.6))
    # legend: what the four colours mean
    lx0, ly0 = w - (50 if not slim else 30), H - 34
    o.append(f4.text("MORE", 8.6, lx0, ly0 + 3.2, t["mu"], "end", 1.4))
    x = lx0 - f4.width("MORE", 8.6, 1.4) - 8
    for lv in (4, 3, 2, 1):
        x -= 13
        o.append(f'<rect x="{x:.1f}" y="{ly0 - 5}" width="10" height="10" rx="2" fill="{cols[lv]}"/>')
    o.append(f4.text("LESS", 8.6, x - 7, ly0 + 3.2, t["mu"], "end", 1.4))
    s["style"] += f".sweep{{animation:sw 6s ease-in-out infinite}}@keyframes sw{{0%,100%{{opacity:0}}50%{{opacity:{.22 if dark else .3}}}}}"
    return finish(s)
