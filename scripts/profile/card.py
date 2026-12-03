"""The profile card: portrait, level, four numbers, language gauges, a 26-week activity trail."""
from __future__ import annotations

import base64
import io
import math

from PIL import Image

from common import (ACTIVE_DAYS, AVATAR, BIO, DAYS, LANGS, LOGIN, STATS, STREAK, TODAY, TOTAL, WEEKS, fit, font, n, rng, svg)
from ui import T, cham



def _avatar_uri(size: int = 472) -> str:
    im = Image.open(AVATAR).convert("RGB").resize((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


ICONS = {
    "commit": "M-9 0H-4.5M4.5 0H9M4.5 0A4.5 4.5 0 1 1 -4.5 0A4.5 4.5 0 1 1 4.5 0",
    "star": "M0 -9L2.6 -3.2L8.8 -2.7L4.1 1.5L5.5 7.6L0 4.4L-5.5 7.6L-4.1 1.5L-8.8 -2.7L-2.6 -3.2Z",
    "down": "M0 -8.5V3.5M-4.6 -1L0 3.6L4.6 -1M-8 8H8",
    "tag": "M-8 -8H0L8.5 .5L.5 8.5L-8 0ZM-3.6 -3.6h.01",
}


def card(dark: bool, mobile: bool = False) -> str:
    """Desktop: portrait on the left, numbers on the right. Mobile: the same two blocks stacked."""
    t = T[dark]
    W, H = (420, 1096) if mobile else (1000, 600)
    pcx, pcy = (210 if mobile else 250), 226          # portrait centre
    RX, RR = (28, W - 28) if mobile else (470, W - 50)   # numbers block: left / right edge
    y0 = 582 if mobile else 72                         # ...and its top
    f7 = font("Bold")
    f6 = font("Semibold")
    f4 = font("Medium")
    R = rng(76769653)
    o: list[str] = []
    line = f'stroke="{t["line"]}" stroke-opacity="{t["la"]}"'
    defs = [
        f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t["bg0"]}"/><stop offset="1" stop-color="{t["bg1"]}"/></linearGradient>',
        f'<radialGradient id="g1"><stop offset="0" stop-color="{t["glow1"]}" stop-opacity="{.5 if dark else .75}"/><stop offset="1" stop-color="{t["glow1"]}" stop-opacity="0"/></radialGradient>',
        f'<radialGradient id="g2"><stop offset="0" stop-color="{t["glow2"]}" stop-opacity="{.5 if dark else .7}"/><stop offset="1" stop-color="{t["glow2"]}" stop-opacity="0"/></radialGradient>',
        f'<linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t["gold"]}"/><stop offset=".5" stop-color="{t["gold2"]}"/><stop offset="1" stop-color="{t["gold"]}"/></linearGradient>',
        f'<linearGradient id="exp" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{t["glow2"]}"/><stop offset="1" stop-color="{t["cyan"]}"/></linearGradient>',
        f'<linearGradient id="fade" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{t["line"]}" stop-opacity="{t["la"] * 1.6}"/><stop offset="1" stop-color="{t["line"]}" stop-opacity="0"/></linearGradient>',
        '<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5"/></filter>',
        f'<clipPath id="clip"><rect width="{W}" height="{H}" rx="16"/></clipPath>',
        f'<pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="1" height="7" fill="{t["line"]}" opacity="{t["la"] * .7}"/></pattern>',
    ]
    # ---------------- backdrop
    o.append(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
    for gx_, gy_, grx, gry, gid, gop in ([(210, 250, 330, 300, "g2", 1), (400, 700, 300, 280, "g1", 1), (60, 1010, 300, 220, "g2", .6)] if mobile
                                         else [(250, 250, 330, 300, "g2", 1), (900, 80, 360, 280, "g1", 1), (640, 640, 360, 220, "g2", .6)]):
        o.append(f'<ellipse cx="{gx_}" cy="{gy_}" rx="{grx}" ry="{gry}" fill="url(#{gid})" opacity="{gop}"/>')
    for _ in range(70 if dark else 34):
        o.append(f'<circle class="tw" style="animation-delay:-{R() * 5:.1f}s" cx="{n(R() * W)}" cy="{n(R() * H)}" r="{n(.5 + R() * 1.1)}" fill="{t["star"]}" opacity="{n(.15 + R() * (.6 if dark else .25), 2)}"/>')
    o.append(f'<rect x="{W - (150 if mobile else 300)}" y="0" width="{150 if mobile else 300}" height="{90 if mobile else 120}" fill="url(#hatch)" opacity=".6"/>')
    # orbit rings behind the portrait
    ticks = "".join(f'<path d="M{pcx + 196 * math.sin(a):.1f} {pcy - 196 * math.cos(a):.1f}L{pcx + (203 if k % 5 else 209) * math.sin(a):.1f} {pcy - (203 if k % 5 else 209) * math.cos(a):.1f}"/>'
                    for k in range(60) for a in [math.radians(k * 6)])
    o.append(f'<g><animateTransform attributeName="transform" type="rotate" from="0 {pcx} {pcy}" to="360 {pcx} {pcy}" dur="120s" repeatCount="indefinite"/>'
             f'<g fill="none" {line}><circle cx="{pcx}" cy="{pcy}" r="196"/>{ticks}</g>'
             f'<circle cx="{pcx}" cy="{pcy - 196}" r="4" fill="{t["gold"]}"/></g>')
    o.append(f'<g><animateTransform attributeName="transform" type="rotate" from="360 {pcx} {pcy}" to="0 {pcx} {pcy}" dur="80s" repeatCount="indefinite"/>'
             f'<circle cx="{pcx}" cy="{pcy}" r="172" fill="none" stroke="{t["cyan"]}" stroke-opacity=".45" stroke-width="1" stroke-dasharray="2 9"/>'
             f'<path d="M{pcx + 172} {pcy - 5}l5 5l-5 5l-5 -5z" fill="{t["cyan"]}"/></g>')

    # ---------------- frame + chrome
    for (x, y, sx, sy) in [(24, 24, 1, 1), (W - 24, 24, -1, 1), (24, H - 24, 1, -1), (W - 24, H - 24, -1, -1)]:
        o.append(f'<path d="M{x} {y + sy * 22}V{y}H{x + sx * 22}" fill="none" stroke="{t["gold"]}" stroke-width="1.6"/>')
    o.append(f4.text("PROFILE", 10, 56, 33.4, t["mu"], "start", 3))
    date = TODAY.strftime("%Y.%m.%d  %a").upper()
    o.append(f4.text(date, 10, W - 56, 33.4, t["mu"], "end", 2.2))
    o.append(f'<circle class="pulse" cx="{W - 56 - f4.width(date, 10, 2.2) - 12}" cy="29.5" r="3" fill="#56e39a"/>')

    # ---------------- portrait
    ps = 236
    px, py = pcx - ps / 2, pcy - ps / 2
    defs.append(f'<clipPath id="pc"><path d="{cham(px, py, ps, ps, 28)}"/></clipPath>')
    o.append(f'<path d="{cham(px - 9, py - 9, ps + 18, ps + 18, 34)}" fill="none" stroke="{t["cyan"]}" stroke-opacity=".5" stroke-width="1"/>')
    o.append(f'<image href="{_avatar_uri()}" x="{px}" y="{py}" width="{ps}" height="{ps}" clip-path="url(#pc)" preserveAspectRatio="xMidYMid slice"/>')
    o.append(f'<g clip-path="url(#pc)"><rect class="scan" x="{px}" y="{py - 60}" width="{ps}" height="46" fill="#fff" opacity=".13"/></g>')
    o.append(f'<path d="{cham(px, py, ps, ps, 28)}" fill="none" stroke="url(#gold)" stroke-width="2.4"/>')
    for (dx, dy) in [(ps / 2, 0), (ps, ps / 2), (ps / 2, ps), (0, ps / 2)]:
        o.append(f'<path d="M{px + dx} {py + dy - 5}l5 5l-5 5l-5 -5z" fill="{t["gold"]}" stroke="{t["bg0"]}" stroke-width="1.2"/>')
    # level emblem
    lvl = int(math.sqrt(TOTAL))
    nxt = (lvl + 1) ** 2
    ex, ey = px + ps - 18, py + ps - 14
    hexp = " ".join(f"{ex + 31 * math.sin(math.radians(a)):.1f},{ey - 31 * math.cos(math.radians(a)):.1f}" for a in range(0, 360, 60))
    o.append(f'<polygon points="{hexp}" fill="{t["bg0"]}" stroke="url(#gold)" stroke-width="2"/>')
    o.append(f4.text("LV", 8.5, ex, ey - 9, t["gold"], "middle", 2) + f7.text(str(lvl), 26, ex, ey + 14, t["ink"], "middle"))

    # ---------------- identity
    o.append(f7.text(LOGIN, 40, pcx, 402, t["ink"], "middle", .5))
    uid = f"github.com/{LOGIN}"
    uw = f4.width(uid, 10.5, 1.2) + 22
    o.append(f'<path d="{cham(pcx - uw / 2, 414, uw, 20, 5)}" fill="{t["panel"]}" fill-opacity="{t["pa"]}" {line}/>' + f4.text(uid, 10.5, pcx, 428, t["mu"], "middle", 1.2))
    bio, bsz = fit(f4, BIO, 12.5, 330, .4)
    o.append(f4.text(bio, bsz, pcx, 456, t["mu"], "middle", .4))
    chips = [f"SINCE {STATS['since']}", f"STREAK {STREAK}D", f"BEST {STATS['longest_streak']}D"]
    cw = [f6.width(s, 10, 1.6) + 22 for s in chips]
    cx0 = pcx - (sum(cw) + 8 * (len(chips) - 1)) / 2
    for s, w_ in zip(chips, cw):
        o.append(f'<path d="{cham(cx0, 470, w_, 23, 6, tr=False, bl=False)}" fill="none" stroke="{t["gold"]}" stroke-opacity=".6"/>' + f6.text(s, 10, cx0 + w_ / 2, 485.4, t["ink"], "middle", 1.6))
        cx0 += w_ + 8
    # exp bar
    bx, by, bw = pcx - 150, 528, 300
    frac = (TOTAL - lvl * lvl) / (nxt - lvl * lvl)
    o.append(f6.text("NEXT LEVEL", 10, bx, by - 8, t["gold"], "start", 2.4) + f4.text(f"{TOTAL} / {nxt}", 10, bx + bw, by - 8, t["mu"], "end", 1.4))
    defs.append(f'<clipPath id="ec"><path d="{cham(bx, by, bw * frac, 8, 3, tl=False, br=False)}"/></clipPath>')
    o.append(f'<path d="{cham(bx, by, bw, 8, 3, tl=False, br=False)}" fill="{t["track"]}" fill-opacity="{t["ta"]}"/>'
             f'<path d="{cham(bx, by, bw * frac, 8, 3, tl=False, br=False)}" fill="url(#exp)"/>'
             f'<g clip-path="url(#ec)"><rect class="shim" x="{bx - 60}" y="{by}" width="46" height="8" fill="#fff" opacity=".6" transform="skewX(-24)"/></g>')
    o.append("".join(f'<rect x="{bx + bw * k / 10 - .5:.1f}" y="{by}" width="1" height="8" fill="{t["bg0"]}" opacity=".55"/>' for k in range(1, 10)))

    # ---------------- numbers block

    def section(y: float, cn: str, en: str):
        o.append(f'<path d="M{RX} {y - 5}l5 5l-5 5l-5 -5z" fill="{t["gold"]}"/>' + f7.text(cn, 15, RX + 14, y + 5.4, t["ink"], "start", 2.2)
                 + f4.text(en, 9.5, RX + 14 + f7.width(cn, 15, 2.2) + 14, y + 4.4, t["mu"], "start", 2.4))
        x0 = RX + 14 + f7.width(cn, 15, 2.2) + 14 + f4.width(en, 9.5, 2.4) + 14
        o.append(f'<rect x="{x0:.1f}" y="{y - .5}" width="{max(0, RR - x0):.1f}" height="1" fill="url(#fade)"/>')

    cw_ = 176 if mobile else 232                        # stat card width
    section(y0, "OVERVIEW", "LAST 12 MONTHS")
    week = sum(c for _, c in DAYS[-7:])
    per = lambda a, b: n(a / b, 1) if b else "0"
    stats = [("commit", TOTAL, f"+{week} / 7 DAYS", "CONTRIBUTIONS"), ("star", STATS["stars"], f"{STATS['repos']} REPOS", "STARS"),
             ("down", STATS["downloads"], f"{round(STATS['downloads'] / max(1, STATS['releases']))} / RELEASE", "DOWNLOADS"),
             ("tag", STATS["releases"], f"{per(STATS['releases'], STATS['repos'])} / REPO", "RELEASES")]
    for i, (ic, val, cn, en) in enumerate(stats):
        x, y = RX + (i % 2) * (cw_ + 12), y0 + 22 + (i // 2) * 92
        o.append(f'<path d="{cham(x, y, cw_, 80, 14, tr=False, bl=False)}" fill="{t["panel"]}" fill-opacity="{t["pa"]}" {line}/>')
        o.append(f'<rect x="{x}" y="{y + 18}" width="3" height="44" fill="url(#gold)"/>')
        ix, iy = x + (38 if mobile else 44), y + 40
        o.append(f'<path d="M{ix} {iy - 23}l23 23l-23 23l-23 -23z" fill="none" stroke="{t["cyan"]}" stroke-opacity=".7"/>'
                 f'<path d="M{ix} {iy - 17}l17 17l-17 17l-17 -17z" fill="{t["cyan"]}" fill-opacity=".1"/>'
                 f'<path transform="translate({ix} {iy})" d="{ICONS[ic]}" fill="none" stroke="{t["ink"]}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>')
        o.append(f7.text(f"{val:,}", 28 if mobile else 34, x + (70 if mobile else 84), y + (45 if mobile else 47), t["ink"]))
        o.append(f4.text(en, 8.8 if mobile else 9.8, x + (71 if mobile else 85), y + 66, t["mu"], "start", 1.1 if mobile else 2))
        o.append(f4.text(cn, 8 if mobile else 8.6, x + cw_ - 13, y + 18, t["cyan"] if i == 0 and week else t["mu"], "end", .8 if mobile else 1.3))

    section(y0 + 230, "LANGUAGES", "BY CODE SIZE")
    for i, (name, v) in enumerate(LANGS[:4]):
        gx, gy, gr = (RX + 45 + i * 91, y0 + 290, 28) if mobile else (RX + 52 + i * 122, y0 + 290, 31)
        col = t["lang"][i]
        o.append(f'<circle cx="{gx}" cy="{gy}" r="{gr}" fill="none" stroke="{t["track"]}" stroke-opacity="{t["ta"]}" stroke-width="5"/>')
        o.append(f'<circle cx="{gx}" cy="{gy}" r="{gr}" fill="none" stroke="{col}" stroke-width="5" stroke-opacity=".35" filter="url(#soft)" pathLength="100" stroke-dasharray="{v * 100:.1f} 100" transform="rotate(-90 {gx} {gy})"/>')
        o.append(f'<circle cx="{gx}" cy="{gy}" r="{gr}" fill="none" stroke="{col}" stroke-width="5" stroke-linecap="round" pathLength="100" stroke-dasharray="{v * 100:.1f} 100" transform="rotate(-90 {gx} {gy})"/>')
        o.append(f'<circle cx="{gx}" cy="{gy}" r="{gr - 9}" fill="none" {line} stroke-dasharray="1 4"/>')
        pct = f"{round(v * 100)}"
        o.append(f7.text(pct, 20, gx - 3, gy + 7, t["ink"], "middle") + f4.text("%", 9, gx - 3 + f7.width(pct, 20) / 2 + 2, gy + 7, t["mu"]))
        o.append(f6.text(name, 10 if mobile else 11, gx, gy + gr + 22, t["ink"], "middle", .6))
        size = STATS["languages"].get(name, 0)
        o.append(f4.text(f"{size / 1e6:.1f} MB" if size >= 1e6 else f"{size / 1e3:.0f} KB", 8.4, gx, gy + gr + 34, t["mu"], "middle", .8))

    nwk = 13 if mobile else 26
    section(y0 + 374, "ACTIVITY", f"LAST {nwk} WEEKS")
    wk = WEEKS[-nwk:]
    wm = max(wk) or 1
    xs = [RX + 8 + i * (RR - 10 - RX - 8) / (nwk - 1) for i in range(nwk)]
    ys = [y0 + 432 + (12 if i % 2 else -12) for i in range(nwk)]
    pth = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in zip(xs, ys))
    o.append(f'<path d="{pth}" fill="none" {line} stroke-width="1"/>')
    first = next((i for i, v in enumerate(wk) if v), nwk - 1)
    lit = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in list(zip(xs, ys))[first:])
    o.append(f'<path d="{lit}" fill="none" stroke="{t["gold"]}" stroke-width="1.4" stroke-opacity=".8"/>')
    for i, (x, y, v) in enumerate(zip(xs, ys, wk)):
        if v:
            r_ = 3.5 + 8 * math.sqrt(v / wm)
            o.append(f'<circle cx="{x:.1f}" cy="{y}" r="{r_ + 5:.1f}" fill="{t["gold"]}" opacity=".16" filter="url(#soft)"/>'
                     f'<path d="M{x:.1f} {y - r_:.1f}l{r_:.1f} {r_:.1f}l{-r_:.1f} {r_:.1f}l{-r_:.1f} {-r_:.1f}z" fill="{t["bg0"]}" stroke="{t["gold"]}" stroke-width="1.6"/>'
                     f'<path d="M{x:.1f} {y - r_ * .45:.1f}l{r_ * .45:.1f} {r_ * .45:.1f}l{-r_ * .45:.1f} {r_ * .45:.1f}l{-r_ * .45:.1f} {-r_ * .45:.1f}z" fill="{t["gold"]}"/>')
        else:
            o.append(f'<path d="M{x:.1f} {y - 3}l3 3l-3 3l-3 -3z" fill="{t["bg0"]}" {line} stroke-width="1"/>')
    o.append(f'<circle cx="{xs[-1]:.1f}" cy="{ys[-1]}" r="6" fill="none" stroke="{t["cyan"]}" stroke-width="1.4"><animate attributeName="r" values="6;17" dur="2s" repeatCount="indefinite"/><animate attributeName="opacity" values=".9;0" dur="2s" repeatCount="indefinite"/></circle>')
    o.append(f'<g><animateMotion dur="9s" repeatCount="indefinite" path="{lit}" rotate="auto"/><path d="M8 0L-4 -4.5L-1.5 0L-4 4.5Z" fill="{t["cyan"]}"/></g>')
    o.append(f4.text(f"{ACTIVE_DAYS} ACTIVE DAYS", 9.5, RX, y0 + 481, t["mu"], "start", 2.2) + f4.text("NOW", 9.5, xs[-1], y0 + 481, t["cyan"], "middle", 2.2))

    style = (".tw{animation:tw 4s ease-in-out infinite}@keyframes tw{50%{opacity:.05}}"
             ".pulse{animation:pu 1.8s ease-in-out infinite}@keyframes pu{50%{opacity:.3}}"
             f".scan{{animation:sc 5.5s ease-in-out infinite}}@keyframes sc{{0%,55%{{transform:translateY(0)}}100%{{transform:translateY({ps + 120}px)}}}}"
             ".shim{animation:sh 3.2s ease-in-out infinite}@keyframes sh{0%,40%{transform:translateX(0) skewX(-24deg)}100%{transform:translateX(460px) skewX(-24deg)}}")
    rim = f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="15.5" fill="none" {line}/>'
    return svg(W, H, f'<g clip-path="url(#clip)">{"".join(o)}</g>{rim}', style, "".join(defs))


def link(name: str, dark: bool, mobile: bool = False) -> str:
    """One link button - each is its own image so the README can wrap it in its own <a>."""
    t = T[dark]
    f6 = font("Semibold")
    if mobile:                      # three of these share a phone's width, so: just the name, large
        w, h = 176, 64
        label, size = fit(f6, name.upper(), 17, w - 44, 2)
        return svg(w, h, f'<path d="{cham(5, 5, w - 10, h - 10, 12, tr=False, bl=False)}" fill="{t["bg1"] if dark else "#ffffff"}" stroke="{t["gold"]}" stroke-opacity=".7" stroke-width="1.4"/>'
                         f'<path d="M22 {h / 2 - 6}l6 6l-6 6l-6 -6z" fill="{t["gold"]}"/>' + f6.text(label, size, (w + 22) / 2, h / 2 + size * .36, t["ink"], "middle", 2))
    w, h = 320, 56
    body = (f'<path d="{cham(6, 6, w - 12, 44, 12, tr=False, bl=False)}" fill="{t["bg1"] if dark else "#ffffff"}" stroke="{t["gold"]}" stroke-opacity=".7"/>'
            f'<path d="M32 21l7 7l-7 7l-7 -7z" fill="{t["gold"]}"/>' + f6.text(name.upper(), 13, 52, 33, t["ink"], "start", 3)
            + f'<path d="M{w - 42} 23h9v9m0 -9l-10 10" fill="none" stroke="{t["cyan"]}" stroke-width="1.8"/>')
    return svg(w, h, body)
