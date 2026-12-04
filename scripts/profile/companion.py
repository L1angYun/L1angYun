"""COMPANION - a pixel creature that lives on the commit history, and the quests it is waiting on.

Its form follows the level, its mood follows how recently there was a contribution, and every quest is
a real number with a real target, so the whole panel changes by itself from day to day.
"""
from __future__ import annotations

import math

import config
import ui
from common import DAYS, STATS, STREAK, TODAY, TOTAL, fit, font, mix
from ui import W, cham, finish, stage

LVL = int(math.sqrt(TOTAL))

# 16 x 14 sprite. o outline, b body, h highlight, s shade, e eye, w eye glint, c cheek, m mouth, t tongue, y gold, g leaf
CAT = ["..oo........oo..",
       ".obco......ocbo.",
       ".obbboooooobbbo.",
       "obhhbbbbbbbbbbbo",
       "obhbwebbbbwebbbo",
       "obbbeebbbbeebbbo",
       "obbbeebbbbeebbbo",
       "obccbbbbbbbbccbo",
       "obbbbbbmmbbbbbbo",
       "obbbbbbttbbbbbbo",
       "osbbbbbbbbbbbbso",
       ".ossbbbbbbbbsso.",
       "..oossssssssoo..",
       "....oooooooo...."]
SPROUT_TOP = ["........gg......",
              ".......gg.......",
              "....oooooooo....",
              ".oobbbbbbbbbboo."]
CROWN_TOP = ["..oo.y.yy.y.oo..",
             ".obboyyyyyyobbo."]


def _form() -> tuple[list[str], str, str]:
    if LVL < 8:
        return SPROUT_TOP + CAT[4:], "FORM I", "EVOLVES AT LV 8"
    if LVL < 25:
        return list(CAT), "FORM II", "EVOLVES AT LV 25"
    return CROWN_TOP + CAT[2:], "FORM III", "FINAL FORM"


def _idle() -> int:
    """Days since the last contribution; today and yesterday both count as fresh (the art is drawn once a day)."""
    for k, (_, c) in enumerate(reversed(DAYS)):
        if c:
            return max(0, k - 1)
    return 365


def _eyes(rows: list[str], mood: str) -> list[str]:
    rows = list(rows)
    if mood in ("ASLEEP", "SLEEPY", "WAITING"):
        rows[4] = rows[4].replace("we", "bb")
        rows[5] = rows[5].replace("ee", "bb" if mood == "ASLEEP" else "ss")       # shut, or heavy eyelids
        rows[9] = rows[9].replace("tt", "bb")                                      # mouth closed
    return rows


def _sprite(rows: list[str], pal: dict, px: float, x0: float, y0: float) -> str:
    out = []
    for r, row in enumerate(rows):
        c = 0
        while c < len(row):
            ch = row[c]
            run = 1
            while c + run < len(row) and row[c + run] == ch:
                run += 1
            if ch != ".":
                out.append(f'<rect x="{x0 + c * px:g}" y="{y0 + r * px:g}" width="{run * px:g}" height="{px:g}" fill="{pal[ch]}"/>')
            c += run
    return "".join(out)


def _next(v: int) -> int:
    for m in (10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 25000, 50000, 100000):
        if m > v:
            return m
    return v * 2


