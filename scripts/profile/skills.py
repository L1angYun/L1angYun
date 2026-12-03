"""SKILL TREE - every detected language on its branch, placed by how much code there is (log scale)."""
from __future__ import annotations

import math

import config
from common import STATS, font
from ui import W, finish, stage

_BRANCH_OF = {name.strip(): b for b, names in config.BRANCHES.items() for name in names.split(",")}


def _size(v: int) -> str:
    if v >= 1e6:
        return f"{v / 1e6:.1f}".rstrip("0").rstrip(".") + " MB"
    if v >= 1e3:
        return f"{v / 1e3:.0f} KB"
    return f"{v} B"


def skills(dark: bool, w: int = W) -> str:
    slim = w < 600
    langs = STATS["languages"]
    total = sum(langs.values()) or 1
    lanes: dict[str, list] = {}
    for name, v in langs.items():
        if v > 0:
            lanes.setdefault(_BRANCH_OF.get(name, "OTHER"), []).append((name, v))
    order = sorted(lanes, key=lambda b: -sum(v for _, v in lanes[b]))
    for b in order:
        lanes[b].sort(key=lambda kv: kv[1])
    tx, X0, X1, top, LH, gap = (36, 112, w - 48, 128, 68, 74) if slim else (72, 268, w - 96, 122, 52, 116)
    h = round(top + (len(order) - 1) * LH + (92 if slim else 78))
    s = stage(dark, h, "SKILL TREE", "EVERY LANGUAGE, BY HOW MUCH CODE", f"{len(langs)} LANGUAGES", w=w, glow=(w * .8, top + 40, w * .4, 220, "glow2"))
    t, o = s["t"], s["o"]
    f4, f6, f7 = font("Medium"), font("Semibold"), font("Bold")
    cols = [t["cyan"], t["lang"][0], t["lang"][2], t["lang"][3], t["gold"], t["lang"][1], t["mu"]]
    lo, hi = 2.3, math.log10(max(langs.values())) + .08
    X = lambda v: X0 + (math.log10(max(v, 200)) - lo) / (hi - lo) * (X1 - X0)
    ybot = top + (len(order) - 1) * LH + (46 if slim else 34)

    # how far each language has come: bands along the size axis
    bands = [(0, "TRIED" if slim else "TRIED IT"), (1e4, "USED" if slim else "USED IT"), (1e5, "SHIPPED" if slim else "SHIPPED WITH IT"), (1e6, "DAILY" if slim else "LIVE IN IT")]
    for i, (v, lab) in enumerate(bands):
        x0 = X(v) if v else X0 - 36
        x1 = X(bands[i + 1][0]) if i + 1 < len(bands) else X1 + 36
        if x0 >= x1:
            continue
        if v:
            o.append(f'<path d="M{x0:.1f} {top - 30}V{ybot}" stroke="{t["line"]}" stroke-opacity="{t["la"]}" stroke-dasharray="2 5"/>'
                     + f4.text(_size(int(v)), 8.6, x0, ybot + 14, t["mu"], "middle", 1))
        if i % 2:
            o.append(f'<rect x="{x0:.1f}" y="{top - 30}" width="{x1 - x0:.1f}" height="{ybot - top + 30}" fill="{t["line"]}" opacity="{t["la"] * .16:.3f}"/>')
        o.append(f4.text(lab, 8.6, (x0 + x1) / 2, ybot + (28 if slim else 14), t["cyan"] if v >= 1e6 else t["mu"], "middle", 1.6))

    # the size axis itself, with 2x and 5x ticks between the decades
    ax0, ax1 = X0 - 36, X1 + 36
    ticks = "".join(f"M{X(m * 10 ** e):.1f} {ybot}v{4 if m == 1 else 2.5}" for e in range(2, 8) for m in (1, 2, 5) if ax0 <= X(m * 10 ** e) <= ax1 and m * 10 ** e >= 500)
    o.append(f'<path d="M{ax0:.1f} {ybot}H{ax1:.1f}{ticks}" fill="none" stroke="{t["line"]}" stroke-opacity="{t["la"] * 1.4:.2f}"/>')

    # trunk
    ys = [top + i * LH for i in range(len(order))]
    o.append(f'<path d="M{tx} {ys[0]}V{ys[-1]}" stroke="{t["gold"]}" stroke-opacity=".7" stroke-width="1.6"/>')
    for i, b in enumerate(order):
        y, col, items = ys[i], cols[i % len(cols)], lanes[b]
        xs = [X(v) for _, v in items]
        for k in range(1, len(xs)):                          # keep neighbours apart...
            xs[k] = max(xs[k], xs[k - 1] + gap)
        if xs[-1] > X1:                                      # ...without leaving the plot
            xs[-1] = X1
            for k in range(len(xs) - 2, -1, -1):
                xs[k] = min(xs[k], xs[k + 1] - gap)
        share = sum(v for _, v in items) / total
        lane = f"M{tx} {y}H{xs[-1]:.1f}"
        o.append(f'<path d="{lane}" stroke="{col}" stroke-width="5" opacity="{.2 if dark else .14}" filter="url(#soft)"/><path d="{lane}" stroke="{col}" stroke-width="1.6" stroke-opacity=".75"/>'
                 f'<path d="M{tx} {y - 5}l5 5l-5 5l-5 -5z" fill="{t["bg0"]}" stroke="{t["gold"]}" stroke-width="1.5"/>')
        pct = f"{share * 100:.0f}%" if share >= .01 else "<1%"
        px_ = tx + 14 + f6.width(b, 10.5, 2) + 8
        o.append(f6.text(b, 10.5, tx + 14, y - 9, t["ink"], "start", 2) + f4.text(pct, 9.2, px_, y - 9, col, "start", .6)
                 + f4.text(_size(sum(v for _, v in items)), 8.6, px_ + f4.width(pct, 9.2, .6) + 8, y - 9, t["mu"], "start", .5))
        # the stretch to the next band is still locked: a dotted line and a hollow node
        nxt = next((bv for bv in (1e4, 1e5, 1e6) if bv > items[-1][1]), None)
        if nxt and X(nxt) - xs[-1] > 34:
            gx_ = X(nxt)
            o.append(f'<path d="M{xs[-1] + 14:.1f} {y}H{gx_ - 7:.1f}" stroke="{col}" stroke-opacity=".5" stroke-dasharray="1.5 5" stroke-linecap="round"/>'
                     f'<path d="M{gx_:.1f} {y - 5}l5 5l-5 5l-5 -5z" fill="none" stroke="{col}" stroke-opacity=".7" stroke-linejoin="round"/>')
        o.append(f'<circle r="2.6" fill="{col}"><animateMotion dur="{2.6 + (xs[-1] - tx) / 260:.1f}s" begin="-{i * .7:.1f}s" repeatCount="indefinite" path="{lane}"/>'
                 f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.1;.85;1" dur="{2.6 + (xs[-1] - tx) / 260:.1f}s" begin="-{i * .7:.1f}s" repeatCount="indefinite"/></circle>')
        for k, ((name, v), x) in enumerate(zip(items, xs)):
            norm = (math.log10(max(v, 200)) - lo) / (hi - lo)
            r = (6 if slim else 6.5) + (7 if slim else 8.5) * norm
            top_dog = v >= 1e6
            dia = lambda q: f"M{x:.1f} {y - q:.1f}l{q:.1f} {q:.1f}l{-q:.1f} {q:.1f}l{-q:.1f} {-q:.1f}z"
            if top_dog:
                o.append(f'<path d="{dia(r + 7)}" fill="{col}" opacity=".3" filter="url(#soft)"/><path d="{dia(r + 5)}" fill="none" stroke="{col}" stroke-opacity=".55"/>')
            o.append(f'<path d="{dia(r)}" fill="{t["bg0"]}" stroke="{col}" stroke-width="1.8" stroke-linejoin="round"/><path d="{dia(r * (.5 if top_dog else .34))}" fill="{col}"/>')
            if k == len(items) - 1 and i == 0:               # the single biggest skill pulses
                o.append(f'<path d="{dia(r + 5)}" fill="none" stroke="{col}" stroke-width="1.4"><animate attributeName="opacity" values=".9;0;.9" dur="2.4s" repeatCount="indefinite"/></path>')
            nm, sz = name.upper(), _size(v)
            ly = y + r + (15 if slim else 16)
            if slim:
                o.append(f6.text(nm, 8.8, x, ly, t["ink"], "middle", .5) + f4.text(sz, 8.2, x, ly + 11.5, t["mu"], "middle", .4))
            else:
                wn, ws = f6.width(nm, 9.8, .7), f4.width(sz, 8.8, .4)
                x0 = x - (wn + 7 + ws) / 2
                o.append(f6.text(nm, 9.8, x0, ly, t["ink"], "start", .7) + f4.text(sz, 8.8, x0 + wn + 7, ly, t["mu"], "start", .4))
    # the root everything grows from
    my = (ys[0] + ys[-1]) / 2
    hexp = " ".join(f"{tx + 15 * math.sin(math.radians(a)):.1f},{my - 15 * math.cos(math.radians(a)):.1f}" for a in range(0, 360, 60))
    if not slim:
        o.append(f'<polygon points="{hexp}" fill="{t["bg0"]}" stroke="{t["gold"]}" stroke-width="1.8"/>' + f7.text(str(len(langs)), 12, tx, my + 4.3, t["ink"], "middle"))
    return finish(s)
