"""COMMIT DNA - a slowly turning double helix with one rung per commit, coloured by what the commit was about."""
from __future__ import annotations

import math

from common import KINDS, SEQ, font
from ui import W, finish, stage

ORDER = ["build", "fix", "polish", "ship", "test", "docs", "other"]
LETTER = {k[0]: k for k in ORDER}


def dna(dark: bool, w: int = W) -> str | None:
    """None when the commit history could not be read (the panel is then left as it was)."""
    if not KINDS or not SEQ:
        return None
    slim = w < 600
    pad = 30 if slim else 50
    p, A, cy = (11, 30, 136) if slim else (13, 38, 148)
    h = 314 if slim else 306
    total = sum(KINDS.values())
    s = stage(dark, h, "COMMIT DNA", f"ONE RUNG PER COMMIT · LATEST {min(len(SEQ), 158)} SHOWN", f"{total} COMMITS", w=w, glow=(w / 2, cy, w * .5, 120, "glow1"))
    t, o = s["t"], s["o"]
    f4, f6, f7 = font("Medium"), font("Semibold"), font("Bold")
    col = dict(build=t["cyan"], fix=t["lang"][0], polish=t["lang"][2], ship=t["gold"], test=t["lang"][3], docs=t["lang"][1], other=t["mu"])

    # ---- the helix: drawn longer than the panel, then slid left by exactly one cycle, forever
    lam = 16                                                 # rungs per full turn
    seq = SEQ[-(lam * 10 - 2):]
    cyc = math.ceil((len(seq) + 2) / lam) * lam              # rungs in one cycle, incl. the gap after the newest commit
    count = cyc + math.ceil(w / p) + 2
    back, front, rungs, ruler = [], [], [], []
    seg = {q: [] for q in range(4)}                          # strand pieces by depth: 0 far ... 3 near
    first = total - len(seq) + 1                             # the ordinal of the oldest commit drawn
    for i in range(count):
        x, ph = i * p, 2 * math.pi * i / lam
        ya, yb, z = cy + A * math.sin(ph), cy - A * math.sin(ph), math.cos(ph)
        if i + 1 < count:
            ph2 = 2 * math.pi * (i + 1) / lam
            zm = math.cos((ph + ph2) / 2)
            for sign in (1, -1):
                q = min(3, int((sign * zm + 1) / 2 * 4))
                seg[q].append(f"M{x:.1f} {cy + sign * A * math.sin(ph):.1f}L{x + p:.1f} {cy + sign * A * math.sin(ph2):.1f}")
        k = i % cyc
        if k >= len(seq):
            continue
        ruler.append(f"M{x:.1f} {cy + A + 9}v{5 if k % 8 == 0 else 2.5}")
        if k % 16 == 0:
            ruler.append("")                                 # (label added below)
            rungs.append(f4.text(f"#{first + k}", 7.8, x, cy + A + 23.5, t["mu"], "middle", .6))
        c = col[LETTER.get(seq[k], "other")]
        rungs.append(f'<path d="M{x:.1f} {ya:.1f}V{yb:.1f}" stroke="{c}" stroke-opacity="{.3 + .6 * abs(math.sin(ph)):.2f}"/>')
        for y, zz in ((ya, z), (yb, -z)):
            dot = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{2.1 + 1.5 * (zz + 1) / 2:.1f}" fill="{c}" opacity="{.4 + .6 * (zz + 1) / 2:.2f}"/>'
            (front if zz > 0 else back).append(dot)
        if k == len(seq) - 1:                                # the newest commit carries a tag
            lab = "LATEST"
            lw = f6.width(lab, 8.6, 1.6)
            rungs.append(f'<path d="M{x:.1f} {cy - A - 6}V{cy - A - 18}" stroke="{t["gold"]}" stroke-dasharray="2 2"/><path d="M{x:.1f} {cy - A - 27}l4 4l-4 4l-4 -4z" fill="{t["gold"]}"/>'
                         + f6.text(lab, 8.6, x - 9, cy - A - 20, t["gold"], "end", 1.6))
    strand = lambda q: f'<path d="{"".join(seg[q])}" fill="none" stroke="{t["ink"]}" stroke-opacity="{.2 + .17 * q:.2f}" stroke-width="{.8 + .5 * q:.1f}" stroke-linecap="round"/>'
    s["defs"].append(f'<linearGradient id="hf" gradientUnits="userSpaceOnUse" x1="{pad - 20}" y1="0" x2="{w - pad + 20}" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".1" stop-color="#fff"/>'
                     f'<stop offset=".9" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><mask id="hm" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}"><rect width="{w}" height="{h}" fill="url(#hf)"/></mask>')
    o.append(f'<g mask="url(#hm)"><g><animateTransform attributeName="transform" type="translate" from="0 0" to="{-cyc * p} 0" dur="{cyc * .5:.0f}s" repeatCount="indefinite"/>'
             f'<path d="{"".join(ruler)}" stroke="{t["mu"]}" stroke-opacity=".7"/>{strand(0)}{strand(1)}{"".join(back)}<g stroke-width="{2.4 if slim else 2.8}" stroke-linecap="round">{"".join(rungs)}</g>{strand(2)}{strand(3)}{"".join(front)}</g></g>')
    # the reading head the strand slides through
    hx = w / 2
    o.append(f'<rect x="{hx - p * 1.5:.1f}" y="{cy - A - 12}" width="{p * 3}" height="{2 * A + 24}" rx="4" fill="{t["cyan"]}" fill-opacity=".06" stroke="{t["cyan"]}" stroke-opacity=".5" stroke-dasharray="3 4"/>'
             f'<path d="M{hx - 5} {cy - A - 19}l5 5l5 -5z" fill="{t["cyan"]}"/>')

    # ---- what the year's commits were about
    kinds = sorted(((k, KINDS.get(k, 0)) for k in ORDER if KINDS.get(k, 0)), key=lambda kv: (kv[0] == "other", -kv[1]))
    by = cy + A + (40 if slim else 42)
    x = pad
    for k, v in kinds:
        seg = (w - 2 * pad) * v / total
        o.append(f'<rect x="{x:.1f}" y="{by}" width="{max(1.5, seg - 3):.1f}" height="7" rx="2" fill="{col[k]}"/>')
        x += seg
    per = 4 if slim else len(kinds)
    cw = (w - 2 * pad) / per
    for i, (k, v) in enumerate(kinds):
        x, y = pad + (i % per) * cw, by + 34 + (i // per) * 42
        pct = f"{v * 100 / total:.0f}%"
        o.append(f'<rect x="{x}" y="{y - 11}" width="8" height="8" rx="2" fill="{col[k]}"/>' + f7.text(str(v), 17, x + 14, y - 1, t["ink"])
                 + f4.text(pct, 9.4, x + 14 + f7.width(str(v), 17) + 6, y - 1, t["mu"], "start", .4) + f4.text(k.upper(), 8.8, x + 14, y + 14, t["mu"], "start", 1.6))
    return finish(s)