def _short(v: int) -> str:
    """25000 -> 25K, 2500 -> 2.5K; anything that would lose digits stays as it is."""
    for unit, sfx in ((1_000_000, "M"), (1000, "K")):
        if v >= unit and v % (unit // 10) == 0:
            return f"{v / unit:g}{sfx}"
    return f"{v:,}"


def _quests() -> list[tuple[str, str, int, int, str]]:
    """(tag, title, value, target, note)"""
    wd = TODAY.weekday()                                                   # Monday = 0
    this_w = sum(c for _, c in DAYS[-(wd + 1):])
    last_w = sum(c for _, c in DAYS[-(wd + 8):-(wd + 1)])
    month = lambda y, m: sum(c for d, c in DAYS if (d.year, d.month) == (y, m))
    py, pm = (TODAY.year, TODAY.month - 1) if TODAY.month > 1 else (TODAY.year - 1, 12)
    this_m, last_m = month(TODAY.year, TODAY.month), month(py, pm)
    nxt_month = (TODAY.replace(day=28) + (TODAY.replace(day=28) - TODAY.replace(day=24)))    # +4 days: always next month
    left_m = (nxt_month.replace(day=1) - TODAY).days
    pace = sum(c for _, c in DAYS[-30:]) / 30
    goal = _next(TOTAL)
    eta = f"≈ {math.ceil((goal - TOTAL) / pace)} DAYS" if pace > 0 else ""
    plural = lambda k: f"{k} DAY{'S' if k != 1 else ''} LEFT"
    best = STATS["longest_streak"]
    return [("WEEKLY", "Out-do last week", this_w, last_w + 1, plural(7 - wd)),
            ("MONTHLY", f"Out-do {TODAY.replace(day=1, year=py, month=pm).strftime('%B')}", this_m, last_m + 1, plural(left_m)),
            ("STREAK", "Beat the streak record", STREAK, best + 1, f"BEST {best}D"),
            ("MILESTONE", f"{goal:,} contributions", TOTAL, goal, eta),
            ("MILESTONE", f"{_next(STATS['downloads']):,} downloads", STATS["downloads"], _next(STATS["downloads"]), ""),
            ("MILESTONE", f"{_next(STATS['stars']):,} stars", STATS["stars"], _next(STATS["stars"]), "")]


def companion(dark: bool, w: int = W) -> str:
    slim = w < 600
    pad = ui.pad_of(w)
    gut = 8 if slim else 10
    idle = _idle()
    mood = "ON FIRE" if idle == 0 and STREAK >= 3 else "HAPPY" if idle == 0 else "WAITING" if idle <= 3 else "SLEEPY" if idle <= 7 else "ASLEEP"
    say = {"ON FIRE": f"{STREAK}-day streak. Don't stop now.", "HAPPY": "Fresh commits. Life is good.",
           "WAITING": f"{idle} day{'s' if idle != 1 else ''} without a commit…", "SLEEPY": "Getting sleepy…",
           "ASLEEP": f"Asleep for {idle} days. Push to wake."}[mood]
    quests = _quests()
    done = sum(1 for q in quests if q[2] >= q[3])
    head_y = ui.TOP + 9                                       # sub-head baseline: its diamond starts on the common top line
    top = head_y + 17                                         # pet frame and first quest tile share this top edge
    pitch, pip_h = 20, 8
    qcols, nrows = 2, math.ceil(len(quests) / 2)
    if slim:
        cx0, cy0, cw, ch = pad, top, w - 2 * pad, 170
        bars_y = cy0 + ch + 20
        qx, qhead = pad, bars_y + 3 * pitch + pip_h / 2 + 28
        qy, qw, qh = qhead + 17, (w - 2 * pad - gut) / 2, 66
        h = round(qy + nrows * qh + (nrows - 1) * gut + 34)
    else:
        qx, qhead, qy, qh = 340, head_y, top, 80
        qw = (w - pad - qx - gut) / 2
        bottom = qy + nrows * qh + (nrows - 1) * gut         # left column ends on the same line as the last quest tile
        cx0, cy0, cw = pad, top, 250
        bars_y = bottom - pip_h / 2 - 3 * pitch
        ch = bars_y - 20 - cy0
        h = round(bottom + 30)
    s = stage(dark, h, "COMPANION", "IT LIVES ON MY COMMITS", f"{done} / {len(quests)} QUESTS", w=w, glow=(cx0 + cw / 2, cy0 + ch / 2, cw * .9, ch * .9, "glow2"))
    t, o = s["t"], s["o"]
    f3, f4, f6, f7 = font("Regular"), font("Medium"), font("Demibold"), font("Bold")
    x1 = cx0 + cw                                             # right edge shared by the frame, the mood and the stat notes

    # ---- the capsule it lives in
    rows, form, evo = _form()
    rows = _eyes(rows, mood)
    px = 8
    sw, sh = 16 * px, len(rows) * px
    sx, sy = cx0 + cw / 2 - sw / 2, cy0 + ch - 46 - sh
    ink = "#0b1230" if dark else "#18203c"
    body = t["cyan"] if dark else "#4fb4e6"
    pal = dict(o=ink, b=body, h="#ffffff", s=mix(body, ink, .28), e=ink, w="#ffffff", c="#ff9ab0", m=ink, t="#ff7f9c", y=t["gold"], g="#5fe0b0")
    gx, gy = cx0 + cw / 2, sy + sh + 4
    frame = cham(cx0, cy0, cw, ch, 16, tr=False, bl=False)
    s["defs"].append(f'<pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse"><rect x="7" y="7" width="1.4" height="1.4" fill="{t["line"]}" opacity="{t["la"] * .65:.3f}"/></pattern>'
                     f'<clipPath id="cap"><path d="{frame}"/></clipPath>'
                     f'<radialGradient id="spot" gradientUnits="userSpaceOnUse" cx="{gx}" cy="{sy + sh * .55:g}" r="{cw * .7:g}"><stop offset="0" stop-color="{t["glow1"]}" stop-opacity="{.22 if dark else .3}"/>'
                     f'<stop offset="1" stop-color="{t["glow1"]}" stop-opacity="0"/></radialGradient>')
    o.append(ui.tile(t, cx0, cy0, cw, ch, c=16)
             + f'<g clip-path="url(#cap)"><rect x="{cx0}" y="{cy0}" width="{cw}" height="{ch}" fill="url(#spot)"/><rect x="{cx0}" y="{cy0}" width="{cw}" height="{ch}" fill="url(#dots)"/></g>')
    o.append(f'<ellipse cx="{gx}" cy="{gy}" rx="86" ry="15" fill="{t["cyan"]}" fill-opacity=".1" stroke="{t["cyan"]}" stroke-opacity=".55"/>'
             f'<ellipse cx="{gx}" cy="{gy}" rx="62" ry="10" fill="none" stroke="{t["cyan"]}" stroke-opacity=".35" stroke-dasharray="3 5"><animate attributeName="stroke-dashoffset" values="0;-64" dur="6s" repeatCount="indefinite"/></ellipse>'
             f'<ellipse cx="{gx}" cy="{gy + .5}" rx="46" ry="4.5" fill="{ink}" opacity=".25" filter="url(#soft3)"/>')
    asleep = mood == "ASLEEP"
    squash = ["." * 16] + rows[:10] + rows[11:]

    def tail(frame_: list[str], pts) -> list[str]:           # a one-pixel tail that flicks between the two frames
        grid = [list(r.ljust(19, ".")) for r in frame_]
        for r, c in pts:
            grid[r][c] = "b"
        return ["".join(r) for r in grid]
    up, down = tail(rows, [(10, 16), (9, 17), (8, 17), (7, 16)]), tail(squash, [(11, 16), (11, 17), (10, 18), (9, 18)])
    if asleep:                                               # no bounce while it sleeps, just slow breathing
        o.append(f'<g shape-rendering="crispEdges">{_sprite(down, pal, px, sx, sy)}</g>')
    else:
        o.append(f'<g shape-rendering="crispEdges"><g class="fa">{_sprite(up, pal, px, sx, sy)}</g><g class="fb" opacity="0">{_sprite(down, pal, px, sx, sy)}</g>'
                 f'<g class="blink" opacity="0"><rect x="{sx + 4 * px}" y="{sy + 4 * px}" width="{2 * px}" height="{2 * px}" fill="{body}"/><rect x="{sx + 10 * px}" y="{sy + 4 * px}" width="{2 * px}" height="{2 * px}" fill="{body}"/></g></g>')
    # what floats around it (kept inside the frame, clear of its edges)
    q = 4
    reach = cw / 2 - 22
    plus = lambda x, y, c, cls, d: (f'<g class="{cls}" style="animation-delay:-{d}s" shape-rendering="crispEdges" fill="{c}"><rect x="{x - q / 2}" y="{y - q * 1.5}" width="{q}" height="{q * 3}"/><rect x="{x - q * 1.5}" y="{y - q / 2}" width="{q * 3}" height="{q}"/></g>')
    if mood in ("HAPPY", "ON FIRE"):
        for i, (dx, dy) in enumerate([(-.88, 22), (.86, 8), (-.72, 78), (1, 52)] if not slim else [(-.66, 22), (.66, 8), (-.56, 78), (.8, 52)]):
            x_ = gx + dx * reach
            clear = sw / 2 + 14 + q * 1.5                    # every sparkle floats: 14px or more from the sprite box
            x_ = min(x_, gx - clear) if dx < 0 else max(x_, gx + clear)
            o.append(plus(round(x_), sy + dy, t["gold"] if i == 0 else t["cyan"], "spk", i * .7))
    elif mood in ("SLEEPY", "ASLEEP"):
        for i, (dx, dy, sz) in enumerate([(80, 30, 14), (92, 18, 11.5), (102, 8, 9.5)]):
            zy = max(sy + dy, cy0 + 14 + .72 * sz)           # anchored to the frame: 8px inside its top edge at the peak of the 6px rise
            o.append(f'<g class="zz" style="animation-delay:-{i * .9}s">' + f7.text("Z", sz, gx + dx, zy, t["mu"], "middle") + "</g>")
    # all text after the particles, so nothing can sit on top of a label
    mcol = {"ON FIRE": t["goldT"], "HAPPY": t["lang"][3], "WAITING": t["cyan"], "SLEEPY": t["mu"], "ASLEEP": t["mu"]}[mood]
    mw = f6.width(mood, ui.MICRO, 1.2)
    name = config.PET_NAME.upper()
    hd, hw = ui.subhead(t, cx0, head_y, name, form)
    if hw + 24 + mw > cw:                                    # a long pet name keeps its mood, the form note gives way
        hd, hw = ui.subhead(t, cx0, head_y, fit(f7, name, ui.HEAD, cw - 40 - mw, ui.LS_HEAD)[0])
    o.append(hd + f'<circle class="pulse" cx="{x1 - mw - 8:.1f}" cy="{head_y - .36 * ui.MICRO:.1f}" r="3" fill="{mcol}"/>' + f6.text(mood, ui.MICRO, x1, head_y, mcol, "end", 1.2))
    txt, sz = fit(f3, say, 11.5, cw - 24, .3)
    o.append(f3.text(txt, sz, gx, cy0 + ch - 12, t["ink2"], "middle", .3))

    # ---- its needs, as stat bars
    w7 = [sum(c for _, c in DAYS[i:i + 7]) for i in range(len(DAYS) - 6)]
    energy = w7[-1] / (max(w7) or 1)
    mood_v = max(0.0, 1 - idle * .15)
    bond = sum(1 for _, c in DAYS[-30:] if c) / 30
    lo_, hi_ = (0, 8) if LVL < 8 else (8, 25) if LVL < 25 else (25, 25)
    growth = 1.0 if hi_ == lo_ else (LVL - lo_) / (hi_ - lo_)
    needs = [("ENERGY", energy, f"{w7[-1]} IN 7 DAYS", t["cyan"]), ("MOOD", mood_v, "FED TODAY" if idle == 0 else f"{idle}D HUNGRY", t["gold"]),
             ("BOND", bond, f"{round(bond * 30)}/30 DAYS", t["violet"]), ("GROWTH", growth, evo.replace("EVOLVES AT ", f"LV {LVL} / "), t["lang"][3])]
    ssz = 9.8
    lw_ = max(f4.width(x[0], ssz, 1.4) for x in needs) + 10
    nw = max(f6.width(x[2], ssz, .8) for x in needs) + 12
    bw = cw - lw_ - nw
    gap = 3 if bw / 10 >= 9 else 2
    ta = t["ta"] + (.07 if dark else .02)                     # empty pips and tracks sit on a tinted tile: keep them clearly visible
    for i, (lab, v, note, col) in enumerate(needs):
        y = bars_y + i * pitch
        o.append(f4.text(lab, ssz, cx0, ui.mid(y, ssz), t["mu"], "start", 1.4) + f6.text(note, ssz, x1, ui.mid(y, ssz), t["ink"], "end", .8))
        for k in range(10):                                  # ten pips, like a game's stat bar
            on = v * 10 >= k + .5
            o.append(f'<rect x="{cx0 + lw_ + k * (bw + gap) / 10:.1f}" y="{y - pip_h / 2:g}" width="{(bw + gap) / 10 - gap:.1f}" height="{pip_h}" rx="1.5" fill="{col if on else t["track"]}" fill-opacity="{1 if on else ta}"/>')

    # ---- quests
    o.append(ui.subhead(t, qx, qhead, "QUESTS")[0])
    open_ = [i for i, q_ in enumerate(quests) if q_[2] < q_[3]]
    near = max(open_, key=lambda i: quests[i][2] / max(1, quests[i][3])) if open_ else -1     # the one closest to done
    px_ = 14                                                 # inner padding from the tile edge
    for i, (tag, title, val, target, note) in enumerate(quests):
        x, y = qx + (i % qcols) * (qw + gut), qy + (i // qcols) * (qh + gut)
        ok, hot = val >= target, i == near
        colr = t["gold"] if hot else t["cyan"]
        o.append(ui.tile(t, x, y, qw, qh, accent="gold" if hot else "cyan"))
        y1 = y + 12 + .72 * ui.MICRO                         # caps start 12px below the tile top
        xr = x + qw - px_
        tagw = f6.width(tag, ui.MICRO, 1.2)
        vparts = lambda a, b: [(f"{val:,}", "Bold", a, t["ink"], 0), (f"/ {target:,}", "Medium", b, t["mu"], .4)]
        if slim:                                              # two narrow columns: the numbers take the note's place
            room = qw - 2 * px_ - tagw - 8                    # what the tag leaves: the numbers give way first, the tag last
            num = lambda a, full=True: [(f"{val:,}", "Bold", a, t["ink"], 0)] + ([(f"/ {_short(target) if full is None else f'{target:,}'}", "Medium", ui.MICRO, t["mu"], .4)] if full is not False else [])
            tries = [num(12.5), num(12.5, None), num(11, None), num(11)] + ([num(12.5, False), num(11, False)] if f"{target:,}" in title else [])
            for parts in tries:                              # full -> "/ 25K" -> smaller value -> no target when the title already states it
                vsvg, vw = ui.run(xr, y1, parts, "end", 4)
                if vw <= room:
                    break
            left = qw - 2 * px_ - vw - 8
            o.append(vsvg + f6.text(fit(f6, tag, ui.MICRO, left, 1.2)[0], ui.MICRO, x + px_, y1, t["cyan"], "start", 1.2))
            y2 = y1 + 20.5
            tt, tsz = fit(f3, title, 12, qw - 2 * px_, .1)
            o.append(f3.text(tt, tsz, x + px_, y2, t["ink"], "start", .1))
            pill_room = left - tagw - 8
        else:
            right = "COMPLETE" if ok else note
            rw = f4.width(right, ui.MICRO, 1) if right else 0
            if right and tagw + 16 + rw <= qw - 2 * px_:
                o.append((f6 if ok else f4).text(right, ui.MICRO, xr, y1, t["cyan"] if ok else t["mu"], "end", 1))
            else:
                rw = 0
            o.append(f6.text(tag, ui.MICRO, x + px_, y1, t["cyan"], "start", 1.2))
            y2 = y1 + 25.5
            vsvg, vw = ui.run(xr, y2, vparts(14, 11), "end", 5)
            tt, tsz = fit(f3, title, 13, qw - vw - 34, .1)
            o.append(vsvg + f3.text(tt, tsz, x + px_, y2, t["ink"], "start", .1))
            pill_room = qw - 2 * px_ - tagw - 8 - (rw + 10 if rw else 0)
        if hot:
            pw_ = f6.width("NEXT UP", ui.MICRO, 1.2) + 20
            if pw_ <= pill_room:
                o.append(ui.pill(t, x + px_ + tagw + 8, y1 - .36 * ui.MICRO - 7.5, "NEXT UP", tone="solid", h=15)[0])
        by, bw = y + qh - 16, qw - 2 * px_
        frac = max(.03, min(1.0, val / max(1, target)))
        ex = x + px_ + bw * frac
        o.append(f'<rect x="{x + px_}" y="{by}" width="{bw:.1f}" height="4" rx="1.5" fill="{t["track"]}" fill-opacity="{ta}"/><rect x="{x + px_}" y="{by}" width="{bw * frac:.1f}" height="4" rx="1.5" fill="{colr}"/>')
        if not ok:
            kcol = t["gold"] if hot else t["cyan"]                # gold belongs to the NEXT UP tile alone
            o.append(f'<circle cx="{ex:.1f}" cy="{by + 2}" r="3.4" fill="{t["card"]}" stroke="{kcol}" stroke-width="1.6"/>'
                     + (f'<circle cx="{ex:.1f}" cy="{by + 2}" r="3.4" fill="none" stroke="{t["gold"]}" stroke-width="1.2"><animate attributeName="r" values="3.4;9" dur="2s" repeatCount="indefinite"/><animate attributeName="opacity" values=".9;0" dur="2s" repeatCount="indefinite"/></circle>' if hot else ""))
    s["style"] += (".fa{animation:fa 1s steps(1) infinite}@keyframes fa{50%{opacity:0}}.fb{animation:fb 1s steps(1) infinite}@keyframes fb{50%{opacity:1}}"
                   ".blink{animation:bk 5s steps(1) infinite}@keyframes bk{0%{opacity:1}4%,100%{opacity:0}}"
                   ".spk{animation:spk 2.8s steps(1) infinite}@keyframes spk{0%,100%{opacity:1}40%{opacity:0}70%{opacity:.5}}"
                   ".zz{animation:zz 2.7s ease-in-out infinite}@keyframes zz{0%{opacity:0;transform:translateY(6px)}40%{opacity:1}100%{opacity:0;transform:translateY(-6px)}}"
                   ".pulse{animation:pu 1.8s ease-in-out infinite}@keyframes pu{50%{opacity:.55}}")
    return finish(s)
