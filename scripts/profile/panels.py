"""Two showpieces: GALAXY (365 stars on slowly turning spiral arms) and RIDGES (one breathing line per week)."""
from __future__ import annotations

import math

import terrain
import datetime as dt

from common import ACTIVE_DAYS, CAL, CMAX, DAYS, PEAK_DAY, STATS, TOTAL, curve, font, level, rng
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
    glow, stars, here, pos = [], [], (0.0, 0.0), {}
    for i, (d, c) in enumerate(DAYS):
        ang, rad = spot(i, 1 - i / 364, (R() - .5) * .16, 30 + (R() - .5) * 10)     # today at the core, a year ago on the rim
        x, y = rad * math.cos(ang), rad * math.sin(ang)
        here = (x, y)
        pos[d] = (x, y)
        if not c:
            stars.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.1" fill="{t["mu"]}" opacity=".55"/>')
            continue
        col, rr = s["ramp"][level(c)], (1.8 + 5.2 * math.sqrt(c / CMAX)) * k
        glow.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rr * 2.6:.1f}" fill="{col}" opacity=".3"/>')
        tw = f'class="tw" style="animation-delay:-{R() * 4:.1f}s" ' if i % 4 == 0 else ""
        stars.append(f'<circle {tw}cx="{x:.1f}" cy="{y:.1f}" r="{rr:.1f}" fill="{col}"/><circle cx="{x:.1f}" cy="{y:.1f}" r="{rr * .42:.1f}" fill="#ffffff" opacity=".85"/>')
    f4, f6 = font("Medium"), font("Semibold")

    def upright(x: float, y: float, inner: str) -> str:      # labels ride the rotation but stay level
        return (f'<g transform="translate({x:.1f} {y:.1f})"><g><animateTransform attributeName="transform" type="rotate" from="0" to="-360" dur="150s" repeatCount="indefinite"/>{inner}</g></g>')

    # the longest streak, joined up into a constellation
    lines = []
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
                lines.append(f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in pts)}" fill="none" stroke="{t["gold"]}" stroke-opacity=".75" stroke-width="1" stroke-dasharray="1 3" stroke-linecap="round"/>')
        mx, my_ = max(run, key=lambda q: q[0] ** 2 + q[1] ** 2)
        lab = f"LONGEST STREAK · {STATS['longest_streak']}D"
        lines.append(upright(mx, my_, f6.text(lab, 8.8, 12 * k, -10 * k, t["gold"], "start", 1.4)))
    spin.append("".join(lines))
    spin.append(f'<g filter="url(#soft)">{"".join(glow)}</g>{"".join(stars)}')
    if PEAK_DAY[1] and PEAK_DAY[0] in pos:                     # the brightest star gets a name
        bx, by = pos[PEAK_DAY[0]]
        lab = f"{PEAK_DAY[0].strftime('%b %d').upper()} · {PEAK_DAY[1]}"
        spin.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{13 * k:.1f}" fill="none" stroke="{t["gold"]}" stroke-width="1.2" stroke-dasharray="3 3"/>'
                    + ("" if slim else upright(bx, by, f'<path d="M{9 * k:.1f} {9 * k:.1f}l{9 * k:.1f} {9 * k:.1f}h{f6.width(lab, 8.8, 1.4) + 6:.1f}" fill="none" stroke="{t["gold"]}" stroke-opacity=".8"/>' + f6.text(lab, 8.8, 21 * k, 15 * k, t["ink"], "start", 1.4))))
    spin.append(f'<circle cx="{here[0]:.1f}" cy="{here[1]:.1f}" r="6" fill="none" stroke="{t["cyan"]}" stroke-width="1.6"><animate attributeName="r" values="5;18" dur="2.2s" repeatCount="indefinite"/><animate attributeName="opacity" values=".9;0" dur="2.2s" repeatCount="indefinite"/></circle>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{100 if slim else 150}" fill="url(#core)"/>')
    for months in (3, 6, 9):                                 # how far out is how long ago
        rr_ = rmax * (months / 12) ** .78 + 30
        o.append(f'<circle cx="{cx}" cy="{cy}" r="{rr_:.1f}" fill="none" stroke="{t["line"]}" stroke-opacity="{t["la"] * .9:.3f}" stroke-dasharray="2 7"/>')
        if not slim:
            lab = f"{months} MONTHS AGO"
            lx = cx - rr_ * math.cos(math.radians(24))
            ly = cy + rr_ * math.sin(math.radians(24))
            o.append(f'<rect x="{lx - font("Medium").width(lab, 8.2, 1.4) / 2 - 5:.1f}" y="{ly - 7:.1f}" width="{font("Medium").width(lab, 8.2, 1.4) + 10:.1f}" height="13" fill="url(#bg)"/>' + font("Medium").text(lab, 8.2, lx, ly + 3, t["mu"], "middle", 1.4))
    o.append(f'<g transform="translate({cx} {cy})"><g><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="150s" repeatCount="indefinite"/>{"".join(spin)}</g></g>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="20" fill="url(#core)" opacity=".7"/>')
    s["defs"].append(f'<linearGradient id="comet" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{t["ink"]}" stop-opacity="0"/><stop offset="1" stop-color="{t["ink"]}"/></linearGradient>')
    o.append(f'<g opacity="0"><animateMotion dur="13s" repeatCount="indefinite" keyPoints="0;0;1;1" keyTimes="0;.74;.84;1" calcMode="linear" path="M{w * .12:.0f} 92L{w * .5:.0f} {h * .62:.0f}" rotate="auto"/>'
             f'<animate attributeName="opacity" values="0;0;.9;0;0" keyTimes="0;.74;.78;.84;1" dur="13s" repeatCount="indefinite"/><rect x="-70" y="-.8" width="70" height="1.6" rx=".8" fill="url(#comet)"/></g>')
    if not slim:                                             # how big a star is for how busy a day
        for idx, v in enumerate([CMAX, 10, 1] if CMAX > 10 else [CMAX, 1]):
            lx_, rr_ = w - 62 - idx * 50, (1.8 + 5.2 * math.sqrt(v / CMAX)) * k
            o.append(f'<circle cx="{lx_}" cy="{h - 44}" r="{rr_:.1f}" fill="{s["ramp"][level(v)]}"/><circle cx="{lx_}" cy="{h - 44}" r="{rr_ * .42:.1f}" fill="#fff" opacity=".85"/>'
                     + f4.text(str(v), 8.8, lx_ - rr_ - 6, h - 40.8, t["mu"], "end", .4))
        o.append(f4.text("PER DAY", 8.6, w - 62 - (3 if CMAX > 10 else 2) * 50 + 14, h - 40.8, t["mu"], "end", 1.6))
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
    seen, totals, summit = None, [], None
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
        if sum(vals) and not slim:
            totals.append((base, sum(vals)))
        for r in range(7):
            if CAL[c][r]["d"] == PEAK_DAY[0] and PEAK_DAY[1]:
                summit = (xl + inset + r * dx, base - amp)
    for r, lab in enumerate("SMTWTFS"):
        o.append(f4.text(lab, 9.5, xl + inset + r * dx, h - 29, t["mu"], "middle", 1))
    if summit:                                               # the year's highest point gets a flag
        lab = f"{PEAK_DAY[1]} · {PEAK_DAY[0].strftime('%b %d').upper()}"
        o.append(f'<path d="M{summit[0]:.1f} {summit[1] - 5:.1f}V{summit[1] - 20:.1f}" stroke="{t["gold"]}" stroke-dasharray="2 3"/><circle cx="{summit[0]:.1f}" cy="{summit[1]:.1f}" r="3.2" fill="{t["gold"]}"><animate attributeName="opacity" values="1;.35;1" dur="2s" repeatCount="indefinite"/></circle>'
                 + font("Semibold").text(lab, 9.2, summit[0], summit[1] - 25, t["gold"], "middle", 1.4))
    if totals:                                               # each active week's total, the best one in gold
        best = max(v for _, v in totals)
        tx0 = xr + tail + 10
        o.append(f4.text("WEEK", 8.6, tx0 + 22, top - 20, t["mu"], "end", 1.6))
        for base, v in totals:
            hot = v == best
            o.append((font("Semibold") if hot else f4).text(str(v), 8.8, tx0 + 22, base + 3.1, t["gold"] if hot else t["mu"], "end", .2)
                     + f'<rect x="{tx0 + 28}" y="{base - 1.5}" width="{3 + 20 * v / best:.1f}" height="3" rx="1.5" fill="{t["gold"] if hot else t["cyan"]}" opacity="{1 if hot else .75}"/>')
    return finish(s)
