#!/usr/bin/env python3
"""Generate the profile README and its SVG artwork (light and dark).

Standard library only. Run from anywhere:  python3 scripts/build.py
Change USER below after a username rename and run it again.
"""
import math
import pathlib
import random

USER = "fanispapaspyrou"
ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

THEMES = {
    "light": dict(
        bg="#F4F6F3", ink="#1D2A31", muted="#5B6871", contour="#B08260",
        contour_index="#8C5B36", route="#D42A2F", course="#B4317A",
        grid="#CCD5D8", dot="#97A3AA", frame="#C3CDD0", water="#3F7FA8",
        slope=["#F3D23C", "#EE8A2C", "#D42A2F", "#8A3F9E"], slope_op=0.62,
    ),
    "dark": dict(
        bg="#132029", ink="#E9EDE7", muted="#9AA8B1", contour="#6E5642",
        contour_index="#9A7758", route="#FF5B54", course="#E46BB0",
        grid="#253642", dot="#5F707B", frame="#2C3F4B", water="#6FA8CF",
        slope=["#C9AC2C", "#D4762A", "#D9423C", "#9A5AB5"], slope_op=0.8,
    ),
}

DISPLAY = "'DIN Condensed','Bahnschrift Condensed','Bahnschrift','Roboto Condensed','Arial Narrow',sans-serif"
TEXT = "'Avenir Next','Segoe UI','Helvetica Neue',Arial,sans-serif"


# --------------------------------------------------------------------------- geometry

