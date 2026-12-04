"""SKYLINE - the contribution calendar as a hologram of columns on a receding platform."""
from __future__ import annotations

import math

from common import CAL, CMAX, PEAK_DAY, TOTAL, font, level, mix
import ui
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


def _tops(dark: bool) -> list:
    """One hue per level (cool to warm); every face of a column is derived from its top."""
    return [None, "#2f6fb0", "#5ec8ff", "#e6b450", "#ffe9b0"] if dark else [None, "#9fd0ee", "#3fa0d4", "#e6b54a", "#cf9620"]


def _hit(a, b) -> float:
    """Overlap area of two (x0, y0, x1, y1) rects."""
    return max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))


def _dense(pts, step: float = 2.0) -> list:
    """A polyline resampled every `step` px, for cheap clearance tests against rects."""
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        out += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    return out + list(pts[-1:])


def _inside(box, pts) -> list:
    return [q for q in pts if box[0] <= q[0] <= box[2] and box[1] <= q[1] <= box[3]]


def terrain(dark: bool, w: int = W) -> str:
    slim = w < 600
    pad = ui.pad_of(w)
    f4, f6, f7 = font("Medium"), font("Demibold"), font("Bold")
    unit = min(32.0, (w - (190 if not slim else 74)) / (NCOL + 3.5))
    AX, AY = unit, unit * .17             # one week along the platform
    BX, BY = -unit * .5, unit * .52       # one day across it (steep enough that rows do not hide each other)
    HMAX = min(110.0, 21 + unit * 3)
    TH = 7                                # the platform is a slab this thick
    # horizontal fit: weekday letters on the left, the far corner on the right; a slight left bias on desktop
    left, right = -1.25 * AX + 6.5 * BX - 6, (NCOL + .5) * AX - .5 * BX
    OX = (w - (right - left)) / 2 - left - (0 if slim else 14)
    OX = max(pad - left, min(w - pad - right, OX))
    OY = ui.TOP + 6 + HMAX + .5 * (AY + BY)   # the height axis starts exactly on the common top line
    low = OY + (NCOL + .5) * AY + 7.5 * BY + TH   # the platform's lowest corner
    H = round(low + 24 + (34 if slim else 26))

    def P(c: float, r: float, z: float = 0.0):
        c -= C0
        return OX + c * AX + r * BX, OY + c * AY + r * BY - z

    height = lambda v: 8 + math.sqrt(v / CMAX) * (HMAX - 8)
    gcx = (P(C0, 3.5)[0] + P(53, 3.5)[0]) / 2 + (w * .12 if not slim else w * .08)
    s = stage(dark, H, "SKYLINE", SPAN, f"{TOTAL} CONTRIBUTIONS", glow=(round(gcx), round(H * .56), round(w * .46), round(H * .5), "glow2" if dark else "glow1"), w=w)
    t, o = s["t"], s["o"]
    foot = min(s["safe"], H - (34 if slim else 26))
    cols = _tops(dark)
    shade = "#0b1030" if dark else "#1b2a55"
    k_left, k_right = (.28, .45) if dark else (.14, .28)

    # platform, grid
    pl = [P(C0 - .5, -.5), P(53.5, -.5), P(53.5, 7.5), P(C0 - .5, 7.5)]
    down = lambda q: (q[0], q[1] + TH)
    if dark:
        o.append(f'<polygon points="{pg([pl[3], pl[2], down(pl[2]), down(pl[3])])}" fill="{t["cyan"]}" fill-opacity=".2" stroke="{t["cyan"]}" stroke-opacity=".5"/>'
                 f'<polygon points="{pg([pl[1], pl[2], down(pl[2]), down(pl[1])])}" fill="{t["cyan"]}" fill-opacity=".1" stroke="{t["cyan"]}" stroke-opacity=".5"/>'
                 f'<polygon points="{pg(pl)}" fill="{t["cyan"]}" fill-opacity=".06" stroke="{t["cyan"]}" stroke-opacity=".6"/>')
        gcol, gop = t["cyan"], .14
    else:
        fl, ed = "#e6f1fb", mix(t["cyan"], "#ffffff", .25)
        o.append(f'<polygon points="{pg([pl[3], pl[2], down(pl[2]), down(pl[3])])}" fill="{mix(fl, t["cyan"], .34)}" stroke="{ed}" stroke-linejoin="round"/>'
                 f'<polygon points="{pg([pl[1], pl[2], down(pl[2]), down(pl[1])])}" fill="{mix(fl, t["cyan"], .2)}" stroke="{ed}" stroke-linejoin="round"/>'
                 f'<polygon points="{pg(pl)}" fill="{fl}" stroke="{ed}" stroke-linejoin="round"/>')
        gcol, gop = "#a9c6e6", .6
    grid = "".join(f"M{P(c, 0)[0]:.1f} {P(c, 0)[1]:.1f}L{P(c, 7)[0]:.1f} {P(c, 7)[1]:.1f}" for c in range(C0, 54))
    grid += "".join(f"M{P(C0, r)[0]:.1f} {P(C0, r)[1]:.1f}L{P(53, r)[0]:.1f} {P(53, r)[1]:.1f}" for r in range(8))
    o.append(f'<path d="{grid}" fill="none" stroke="{gcol}" stroke-opacity="{gop}" stroke-width=".7"/>')

    # the back wall carries each week's total, like the shadow the columns would cast
    wk = [sum(d["c"] for d in CAL[c] if not d["future"]) for c in range(53)]
    wmax = max(wk[C0:]) or 1
    last = max((c for c in range(C0, 53) if not CAL[c][0]["future"]), default=52)   # weeks that have not started are not drawn
    wall = [P(c + .5, -.5, wk[c] / wmax * HMAX * .82) for c in range(C0, last + 1)]
    y0, y1 = min(q[1] for q in wall), P(52.5, -.5)[1]
    s["defs"].append(f'<linearGradient id="wallg" gradientUnits="userSpaceOnUse" x1="0" y1="{y0:.1f}" x2="0" y2="{y1:.1f}">'
                     f'<stop offset="0" stop-color="{t["cyan"]}" stop-opacity="{".2" if slim else ".26"}"/><stop offset="1" stop-color="{t["cyan"]}" stop-opacity="0"/></linearGradient>')
    o.append(f'<polygon points="{pg([P(C0 + .5, -.5)] + wall + [P(last + .5, -.5)])}" fill="url(#wallg)"/>'
             f'<polyline points="{pg(wall)}" fill="none" stroke="{t["cyan"]}" stroke-opacity="{".75" if slim else ".6"}" stroke-width="1" stroke-linejoin="round"/>'
             + ("" if slim else f'<g fill="{t["cyan"]}">' + "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1"/>' for (x, y), c in zip(wall, range(C0, last + 1)) if wk[c]) + "</g>"))
    wpts = _dense(wall)

    # a height scale on the back-left corner, so the columns can be read
    sx, sy = P(C0 - .5, -.5)
    marks, kept = sorted({v for v in (10, 25, 50, CMAX) if v <= CMAX}, reverse=True), []
    for v in marks:                       # the maximum always stays; a tick closer than 10px to the one above is dropped
        if not kept or height(kept[-1]) - height(v) >= 10:
            kept.append(v)
    o.append(f'<path d="M{sx:.1f} {sy:.1f}V{sy - HMAX - 6:.1f}" stroke="{t["mu2"]}" stroke-width="1"/>')
    for v in kept:
        y, top = sy - height(v), v == CMAX
        o.append(f'<path d="M{sx - 5:.1f} {y:.1f}H{sx + (5 if top else 0):.1f}" stroke="{t["gold"] if top else t["mu2"]}" stroke-width="1"/>'
                 + (f6 if top else f4).text(str(v), ui.MICRO, sx - 9, ui.mid(y, ui.MICRO), t["goldT"] if top else t["mu"], "end", .4))
    # weekdays down the left edge, months along the near edge
    for r, lab in enumerate("SMTWTFS"):
        if slim and r not in (1, 3, 5):
            continue
        x, y = P(C0 - 1.25, r + .5)
        o.append(f4.text(lab, ui.MICRO if slim else 10, x, ui.mid(y, 10), t["mu"], "middle"))
    seen, ang = None, math.degrees(math.atan2(AY, AX))
    xend = P(53.5, 7.5)[0]
    for c in range(C0, 53):
        m = CAL[c][0]["d"].month
        if m != seen and c > C0:
            x, y = P(c, 8.05)
            y += TH
            mon = CAL[c][0]["d"].strftime("%b").upper()
            msum = sum(d["c"] for col_ in CAL for d in col_ if not d["future"] and (d["d"].year, d["d"].month) == (CAL[c][0]["d"].year, m))
            fs = ui.MICRO if slim else 10
            parts = [(mon, "Medium", fs, t["mu"], 1.4)] + ([(str(msum), "Demibold", fs, t["ink"], .4)] if msum and not slim else [])
            lab, lw_ = ui.run(x, y + 9, parts, gap=6)
            if x + lw_ > xend + 2 and len(parts) > 1:
                lab, lw_ = ui.run(x, y + 9, parts[:1])
            if x + lw_ <= xend + 2:        # a month that starts on the last week has no room for a label
                o.append(f'<g transform="rotate({ang:.1f} {x:.1f} {y:.1f})">{lab}</g>')
            t0, t1 = down(P(c, 7.5)), down(P(c, 7.9))
            o.append(f'<path d="M{t0[0]:.1f} {t0[1]:.1f}L{t1[0]:.1f} {t1[1]:.1f}" stroke="{t["mu2"]}"/>')
        seen = m

    # columns, back to front
    peak, today, boxes = None, None, []
    a0, a1 = (1 - S) / 2, (1 + S) / 2
    edges = [None] + [(mix(c_, "#ffffff", .45) if dark else mix(c_, t["ink"], .35)) for c_ in cols[1:]]
    for r in range(7):
        for c in range(C0, 53):
            d = CAL[c][r]
            if d["future"] or not d["c"]:
                continue
            b = [P(c + a0, r + a0), P(c + a1, r + a0), P(c + a1, r + a1), P(c + a0, r + a1)]
            lv = level(d["c"])
            top = [(x, y - height(d["c"])) for x, y in b]
            col, edge = cols[lv], edges[lv]
            side = f' stroke="{edge}" stroke-width=".6" stroke-linejoin="round"' if not dark else ""
            sh, kl, kr = ("#5a3d10", .22, .4) if dark and lv >= 3 else (shade, k_left, k_right)   # warm faces stay golden, never grey
            o.append(f'<polygon points="{pg([b[3], b[2], top[2], top[3]])}" fill="{mix(col, sh, kl)}"{side}/>'
                     f'<polygon points="{pg([b[1], b[2], top[2], top[1]])}" fill="{mix(col, sh, kr)}"{side}/>'
                     f'<polygon class="sw{lv}" points="{pg(top)}" fill="{col}" stroke="{edge}" stroke-width=".6" stroke-linejoin="round"/>')
            boxes.append((b[3][0], top[0][1], b[1][0], b[2][1]))
            mid = ((top[0][0] + top[2][0]) / 2, (top[0][1] + top[2][1]) / 2)
            if d["d"] == PEAK_DAY[0]:
                peak = (*mid, d)
            if d["today"]:
                today = mid

    # PEAK and TODAY share one tag: chamfered TL+BR, card backing, 10 Demibold
    TS, TLS, THH = 10, 1.2, 20

    def tagbox(x, y, wd, stroke):
        return f'<path d="{cham(x, y, wd, THH, 5, tr=False, bl=False)}" fill="{t["card"]}" fill-opacity=".92" stroke="{stroke}"/>'

    avoid = []
    if peak:
        px, py, d = peak
        parts = [("PEAK", "Demibold", TS, t["goldT"], TLS), (str(d["c"]), "Bold", TS, t["ink"], .4),
                 ("· " + d["d"].strftime("%b %d").upper(), "Demibold", TS, t["goldT"], TLS)]
        lw = ui.run(0, 0, parts)[1] + 20
        lx = max(pad, min(w - pad - lw, px - lw / 2))
        ty = max(ui.TOP - 12, py - 50)
        if py - (ty + THH) < 8:           # no room above the column: sit beside it instead
            ty = max(ui.TOP - 12, py - THH / 2)
            lx = px + 12 if px + 12 + lw <= w - pad else px - 12 - lw
            lead = f'<path d="M{px:.1f} {py:.1f}H{(lx if lx > px else lx + lw):.1f}" stroke="{t["gold"]}" stroke-width="1.2" stroke-dasharray="2 3"/>'
        else:
            lead = f'<path d="M{px:.1f} {py - 5:.1f}V{ty + THH:.1f}" stroke="{t["gold"]}" stroke-width="1.2" stroke-dasharray="2 3"/>'
            near = lambda x_, y_: _inside((x_ - 8, y_ - 8, x_ + lw + 8, y_ + THH + 8), wpts)
            hit = near(lx, ty)
            if hit:                       # keep 8px between the tag and the back wall: slide sideways, else lift
                opts = [x_ for x_ in (min(q[0] for q in hit) - 9 - lw, max(q[0] for q in hit) + 9)
                        if pad <= x_ <= w - pad - lw and x_ + 10 <= px <= x_ + lw - 10 and not near(x_, ty)]
                if opts:
                    lx = min(opts, key=lambda x_: abs(x_ + lw / 2 - px))
                else:
                    ty = max(ui.TOP - 12, min(q[1] for q in hit) - 9 - THH)
            lead = f'<path d="M{px:.1f} {py - 5:.1f}V{ty + THH:.1f}" stroke="{t["gold"]}" stroke-width="1.2" stroke-dasharray="2 3"/>'
        o.append(lead + f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3" fill="{t["gold"]}" stroke="{t["card"]}" stroke-width="1"><animate attributeName="opacity" values="1;.35;1" dur="2s" repeatCount="indefinite"/></circle>'
                 + tagbox(lx, ty, lw, t["gold"]) + ui.run(lx + 10, ui.mid(ty + THH / 2, TS), parts)[0])
        avoid = [(lx - 6, ty - 6, lx + lw + 6, ty + THH + 6), (px - 6, ty, px + 6, py + 6)]
    if today:
        tx, ty0 = today
        tw_ = f6.width("TODAY", TS, TLS) + 20
        best = None
        clr = 6 if slim else 8            # clearance kept to roofs, the back wall and the PEAK tag
        for dy in range(18, int(HMAX) + 60, 3):   # right of, left of, above the column or against the right margin, nearest first
            for side, x in ((1, tx + 10), (-1, tx - 10 - tw_), (0, tx - tw_ / 2), (0, tx - 12), (0, w - pad - tw_)):
                y = ty0 - dy - THH / 2 if side else ty0 - dy - THH
                if x < pad or x + tw_ > w - pad or y < ui.TOP - 12 or (not side and not x + 8 <= tx <= x + tw_ - 8):
                    continue
                box = (x - clr, y - clr, x + tw_ + clr, y + THH + clr)
                cost = (4 * sum(_hit(box, b_) for b_ in boxes) + 50 * sum(_hit(box, a_) for a_ in avoid)
                        + 60 * len(_inside(box, wpts)) + dy * .5 + (6 if side < 0 else 0))
                if best is None or cost < best[0] - .01:
                    best = (cost, x, y, side, dy)
        o.append(f'<circle cx="{tx:.1f}" cy="{ty0:.1f}" r="5" fill="none" stroke="{t["cyan"] if not dark else t["ink"]}" stroke-width="1.5"><animate attributeName="r" values="4;16" dur="2.2s" repeatCount="indefinite"/><animate attributeName="opacity" values=".9;0" dur="2.2s" repeatCount="indefinite"/></circle>'
                 f'<circle cx="{tx:.1f}" cy="{ty0:.1f}" r="2.5" fill="{t["cyan"]}" stroke="{t["card"]}" stroke-width="1"/>')
        if best:
            _, x, y, side, dy = best
            if side:
                ex = x if side > 0 else x + tw_
                lead = f'M{tx:.1f} {ty0 - 5:.1f}V{y + THH / 2:.1f}H{ex:.1f}'
            else:
                lead = f'M{tx:.1f} {ty0 - 5:.1f}V{y + THH:.1f}'
            o.append(f'<path d="{lead}" fill="none" stroke="{t["cyan"]}" stroke-width="1.2"/>' + tagbox(x, y, tw_, t["cyan"])
                     + f6.text("TODAY", TS, x + 10, ui.mid(y + THH / 2, TS), t["ink"], "start", TLS))

    # footer: what the back wall is, and what the four colours mean
    lx0 = w - pad
    leg = [f4.text("MORE", ui.MICRO, lx0, ui.mid(foot - 3.4, ui.MICRO), t["mu"], "end", ui.LS_MICRO)]
    x = lx0 - f4.width("MORE", ui.MICRO, ui.LS_MICRO) - 8
    for lv in (4, 3, 2, 1):
        x -= 13
        leg.append(f'<rect x="{x:.1f}" y="{foot - 8.4:.1f}" width="10" height="10" rx="2" fill="{cols[lv]}"' + ("" if dark else f' stroke="{edges[lv]}" stroke-width=".6"') + "/>")
    leg.append(f4.text("LESS", ui.MICRO, x - 7, foot, t["mu"], "end", ui.LS_MICRO))
    room = x - 7 - f4.width("LESS", ui.MICRO, ui.LS_MICRO) - 16 - (pad + 20)
    note = next((v for v in (f"BACK WALL · WEEKLY TOTALS · BEST {wmax}", f"WEEKLY TOTALS · BEST {wmax}", "WEEKLY TOTALS")
                 if f4.width(v, ui.MICRO, ui.LS_MICRO) <= room), "")
    if note:
        o.append(f'<path d="M{pad} {foot - 3.4:.1f}h14" stroke="{t["cyan"]}" stroke-opacity=".8" stroke-width="1.2"/>'
                 + f4.text(note, ui.MICRO, pad + 20, foot, t["mu"], "start", ui.LS_MICRO))
    o += leg
    # a slow shimmer: each roof brightens towards white and back (the roof itself, so hidden columns never show through)
    s["style"] += "".join(f".sw{lv}{{animation:sw{lv} 6s ease-in-out infinite}}@keyframes sw{lv}{{50%{{fill:{mix(cols[lv], '#ffffff', .24)}}}}}" for lv in (1, 2, 3, 4))
    return finish(s)
