"""SKYLINE - the contribution calendar as a hologram of columns on a receding platform."""
from __future__ import annotations

import math

from common import CAL, CMAX, PEAK_DAY, TOTAL, font, level, mix, n, rng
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
    unit = min(30.0, (w - (168 if w >= 600 else 56)) / (NCOL + 3.75))
    AX, AY = unit, unit * .162            # one week along the platform
    BX, BY = -unit * .535, unit * .478    # one day across it
    HMAX = min(150.0, 30 + unit * 4.2)
    OX = (w - (NCOL * AX - 7 * BX)) / 2 - 7 * BX
    OY = 74 + HMAX
    H = round(OY + NCOL * AY + 7 * BY + 56)

    def P(c: float, r: float, z: float = 0.0):
        c -= C0
        return OX + c * AX + r * BX, OY + c * AY + r * BY - z

    s = stage(dark, H, "SKYLINE", SPAN, f"{TOTAL} CONTRIBUTIONS", glow=(w * .7, 230, w * .46, 230, "glow2"), w=w)
    t, o, R = s["t"], s["o"], rng(365)
    f4, f6 = font("Medium"), font("Semibold")
    cols = s["ramp"]
    for i in (1, 2, 3, 4):
        s["defs"].append(f'<linearGradient id="b{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{cols[i]}" stop-opacity="{.78 if dark else .82}"/><stop offset="1" stop-color="{cols[i]}" stop-opacity="{.06 if dark else .14}"/></linearGradient>')
    # platform + grid
    pl = [P(C0 - .5, -.5), P(53.3, -.5), P(53.3, 7.3), P(C0 - .5, 7.3)]
    o.append(f'<polygon points="{pg(pl)}" fill="{t["cyan"]}" fill-opacity=".05" stroke="{t["cyan"]}" stroke-opacity=".55"/>')
    grid = "".join(f"M{P(c, -.1)[0]:.1f} {P(c, -.1)[1]:.1f}L{P(c, 6.9)[0]:.1f} {P(c, 6.9)[1]:.1f}" for c in range(C0, 54, 2 if NCOL < 30 else 4))
    grid += "".join(f"M{P(C0 - .1, r)[0]:.1f} {P(C0 - .1, r)[1]:.1f}L{P(52.9, r)[0]:.1f} {P(52.9, r)[1]:.1f}" for r in range(8))
    o.append(f'<path d="{grid}" fill="none" stroke="{t["cyan"]}" stroke-opacity=".16" stroke-width=".8"/>')
    # columns, back to front
    peak, tops = None, []
    a0, a1 = (1 - S) / 2, (1 + S) / 2
    for r in range(7):
        for c in range(C0, 53):
            d = CAL[c][r]
            if d["future"]:
                continue
            b = [P(c + a0, r + a0), P(c + a1, r + a0), P(c + a1, r + a1), P(c + a0, r + a1)]
            if not d["c"]:
                o.append(f'<polygon points="{pg(b)}" fill="none" stroke="{t["cyan"]}" stroke-opacity=".2" stroke-width=".7"/>')
                continue
            lv = level(d["c"])
            h = 9 + math.sqrt(d["c"] / CMAX) * (HMAX - 9)
            top = [(x, y - h) for x, y in b]
            col = cols[lv]
            o.append(f'<polygon points="{pg([b[3], b[2], top[2], top[3]])}" fill="url(#b{lv})"/><polygon points="{pg([b[1], b[2], top[2], top[1]])}" fill="url(#b{lv})" opacity=".62"/>'
                     f'<polygon points="{pg(top)}" fill="{col}" fill-opacity=".92"/>'
                     f'<path d="M{top[3][0]:.1f} {top[3][1]:.1f}L{top[2][0]:.1f} {top[2][1]:.1f}L{top[1][0]:.1f} {top[1][1]:.1f}M{top[2][0]:.1f} {top[2][1]:.1f}L{b[2][0]:.1f} {b[2][1]:.1f}" fill="none" '
                     f'stroke="{mix(col, "#ffffff", .5) if dark else mix(col, "#000000", .2)}" stroke-width=".7" stroke-opacity=".8"/>')
            tops.append(f'<polygon points="{pg(top)}"/>')
            mid = ((top[0][0] + top[2][0]) / 2, (top[0][1] + top[2][1]) / 2)
            if d["d"] == PEAK_DAY[0]:
                peak = (*mid, d)
            if d["today"]:
                o.append(f'<circle cx="{mid[0]:.1f}" cy="{mid[1]:.1f}" r="5" fill="none" stroke="{t["cyan"]}" stroke-width="1.5"><animate attributeName="r" values="4;16" dur="2.2s" repeatCount="indefinite"/><animate attributeName="opacity" values=".9;0" dur="2.2s" repeatCount="indefinite"/></circle>')
    o.append(f'<g class="sweep" fill="#fff" opacity="0">{"".join(tops)}</g>')
    s0, s1 = P(C0, -.6), P(C0, 7.4)
    o.append(f'<g class="scan"><path d="M{s0[0]:.1f} {s0[1]:.1f}L{s1[0]:.1f} {s1[1]:.1f}" stroke="{t["cyan"]}" stroke-width="1.6"/>'
             f'<polygon points="{pg([s0, s1, (s1[0], s1[1] - HMAX), (s0[0], s0[1] - HMAX)])}" fill="{t["cyan"]}" opacity=".07"/></g>')
    # month ticks along the near edge
    seen, ang = None, math.degrees(math.atan2(AY, AX))
    for c in range(C0, 53):
        m = CAL[c][0]["d"].month
        if m != seen and c > C0:
            x, y = P(c, 7.9)
            o.append(f'<g transform="rotate({ang:.1f} {x:.1f} {y:.1f})">' + f4.text(CAL[c][0]["d"].strftime("%b").upper(), 8.4 if NCOL > 30 or w < 600 else 10, x, y + 9, t["mu"], "start", 1.4) + "</g>")
            t0, t1 = P(c, 7.3), P(c, 7.7)
            o.append(f'<path d="M{t0[0]:.1f} {t0[1]:.1f}L{t1[0]:.1f} {t1[1]:.1f}" stroke="{t["mu"]}" opacity=".7"/>')
        seen = m
    if peak:
        px, py, d = peak
        lab = f"PEAK {d['c']} · {d['d'].strftime('%b %d').upper()}"
        lw = f6.width(lab, 9.5, 1.6) + 22
        lx = max(24, min(w - lw - 24, px - lw / 2))
        o.append(f'<path d="M{px:.1f} {py - 4:.1f}V{py - 30:.1f}" stroke="{t["cyan"]}" stroke-width="1.2" stroke-dasharray="2 3"/><circle cx="{px:.1f}" cy="{py:.1f}" r="3" fill="{t["cyan"]}"/>'
                 f'<path d="{cham(lx, py - 52, lw, 22, 6, tr=False, bl=False)}" fill="{t["bg0"]}" stroke="{t["gold"]}"/>' + f6.text(lab, 9.5, lx + 11, py - 37, t["gold"], "start", 1.6))
        for _ in range(16):
            o.append(f'<circle class="mote" style="animation-delay:-{R() * 6:.1f}s;animation-duration:{4 + R() * 4:.1f}s" cx="{px + (R() - .5) * min(150, w * .3):.1f}" cy="{py + 10 + R() * 70:.1f}" r="{1 + R() * 1.4:.1f}" fill="{t["cyan"]}"/>')
    s["style"] += (".mote{animation:mo 6s linear infinite}@keyframes mo{0%{transform:translateY(0);opacity:0}15%{opacity:.8}100%{transform:translateY(-120px);opacity:0}}"
                   f".sweep{{animation:sw 7s ease-in-out infinite}}@keyframes sw{{0%,100%{{opacity:0}}50%{{opacity:{.34 if dark else .5}}}}}"
                   f".scan{{animation:sc 9s linear infinite}}@keyframes sc{{0%{{transform:translate(0,0);opacity:0}}6%{{opacity:1}}94%{{opacity:1}}100%{{transform:translate({NCOL * AX:.0f}px,{NCOL * AY:.0f}px);opacity:0}}}}")
    return finish(s)