def gauss(x, y, cx, cy, sx, sy, a, rot=0.0, power=2.0):
    """A hill. rot turns it (degrees); power < 2 makes it sharper, closer to a cone."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    u, v = (x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c
    return a * math.exp(-((((u / sx) ** 2 + (v / sy) ** 2) / 2) ** (power / 2)))


def sample(f, w, h, step):
    nx, ny = int(w / step) + 2, int(h / step) + 2
    return [[f(i * step, j * step) for i in range(nx)] for j in range(ny)], nx, ny


def marching_squares(grid, nx, ny, step, level):
    """Return contour polylines [(points, closed)] for one level."""
    pts, adj = {}, {}

    def point(key):
        if key not in pts:
            kind, i, j = key
            if kind == "h":
                a, b = grid[j][i], grid[j][i + 1]
                pts[key] = ((i + (level - a) / (b - a)) * step, j * step)
            else:
                a, b = grid[j][i], grid[j + 1][i]
                pts[key] = (i * step, (j + (level - a) / (b - a)) * step)
        return pts[key]

    def link(k1, k2):
        adj.setdefault(k1, []).append(k2)
        adj.setdefault(k2, []).append(k1)

    single = {1: ("L", "B"), 2: ("B", "R"), 3: ("L", "R"), 4: ("T", "R"), 6: ("T", "B"),
              7: ("L", "T"), 8: ("L", "T"), 9: ("T", "B"), 11: ("T", "R"), 12: ("L", "R"),
              13: ("B", "R"), 14: ("L", "B")}
    for j in range(ny - 1):
        for i in range(nx - 1):
            tl, tr = grid[j][i], grid[j][i + 1]
            br, bl = grid[j + 1][i + 1], grid[j + 1][i]
            c = (tl >= level) * 8 + (tr >= level) * 4 + (br >= level) * 2 + (bl >= level)
            if c in (0, 15):
                continue
            e = {"T": ("h", i, j), "B": ("h", i, j + 1), "L": ("v", i, j), "R": ("v", i + 1, j)}
            if c in (5, 10):
                high_centre = (tl + tr + br + bl) / 4 >= level
                if (c == 5) == high_centre:
                    pairs = [("L", "T"), ("B", "R")]
                else:
                    pairs = [("T", "R"), ("L", "B")]
            else:
                pairs = [single[c]]
            for a, b in pairs:
                link(e[a], e[b])

    seen, out = set(), []
    for start in sorted(adj, key=lambda k: len(adj[k])):
        if start in seen:
            continue
        chain, cur = [start], start
        seen.add(start)
        while True:
            nxt = [n for n in adj[cur] if n not in seen]
            if not nxt:
                break
            cur = nxt[0]
            seen.add(cur)
            chain.append(cur)
        closed = len(chain) > 2 and start in adj[chain[-1]]
        out.append(([point(k) for k in chain], closed))
    return out


def simplify(points, eps):
    """Ramer-Douglas-Peucker."""
    if len(points) < 3:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        s, e = stack.pop()
        (x1, y1), (x2, y2) = points[s], points[e]
        dx, dy = x2 - x1, y2 - y1
        norm = math.hypot(dx, dy) or 1e-9
        best, idx = 0.0, None
        for k in range(s + 1, e):
            px, py = points[k]
            d = abs(dy * px - dx * py + x2 * y1 - y2 * x1) / norm
            if d > best:
                best, idx = d, k
        if idx is not None and best > eps:
            keep[idx] = True
            stack += [(s, idx), (idx, e)]
    return [p for p, k in zip(points, keep) if k]


def fmt(v):
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


def poly_d(points, closed=False):
    d = "M" + " L".join(f"{fmt(x)} {fmt(y)}" for x, y in points)
    return d + ("Z" if closed else "")


def contour_layer(f, w, h, step, levels, index_every, t, opacity=1.0, eps=0.7):
    grid, nx, ny = sample(f, w, h, step)
    thin, thick = [], []
    for n, level in enumerate(levels):
        for pts, closed in marching_squares(grid, nx, ny, step, level):
            pts = simplify(pts, eps)
            if len(pts) < 3:
                continue
            (thick if n % index_every == index_every - 1 else thin).append(poly_d(pts, closed))
    return (
        f'<g fill="none" stroke-linejoin="round" stroke-linecap="round" opacity="{opacity}">'
        f'<path d="{"".join(thin)}" stroke="{t["contour"]}" stroke-width="1"/>'
        f'<path d="{"".join(thick)}" stroke="{t["contour_index"]}" stroke-width="1.7"/></g>'
    ), grid, nx, ny


def argmax(grid, step):
    best = max((v, i, j) for j, row in enumerate(grid) for i, v in enumerate(row))
    return best[1] * step, best[2] * step


def switchback(start, end, legs, amp):
    """A skin track: zig-zags with rounded kick turns, returns (path d, length)."""
    (sx, sy), (ex, ey) = start, end
    dx, dy = ex - sx, ey - sy
    length = math.hypot(dx, dy)
    px, py = -dy / length, dx / length
    pts = []
    for k in range(legs + 1):
        t = k / legs
        off = 0 if k in (0, legs) else (-1) ** k * amp * (1 - 0.65 * t)
        pts.append((sx + dx * t + px * off, sy + dy * t + py * off))
    mids = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(pts, pts[1:])]
    d = f"M{fmt(pts[0][0])} {fmt(pts[0][1])} L{fmt(mids[0][0])} {fmt(mids[0][1])}"
    samples = [pts[0], mids[0]]
    for k in range(1, legs):
        c, m = pts[k], mids[k]
        d += f" Q{fmt(c[0])} {fmt(c[1])} {fmt(m[0])} {fmt(m[1])}"
        p0 = samples[-1]
        for s in range(1, 9):
            u = s / 8
            samples.append(((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * c[0] + u * u * m[0],
                            (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * c[1] + u * u * m[1]))
    d += f" L{fmt(pts[-1][0])} {fmt(pts[-1][1])}"
    samples.append(pts[-1])
    total = sum(math.dist(a, b) for a, b in zip(samples, samples[1:]))
    return d, total


def summit_marker(x, y, t, label, size=12):
    h = size * 0.9
    return (f'<path d="M{fmt(x)} {fmt(y - h * 0.66)} L{fmt(x + size / 2)} {fmt(y + h / 3)} '
            f'L{fmt(x - size / 2)} {fmt(y + h / 3)}Z" fill="{t["ink"]}"/>'
            f'<text x="{fmt(x + size * 0.9)}" y="{fmt(y + 5)}" class="d halo" font-size="{size * 1.75:.0f}" '
            f'fill="{t["ink"]}">{label}</text>')


def styles(t, extra=""):
    return (f"<style>.d{{font-family:{DISPLAY};font-weight:700}}.t{{font-family:{TEXT}}}"
            f".halo{{paint-order:stroke;stroke:{t['bg']};stroke-width:7px;stroke-linejoin:round}}"
            f"{extra}</style>")


# --------------------------------------------------------------------------- hero

def hero(t):
    W, H = 1200, 420

    def f(x, y):
        return (gauss(x, y, 905, 165, 210, 140, 1.0, -15, 1.15)
                + gauss(x, y, 760, 250, 230, 50, 0.42, -35, 1.4)
                + gauss(x, y, 1060, 95, 170, 48, 0.42, -25, 1.4)
                + gauss(x, y, 1110, 305, 110, 85, 0.5, 20, 1.25)
                + gauss(x, y, 600, 345, 170, 90, 0.24)
                + 0.035 * math.sin(x / 41 + y / 67) + 0.03 * math.sin(x / 23 - y / 37)
                + 0.02 * math.sin((x + y) / 17))

    levels = [0.08 + 0.045 * k for k in range(30)]
    layer, grid, _, _ = contour_layer(f, W, H, 6, levels, 5, t)
    sx, sy = argmax(grid, 6)
    route, length = switchback((660, 440), (sx - 4, sy + 16), 8, 62)
    L = f"{math.ceil(length) + 12}"  # + cap width, so no dot shows before the draw
    css = (f".draw{{stroke-dasharray:{L} {L};stroke-dashoffset:0;"
           f"animation:draw 2.8s cubic-bezier(.45,0,.2,1) .4s both}}"
           f"@keyframes draw{{from{{stroke-dashoffset:{L}}}}}"
           f".pin{{animation:pin .6s ease-out 3.1s both}}"
           f"@keyframes pin{{from{{opacity:0;transform:translateY(-8px)}}}}"
           f"@media (prefers-reduced-motion:reduce){{.draw,.pin{{animation:none}}}}")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="title">
<title id="title">Theofanis Papaspyrou. Tech enthusiast building AI agents and web tools. Management Science and Technology at AUEB, Athens.</title>
{styles(t, css)}
<defs>
<linearGradient id="fg" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#383838"/><stop offset=".44" stop-color="#424242"/><stop offset=".64" stop-color="#fff"/></linearGradient>
<mask id="fade" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="url(#fg)"/></mask>
<mask id="track" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><path class="draw" d="{route}" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/></mask>
</defs>
<rect width="{W}" height="{H}" fill="{t['bg']}"/>
<g mask="url(#fade)">{layer}</g>
<g mask="url(#track)"><path d="{route}" fill="none" stroke="{t['route']}" stroke-width="3.2" stroke-dasharray="11 7" stroke-linejoin="round"/></g>
<g class="pin">{summit_marker(sx, sy, t, "2918", 14)}</g>
<g fill="{t['ink']}">
<text x="64" y="176" class="d halo" font-size="108" letter-spacing="1">Theofanis</text>
<text x="64" y="276" class="d halo" font-size="108" letter-spacing="1">Papaspyrou</text>
<text x="66" y="334" class="t halo" font-size="27" font-weight="600">Tech enthusiast building AI agents and web tools.</text>
<text x="66" y="370" class="t halo" font-size="22" fill="{t['muted']}">Management Science and Technology at AUEB, Athens</text>
</g>
<rect x="12.5" y="12.5" width="{W - 25}" height="{H - 25}" fill="none" stroke="{t['frame']}"/>
</svg>
"""


