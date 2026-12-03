"""Two showpieces: GALAXY (365 stars on slowly turning spiral arms) and RIDGES (one breathing line per week)."""
from __future__ import annotations

import math

import terrain
from common import ACTIVE_DAYS, CAL, CMAX, DAYS, TOTAL, curve, font, level, rng
from ui import W, finish, stage


def galaxy(dark: bool, w: int = W) -> str:
    slim = w < 600
    h = 430 if slim else 440
    s = stage(dark, h, "GALAXY", "365 STARS, ONE PER DAY", f"{ACTIVE_DAYS} LIT", w=w)
    t, o, R = s["t"], s["o"], rng(42)
    cx, cy, rmax, arms = (w / 2, 206, 200, 3) if slim else (610, 232, 330, 3)
    k = .78 if slim else 1.0              # star size
    s["defs"].append(f'<radialGradient id="core"><stop offset="0" stop-color="#ffffff" stop-opacity="{.95 if dark else .9}"/><stop offset=".18" stop-color="{t["gold"]}" stop-opacity=".7"/>'
                     f'<stop offset=".55" stop-color="{t["cyan"]}" stop-opacity=".18"/><stop offset="1" stop-color="{t["cyan"]}" stop-opacity="0"/></radialGradient>')
    spot = lambda arm, f, da=0.0, dr=0.0: ((arm % arms) * 2 * math.pi / arms + f * 1.75 * 2 * math.pi + da, rmax * f ** .78 + dr)
    spin: list[str] = []
    for a in range(arms):                                # soft haze along each arm
        pts = [(rad * math.cos(ang), rad * math.sin(ang)) for ang, rad in (spot(a, k / 59, 0, 18) for k in range(60))]
        spin.append(f'<path d="{curve(pts)}" fill="none" stroke="{t["cyan"] if a % 2 else t["gold"]}" stroke-width="{30 if slim else 46}" stroke-linecap="round" opacity="{.1 if dark else .13}" filter="url(#big)"/>')
    dust = []
    for _ in range(380 if slim else 620):
        f = R() ** .8
        ang, rad = spot(int(R() * arms), f, (R() - .5) * (.9 - .5 * f), 14 + (R() - .5) * 34)
        dust.append(f'<circle cx="{rad * math.cos(ang):.1f}" cy="{rad * math.sin(ang):.1f}" r="{.5 + R() * .7:.1f}" opacity="{.12 + R() * .35:.2f}"/>')
    spin.append(f'<g fill="{t["ink"]}">{"".join(dust)}</g>')
    glow, stars, here = [], [], (0.0, 0.0)
    for i, (d, c) in enumerate(DAYS):
        ang, rad = spot(i, 1 - i / 364, (R() - .5) * .16, 30 + (R() - .5) * 10)     # today at the core, a year ago on the rim
        x, y = rad * math.cos(ang), rad * math.sin(ang)
        here = (x, y)
        if not c:
            stars.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.1" fill="{t["mu"]}" opacity=".55"/>')
            continue
        col, rr = s["ramp"][level(c)], (1.8 + 5.2 * math.sqrt(c / CMAX)) * k
        glow.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rr * 2.6:.1f}" fill="{col}" opacity=".3"/>')
        tw = f'class="tw" style="animation-delay:-{R() * 4:.1f}s" ' if i % 4 == 0 else ""
        stars.append(f'<circle {tw}cx="{x:.1f}" cy="{y:.1f}" r="{rr:.1f}" fill="{col}"/><circle cx="{x:.1f}" cy="{y:.1f}" r="{rr * .42:.1f}" fill="#ffffff" opacity=".85"/>')
    spin.append(f'<g filter="url(#soft)">{"".join(glow)}</g>{"".join(stars)}')
    spin.append(f'<circle cx="{here[0]:.1f}" cy="{here[1]:.1f}" r="6" fill="none" stroke="{t["cyan"]}" stroke-width="1.6"><animate attributeName="r" values="5;18" dur="2.2s" repeatCount="indefinite"/><animate attributeName="opacity" values=".9;0" dur="2.2s" repeatCount="indefinite"/></circle>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{100 if slim else 150}" fill="url(#core)"/>')
    o.append(f'<g transform="translate({cx} {cy})"><g><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="150s" repeatCount="indefinite"/>{"".join(spin)}</g></g>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="20" fill="url(#core)" opacity=".7"/>')
    if slim:
        o.append(font("Bold").text(f"{TOTAL:,}", 40, 30, h - 54, t["ink"], "start", -1.4) + font("Medium").text("TODAY AT THE CORE, A YEAR AGO ON THE RIM", 9, 31, h - 35, t["mu"], "start", 1.2))
    else:
        o.append(font("Bold").text(f"{TOTAL:,}", 58, 48, h - 62, t["ink"], "start", -2) + font("Medium").text("CONTRIBUTIONS · TODAY AT THE CORE, A YEAR AGO ON THE RIM", 9.8, 50, h - 39, t["mu"], "start", 1.6))
    return finish(s)


