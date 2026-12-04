"""COMMIT DNA - a slowly turning double helix with one rung per commit, coloured by what the commit was about."""
from __future__ import annotations

import math

import ui
from common import KINDS, SEQ, font, mix
from ui import W, cham, finish, stage

ORDER = ["build", "fix", "polish", "ship", "test", "docs", "other"]
LETTER = {k[0]: k for k in ORDER}


def _spread(vals: list[int], span: float, gap: float, least: float) -> list[float]:
    """Bar segment widths in proportion to vals, filling span exactly; slivers are held at `least` and the rest rescaled."""
    room = span - gap * (len(vals) - 1)
    least = min(least, room / len(vals))
    held: set[int] = set()
    while True:
        free = room - least * len(held)
        tot = sum(v for i, v in enumerate(vals) if i not in held) or 1
        ws = [least if i in held else free * v / tot for i, v in enumerate(vals)]
        small = {i for i, x in enumerate(ws) if x < least - 1e-6}
        if not small:
            return ws
        held |= small


def dna(dark: bool, w: int = W) -> str | None:
    """None when the commit history could not be read (the panel is then left as it was)."""
    if not KINDS or not SEQ:
        return None
    slim = w < 600
    pad = ui.pad_of(w)
    p, A = (11, 30) if slim else (13, 38)
    cy = ui.TOP + 20 + A                                     # the LATEST flag above the strand tops out on the shared top line
    B = cy + A                                               # lowest point of the strands
    ry, ly, by = (B + 10, B + 26, B + 40) if slim else (B + 11, B + 27, B + 42)      # ruler line, its labels, the bar
    ny = by + 6 + 24                                         # first legend number baseline
    cap_dy, pitch = .45 * ui.NUM_S + .55 * 9.8, 38
    total = sum(KINDS.values())
    kinds = sorted(((k, KINDS.get(k, 0)) for k in ORDER if KINDS.get(k, 0)), key=lambda kv: (kv[0] == "other", -kv[1]))
    per = 4 if slim else len(kinds)
    rows = math.ceil(len(kinds) / per)
    last = ny + (rows - 1) * pitch + cap_dy
    h = math.ceil(last + 34) if slim else 306
    s = stage(dark, h, "COMMIT DNA", "ONE RUNG PER COMMIT", f"{total} COMMITS", w=w, glow=(w / 2, cy, w * .62, 112, "glow1"))
    t, o = s["t"], s["o"]
    f4, f6 = font("Medium"), font("Demibold")
    col = dict(build=t["cyan"], fix=t["lang"][0], polish=t["lang"][2], ship=t["gold"], test=t["lang"][3], docs=t["lang"][1],
               other=mix(t["mu"], t["bg1"], .3))

    # ---- the helix: drawn longer than the panel, then slid left by exactly one cycle, forever
    lam = 16                                                 # rungs per full turn
    seq = SEQ[-(lam * 10 - 2):]
    cyc = len(seq) + 3                                       # rungs in one cycle, incl. the seam after the newest commit
    count = cyc + math.ceil(w / p) + 2
    back, front, rungs, ticks, labels, flag = [], [], [], [], [], []
    seg = {q: [] for q in range(4)}                          # strand pieces by depth: 0 far ... 3 near
    first = total - len(seq) + 1                             # the ordinal of the oldest commit drawn
    every = 8 if slim else 16                                # rungs between two index labels
    for i in range(count):
        k = i % cyc                                          # the phase follows the commit, so every cycle is the same picture
        x, ph = i * p, 2 * math.pi * k / lam
        ya, yb, z = cy + A * math.sin(ph), cy - A * math.sin(ph), math.cos(ph)
        if k == len(seq) + 1:                                # the seam: the strands stop at the newest commit and restart at the oldest shown
            sx = x - p / 2
            rungs.append(f'<path d="M{sx:.1f} {cy - A:.1f}V{ry - 6}" stroke="{t["mu"]}" stroke-opacity=".55" stroke-width="1" stroke-dasharray="2 4" stroke-linecap="butt"/>'
                         f'<path d="M{sx:.1f} {ry - 3.5}l3.5 3.5l-3.5 3.5l-3.5 -3.5z" fill="{t["mu"]}" stroke="none"/>')
        if k + 1 < len(seq) and i + 1 < count:
            ph2 = 2 * math.pi * (k + 1) / lam
            zm = math.cos((ph + ph2) / 2)
            for sign in (1, -1):
                q = min(3, int((sign * zm + 1) / 2 * 4))
                seg[q].append(f"M{x:.1f} {cy + sign * A * math.sin(ph):.1f}L{x + p:.1f} {cy + sign * A * math.sin(ph2):.1f}")
        if k >= len(seq):
            continue
        ticks.append(f"M{x:.1f} {ry}v{5 if k % 8 == 0 else 2.5}")
        if k % every == 0:
            labels.append(f4.d(f"#{first + k}", ui.MICRO, x, ly, "middle", .6))
        c = col[LETTER.get(seq[k], "other")]
        rungs.append(f'<path d="M{x:.1f} {ya:.1f}V{yb:.1f}" stroke="{c}" stroke-opacity="{.35 + .6 * abs(math.sin(ph)):.2f}"/>')
        for y, zz in ((ya, z), (yb, -z)):
            dot = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{2.1 + 1.5 * (zz + 1) / 2:.1f}" fill="{c}" opacity="{.45 + .55 * (zz + 1) / 2:.2f}"/>'
            (front if zz > 0 else back).append(dot)
        if k == len(seq) - 1:                                # the newest commit carries a flag
            fy = cy - A - 16
            flag.append(f'<path d="M{x:.1f} {cy - A - 5}V{fy + 5}" stroke="{t["gold"]}" stroke-width="1" stroke-dasharray="2 2"/>'
                         f'<path d="M{x:.1f} {fy - 4}l4 4l-4 4l-4 -4z" fill="{t["gold"]}"/>'
                         + f6.text("LATEST", ui.MICRO, x - 9, ui.mid(fy, ui.MICRO), t["goldT"], "end", 1.2))
    near = t["ink"] if dark else t["cyan"]
    far = mix(t["cyan"], t["bg1"], .5) if dark else "#9db4d6"
    strand = lambda q: (f'<path d="{"".join(seg[q])}" fill="none" stroke="{near if q > 1 else far}" stroke-opacity="{(.6, .85, .8, 1)[q]}" '
                        f'stroke-width="{(1.2, 1.4, 1.6, 1.6)[q]}" stroke-linecap="round"/>')
    slide = f'<animateTransform attributeName="transform" type="translate" from="0 0" to="{-cyc * p} 0" dur="{cyc * .5:.1f}s" repeatCount="indefinite"/>'
    note = f"LATEST {min(len(SEQ), 158)} OF {total}"
    nx = w - pad - f4.width(note, ui.MICRO, ui.LS_MICRO)     # the index labels fade out before they reach the note

    def fade(i: str, x1: float, x2: float, edge: float) -> None:
        """A mask that is clear between x1 and x2 and eases to nothing over `edge` at both ends (slow at the outer end, so a
        word sliding out is almost gone before any of it is cut)."""
        k = min(.45, edge / max(1, x2 - x1))
        ramp = [(0, 0), (k * .3, .05), (k * .6, .3), (k * .82, .7), (k, 1)]
        stops = ramp + [(1 - a, v) for a, v in reversed(ramp)]
        s["defs"].append(f'<linearGradient id="{i}f" gradientUnits="userSpaceOnUse" x1="{x1:.1f}" y1="0" x2="{x2:.1f}" y2="0">'
                         + "".join(f'<stop offset="{a:.3f}" stop-color="#fff" stop-opacity="{v}"/>' for a, v in stops) + '</linearGradient>'
                         f'<mask id="{i}" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}"><rect width="{w}" height="{h}" fill="url(#{i}f)"/></mask>')

    fade("hm", pad, w - pad, 44 if slim else 90)
    fade("lm", pad + 4, nx - 14, 48 if slim else 64)          # index labels: gone well before the pad edge and the note
    fade("fm", pad, w - pad, 84 if slim else 110)             # the flag: a ramp much wider than its word
    o.append(f'<g mask="url(#hm)"><g>{slide}<path d="{"".join(ticks)}" stroke="{t["mu"]}"/>{strand(0)}{strand(1)}{"".join(back)}'
             f'<g stroke-width="{2.4 if slim else 2.8}" stroke-linecap="round">{"".join(rungs)}</g>{strand(2)}{strand(3)}{"".join(front)}</g></g>')
    o.append(f'<g mask="url(#lm)"><g>{slide}<path d="{"".join(labels)}" fill="{t["mu"]}"/></g></g>')
    o.append(f'<g mask="url(#fm)"><g>{slide}{"".join(flag)}</g></g>')
    o.append(f'<rect x="{pad}" y="{ry - .5}" width="{w - 2 * pad}" height="1" fill="{t["track"]}" fill-opacity="{min(1, t["ta"] * 1.6):.2f}"/>'
             + f4.text(note, ui.MICRO, w - pad, ly, t["mu"], "end", ui.LS_MICRO))
    # the reading head the strand slides through
    hx = w / 2
    dur, speed = cyc * .5, 2 * p                             # the flag takes the pointer's place while it passes the head
    reach = f6.width("LATEST", ui.MICRO, 1.2) + 9 + 12       # the flag's word leads its diamond by this much
    t0 = ((len(seq) - 1) * p - (hx + reach)) / speed - .5    # when the pointer starts to fade
    hold = (reach + 22) / speed + .5
    blink = (f'<animate attributeName="opacity" values="1;0;0;1;1" keyTimes="0;{.5 / dur:.4f};{hold / dur:.4f};{(hold + .5) / dur:.4f};1" '
             f'dur="{dur:.1f}s" begin="{t0 % dur - dur:.2f}s" repeatCount="indefinite"/>')
    o.append(f'<path d="{cham(hx - p * 1.5, cy - A - 11, p * 3, 2 * A + 16.5, 5, tr=False, bl=False)}" fill="{t["cyan"]}" fill-opacity=".06" stroke="{t["cyan"]}" stroke-opacity=".6"/>'
             f'<path d="M{hx - 5} {cy - A - 19}l5 5l5 -5z" fill="{t["cyan"]}">{blink}</path>')

    # ---- what the year's commits were about
    gap = 2 if slim else 3
    x = pad
    for (k, v), sw in zip(kinds, _spread([v for _, v in kinds], w - 2 * pad, gap, 10)):
        o.append(f'<rect x="{x:.1f}" y="{by}" width="{sw:.1f}" height="6" rx="1.5" fill="{col[k]}"/>')
        x += sw + gap
    items = []
    for k, v in kinds:
        parts = [(str(v), "Bold", ui.NUM_S, t["ink"], 0), (f"{v * 100 / total:.0f}%", "Medium", 10, t["mu"], .3)]
        items.append((k, parts, 12 + max(ui.run(0, 0, parts)[1], f4.width(k.upper(), 9.8, 1.4))))
    step = (w - 2 * pad - max(iw for i, (_, _, iw) in enumerate(items) if i % per == per - 1 or len(items) < per)) / max(1, min(per, len(items)) - 1)
    for i, (k, parts, iw) in enumerate(items):
        x, y = pad + (i % per) * step, ny + (i // per) * pitch
        if iw > step - 8 and (i % per) < per - 1:            # a crowded cell: the percentage gives way first
            parts[1] = (parts[1][0], "Medium", ui.MICRO, t["mu"], 0)
        o.append(f'<path d="M{x + 3.5:.1f} {y - 9.2:.1f}l3.5 3.5l-3.5 3.5l-3.5 -3.5z" fill="{col[k]}"/>' + ui.run(x + 12, y, parts)[0]
                 + f4.text(k.upper(), 9.8, x + 12, y + cap_dy, t["mu"], "start", 1.4))
    return finish(s)