# --------------------------------------------------------------------------- project cards

CW, CH, IH = 600, 380, 214  # card size, illustration height


def card(t, title, lines, stack, art, alt):
    body = "".join(
        f'<text x="34" y="{292 + 28 * k}" class="t" font-size="20" fill="{t["ink"]}">{line}</text>'
        for k, line in enumerate(lines))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {CW} {CH}" width="{CW}" height="{CH}" role="img" aria-labelledby="title">
<title id="title">{alt}</title>
{styles(t)}
<defs><clipPath id="art"><rect x="1" y="1" width="{CW - 2}" height="{IH}"/></clipPath></defs>
<rect width="{CW}" height="{CH}" fill="{t['bg']}"/>
<g clip-path="url(#art)">{art}</g>
<line x1="1" x2="{CW - 1}" y1="{IH + 0.5}" y2="{IH + 0.5}" stroke="{t['frame']}"/>
<text x="32" y="260" class="d" font-size="{42 if len(title) < 14 else 36}" fill="{t['ink']}">{title}</text>
{body}
<text x="34" y="355" class="t" font-size="16" fill="{t['muted']}">{stack}</text>
<rect x=".5" y=".5" width="{CW - 1}" height="{CH - 1}" fill="none" stroke="{t['frame']}"/>
</svg>
"""


def art_alpenguard(t):
    def f(x, y):
        return (gauss(x, y, 330, 112, 120, 78, 1.0) + gauss(x, y, 480, 55, 85, 55, 0.62)
                + gauss(x, y, 150, 175, 110, 60, 0.36)
                + 0.03 * math.sin(x / 29 + y / 43) + 0.02 * math.sin(x / 17 - y / 23))

    step, scale = 5, 105  # height gradient to tan(slope), tuned so most terrain is 25-45 degrees
    rects = [[] for _ in t["slope"]]
    for j in range(0, IH // step + 1):
        y = j * step
        run_cls, run_x = None, 0
        for i in range(0, CW // step + 2):
            x = i * step
            cx, cy = x + step / 2, y + step / 2
            gx = (f(cx + 1, cy) - f(cx - 1, cy)) / 2
            gy = (f(cx, cy + 1) - f(cx, cy - 1)) / 2
            deg = math.degrees(math.atan(math.hypot(gx, gy) * scale))
            cls = None if deg < 30 else min(3, int((deg - 30) // 5))
            if cls != run_cls:
                if run_cls is not None:
                    rects[run_cls].append(f"M{run_x} {y}h{x - run_x}v{step}h-{x - run_x}Z")
                run_cls, run_x = cls, x
        if run_cls is not None:
            rects[run_cls].append(f"M{run_x} {y}h{CW + step - run_x}v{step}h-{CW + step - run_x}Z")
    slope = "".join(f'<path d="{"".join(r)}" fill="{c}"/>' for r, c in zip(rects, t["slope"]))
    layer, grid, _, _ = contour_layer(f, CW, IH, 5, [0.06 + 0.06 * k for k in range(17)], 5, t)
    sx, sy = argmax(grid, 5)
    route, _ = switchback((90, 230), (sx - 3, sy + 12), 5, 34)
    return (f'<rect width="{CW}" height="{IH}" fill="{t["bg"]}"/>'
            f'<g opacity="{t["slope_op"]}">{slope}</g>{layer}'
            f'<path d="{route}" fill="none" stroke="{t["bg"]}" stroke-width="6" stroke-linejoin="round"/>'
            f'<path d="{route}" fill="none" stroke="{t["route"]}" stroke-width="2.6" stroke-dasharray="9 6"/>'
            f'{summit_marker(sx, sy, t, "", 11)}')


def art_hackscout(t):
    rng = random.Random(11)
    grid = "".join(f"M{x} 0V{IH}" for x in range(30, CW, 60)) + "".join(f"M0 {y}H{CW}" for y in range(17, IH, 60))
    cx, cy = 236, 108
    rings = "".join(
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{t["muted"]}" stroke-width="1.2" '
        f'stroke-dasharray="3 5" opacity="{op}"/>' for r, op in ((48, .9), (96, .65), (144, .4)))
    dots, hits = [], []
    while len(dots) + len(hits) < 52:
        x, y = rng.uniform(18, CW - 18), rng.uniform(16, IH - 16)
        if math.dist((x, y), (cx, cy)) < 20:
            continue
        inside = math.dist((x, y), (cx, cy)) < 140
        if inside and len(hits) < 6 and rng.random() < 0.45:
            hits.append((x, y))
        else:
            dots.append((x, y))
    d = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2"/>' for x, y in dots)
    h = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6"/>' for x, y in hits)
    return (f'<path d="{grid}" stroke="{t["grid"]}" stroke-width="1"/>{rings}'
            f'<g fill="{t["dot"]}">{d}</g>'
            f'<g fill="{t["route"]}" stroke="{t["bg"]}" stroke-width="2.5">{h}</g>'
            f'<path d="M{cx - 9} {cy}h18M{cx} {cy - 9}v18" stroke="{t["ink"]}" stroke-width="2"/>')


def art_agent(t):
    def f(x, y):
        return (gauss(x, y, 420, 40, 160, 90, 0.8) + gauss(x, y, 120, 210, 140, 80, 0.55)
                + 0.04 * math.sin(x / 31 + y / 47) + 0.03 * math.sin(x / 19 - y / 29))

    layer, *_ = contour_layer(f, CW, IH, 6, [0.08 + 0.07 * k for k in range(12)], 5, t, opacity=0.45)
    c = t["course"]
    start = (62, 160)
    controls = [((172, 68), "map_site"), ((300, 148), "scrape_page"),
                ((410, 60), "web_search"), ((468, 166), "validate")]
    finish = (548, 92)
    nodes = [start] + [p for p, _ in controls] + [finish]
    radius = [17] + [16] * len(controls) + [17]
    legs = ""
    for (a, ra), (b, rb) in zip(zip(nodes, radius), zip(nodes[1:], radius[1:])):
        d = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
        legs += f"M{a[0] + ux * ra:.1f} {a[1] + uy * ra:.1f}L{b[0] - ux * rb:.1f} {b[1] - uy * rb:.1f}"
    s = 30
    tri = (f"M{start[0]} {start[1] - s * 0.6}L{start[0] + s / 2} {start[1] + s * 0.3}"
           f"L{start[0] - s / 2} {start[1] + s * 0.3}Z")
    circles = "".join(f'<circle cx="{x}" cy="{y}" r="16"/>' for (x, y), _ in controls)
    labels = "".join(
        f'<text x="{x + 20}" y="{y - 14}" class="d halo" font-size="24" fill="{c}">{n}</text>'
        f'<text x="{x}" y="{y + 36}" class="t halo" font-size="14" fill="{t["muted"]}" text-anchor="middle">{name}</text>'
        for n, ((x, y), name) in enumerate(controls, 1))
    fin = (f'<circle cx="{finish[0]}" cy="{finish[1]}" r="17"/><circle cx="{finish[0]}" cy="{finish[1]}" r="11"/>'
           f'<text x="{finish[0]}" y="{finish[1] + 38}" class="t halo" font-size="14" fill="{t["muted"]}" '
           f'text-anchor="middle" stroke-width="7">profile</text>')
    return (f'<rect width="{CW}" height="{IH}" fill="{t["bg"]}"/>{layer}'
            f'<g fill="none" stroke="{c}" stroke-width="2.6"><path d="{legs}{tri}"/>{circles}{fin}</g>{labels}')


def art_cue(t):
    """Course sources as tributaries that join into one river and end in one lake."""
    def f(x, y):
        return (gauss(x, y, 150, 0, 260, 70, 0.7) + gauss(x, y, 170, 240, 240, 60, 0.6)
                + gauss(x, y, 560, 230, 120, 70, 0.4)
                + 0.03 * math.sin(x / 27 + y / 41) + 0.02 * math.sin(x / 15 - y / 33))

    layer, *_ = contour_layer(f, CW, IH, 6, [0.1 + 0.07 * k for k in range(10)], 5, t, opacity=0.4)
    w = t["water"]
    streams = [  # (path, width)
        ("M20 32 C90 32 140 72 200 86", 1.6),
        ("M20 110 C90 112 150 94 200 86", 1.6),
        ("M200 86 C240 96 265 116 300 121", 2.4),
        ("M20 188 C120 188 220 142 300 121", 1.6),
        ("M300 121 C330 126 345 133 370 133", 3.1),
        ("M300 214 C318 178 345 142 370 133", 1.6),
        ("M370 133 C400 131 425 119 456 114", 3.8),
    ]
    rivers = "".join(f'<path d="{d}" stroke-width="{sw}"/>' for d, sw in streams)
    labels = "".join(
        f'<text x="{x}" y="{y}" class="t halo" font-size="14" fill="{t["muted"]}">{name}</text>'
        for x, y, name in ((22, 24, "files"), (22, 102, "announcements"), (22, 180, "forums"),
                           (316, 205, "pages")))
    lake = (f'<ellipse cx="516" cy="108" rx="62" ry="40" fill="{w}" fill-opacity=".22" '
            f'stroke="{w}" stroke-width="2"/>'
            f'<text x="516" y="104" class="t" font-size="14" fill="{t["ink"]}" text-anchor="middle">one page</text>'
            f'<text x="516" y="122" class="t" font-size="14" fill="{t["ink"]}" text-anchor="middle">per project</text>')
    return (f'<rect width="{CW}" height="{IH}" fill="{t["bg"]}"/>{layer}'
            f'<g fill="none" stroke="{w}" stroke-linecap="round">{rivers}</g>{labels}{lake}')


def art_lineup(t, w, h):
    """Events as spot heights: each one's score is the height of the terrain where it sits."""
    hills = [(260, 95, 150, 90, 1.0), (700, 150, 170, 80, 0.86), (1010, 70, 120, 70, 0.78),
             (470, 210, 140, 60, 0.45), (900, 230, 160, 50, 0.4)]

    def f(x, y):
        return (sum(gauss(x, y, cx, cy, sx, sy, a, power=1.5) for cx, cy, sx, sy, a in hills)
                + 0.03 * math.sin(x / 37 + y / 53) + 0.025 * math.sin(x / 21 - y / 31))

    layer, grid, _, _ = contour_layer(f, w, h, 6, [0.08 + 0.06 * k for k in range(16)], 5, t, opacity=0.55)
    top = max(max(row) for row in grid)
    rng = random.Random(5)
    spots = [(cx, cy) for cx, cy, *_ in hills[:3]]
    tries = 0
    while len(spots) < 22 and tries < 4000:
        tries += 1
        p = (rng.uniform(40, w - 50), rng.uniform(36, h - 26))
        if all(math.dist(p, q) > 92 for q in spots):
            spots.append(p)
    marks = []
    for x, y in spots:
        score = max(0, min(10, round(10 * f(x, y) / top)))
        if score >= 8:
            s = 17
            marks.append(
                f'<path d="M{x:.1f} {y - s * 0.62:.1f}L{x + s / 2:.1f} {y + s * 0.32:.1f}L{x - s / 2:.1f} {y + s * 0.32:.1f}Z" '
                f'fill="{t["route"]}" stroke="{t["bg"]}" stroke-width="2.5" paint-order="stroke"/>'
                f'<text x="{x + 14:.1f}" y="{y + 9:.1f}" class="d halo" font-size="30" fill="{t["ink"]}">{score}</text>')
        else:
            colour = t["ink"] if score >= 5 else t["dot"]
            marks.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="{colour}"/>'
                f'<text x="{x + 8:.1f}" y="{y + 6:.1f}" class="d halo" font-size="19" fill="{colour}">{score}</text>')
    return f'<rect width="{w}" height="{h}" fill="{t["bg"]}"/>{layer}{"".join(marks)}'