def ridges(dark: bool, w: int = W) -> str:
    slim = w < 600
    c0, ncol, h = terrain.C0, terrain.NCOL, (410 if slim else 470)
    s = stage(dark, h, "RIDGES", f"ONE LINE PER WEEK · {terrain.SPAN}", f"{TOTAL} CONTRIBUTIONS", w=w)
    t, o, R = s["t"], s["o"], rng(7)
    f4 = font("Medium")
    xl, xr, top, bot, amp = (62, w - 22, 140, h - 60, 104) if slim else (170, 830, 150, h - 64, 150)
    inset, lab_x, tail = (26, xl - 10, 0) if slim else (70, xl - 76, 60)     # tail: how far the flat ends run past the plot
    s["defs"].append(f'<linearGradient id="rg" gradientUnits="userSpaceOnUse" x1="{xl}" y1="0" x2="{xr}" y2="0"><stop offset="0" stop-color="{t["gold"]}"/><stop offset="1" stop-color="{t["cyan"]}"/></linearGradient>')
    dx = (xr - xl - 2 * inset) / 6
    seen = None
    for j in range(ncol):
        c = c0 + j
        base = top + j * (bot - top) / max(1, ncol - 1)
        vals = [0 if CAL[c][r]["future"] else CAL[c][r]["c"] for r in range(7)]

        def shape(k: float, wob: float) -> str:
            pts = [(xl - tail, base), (xl, base)] if tail else [(xl, base)]
            pts += [(xl + inset + r * dx + wob * 4 * math.sin(j + r), base - math.sqrt(v / CMAX) * amp * k - (0 if v else 1.2 * math.sin(j * 1.7 + r * 2.1))) for r, v in enumerate(vals)]
            return curve(pts + ([(xr, base), (xr + tail, base)] if tail else [(xr, base)]))
        d0 = shape(1.0, 0)
        close = f"V{h}H{xl - tail}Z"
        if any(vals):                                     # active weeks glow and breathe
            d1, dur, beg = shape(.86 + R() * .08, 1), 4.5 + R() * 3, R() * 4
            an = lambda tail="": f'<animate attributeName="d" values="{d0}{tail};{d1}{tail};{d0}{tail}" dur="{dur:.1f}s" begin="-{beg:.1f}s" repeatCount="indefinite"/>'
            o.append(f'<path d="{d0}{close}" fill="url(#bg)">{an(close)}</path>'
                     f'<path d="{d0}" fill="none" stroke="url(#rg)" stroke-width="6" opacity="{.35 if dark else .22}" filter="url(#soft)">{an()}</path>'
                     f'<path d="{d0}" fill="none" stroke="url(#rg)" stroke-width="2.2" stroke-linecap="round">{an()}</path>')
        else:
            o.append(f'<path d="{d0}{close}" fill="url(#bg)"/><path d="{d0}" fill="none" stroke="{t["mu"]}" opacity=".55"/>')
        m = CAL[c][0]["d"].month
        if m != seen:
            o.append(f4.text(CAL[c][0]["d"].strftime("%b").upper(), 9.5, lab_x, base + 3.4, t["mu"], "end", 1.6))
        seen = m
    for r, lab in enumerate("SMTWTFS"):
        o.append(f4.text(lab, 9.5, xl + inset + r * dx, h - 29, t["mu"], "middle", 1))
    return finish(s)
