"""SKILL TREE - every detected language on its branch, placed by how much code there is (log scale)."""
from __future__ import annotations

import math
import re

import config
import ui
from common import STATS, fit, font, mix, n
from ui import W, finish, stage

_BRANCH_OF = {name.strip(): b for b, names in config.BRANCHES.items() for name in names.split(",")}
_NAME, _LS_NAME, _LS_SIZE = 10, .8, .6          # node label: name in Demibold, size at MICRO


def _size(v: int) -> str:
    if v >= 1e6:
        return f"{v / 1e6:.1f}".rstrip("0").rstrip(".") + " MB"
    if v >= 1e3:
        return f"{v / 1e3:.0f} KB"
    return f"{v} B"


def _spread(xs: list, need: list, lo: list, hi: list) -> list:
    """Keep each pair `need` apart inside [lo, hi]. The top of the branch (rightmost) stays where it is and the
    smaller ones give way to the left; only when the left edge is reached does the row push back to the right."""
    xs = [min(max(x, a), b) for x, a, b in zip(xs, lo, hi)]
    for k in range(len(xs) - 2, -1, -1):
        xs[k] = min(xs[k], xs[k + 1] - need[k])
    if xs:
        xs[0] = max(xs[0], lo[0])
    for k, d in enumerate(need):
        xs[k + 1] = max(xs[k + 1], lo[k + 1], xs[k] + d)
    if xs and xs[-1] > hi[-1]:                               # whatever is left: order wins over the edges
        xs[-1] = hi[-1]
        for k in range(len(xs) - 2, -1, -1):
            xs[k] = min(xs[k], xs[k + 1] - need[k])
    return xs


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
    fm, fd, fb = font("Medium"), font("Demibold"), font("Bold")
    pad = ui.pad_of(w)
    R0, R1, RING = 6, 13, 4                                  # node radius range, and the outer ring of a >= 1 MB node
    HR = 12 if slim else 13                                  # root badge
    hb = 16 if slim else 9                                   # branch header baseline above its line
    LH = 71 if slim else 52                                  # least row pitch; a row opens up when its labels meet the next row
    tx = pad + HR
    hx = tx + 18                                             # branch headers start clear of the root badge
    GAP = 12 if slim else 8                                  # least air between two neighbouring label boxes
    top = ui.TOP + HR + (36 if slim else 30)
    lab = R1 + 13                                            # one label baseline per row, whatever the node size

    def label_w(name: str, v: int, stacked: bool) -> float:
        wn, ws = fd.width(name.upper(), _NAME, _LS_NAME), fm.width(_size(v), ui.MICRO, _LS_SIZE)
        return max(wn, ws) if stacked else wn + 5 + ws

    # branch headers: name, share, size - measured first because they decide where the plot starts
    heads = []
    for i, b in enumerate(order):
        share = sum(v for _, v in lanes[b]) / total
        heads.append([b, f"{share * 100:.0f}%" if share >= .01 else "<1%", _size(sum(v for _, v in lanes[b]))])
    head_w = lambda parts: sum(font(wt).width(s_, sz, ls) for s_, wt, sz, ls in parts) + 7 * (len(parts) - 1)
    head_parts = lambda hd, k: [(hd[0], "Bold", ui.HEAD, 1.6), (hd[1], "Demibold", 10, .6), (hd[2], "Medium", ui.MICRO, _LS_SIZE)][:k]
    big = max(langs, key=lambda k: langs[k])
    X1 = w - pad - max(R1 + RING, label_w(big, langs[big], slim) / 2)
    X0 = 112 if slim else min(w * .32, hx + max(head_w(head_parts(hd, 3)) for hd in heads) + 34)
    lo_, hi_ = 2.3, math.log10(max(max(langs.values()), 2e3))
    X = lambda v: X0 + (math.log10(max(v, 200)) - lo_) / (hi_ - lo_) * (X1 - X0)
    radius = lambda v: min(R0, R1) if slim and v < 1e4 else R0 + (R1 - R0) * (math.log10(max(v, 200)) - lo_) / (hi_ - lo_)

    # lay every row out first. The label form is decided once for the whole card: if any pair of single-line
    # labels would run together, every row goes two-line (name over size).
    sep_of = lambda items, rs, st, k: max((label_w(*items[k], st) + label_w(*items[k + 1], st)) / 2, rs[k] + rs[k + 1])
    pre = [(lanes[b], [radius(v) for _, v in lanes[b]], [X(v) for _, v in lanes[b]]) for b in order]
    stacked = slim or any(xs[k + 1] - xs[k] < sep_of(items, rs, False, k) + 10 for items, rs, xs in pre for k in range(len(items) - 1))
    rows = []
    for items, rs, xs in pre:
        lws = [label_w(*it, stacked) for it in items]
        los = [max(tx + 22 + r, pad + lw / 2) for r, lw in zip(rs, lws)]
        his = [w - pad - lw / 2 for lw in lws]
        cs = _spread(xs, [sep_of(items, rs, stacked, k) + GAP for k in range(len(items) - 1)], los, his)
        rows.append(dict(items=items, rs=rs, stack=[stacked] * len(items), lws=lws, cs=cs, xs=[min(c, w - pad - r - 1) for c, r in zip(cs, rs)]))
    # row pitch: a label must clear the nodes (and the header) of the row under it
    ys = [top]
    for i in range(len(rows) - 1):
        a, b_, gap = rows[i], rows[i + 1], LH
        hx1 = hx + head_w(head_parts(heads[i + 1], 3)) + 6
        for (name, v), c, lw in zip(a["items"], a["cs"], a["lws"]):
            wn, ws = fd.width(name.upper(), _NAME, _LS_NAME), fm.width(_size(v), ui.MICRO, _LS_SIZE)
            spans = [(c - wn / 2, c + wn / 2, lab), (c - ws / 2, c + ws / 2, lab + 11.5)] if stacked else [(c - lw / 2, c + lw / 2, lab)]
            for x0_, x1_, bottom in spans:
                if x0_ < hx1:                                # under it sits the next branch header
                    gap = max(gap, bottom + 3 + hb + ui.HEAD * .74)
                for (_, v2), x2, r2 in zip(b_["items"], b_["xs"], b_["rs"]):
                    q = r2 + (RING + 1 if v2 >= 1e6 else 1)
                    dx = max(x0_ - x2, x2 - x1_, 0)
                    if dx < q:
                        gap = max(gap, bottom + 3 + q - dx)
        ys.append(ys[-1] + gap)
    low = max((lab + (11.5 if any(r["stack"]) else 0)) for r in rows[-1:])
    ybot = round(ys[-1] + low + 10)
    h = round(ybot + 16 + (34 if slim else 26))
    s = stage(dark, h, "SKILL TREE", "EVERY LANGUAGE, BY HOW MUCH CODE", f"{len(langs)} LANGUAGES", w=w, glow=(w * .82, top + 30, w * .36, 190, "glow1"))
    t, o = s["t"], s["o"]
    n_stage = len(o)                                         # backdrop + stars end here
    szc = mix(t["mu"], t["ink"], .6) if dark else t["mu"]    # node sizes sit on the stage glow: one step brighter in dark
    node_fill = t["bg0"] if dark else "#ffffff"
    cols = [t["cyan"], t["lang"][0], t["lang"][2], t["lang"][3], t["gold"], t["lang"][1], t["mu"]]
    ptop = ui.TOP + 12                                       # the plot starts under the tick values

    # how far each language has come: one soft wash that deepens towards the right, fading out on every side
    xe = w - pad
    xa, xb = X(1e4), min(X(1e6), xe - 30)
    if xa < xb:
        wash = t["glow1"] if dark else t["cyan"]
        s["defs"].append(f'<linearGradient id="tier" gradientUnits="userSpaceOnUse" x1="{xa:.1f}" y1="0" x2="{xe}" y2="0"><stop offset="0" stop-color="{wash}" stop-opacity="0"/>'
                         f'<stop offset="{(xb - xa) / (xe - xa) + (1 - (xb - xa) / (xe - xa)) * .35:.3f}" stop-color="{wash}" stop-opacity="{.09 if dark else .09}"/><stop offset="1" stop-color="{wash}" stop-opacity="0"/></linearGradient>'
                         f'<linearGradient id="tierv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".22" stop-color="#fff"/>'
                         f'<stop offset=".8" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
                         f'<mask id="tierm" maskUnits="userSpaceOnUse" x="{xa:.1f}" y="{ptop}" width="{xe - xa:.1f}" height="{ybot - ptop}"><rect x="{xa:.1f}" y="{ptop}" width="{xe - xa:.1f}" height="{ybot - ptop}" fill="url(#tierv)"/></mask>')
        o.append(f'<rect x="{xa:.1f}" y="{ptop}" width="{xe - xa:.1f}" height="{ybot - ptop}" fill="url(#tier)" mask="url(#tierm)"/>')
    divider_at = len(o)                                      # dashed dividers go here once the label boxes are known
    boxes = []                                               # (x0, x1, y0, y1) of everything a divider should not cross

    # trunk, from the root badge down to the last branch
    by = ui.TOP + HR
    o.append(f'<path d="M{tx} {by + HR}V{ys[-1]}" stroke="{t["gold"]}" stroke-opacity="{.7 if dark else .9}" stroke-width="1.4"/>')
    for i, b in enumerate(order):
        y, col, row = ys[i], cols[i % len(cols)], rows[i]
        items, xs, cs, rs = row["items"], row["xs"], row["cs"], row["rs"]
        tcol = t["goldT"] if col == t["gold"] else col
        lane = f"M{tx} {y}H{xs[-1]:.1f}"
        if dark:
            o.append(f'<path d="{lane}" stroke="{col}" stroke-width="4" opacity=".2" filter="url(#soft3)"/>')
        o.append(f'<path d="{lane}" stroke="{col}" stroke-width="1.4" stroke-opacity="{.75 if dark else .9}"/>'
                 f'<path d="M{tx} {y - 5}l5 5l-5 5l-5 -5z" fill="{node_fill}" stroke="{t["gold"]}" stroke-width="1.5"/>')
        # header: drop the size, then the share, when a node of this branch would run into it
        keep = 3
        while keep > 1 and any(x - r - 8 < hx + head_w(head_parts(heads[i], keep)) and r + (RING if v >= 1e6 else 0) > hb - ui.HEAD * .1 - 3
                               for (_, v), x, r in zip(items, xs, rs)):
            keep -= 1
        fills = [t["ink"], tcol, t["mu"]]
        hsvg, hw = ui.run(hx, y - hb, [(s_, wt, sz, fills[k], ls) for k, (s_, wt, sz, ls) in enumerate(head_parts(heads[i], keep))], gap=7)
        o.append(hsvg)
        boxes.append((hx - 4, hx + 4 + hw, y - hb - 11, y - hb + 3))
        # the stretch to the next band is still locked: a dotted line and a hollow node
        nxt = next((bv for bv in (1e4, 1e5, 1e6) if bv > items[-1][1]), None)
        if nxt and X(nxt) - 7 - (xs[-1] + rs[-1] + 6) >= 7 and X(nxt) + 6 <= xe:
            gx_ = X(nxt)
            o.append(f'<path d="M{xs[-1] + rs[-1] + 6:.1f} {y}H{gx_ - 7:.1f}" stroke="{col}" stroke-opacity="{.5 if dark else .7}" stroke-dasharray="1.5 5" stroke-linecap="round"/>'
                     f'<path d="M{gx_:.1f} {y - 5}l5 5l-5 5l-5 -5z" fill="{node_fill}" fill-opacity="{.35 if dark else 1}" stroke="{col}" stroke-width="1.2" stroke-opacity="{.85 if dark else .85}" stroke-linejoin="round"/>')
            boxes.append((gx_ - 7, gx_ + 7, y - 8, y + 8))
        dur = 2.6 + (xs[-1] - tx) / 260
        o.append(f'<circle r="2.2" fill="{col}"><animateMotion dur="{dur:.1f}s" begin="-{i * .7:.1f}s" repeatCount="indefinite" path="{lane}"/>'
                 f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.1;.85;1" dur="{dur:.1f}s" begin="-{i * .7:.1f}s" repeatCount="indefinite"/></circle>')
        for k, ((name, v), x, c, r) in enumerate(zip(items, xs, cs, rs)):
            top_dog = v >= 1e6
            dia = lambda q: f"M{x:.1f} {y - q:.1f}l{q:.1f} {q:.1f}l{-q:.1f} {q:.1f}l{-q:.1f} {-q:.1f}z"
            if top_dog:
                if dark:
                    o.append(f'<path d="{dia(r + RING + 1)}" fill="{col}" opacity=".4" filter="url(#soft3)"/>')
                o.append(f'<path d="{dia(r + RING)}" fill="none" stroke="{col}" stroke-opacity="{.55 if dark else .6}"/>')
            if not dark:                                     # light: a white rim instead of a glow
                o.append(f'<path d="{dia(r)}" fill="#ffffff" stroke="#ffffff" stroke-width="3.8" stroke-linejoin="round"/>')
            o.append(f'<path d="{dia(r)}" fill="{node_fill}" stroke="{col}" stroke-width="1.8" stroke-linejoin="round"/><path d="{dia(r * (.5 if top_dog else .36))}" fill="{col}"/>')
            if k == len(items) - 1 and i == 0:               # the single biggest skill pulses
                o.append(f'<path d="{dia(r + RING)}" fill="none" stroke="{col}" stroke-width="1.4"><animate attributeName="opacity" values=".9;0;.9" dur="2.4s" repeatCount="indefinite"/></path>')
            rr = r + (RING if top_dog else 0) + 2
            boxes.append((x - rr, x + rr, y - rr, y + rr))
            nm, sz, lw, ly = name.upper(), _size(v), row["lws"][k], y + lab
            c = min(max(c, pad + lw / 2), w - pad - lw / 2)
            if row["stack"][k]:
                o.append(fd.text(nm, _NAME, c, ly, t["ink"], "middle", _LS_NAME) + fm.text(sz, ui.MICRO, c, ly + 11.5, szc, "middle", _LS_SIZE))
                boxes.append((c - lw / 2 - 4, c + lw / 2 + 4, ly - 10, ly + 14))
            else:
                o.append(ui.run(c, ly, [(nm, "Demibold", _NAME, t["ink"], _LS_NAME), (sz, "Medium", ui.MICRO, szc, _LS_SIZE)], "middle", 5)[0])
                boxes.append((c - lw / 2 - 4, c + lw / 2 + 4, ly - 10, ly + 3))

    # the root everything grows from sits on top of the trunk
    hexp = " ".join(f"{tx + HR * math.sin(math.radians(a)):.1f},{by - HR * math.cos(math.radians(a)):.1f}" for a in range(0, 360, 60))
    cnt = str(len(langs))
    o.append(f'<polygon points="{hexp}" fill="{node_fill}" stroke="{t["gold"]}" stroke-width="1.5" stroke-linejoin="round"/>'
             + fb.text(cnt, 11 if len(cnt) > 2 else 12, tx, ui.mid(by, 11 if len(cnt) > 2 else 12), t["ink"], "middle"))

    # size axis: values on top of their dividers, stage names along the bottom
    ax0 = (X0 - 36) if slim else X0 - 30
    bands = [(0, "TRIED" if slim else "TRIED IT"), (1e4, "USED" if slim else "USED IT"), (1e5, "SHIPPED" if slim else "SHIPPED WITH IT"), (1e6, "DAILY" if slim else "LIVE IN IT")]
    under = []
    for i, (v, name) in enumerate(bands):
        x0 = X(v) if v else ax0
        x1 = X(bands[i + 1][0]) if i + 1 < len(bands) else xe
        x1 = min(x1, xe)
        if v and x0 < xe - 4:
            tick = _size(int(v))
            tw_ = fm.width(tick, ui.MICRO, ui.LS_MICRO)
            cx = min(max(x0, pad + tw_ / 2), xe - tw_ / 2)
            tb = ui.TOP + 7
            if not any(bx0 < cx + tw_ / 2 + 4 and bx1 > cx - tw_ / 2 - 4 and by0 < tb + 3 for bx0, bx1, by0, _ in boxes):
                o.append(fm.text(tick, ui.MICRO, cx, tb, t["mu"], "middle", ui.LS_MICRO))
                boxes.append((cx - tw_ / 2 - 3, cx + tw_ / 2 + 3, tb - 9, tb + 3))     # the next value keeps clear of this one
            # the divider steps around anything it would cross
            cuts = sorted((max(by0, ptop), min(by1, ybot)) for bx0, bx1, by0, by1 in boxes if bx0 < x0 < bx1 and by1 > ptop and by0 < ybot)
            d, y0 = "", ptop
            for c0, c1 in cuts:
                if c0 - y0 > 3:
                    d += f"M{x0:.1f} {n(y0)}V{n(c0)}"
                y0 = max(y0, c1)
            if ybot - y0 > 3:
                d += f"M{x0:.1f} {n(y0)}V{ybot}"
            under.append(f'<path d="{d}" fill="none" stroke="{t["line"]}" stroke-opacity=".18" stroke-dasharray="2 4"/>')
        if x1 - x0 < 24:
            continue
        ls = 1.2
        if fd.width(name, ui.MICRO, ls) > x1 - x0 - 8:
            ls = .5
        name, sz = fit(fd, name, ui.MICRO, x1 - x0 - 8, ls)
        o.append(fd.text(name, sz, (x0 + x1) / 2, ybot + 16, t["cyan"] if i == len(bands) - 1 else t["mu"], "middle", ls))
    for k in range(n_stage):                                 # no backdrop star may sit on a label (it reads as a stray full stop)
        m = re.search(r'class="tw"[^>]* cx="([-\d.]+)" cy="([-\d.]+)"', o[k])
        if m and any(bx0 - 4 < float(m[1]) < bx1 + 4 and by0 - 4 < float(m[2]) < by1 + 4 for bx0, bx1, by0, by1 in boxes):
            o[k] = ""
    o[divider_at:divider_at] = under
    ticks = "".join(f"M{X(m * 10 ** e):.1f} {ybot}v{4 if m == 1 else 2.5}" for e in range(2, 8) for m in (1, 2, 5) if ax0 <= X(m * 10 ** e) <= xe and m * 10 ** e >= 500)
    o.append(f'<path d="M{ax0:.1f} {ybot}H{xe}{ticks}" fill="none" stroke="{t["line"]}" stroke-opacity="{t["la"] * 1.4:.2f}"/>')
    return finish(s)