FW, FH, FIH = 1200, 470, 262  # featured card size, illustration height

FEATURED = dict(
    slug="lineup", title="lineup", url="https://www.meetlineup.app", url_label="meetlineup.app",
    lines=["Installable web app that scouts hackathons, conferences and fellowships",
           "every morning and scores each one 0 to 10 for you, with the reason why."],
    stack="React, TypeScript, Supabase, Claude Haiku, Vercel, GitHub Actions")


def featured_card(t, p):
    alt = f"{p['title']}, live at {p['url_label']}: {' '.join(p['lines'])}"
    body = "".join(
        f'<text x="42" y="{384 + 34 * k}" class="t" font-size="25" fill="{t["ink"]}">{line}</text>'
        for k, line in enumerate(p["lines"]))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {FW} {FH}" width="{FW}" height="{FH}" role="img" aria-labelledby="title">
<title id="title">{alt}</title>
{styles(t)}
<defs><clipPath id="art"><rect x="1" y="1" width="{FW - 2}" height="{FIH}"/></clipPath></defs>
<rect width="{FW}" height="{FH}" fill="{t['bg']}"/>
<g clip-path="url(#art)">{art_lineup(t, FW, FIH)}</g>
<line x1="1" x2="{FW - 1}" y1="{FIH + 0.5}" y2="{FIH + 0.5}" stroke="{t['frame']}"/>
<text x="40" y="336" class="d" font-size="64" fill="{t['ink']}">{p['title']}</text>
<text x="{FW - 42}" y="334" class="d" font-size="32" fill="{t['route']}" text-anchor="end">{p['url_label']}</text>
{body}
<text x="42" y="{FH - 22}" class="t" font-size="19" fill="{t['muted']}">{p['stack']}</text>
<rect x=".5" y=".5" width="{FW - 1}" height="{FH - 1}" fill="none" stroke="{t['frame']}"/>
</svg>
"""


PROJECTS = [
    dict(slug="cue", title="cue", art=art_cue,
         lines=["Turns AUEB's Moodle into one page per course",
                "project, every deadline linked to its source."],
         stack="Python, Claude, React, TypeScript, Supabase"),
    dict(slug="alpenguard", title="alpenguard", art=art_alpenguard,
         lines=["Avalanche safety map for ski touring with the",
                "bulletin, slope angles and trip reports in 3D."],
         stack="TypeScript, React, Three.js, MapLibre, Vite"),
    dict(slug="company_lookup_agent", title="company_lookup_agent", art=art_agent,
         lines=["Researches a company from its URL and writes a",
                "sourced profile. Hand-written tool-calling loop."],
         stack="Python, Gemini, Firecrawl, Pydantic, Streamlit"),
    dict(slug="hackscout", title="hackscout", art=art_hackscout,
         lines=["Daily scout for hackathons and tech events.",
                "Filters them by my criteria, alerts me on Telegram."],
         stack="TypeScript, Claude, Cloudflare Workers, Turso, Telegram"),
]


# --------------------------------------------------------------------------- README

def picture(name, alt, width=None):
    w = f' width="{width}"' if width else ""
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">'
            f'<img src="assets/{name}-light.svg" alt="{alt}"{w}></picture>')


def readme():
    cards = []
    for p in PROJECTS:
        alt = f"{p['title']}: {' '.join(p['lines'])} Built with {p['stack']}."
        cards.append(f'<a href="https://github.com/{USER}/{p["slug"]}">{picture(p["slug"], alt, "49%")}</a>')
    grid = f"<p>\n{cards[0]}\n{cards[1]}\n</p>\n<p>\n{cards[2]}\n{cards[3]}\n</p>"
    f = FEATURED
    f_alt = (f"{f['title']}, live at {f['url_label']}: {' '.join(f['lines'])} Built with {f['stack']}. "
             "The picture shows events as spot heights on a contour map, the best-scoring ones on the summits.")
    featured = f'<a href="https://github.com/{USER}/{f["slug"]}">{picture(f["slug"], f_alt)}</a>'
    hero_alt = ("Theofanis Papaspyrou. Tech enthusiast building AI agents and web tools. "
                "A contour map with a ski-touring track climbing to a summit.")
    return f"""{picture("hero", hero_alt)}

