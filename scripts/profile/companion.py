"""COMPANION - a pixel creature that lives on the commit history, and the quests it is waiting on.

Its form follows the level, its mood follows how recently there was a contribution, and every quest is
a real number with a real target, so the whole panel changes by itself from day to day.
"""
from __future__ import annotations

import math

import config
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
    pad = 30 if slim else 50
    idle = _idle()
    mood = "ON FIRE" if idle == 0 and STREAK >= 3 else "HAPPY" if idle == 0 else "WAITING" if idle <= 3 else "SLEEPY" if idle <= 7 else "ASLEEP"
    say = {"ON FIRE": f"{STREAK}-DAY STREAK. DON'T STOP NOW.", "HAPPY": "FRESH COMMITS. LIFE IS GOOD.",
           "WAITING": f"{idle} DAY{'S' if idle != 1 else ''} WITHOUT A COMMIT…", "SLEEPY": "GETTING SLEEPY…",
           "ASLEEP": f"ASLEEP FOR {idle} DAYS. PUSH TO WAKE."}[mood]
    quests = _quests()
    done = sum(1 for q in quests if q[2] >= q[3])
    if slim:
        cx0, cy0, cw, ch = pad, 84, w - 2 * pad, 186
        bars_y, bar_x0, bar_x1 = cy0 + ch + 22, pad, w - pad
        qx, qy, qw, qh, qcols, qstep = pad, bars_y + 96, (w - 2 * pad - 8) / 2, 66, 2, 74
        h = round(qy + 16 + 3 * qstep + 24)
    else:
        cx0, cy0, cw, ch = pad, 84, 250, 200
        bars_y, bar_x0, bar_x1 = cy0 + ch + 22, pad, pad + cw
        qx, qy, qw, qh, qcols, qstep = 340, 96, 299, 76, 2, 87
        h = 396
    s = stage(dark, h, "COMPANION", "IT LIVES ON MY COMMITS", f"{done} / {len(quests)} QUESTS", w=w, glow=(cx0 + cw / 2, cy0 + ch / 2, cw * .9, ch * .9, "glow2"))
    t, o = s["t"], s["o"]
    f4, f6, f7 = font("Medium"), font("Semibold"), font("Bold")
    line = f'stroke="{t["line"]}" stroke-opacity="{t["la"]}"'

    # ---- the capsule it lives in
    rows, form, evo = _form()
    rows = _eyes(rows, mood)
    px = 8
    sw, sh = 16 * px, len(rows) * px
    sx, sy = cx0 + cw / 2 - sw / 2, cy0 + ch - 48 - sh
    ink = "#0b1230" if dark else "#18203c"
    body = t["cyan"] if dark else "#4fb4e6"
    pal = dict(o=ink, b=body, h="#ffffff", s=mix(body, ink, .28), e=ink, w="#ffffff", c="#ff9ab0", m=ink, t="#ff7f9c", y=t["gold"], g="#5fe0b0")
    s["defs"].append(f'<pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse"><rect x="7" y="7" width="1.4" height="1.4" fill="{t["line"]}" opacity="{t["la"] * 1.3}"/></pattern>'
                     f'<clipPath id="cap"><path d="{cham(cx0, cy0, cw, ch, 16, tr=False, bl=False)}"/></clipPath>')
    o.append(f'<path d="{cham(cx0, cy0, cw, ch, 16, tr=False, bl=False)}" fill="{t["panel"]}" fill-opacity="{t["pa"]}" {line}/>'
             f'<g clip-path="url(#cap)"><rect x="{cx0}" y="{cy0}" width="{cw}" height="{ch}" fill="url(#dots)"/>'
             f'<rect class="cscan" x="{cx0}" y="{cy0 - 30}" width="{cw}" height="26" fill="{t["cyan"]}" opacity=".07"/></g>')
    gx, gy = cx0 + cw / 2, sy + sh + 4
    o.append(f'<ellipse cx="{gx}" cy="{gy}" rx="86" ry="15" fill="{t["cyan"]}" fill-opacity=".1" stroke="{t["cyan"]}" stroke-opacity=".55"/>'
             f'<ellipse cx="{gx}" cy="{gy}" rx="62" ry="10" fill="none" stroke="{t["cyan"]}" stroke-opacity=".35" stroke-dasharray="3 5"><animate attributeName="stroke-dashoffset" values="0;-64" dur="6s" repeatCount="indefinite"/></ellipse>'
             f'<rect x="{gx - 44}" y="{gy - 3}" width="88" height="6" fill="{ink}" opacity="{.35 if dark else .16}"/>')
    asleep = mood == "ASLEEP"
    squash = ["." * 16] + rows[:10] + rows[11:]

    def tail(frame: list[str], pts) -> list[str]:            # a one-pixel tail that flicks between the two frames
        grid = [list(r.ljust(19, ".")) for r in frame]
        for r, c in pts:
            grid[r][c] = "b"
        return ["".join(r) for r in grid]
    up, down = tail(rows, [(10, 16), (9, 17), (8, 17), (7, 16)]), tail(squash, [(11, 16), (11, 17), (10, 18), (9, 18)])
    if asleep:                                               # no bounce while it sleeps, just slow breathing
        o.append(f'<g shape-rendering="crispEdges">{_sprite(down, pal, px, sx, sy)}</g>')
    else:
        o.append(f'<g shape-rendering="crispEdges"><g class="fa">{_sprite(up, pal, px, sx, sy)}</g><g class="fb" opacity="0">{_sprite(down, pal, px, sx, sy)}</g>'
                 f'<g class="blink" opacity="0"><rect x="{sx + 4 * px}" y="{sy + 4 * px}" width="{2 * px}" height="{2 * px}" fill="{body}"/><rect x="{sx + 10 * px}" y="{sy + 4 * px}" width="{2 * px}" height="{2 * px}" fill="{body}"/></g></g>')
    # what floats around it
    q = 4
    plus = lambda x, y, c, cls, d: (f'<g class="{cls}" style="animation-delay:-{d}s" shape-rendering="crispEdges" fill="{c}"><rect x="{x - q / 2}" y="{y - q * 1.5}" width="{q}" height="{q * 3}"/><rect x="{x - q * 1.5}" y="{y - q / 2}" width="{q * 3}" height="{q}"/></g>')
    if mood in ("HAPPY", "ON FIRE"):
        col = t["gold"]
        for i, (dx, dy) in enumerate([(-92, 24), (92, 6), (-74, 80), (112, 52)] if not slim else [(-104, 24), (104, 6), (-88, 80), (124, 52)]):
            o.append(plus(gx + dx, sy + dy, col if i % 2 == 0 else t["cyan"], "spk", i * .7))
    elif mood in ("SLEEPY", "ASLEEP"):
        for i, (dx, dy, sz) in enumerate([(70, 22, 14), (88, 2, 11), (102, -14, 8.5)]):
            o.append(f'<g class="zz" style="animation-delay:-{i * .9}s">' + f7.text("Z", sz, gx + dx, sy + dy, t["mu"], "middle") + "</g>")
    o.append(f7.text(config.PET_NAME.upper(), 13, cx0 + 16, cy0 + 25, t["ink"], "start", 1.6) + f4.text(form, 8.8, cx0 + 16 + f7.width(config.PET_NAME.upper(), 13, 1.6) + 9, cy0 + 24.4, t["mu"], "start", 1.6))
    mcol = {"ON FIRE": t["gold"], "HAPPY": "#56e39a", "WAITING": t["cyan"], "SLEEPY": t["mu"], "ASLEEP": t["mu"]}[mood]
    mw = f6.width(mood, 9.4, 1.6)
    o.append(f'<circle class="pulse" cx="{cx0 + cw - 22 - mw}" cy="{cy0 + 20.6}" r="3" fill="{mcol}"/>' + f6.text(mood, 9.4, cx0 + cw - 14, cy0 + 24.2, mcol, "end", 1.6))
    txt, sz = fit(f4, say, 9.4, cw - 28, 1.2, 7.5)
    o.append(f4.text(txt, sz, gx, cy0 + ch - 13, t["ink"], "middle", 1.2))

    # ---- its needs, as stat bars
    w7 = [sum(c for _, c in DAYS[i:i + 7]) for i in range(len(DAYS) - 6)]
    energy = w7[-1] / (max(w7) or 1)
    mood_v = max(0.0, 1 - idle * .15)
    bond = sum(1 for _, c in DAYS[-30:] if c) / 30
    lw_ = max(f4.width(x, 8.8, 1.6) for x in ("ENERGY", "MOOD", "BOND", "GROWTH")) + 12
    lo_, hi_ = (0, 8) if LVL < 8 else (8, 25) if LVL < 25 else (25, 25)
    growth = 1.0 if hi_ == lo_ else (LVL - lo_) / (hi_ - lo_)
    needs = [("ENERGY", energy, f"{w7[-1]} IN 7 DAYS"), ("MOOD", mood_v, "FED TODAY" if idle == 0 else f"{idle}D HUNGRY"), ("BOND", bond, f"{round(bond * 30)}/30 DAYS"),
             ("GROWTH", growth, evo.replace("EVOLVES AT ", f"LV {LVL} / "))]
    for i, (lab, v, note) in enumerate(needs):
        y = bars_y + i * 18
        nw = 82 if not slim else 96
        bw = bar_x1 - bar_x0 - lw_ - nw
        o.append(f4.text(lab, 8.8, bar_x0, y + 3.2, t["mu"], "start", 1.6) + f4.text(note, 8.8, bar_x1, y + 3.2, t["ink"], "end", 1))
        for k in range(10):                                  # ten pips, like a game's stat bar
            on = v * 10 >= k + .5
            o.append(f'<rect x="{bar_x0 + lw_ + k * bw / 10:.1f}" y="{y - 3.5}" width="{bw / 10 - 3:.1f}" height="7" rx="1.5" fill="{(t["gold"] if v >= .8 else t["cyan"]) if on else t["track"]}" fill-opacity="{1 if on else t["ta"]}"/>')

    # ---- quests
    o.append(f'<path d="M{qx + 4} {qy - 4}l4 4l-4 4l-4 -4z" fill="{t["cyan"]}"/>' + f6.text("QUESTS", 10.5, qx + 15, qy + 3.8, t["ink"], "start", 2.2))
    open_ = [i for i, q_ in enumerate(quests) if q_[2] < q_[3]]
    near = max(open_, key=lambda i: quests[i][2] / max(1, quests[i][3])) if open_ else -1     # the one closest to done
    for i, (tag, title, val, target, note) in enumerate(quests):
        x, y = qx + (i % qcols) * (qw + (8 if slim else 12)), qy + 16 + (i // qcols) * qstep
        ok = val >= target
        colr = t["gold"] if ok else t["cyan"]
        edge = f'stroke="{t["gold"]}" stroke-opacity=".75"' if i == near else line
        o.append(f'<path d="{cham(x, y, qw, qh, 10, tr=False, bl=False)}" fill="{t["panel"]}" fill-opacity="{t["pa"]}" {edge}/><rect x="{x}" y="{y + 12}" width="3" height="{qh - 24}" fill="{t["gold"] if i == near else colr}"/>')
        o.append(f4.text(tag, 8.6, x + 14, y + 19.5, colr, "start", 1.6))
        if i == near and not slim:
            tx_ = x + 14 + f4.width(tag, 8.6, 1.6) + 8
            nw_ = f6.width("NEXT UP", 7.6, 1.2) + 10
            o.append(f'<rect x="{tx_}" y="{y + 10.5}" width="{nw_:.1f}" height="12.5" rx="2.5" fill="{t["gold"]}"/>' + f6.text("NEXT UP", 7.6, tx_ + 5, y + 19.6, t["bg0"], "start", 1.2))
        vs = f"{val:,} / {target:,}"
        if slim:                                              # narrow cards: the numbers take the note's place
            o.append(f7.text(vs, 11.5, x + qw - 12, y + 20.5, t["gold"] if ok else t["ink"], "end", .2))
            tt, tsz = fit(f6, title, 11, qw - 26, .2, 8.6)
            o.append(f6.text(tt, tsz, x + 14, y + 40, t["ink"], "start", .2))
        else:
            right = "COMPLETE" if ok else note
            if right:
                o.append(f4.text(right, 8.4, x + qw - 12, y + 19.5, t["gold"] if ok else t["mu"], "end", 1))
            o.append(f7.text(vs, 13.5, x + qw - 12, y + 43, t["ink"], "end", .2))
            tt, tsz = fit(f6, title, 12.5, qw - 34 - f7.width(vs, 13.5, .2), .2, 8.2)
            o.append(f6.text(tt, tsz, x + 14, y + 43, t["ink"], "start", .2))
        by, bw = y + qh - 15, qw - 26
        frac = max(.03, min(1.0, val / max(1, target)))
        o.append(f'<rect x="{x + 14}" y="{by}" width="{bw:.1f}" height="4" rx="2" fill="{t["track"]}" fill-opacity="{t["ta"]}"/><rect x="{x + 14}" y="{by}" width="{bw * frac:.1f}" height="4" rx="2" fill="{colr}"/>')
        o.append("".join(f'<rect x="{x + 14 + bw * k_ / 4 - .5:.1f}" y="{by}" width="1" height="4" fill="{t["bg0"]}" opacity=".55"/>' for k_ in (1, 2, 3)))
        if not ok:
            o.append(f'<circle cx="{x + 14 + bw * frac:.1f}" cy="{by + 2}" r="3.2" fill="{t["bg0"]}" stroke="{colr}" stroke-width="1.4"/>'
                     + (f'<circle cx="{x + 14 + bw * frac:.1f}" cy="{by + 2}" r="3.2" fill="none" stroke="{t["gold"]}" stroke-width="1.2"><animate attributeName="r" values="3.2;9" dur="2s" repeatCount="indefinite"/><animate attributeName="opacity" values=".9;0" dur="2s" repeatCount="indefinite"/></circle>' if i == near else ""))
    s["style"] += (".fa{animation:fa 1s steps(1) infinite}@keyframes fa{50%{opacity:0}}.fb{animation:fb 1s steps(1) infinite}@keyframes fb{50%{opacity:1}}"
                   ".blink{animation:bk 5s steps(1) infinite}@keyframes bk{0%{opacity:1}4%,100%{opacity:0}}"
                   ".spk{animation:spk 2.8s steps(1) infinite}@keyframes spk{0%,100%{opacity:1}40%{opacity:0}70%{opacity:.5}}"
                   ".zz{animation:zz 2.7s ease-in-out infinite}@keyframes zz{0%{opacity:0;transform:translateY(6px)}40%{opacity:1}100%{opacity:0;transform:translateY(-10px)}}"
                   ".pulse{animation:pu 1.8s ease-in-out infinite}@keyframes pu{50%{opacity:.3}}"
                   f".cscan{{animation:cs 6s linear infinite}}@keyframes cs{{to{{transform:translateY({ch + 40}px)}}}}")
    return finish(s)
