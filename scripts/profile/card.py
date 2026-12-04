"""The profile card: portrait, level, four numbers, language gauges, a 26-week activity trail."""
from __future__ import annotations

import base64
import io
import math

from PIL import Image

import config
import ui
from common import (ACTIVE_DAYS, AVATAR, BIO, DAYS, LANGS, LOGIN, STATS, STREAK, TODAY, TOTAL, WEEKS, fit, font, n, rng, svg)
from ui import CAP, HEAD, LS_CAP, LS_MICRO, MICRO, T, cham


def _avatar_uri(size: int = 472) -> str:
    im = Image.open(AVATAR).convert("RGB")
    size = min(size, max(im.size))                     # never upscale: it only costs bytes
    im = im.resize((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=84, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


ICONS = {
    "commit": "M-9 0H-4.5M4.5 0H9M4.5 0A4.5 4.5 0 1 1 -4.5 0A4.5 4.5 0 1 1 4.5 0",
    "star": "M0 -9L2.6 -3.2L8.8 -2.7L4.1 1.5L5.5 7.6L0 4.4L-5.5 7.6L-4.1 1.5L-8.8 -2.7L-2.6 -3.2Z",
    "down": "M0 -8.5V3.5M-4.6 -1L0 3.6L4.6 -1M-8 8H8",
    "tag": "M-8 -8H0L8.5 .5L.5 8.5L-8 0ZM-3.6 -3.6h.01",
}


def _dia(x: float, y: float, r: float) -> str:
    return f"M{n(x)} {n(y - r)}l{n(r)} {n(r)}l{n(-r)} {n(r)}l{n(-r)} {n(-r)}z"


def card(dark: bool, mobile: bool = False) -> str:
    """Desktop: portrait on the left, numbers on the right. Mobile: the same two blocks stacked."""
    t = T[dark]
    W = 420 if mobile else 1000
    pad = ui.pad_of(W)
    pcx, pcy = (W / 2 if mobile else 250), 226         # portrait centre
    X0, X1 = (pad, W - pad) if mobile else (470, W - pad)   # the numbers column: every right-hand element uses these edges
    f7, f6, f4, f3 = font("Bold"), font("Demibold"), font("Medium"), font("Regular")
    R = rng(76769653)
    o: list[str] = []
    paper = t["bg0"] if dark else "#ffffff"
    fc, fo = (t["line"], t["la"] * 1.6) if dark else (t["edge"], .9)

    def glow(i, key):
        return (f'<radialGradient id="g{i}"><stop offset="0" stop-color="{t[key]}" stop-opacity="{.5 if dark else .42}"/>'
                f'<stop offset=".55" stop-color="{t[key]}" stop-opacity="{.16 if dark else .13}"/><stop offset="1" stop-color="{t[key]}" stop-opacity="0"/></radialGradient>')

    exp_stops = (f'<stop offset="0" stop-color="{t["cyan"]}"/><stop offset=".55" stop-color="{t["cyan"]}"/><stop offset="1" stop-color="{t["gold"]}"/>' if dark
                 else f'<stop offset="0" stop-color="{t["cyan"]}"/><stop offset=".6" stop-color="#5b7fd0"/><stop offset="1" stop-color="{t["gold"]}"/>')
    defs = [
        f'<linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t["gold"]}"/><stop offset=".5" stop-color="{t["gold2"]}"/><stop offset="1" stop-color="{t["gold"]}"/></linearGradient>',
        f'<linearGradient id="fade" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{fc}" stop-opacity="{n(fo, 3)}"/><stop offset="1" stop-color="{fc}" stop-opacity="0"/></linearGradient>',
        glow(1, "glow1"), glow(2, "glow2"),
    ]

    # ---------------- portrait + identity geometry (the numbers column on phones hangs below it)
    ps = 236
    px, py = pcx - ps / 2, pcy - ps / 2
    lvl = int(math.sqrt(TOTAL))
    nxt = (lvl + 1) ** 2
    y_name = py + ps + 58
    y_bio = y_name + 23
    y_url = y_bio + 13                                   # top of the url pill
    y_chip = y_url + 31
    y_lab = y_chip + 46                                  # NEXT LEVEL baseline
    y_bar = y_lab + 9

    # ---------------- numbers column geometry
    th, tgap, rgap = 74, (8 if mobile else 10), 8
    tw = (X1 - X0 - tgap) / 2
    gr = 26 if mobile else 29
    amp = 46 if mobile else 54
    hb1 = y_bar + 6 + 44 if mobile else 92               # OVERVIEW baseline
    y_t = hb1 + 18
    hb2 = y_t + 2 * th + rgap + 28                       # LANGUAGES baseline
    gy = hb2 + 18 + 2.5 + gr
    y_ln = gy + gr + 2.5 + 17                            # language name baseline
    y_ls = y_ln + 14
    hb3 = y_ls + 28                                      # ACTIVITY baseline
    y_hi = hb3 + 18 + 7 + 6 + 9                          # highest node centre
    y_lo = y_hi + amp                                    # zero line
    y_foot = y_lo + 27
    H = round(y_foot + 34) if mobile else 600
    safe = ui.safe_bottom(H, W)

    defs += [f'<linearGradient id="bg" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{W}" y2="{H}"><stop offset="0" stop-color="{t["bg0"]}"/><stop offset="1" stop-color="{t["bg1"]}"/></linearGradient>',
             f'<clipPath id="clip"><rect width="{W}" height="{H}" rx="16"/></clipPath>']

    # ---------------- backdrop
    o.append(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
    for gx_, gy_, grx, gry, gid, gop in ([(210, 250, 330, 300, 2, 1), (400, 760, 300, 280, 1, 1), (60, H - 90, 300, 220, 2, .6)] if mobile
                                         else [(250, 250, 330, 300, 2, 1), (900, 80, 360, 280, 1, 1), (640, 640, 360, 220, 2, .6)]):
        o.append(f'<ellipse cx="{gx_}" cy="{n(gy_)}" rx="{grx}" ry="{gry}" fill="url(#g{gid})" opacity="{gop}"/>')
    count, made, tries = ((40 if not mobile else 30) if dark else (14 if not mobile else 10)), 0, 0
    while made < count and tries < 600:                 # same recipe as ui.stage: dark = small stars, light = margin sparkles
        tries += 1
        x, y, keep = R() * W, R() * H, R()
        outer = x < pad - 6 or x > W - pad + 6 or y < 22 or y > H - 22
        if 22 <= y <= 46 or not (outer or (dark and keep < .15)):
            continue
        delay = f'class="tw" style="animation-delay:-{R() * 5:.1f}s"'
        if dark:
            o.append(f'<circle {delay} cx="{n(x)}" cy="{n(y)}" r="{n(.5 + R() * .7)}" fill="{t["star"]}" opacity="{n(.12 + R() * .38, 2)}"/>')
        else:
            x, y = min(max(x, 5), W - 5), min(max(y, 6), H - 6)
            o.append(f'<path {delay} d="M0 -2.6L.8 0L0 2.6L-.8 0Z" transform="translate({n(x)} {n(y)}) scale({n(.7 + R() * .4, 2)})" fill="{t["gold"] if made % 4 == 3 else t["cyan"]}" opacity="{n(.16 + R() * .14, 2)}"/>')
        made += 1
    if not mobile:                                      # corner hatch, faded radially so it has no edge and never dims a tile
        defs.append(f'<pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="1" height="7" fill="{t["line"]}" opacity="{n(t["la"] * .55, 3)}"/></pattern>'
                    f'<radialGradient id="hm" gradientUnits="userSpaceOnUse" cx="{W}" cy="0" r="230"><stop offset="0" stop-color="#fff"/><stop offset=".35" stop-color="#fff" stop-opacity=".6"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
                    f'<mask id="hmk" maskUnits="userSpaceOnUse" x="{W - 230}" y="0" width="230" height="230"><rect x="{W - 230}" y="0" width="230" height="230" fill="url(#hm)"/></mask>')
        o.append(f'<rect x="{W - 230}" y="0" width="230" height="230" fill="url(#hatch)" mask="url(#hmk)"/>')

    # orbit behind the portrait: one dotted ring, one orbit with a travelling dot; faded out below the portrait so it never crosses the name
    r_in, r_out = 162, 178
    top, bot = pcy - r_out - 6, py + ps + 14
    span = bot - top
    defs.append(f'<linearGradient id="of" gradientUnits="userSpaceOnUse" x1="0" y1="{n(top)}" x2="0" y2="{n(bot)}"><stop offset="0" stop-color="#fff"/>'
                f'<stop offset="{n(1 - 64 / span, 3)}" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
                f'<mask id="om" maskUnits="userSpaceOnUse" x="0" y="{n(top)}" width="{W}" height="{n(span)}"><rect x="0" y="{n(top)}" width="{W}" height="{n(span)}" fill="url(#of)"/></mask>')
    a0 = math.radians(-35)
    o.append(f'<g mask="url(#om)">'
             f'<circle cx="{n(pcx)}" cy="{pcy}" r="{r_in}" fill="none" stroke="{t["cyan"]}" stroke-opacity=".4" stroke-dasharray="2 9"><animateTransform attributeName="transform" type="rotate" from="360 {n(pcx)} {pcy}" to="0 {n(pcx)} {pcy}" dur="80s" repeatCount="indefinite"/></circle>'
             f'<circle cx="{n(pcx)}" cy="{pcy}" r="{r_out}" fill="none" stroke="{t["line"]}" stroke-opacity=".14"/>'
             f'<g><animateTransform attributeName="transform" type="rotate" from="0 {n(pcx)} {pcy}" to="360 {n(pcx)} {pcy}" dur="120s" repeatCount="indefinite"/>'
             f'<circle cx="{n(pcx + r_out * math.sin(a0))}" cy="{n(pcy - r_out * math.cos(a0))}" r="3.5" fill="{t["gold"]}"/></g></g>')

    # ---------------- chrome
    o += ui.corners(t, H, W)
    o.append(f4.text("PROFILE", 10, pad, 33.6, t["mu"], "start", 2))
    date = TODAY.strftime("%Y.%m.%d  %a").upper()
    o.append(f4.text(date, 10, W - pad, 33.6, t["mu"], "end", 2))
    o.append(f'<circle class="pulse" cx="{n(W - pad - f4.width(date, 10, 2) - 8 - 3)}" cy="30" r="3" fill="{"#56e39a" if dark else "#1fa37a"}"/>')

    # ---------------- portrait
    defs.append(f'<clipPath id="pc"><path d="{cham(px, py, ps, ps, 28)}"/></clipPath>')
    o.append(f'<path d="{cham(px - 9, py - 9, ps + 18, ps + 18, 34)}" fill="none" stroke="{t["cyan"]}" stroke-opacity=".5" stroke-width="1"/>')
    o.append(f'<image href="{_avatar_uri()}" x="{px}" y="{py}" width="{ps}" height="{ps}" clip-path="url(#pc)" preserveAspectRatio="xMidYMid slice"/>')
    o.append(f'<g clip-path="url(#pc)"><rect class="scan" x="{px}" y="{py - 60}" width="{ps}" height="46" fill="#fff" opacity=".13"/></g>')
    o.append(f'<path d="{cham(px, py, ps, ps, 28)}" fill="none" stroke="url(#gold)" stroke-width="2.4"/>')
    for (dx, dy) in [(ps / 2, 0), (ps, ps / 2), (ps / 2, ps), (0, ps / 2)]:
        o.append(f'<path d="{_dia(px + dx, py + dy, 5)}" fill="{t["gold"]}" stroke="{paper}" stroke-width="1.2"/>')
    # level emblem
    ex, ey = px + ps - 18, py + ps - 14
    hexp = " ".join(f"{ex + 31 * math.sin(math.radians(a)):.1f},{ey - 31 * math.cos(math.radians(a)):.1f}" for a in range(0, 360, 60))
    o.append(f'<polygon points="{hexp}" fill="{t["bg0"]}" stroke="url(#gold)" stroke-width="2"/>' if dark
             else f'<polygon points="{hexp}" fill="#fff8e6" stroke="{t["goldT"]}" stroke-width="1.6"/>')
    lv, lsz = fit(f7, str(lvl), 24, 40)
    o.append(f6.text("LV", MICRO, ex + 1, ey - 9, t["goldT"], "middle", 2) + f7.text(lv, lsz, ex, ey + 14, t["ink"], "middle"))

    # ---------------- identity
    colw = min(2 * (pcx - pad), 380)
    name, nsz = fit(f7, LOGIN, 40, colw, .5, 20)
    o.append(f7.text(name, nsz, pcx, y_name, t["ink"], "middle", .5))
    bio, bsz = fit(f3, BIO, 13, colw - 30, .3)
    o.append(f3.text(bio, bsz, pcx, y_bio, t["ink2"], "middle", .3))
    uid, usz = fit(f4, f"github.com/{LOGIN}", 10, colw - 60, 1.2)
    uw = f4.width(uid, usz, 1.2) + 22
    o.append(f'<path d="{cham(round(pcx - uw / 2, 1), y_url, round(uw, 1), 20, 5, tr=False, bl=False)}" fill="{t["panel"]}" fill-opacity="{t["pa"]}" stroke="{t["edge"]}" stroke-opacity="{t["ea"]}"/>'
             + f4.text(uid, usz, pcx, ui.mid(y_url + 10, usz), t["mu"], "middle", 1.2))
    chips = [f"SINCE {STATS['since']}", f"STREAK {STREAK}D", f"BEST {STATS['longest_streak']}D"]
    cws = [f6.width(s, MICRO, 1.2) + 20 for s in chips]
    cgap = 8
    bw = sum(cws) + cgap * (len(chips) - 1)             # chip row and exp bar share their left and right edges
    bx = pcx - bw / 2
    cx0 = bx
    for s, w_ in zip(chips, cws):
        o.append(ui.pill(t, cx0, y_chip, s, "gold")[0])
        cx0 += w_ + cgap
    # exp bar
    bh = 6
    frac = max(0.0, min(1.0, (TOTAL - lvl * lvl) / (nxt - lvl * lvl)))
    fw = max(bw * frac, 8)
    o.append(f6.text("NEXT LEVEL", CAP, bx, y_lab, t["goldT"], "start", 2)
             + ui.run(bx + bw, y_lab, [(f"{TOTAL}", "Demibold", 11, t["ink"], .6), (f"/ {nxt}", "Medium", 10, t["mu"], .8)], "end")[0])
    defs.append(f'<linearGradient id="exp" gradientUnits="userSpaceOnUse" x1="{n(bx)}" y1="0" x2="{n(bx + fw)}" y2="0">{exp_stops}</linearGradient>'
                f'<clipPath id="ec"><rect x="{n(bx)}" y="{y_bar}" width="{n(fw)}" height="{bh}" rx="1.5"/></clipPath>'
                '<linearGradient id="shg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".28"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    o.append(f'<rect x="{n(bx)}" y="{y_bar}" width="{n(bw)}" height="{bh}" rx="1.5" fill="{t["track"]}" fill-opacity="{t["ta"]}"/>'
             f'<rect x="{n(bx)}" y="{y_bar}" width="{n(fw)}" height="{bh}" rx="1.5" fill="url(#exp)"/>'
             f'<g clip-path="url(#ec)"><rect class="shim" x="{n(bx - 30)}" y="{y_bar}" width="24" height="{bh}" fill="url(#shg)"/></g>'
             f'<path d="{_dia(bx + fw, y_bar + bh / 2, 5)}" fill="{t["gold"]}" stroke="{paper}" stroke-width="1.2"/>')

    # ---------------- numbers column
    def section(y: float, head: str, note: str):
        s_, w_ = ui.subhead(t, X0, y, head, note)
        o.append(s_)
        x0 = X0 + w_ + 14
        if X1 - x0 >= 40:
            o.append(f'<rect x="{n(x0)}" y="{n(y - 4.5)}" width="{n(X1 - x0)}" height="1" fill="url(#fade)"/>')

    section(hb1, "OVERVIEW", "LAST 12 MONTHS")
    week = sum(c for _, c in DAYS[-7:])
    per = lambda a, b: n(a / b, 1) if b else "0"
    stats = [("commit", TOTAL, f"+{week} / 7 DAYS", "CONTRIBUTIONS"), ("star", STATS["stars"], f"{STATS['repos']} REPOS", "STARS"),
             ("down", STATS["downloads"], f"{round(STATS['downloads'] / max(1, STATS['releases']))} / RELEASE", "DOWNLOADS"),
             ("tag", STATS["releases"], f"{per(STATS['releases'], STATS['repos'])} / REPO", "RELEASES")]
    vs = 26 if mobile else ui.NUM_L
    for i, (ic, val, note, cap) in enumerate(stats):
        x, y = X0 + (i % 2) * (tw + tgap), y_t + (i // 2) * (th + rgap)
        o.append(ui.tile(t, x, y, tw, th, accent="gold" if i == 0 else "cyan"))
        ir = 19 if mobile else 21
        ix, iy = x + 14 + ir, y + th / 2
        o.append(f'<path d="{_dia(ix, iy, ir)}" fill="{t["cyan"]}" fill-opacity="{.08 if dark else .07}" stroke="{t["cyan"]}" stroke-opacity=".55"/>'
                 f'<path transform="translate({n(ix)} {n(iy)}) scale(.9)" d="{ICONS[ic]}" fill="none" stroke="{t["ink"]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
        tx = ix + ir + 12
        room = x + tw - 12 - tx
        nt, ns = fit(f4, note, MICRO, tw - 28, LS_MICRO)
        o.append(f4.text(nt, ns, x + tw - 12, y + 17, t["cyan"] if i == 0 and week else t["mu"], "end", LS_MICRO))
        full = f"{val:,}"
        if f7.width(full, 16) > room:                  # a number is never ellipsized: shorten it instead
            full = f"{val / 1e6:.2f}M" if val >= 1e6 else f"{val / 1e3:.1f}K"
        vls = -.5 if vs >= 28 else 0
        vw = f7.width(full, vs, vls)                    # sized directly: fit() would ellipsize on float rounding
        vsz = vs if vw <= room else max(16, vs * (room - .5) / vw)
        o.append(f7.text(full, vsz, tx - 1, y + 47, t["ink"], "start", vls))
        c_, csz = fit(f4, cap, CAP, room, LS_CAP if not mobile else 1.1)
        o.append(f4.text(c_, csz, tx, y + 47 + .45 * vs + CAP * .55 - (1 if mobile else 3), t["mu"], "start", LS_CAP if not mobile else 1.1))

    section(hb2, "LANGUAGES", "BY CODE SIZE")
    if dark:
        defs.append('<filter id="soft3" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="2.5"/></filter>')
    slot = (X1 - X0) / 4
    for i, (lname, v) in enumerate(LANGS[:4]):
        gx = X0 + slot * (i + .5)
        col = t["lang"][i]
        arc = f'cx="{n(gx)}" cy="{n(gy)}" r="{gr}" fill="none" stroke="{col}" stroke-width="5" stroke-linecap="round" pathLength="100" stroke-dasharray="{v * 100:.1f} 100" transform="rotate(-90 {n(gx)} {n(gy)})"'
        o.append(f'<circle cx="{n(gx)}" cy="{n(gy)}" r="{gr}" fill="none" stroke="{t["track"]}" stroke-opacity="{t["ta"]}" stroke-width="5"/>')
        if dark:
            o.append(f'<circle {arc} stroke-opacity=".4" filter="url(#soft3)"/>')
        o.append(f'<circle {arc}/>')
        o.append(ui.run(gx + 1, gy + 6.5, [(f"{round(v * 100)}", "Bold", 18, t["ink"], 0), ("%", "Medium", 10, t["mu"], 0)], "middle", 1.5)[0])
        nm, nz = fit(f6, lname.upper(), 10, slot - 8, 1.0)
        o.append(f6.text(nm, nz, gx, y_ln, t["ink"], "middle", 1.0))
        size = STATS["languages"].get(lname, 0)
        o.append(f4.text(f"{size / 1e6:.1f} MB" if size >= 1e6 else f"{size / 1e3:.0f} KB", MICRO, gx, y_ls, t["mu"], "middle", LS_MICRO))

    nwk = 13 if mobile else 26
    recent = 6 if mobile else 8                          # the last weeks get the gold diamonds; older ones stay quiet
    section(hb3, "ACTIVITY", f"LAST {nwk} WEEKS")
    wk = WEEKS[-nwk:]
    wm = max(wk) or 1
    rmax = 8.5
    xs = [X0 + rmax + i * (X1 - X0 - 2 * rmax) / (nwk - 1) for i in range(nwk)]
    ys = [y_lo - amp * math.sqrt(v / wm) for v in wk]
    pts = list(zip(xs, ys))
    path = lambda p: "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in p)
    split = nwk - recent
    o.append(f'<path d="M{n(X0)} {n(y_lo)}H{n(X1)}" stroke="{t["track"]}" stroke-opacity="{t["ta"]}" stroke-dasharray="2 5"/>')
    o.append(f'<path d="{path(pts[:split + 1])}" fill="none" stroke="{t["cyan"]}" stroke-width="1.4" stroke-opacity=".45" stroke-linejoin="round"/>')
    o.append(f'<path d="{path(pts[split:])}" fill="none" stroke="{t["gold"]}" stroke-width="1.6" stroke-opacity=".9" stroke-linejoin="round"/>')
    old = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2"/>' for (x, y), v in zip(pts[:split], wk) if v)   # empty weeks stay a quiet baseline
    o.append(f'<g fill="{t["cyan"]}" fill-opacity=".6">{old}</g>')
    # the cyan arrow only travels the cyan history and fades out before the gold part
    o.append(f'<g><animateMotion dur="7s" repeatCount="indefinite" path="{path(pts[:split + 1])}" rotate="auto"/>'
             f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.06;.84;1" dur="7s" repeatCount="indefinite"/>'
             f'<path d="M5.6 0L-2.8 -3.2L-1 0L-2.8 3.2Z" fill="{t["cyan"]}"/></g>')
    halo, marks = [], []
    for (x, y), v in list(zip(pts, wk))[split:]:
        if v:
            r_ = 4.5 + 4 * math.sqrt(v / wm)
            if dark:
                halo.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r_:.1f}"/>')
            marks.append(f'<path d="{_dia(x, y, r_)}" fill="{paper}" stroke="{t["gold"]}" stroke-width="1.6"/><path d="{_dia(x, y, r_ * .45)}" fill="{t["gold"]}"/>')
        else:
            marks.append(f'<path d="{_dia(x, y, 3.5)}" fill="{paper}" stroke="{t["mu"]}" stroke-opacity=".5"/>')
    if halo:
        o.append(f'<g fill="{t["gold"]}" opacity=".5" filter="url(#soft3)">{"".join(halo)}</g>')
    o.append("".join(marks))
    o.append(f'<circle cx="{xs[-1]:.1f}" cy="{ys[-1]:.1f}" r="6" fill="none" stroke="{t["cyan"]}" stroke-width="1.4"><animate attributeName="r" values="6;17" dur="2s" repeatCount="indefinite"/><animate attributeName="opacity" values=".9;0" dur="2s" repeatCount="indefinite"/></circle>')
    if max(wk) > 0:                                     # name the tallest week
        k = max(range(nwk), key=lambda i: (wk[i], i))
        lab = f"{wk[k]}"
        lw = f6.width(lab, MICRO, .6)
        lx = min(max(xs[k], X0 + lw / 2), X1 - lw / 2)
        o.append(f6.text(lab, MICRO, lx, ys[k] - (8.5 if k >= split else 2) - 6, t["goldT"], "middle", .6))
    y_foot = min(y_foot, safe)
    o.append(f4.text(f"{ACTIVE_DAYS} ACTIVE DAYS", MICRO, X0, y_foot, t["mu"], "start", 1.6) + f6.text("NOW", MICRO, X1, y_foot, t["cyan"], "end", 1.6))

    style = (".tw{animation:tw 4s ease-in-out infinite}@keyframes tw{50%{opacity:.06}}"
             ".pulse{animation:pu 1.8s ease-in-out infinite}@keyframes pu{50%{opacity:.55}}"
             f".scan{{animation:sc 5.5s ease-in-out infinite}}@keyframes sc{{0%,55%{{transform:translateY(0)}}100%{{transform:translateY({ps + 120}px)}}}}"
             f".shim{{animation:sh 3.2s ease-in-out infinite}}@keyframes sh{{0%,40%{{transform:translateX(0)}}100%{{transform:translateX({n(bw + 60)}px)}}}}")
    return svg(W, H, f'<g clip-path="url(#clip)">{"".join(o)}</g>{ui.rim(t, dark, W, H)}', style, "".join(defs))


def _link_size(f, size: float, room: float, ls_em: float) -> float:
    """One label size for the whole set: the longest configured name decides."""
    names = [s.upper() for s in getattr(config, "LINKS", [])] or [""]
    return min(fit(f, s, size, room, size * ls_em)[1] for s in names)


def link(name: str, dark: bool, mobile: bool = False) -> str:
    """One link button - each is its own image so the README can wrap it in its own <a>."""
    t = T[dark]
    f6 = font("Demibold")
    w, h = (176, 64) if mobile else (320, 56)           # three of the phone ones share a phone's width
    m, c = (5, 12) if mobile else (6, 12)                # body margin, chamfer
    bx, by, bw, bh = m, m, w - 2 * m, h - 2 * m
    inset = 14 if mobile else 20                         # diamond's left edge and arrow's right edge, from the body
    dr = 5 if mobile else 6
    ar = 8 if mobile else 9                              # arrow box
    cy = h / 2
    lx = bx + inset + 2 * dr + (10 if mobile else 14)
    ax = bx + bw - inset                                 # arrow's right edge
    room = ax - ar - 10 - lx
    em = .14 if mobile else .16
    size = _link_size(f6, 15.5 if mobile else 13, room, em)
    label, size = fit(f6, name.upper(), size, room, size * em)
    g0, g1 = ("#1a2248", "#10162f") if dark else ("#f6f9fe", "#e3ebf9")
    k = 3 * (2 - math.sqrt(2))
    defs = f'<linearGradient id="b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{g0}"/><stop offset="1" stop-color="{g1}"/></linearGradient>'
    body = (f'<path d="{cham(bx, by, bw, bh, c, tr=False, bl=False)}" fill="url(#b)"/>'
            f'<path d="{cham(bx + 3, by + 3, bw - 6, bh - 6, round(c - k, 2), tr=False, bl=False)}" fill="none" stroke="{t["cyan"] if dark else "#ffffff"}" stroke-opacity="{.14 if dark else .9}"/>'
            f'<path d="M{bx + c + 1} {by + 1.2}H{bx + bw - 1.5}" stroke="#ffffff" stroke-opacity="{.16 if dark else 1}"/>'
            f'<path d="{cham(bx, by, bw, bh, c, tr=False, bl=False)}" fill="none" stroke="{t["gold"] if dark else "#c08a22"}" stroke-opacity="{.85 if dark else 1}" stroke-width="1.4"/>'
            f'<path d="{_dia(bx + inset + dr, cy, dr)}" fill="{t["gold"]}"/>'
            + f6.text(label, size, lx, ui.mid(cy, size), t["ink"], "start", size * em)
            + f'<path d="M{n(ax - ar)} {n(cy - ar / 2)}h{ar}v{ar}m0 {-ar}l{-ar - 1} {ar + 1}" fill="none" stroke="{t["cyan"]}" stroke-width="{1.6 if mobile else 1.8}"/>')
    return svg(w, h, body, "", defs)