I'm Fanis, a tech enthusiast in my first year of Management Science and Technology at AUEB in Athens. I learn by building: AI agents and web tools in Python and TypeScript, usually for a problem I actually have. Right now that's lineup, which finds the tech events worth going to, and cue, which turns Moodle into one clear page per course project. Long term, I want to start a company.

### Projects

{featured}

{grid}

lineup is live at [meetlineup.app](https://www.meetlineup.app), and alpenguard at [alpenguard-theta.vercel.app](https://alpenguard-theta.vercel.app).

### What I build with

- **Python** for agents, data pipelines and command-line tools
- **TypeScript and React** with Vite, Tailwind, GSAP, Three.js and MapLibre
- **AI:** the Claude API, Claude Code, Gemini function calling, MCP, Firecrawl
- **Shipping:** Supabase, Vercel, GitHub Actions and Cloudflare Workers, with Playwright for end-to-end tests

### Away from the keyboard

- Led my school's CanSat team in 2024. We designed, built and launched a can-sized satellite prototype in the Greek national competition.
- Skiing every winter since ski academy as a kid, which is where alpenguard came from. I also run: 5 km in 20:40.
- On the sponsors team at FSDET, the DMST student conference.

Hackathons so far: Gen AI Summit in November 2026, and Commit Athens in December 2026, where our team of three built a hand-tracking 3D mini game in about two hours. I'm looking for teammates for the next ones: find me on [LinkedIn](https://www.linkedin.com/in/fanis-papaspyrou).
"""


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    written = set()

    def write(name, svg):
        (ASSETS / name).write_text(svg, encoding="utf-8")
        written.add(name)

    for name, t in THEMES.items():
        write(f"hero-{name}.svg", hero(t))
        write(f"{FEATURED['slug']}-{name}.svg", featured_card(t, FEATURED))
        for p in PROJECTS:
            alt = f"{p['title']}: {' '.join(p['lines'])}"
            write(f"{p['slug']}-{name}.svg", card(t, p["title"], p["lines"], p["stack"], p["art"](t), alt))
    for stale in [*ASSETS.glob("*-light.svg"), *ASSETS.glob("*-dark.svg")]:  # projects no longer listed
        if stale.name not in written:
            stale.unlink()
            print(f"removed {stale.name}")
    (ROOT / "README.md").write_text(readme(), encoding="utf-8")
    for f in sorted(ASSETS.iterdir()):
        print(f"{f.name:34} {f.stat().st_size / 1024:6.1f} KB")


if __name__ == "__main__":
    main()
