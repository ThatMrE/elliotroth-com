#!/usr/bin/env python3
"""Specimen drawings for the research section.

Every experiment is drawn as a naturalist's specimen, as inline SVG, by
build_research.py.

    subject  the work itself    each experiment has its own drawing, of the
                                thing it is about (SUBJECTS, by slug): a
                                habitat dome, a bee trailing DNA, a T. rex
    colour   its status         washed in colour if it runs today, outline if not

Nothing in a subject drawing is counted or measured: only the wash is data,
and the page says so. An experiment with no subject yet falls back to the
older scheme, the form of its category (FORMS) with one part per readout,
seeded from the experiment number.

Standard library only. The classes the paths carry are styled in
assets/er-custom.css: i = ink line, f = fine line, w = main wash,
a = accent wash, d = solid dot.
"""
import math
import random

W, H = 240, 160
CX, CY = 120.0, 80.0

FORMS = {
    'off-world': ('radiolarian', 'a radiolarian', 'spine'),
    'n-of-1': ('cell', 'a single cell', 'vacuole'),
    'molecules': ('lattice', 'a ring lattice', 'ring'),
    'instruments': ('moth', 'a moth', 'wing spot'),
    'commons': ('colony', 'a colony', 'daughter colony'),
    'proposals': ('pod', 'a pod', 'pea'),
}


def n(v):
    s = f'{v:.1f}'
    return s[:-2] if s.endswith('.0') else s


def pt(x, y):
    return f'{n(x)} {n(y)}'


def polar(r, a, cx=CX, cy=CY):
    return cx + r * math.cos(a), cy + r * math.sin(a)


def circle(cx, cy, r, cls):
    return f'<circle class="{cls}" cx="{n(cx)}" cy="{n(cy)}" r="{n(r)}"/>'


def ellipse(cx, cy, rx, ry, cls, rot=0):
    t = f' transform="rotate({n(rot)} {n(cx)} {n(cy)})"' if rot else ''
    return f'<ellipse class="{cls}" cx="{n(cx)}" cy="{n(cy)}" rx="{n(rx)}" ry="{n(ry)}"{t}/>'


def path(d, cls):
    return f'<path class="{cls}" d="{d}"/>'


def line(x1, y1, x2, y2, cls):
    return path(f'M{pt(x1, y1)}L{pt(x2, y2)}', cls)


def both(shape_fn, wash):
    """A filled wash under an ink outline of the same shape."""
    return shape_fn(wash) + shape_fn('i')


# ---------------------------------------------------------------- the six forms

def radiolarian(k, R):
    """A lattice shell with one long spine per readout."""
    out = []
    a0 = R.uniform(0, math.tau)
    shell, inner = 31, 17
    out.append(circle(CX, CY, shell, 'w'))
    for i in range(k):                       # the long spines: data
        a = a0 + i * math.tau / k
        x1, y1 = polar(shell, a)
        x2, y2 = polar(shell + 34, a)
        out.append(line(x1, y1, x2, y2, 'i'))
        for j, t in enumerate((0.35, 0.62)):  # barbs
            bx, by = polar(shell + 34 * t, a)
            for s in (-1, 1):
                ex, ey = polar(7 - 2 * j, a + s * 2.3, bx, by)
                out.append(line(bx, by, ex, ey, 'f'))
    gaps = 3 if k <= 4 else 2
    for i in range(k):                       # short spines between them: scenery
        for j in range(1, gaps + 1):
            a = a0 + (i + j / (gaps + 1)) * math.tau / k
            x1, y1 = polar(shell, a)
            x2, y2 = polar(shell + R.uniform(7, 12), a)
            out.append(line(x1, y1, x2, y2, 'f'))
    out.append(circle(CX, CY, shell, 'i'))
    pores = 11
    for i in range(pores):                   # the lattice
        x, y = polar((shell + inner) / 2, a0 + i * math.tau / pores)
        out.append(circle(x, y, 4.6, 'f'))
    out.append(circle(CX, CY, inner, 'i'))
    for i in range(6):
        x, y = polar(inner - 5.5, a0 + i * math.tau / 6)
        out.append(circle(x, y, 2.6, 'f'))
    out.append(circle(CX, CY, 5.5, 'a') + circle(CX, CY, 5.5, 'i'))
    return out


def cell(k, R):
    """One cell, with one vacuole per readout."""
    out = []
    rot = R.uniform(-22, 22)
    rx, ry = 74, 38
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def at(u, v):                            # a point in the cell's own frame
        return CX + u * ca - v * sa, CY + u * sa + v * ca

    out.append(ellipse(CX, CY, rx, ry, 'w', rot))
    for i in range(46):                      # cilia
        t = i * math.tau / 46
        x1, y1 = at(rx * math.cos(t), ry * math.sin(t))
        lean = t + 0.5
        x2, y2 = at((rx + 8) * math.cos(lean), (ry + 8) * math.sin(lean))
        out.append(line(x1, y1, x2, y2, 'f'))
    out.append(ellipse(CX, CY, rx, ry, 'i', rot))
    # the nucleus: a bean, off to one side
    side = R.choice((-1, 1))
    nx, ny = at(side * 34, R.uniform(-6, 6))
    out.append(ellipse(nx, ny, 15, 10, 'a', rot + side * 28) + ellipse(nx, ny, 15, 10, 'i', rot + side * 28))
    out.append(circle(nx + 2, ny - 1, 2.2, 'd'))
    # the oral groove
    gx1, gy1 = at(-side * 60, -10)
    gx2, gy2 = at(-side * 30, 4)
    gx3, gy3 = at(-side * 44, 22)
    out.append(path(f'M{pt(gx1, gy1)}Q{pt(gx2, gy2)} {pt(gx3, gy3)}', 'f'))
    # the vacuoles: data
    span = 62
    for i in range(k):
        u = -side * (span * (i + 0.5) / k - 12) if k > 1 else -side * 14
        v = (-13 if i % 2 else 13) * (0.9 if k > 2 else 0.4)
        x, y = at(u, v)
        r = 7.2 if k <= 4 else 6
        out.append(circle(x, y, r, 'i'))
        out.append(circle(x, y, r * 0.45, 'f'))
    return out


def lattice(k, R):
    """Fused rings, one per readout."""
    root3 = math.sqrt(3)
    units, heading, last = [(0.0, 0.0)], 0.0, 0
    for _ in range(k - 1):
        turn = R.choice([t for t in (-1, 0, 1) if t == 0 or t != last])
        if turn:
            last = turn
        heading += turn * math.pi / 3
        x, y = units[-1]
        units.append((x + root3 * math.cos(heading), y + root3 * math.sin(heading)))
    xs, ys = [c[0] for c in units], [c[1] for c in units]
    wide, tall = max(xs) - min(xs) + 4.6, max(ys) - min(ys) + 4.6   # rings plus their side groups
    r = min(17.0, (W - 36) / wide, (H - 26) / tall)                 # shrink a long chain to fit the plate
    mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    centres = [(CX + (x - mx) * r, CY + (y - my) * r) for x, y in units]

    def hexagon(cx, cy, rad=r):
        return [polar(rad, math.pi / 6 + i * math.pi / 3, cx, cy) for i in range(6)]

    out = []
    for cx, cy in centres:
        out.append(path('M' + 'L'.join(pt(*p) for p in hexagon(cx, cy)) + 'Z', 'w'))
    for cx, cy in centres:
        out.append(path('M' + 'L'.join(pt(*p) for p in hexagon(cx, cy)) + 'Z', 'i'))
        inner = hexagon(cx, cy, r * 0.74)    # the double bonds
        for i in (0, 2, 4):
            a, b = inner[i], inner[(i + 1) % 6]
            out.append(line(a[0], a[1], b[0], b[1], 'f'))
    # side groups on the two end rings: scenery
    for (cx, cy), (px, py) in ((centres[0], centres[min(1, k - 1)]), (centres[-1], centres[max(k - 2, 0)])):
        away = math.atan2(cy - py, cx - px) if (cx, cy) != (px, py) else R.uniform(0, math.tau)
        verts = sorted(hexagon(cx, cy), key=lambda p: abs(math.remainder(math.atan2(p[1] - cy, p[0] - cx) - away, math.tau)))
        for vx, vy in verts[:2]:
            a = math.atan2(vy - cy, vx - cx)
            ex, ey = polar(r * 0.88, a, vx, vy)
            out.append(line(vx, vy, ex, ey, 'i'))
            out.append(circle(ex, ey, r * 0.25, 'a') + circle(ex, ey, r * 0.25, 'i'))
        if k == 1:
            break
    return out


def moth(k, R):
    """A moth with one spot per readout on each pair of wings."""
    out = []
    cx, top = CX, 44.0
    reach = R.uniform(74, 86)               # how far a forewing goes
    lift = R.uniform(18, 30)                # how high its tip sits
    tail = R.uniform(0, 10)

    def wings(cls):
        d = []
        for s in (-1, 1):
            fore = (f'M{pt(cx + s * 4, top + 22)}'
                    f'C{pt(cx + s * 30, top - 6)} {pt(cx + s * (reach - 12), top - lift + 14)} {pt(cx + s * reach, top + 24 - lift)}'
                    f'C{pt(cx + s * (reach + 2), top + 44)} {pt(cx + s * (reach - 30), top + 58)} {pt(cx + s * 5, top + 50)}Z')
            hind = (f'M{pt(cx + s * 5, top + 48)}'
                    f'C{pt(cx + s * 40, top + 52)} {pt(cx + s * 60, top + 64)} {pt(cx + s * 52, top + 82 + tail)}'
                    f'C{pt(cx + s * 38, top + 98 + tail)} {pt(cx + s * 12, top + 92)} {pt(cx + s * 4, top + 74)}Z')
            d.append(path(hind, cls) + path(fore, cls))
        return ''.join(d)

    out.append(wings('w'))
    for s in (-1, 1):                        # veins
        for t in (0.25, 0.5, 0.75):
            tx = cx + s * (reach - 6) * (0.55 + 0.45 * t)
            ty = top + 26 - lift * (1 - t) + 26 * t
            out.append(path(f'M{pt(cx + s * 6, top + 30)}Q{pt(cx + s * reach * 0.4, top + 20 + 14 * t)} {pt(tx, ty)}', 'f'))
        for t in (0.3, 0.7):
            out.append(path(f'M{pt(cx + s * 6, top + 58)}Q{pt(cx + s * 26, top + 66 + 10 * t)} {pt(cx + s * (30 + 18 * t), top + 80 + tail * t + 6 * t)}', 'f'))
    out.append(wings('i'))
    # the spots: data. Forewings take the first three, the hindwings the rest.
    fore = [(0.74, 30 - lift * 0.74), (0.50, 34 - lift * 0.42), (0.28, 40 - lift * 0.16)]
    hind = [(0.42, 70 + tail * 0.4), (0.27, 82 + tail * 0.6), (0.56, 66 + tail * 0.3),
            (0.14, 68), (0.40, 86 + tail * 0.7)]
    for i, (u, dy) in enumerate((fore + hind)[:k]):
        for s in (-1, 1):
            x, y = cx + s * reach * u, top + dy
            r = 6.2 if i == 0 else 4.8
            out.append(circle(x, y, r, 'a') + circle(x, y, r, 'i') + circle(x, y, r * 0.36, 'd'))
    # body, head, antennae
    out.append(ellipse(cx, top + 48, 6.5, 28, 'w') + ellipse(cx, top + 48, 6.5, 28, 'i'))
    for y in (top + 44, top + 54, top + 63):
        out.append(line(cx - 5.4, y, cx + 5.4, y, 'f'))
    out.append(circle(cx, top + 16, 5.5, 'w') + circle(cx, top + 16, 5.5, 'i'))
    for s in (-1, 1):
        ax, ay = cx + s * 2.5, top + 11
        ex, ey = cx + s * R.uniform(22, 30), top - R.uniform(22, 30)
        mx, my = cx + s * 8, top - 12
        out.append(path(f'M{pt(ax, ay)}Q{pt(mx, my)} {pt(ex, ey)}', 'i'))
        for t in (0.35, 0.5, 0.65, 0.8, 0.95):  # the comb: these read the signal
            qx = (1 - t) ** 2 * ax + 2 * (1 - t) * t * mx + t * t * ex
            qy = (1 - t) ** 2 * ay + 2 * (1 - t) * t * my + t * t * ey
            out.append(line(qx, qy, qx + s * 6, qy + 2.5, 'f'))
    return out


def colony(k, R):
    """One sphere holding one daughter colony per readout."""
    out = []
    big = 60.0
    out.append(circle(CX, CY, big, 'w') + circle(CX, CY, big, 'i'))
    cells = 34
    for i in range(cells):                   # the surface cells
        x, y = polar(big - 5.5, i * math.tau / cells)
        out.append(circle(x, y, 1.9, 'f'))
    rad = {1: 22, 2: 19, 3: 17, 4: 15, 5: 13.5}.get(k, 12.5)
    placed, tries = [], 0
    while len(placed) < k and tries < 4000:  # the daughters: data
        tries += 1
        a, d = R.uniform(0, math.tau), R.uniform(0, big - rad - 12)
        x, y = polar(d, a)
        if all(math.hypot(x - px, y - py) > 2 * rad + 4 for px, py in placed):
            placed.append((x, y))
    if len(placed) < k:                      # a ring always fits
        placed = [polar(big * 0.52, i * math.tau / k) for i in range(k)]
    for x, y in placed:
        out.append(circle(x, y, rad, 'a') + circle(x, y, rad, 'i'))
        for j in range(7):
            dx, dy = polar(rad - 4.2, j * math.tau / 7 + 0.3, x, y)
            out.append(circle(dx, dy, 1.3, 'd'))
    return out


def pod(k, R):
    """A pod cut open, with one pea per readout. Nothing has grown yet."""
    out = []
    rot = R.uniform(-16, 16)
    bend = R.choice((-1, 1)) * R.uniform(10, 20)
    half = 26 + 13.5 * min(k, 6)
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def at(u, v):
        return CX + u * ca - v * sa, CY + u * sa + v * ca

    def spine(t):                            # the pod's midline, t from -1 to 1
        return half * t, bend * (1 - t * t) - bend / 2

    def edge(sign):
        pts = []
        for i in range(25):
            t = -1 + i / 12
            u, v = spine(t)
            pts.append(at(u, v + sign * 17 * math.sqrt(max(0.0, 1 - t * t)) ** 0.8))
        return pts

    upper, lower = edge(-1), edge(1)
    outline = 'M' + 'L'.join(pt(*p) for p in upper) + 'L' + 'L'.join(pt(*p) for p in reversed(lower)) + 'Z'
    out.append(path(outline, 'w') + path(outline, 'i'))
    out.append(path('M' + 'L'.join(pt(*at(*spine(-0.94 + i * 1.88 / 24))) for i in range(25)), 'f'))  # the seam
    for i in range(k):                       # the peas: data
        t = (-0.62 + 1.24 * i / (k - 1)) if k > 1 else 0.0
        u, v = spine(t)
        x, y = at(u, v)
        r = 10.5 if k <= 4 else 9
        out.append(circle(x, y, r, 'a') + circle(x, y, r, 'i'))
        out.append(path(f'M{pt(x - r * 0.45, y - r * 0.3)}Q{pt(x - r * 0.1, y - r * 0.62)} {pt(x + r * 0.3, y - r * 0.45)}', 'f'))
    # the stalk and its tendril
    sx, sy = at(*spine(-1))
    ex, ey = at(-half - 16, -bend / 2 - 6)
    out.append(path(f'M{pt(sx, sy)}L{pt(ex, ey)}', 'i'))
    for s in (-1, 1):
        lx, ly = at(-half - 3, -bend / 2 + s * 9)
        out.append(path(f'M{pt(sx, sy)}Q{pt(*at(-half - 9, -bend / 2 + s * 2))} {pt(lx, ly)}', 'f'))
    curl = R.choice((-1, 1))
    c1 = at(-half - 26, -bend / 2 - 6 - curl * 12)
    c2 = at(-half - 34, -bend / 2 - 6 + curl * 2)
    c3 = at(-half - 26, -bend / 2 - 6 + curl * 4)
    out.append(path(f'M{pt(ex, ey)}Q{pt(*c1)} {pt(*c2)}Q{pt(*at(-half - 32, -bend / 2 - 6 + curl * 8))} {pt(*c3)}', 'f'))
    tx, ty = at(*spine(1))
    out.append(path(f'M{pt(tx, ty)}L{pt(*at(half + 7, -bend / 2 + 2))}', 'i'))
    return out


# ------------------------------------------------------------ the subjects
#
# One drawing per experiment, of the thing the experiment is about. These are
# fixed pictures: nothing in them is counted or measured, and only the wash
# (colour or none) is data. An experiment without one falls back to the form
# of its category, above.

def wash(d, w='w'):
    return path(d, w) + path(d, 'i')


def wcircle(cx, cy, r, w='w'):
    return circle(cx, cy, r, w) + circle(cx, cy, r, 'i')


def wellipse(cx, cy, rx, ry, w='w', rot=0):
    return ellipse(cx, cy, rx, ry, w, rot) + ellipse(cx, cy, rx, ry, 'i', rot)


def poly(pts, close=True):
    return 'M' + 'L'.join(pt(*p) for p in pts) + ('Z' if close else '')


def helix(x1, y1, x2, y2, turns, amp, out):
    """Two strands and their rungs, from one point to another."""
    ln = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / ln, (y2 - y1) / ln
    steps = int(turns * 16)
    a, b = [], []
    for i in range(steps + 1):
        t = i / steps
        s = amp * math.sin(t * turns * math.tau)
        bx, by = x1 + ux * ln * t, y1 + uy * ln * t
        a.append((bx - uy * s, by + ux * s))
        b.append((bx + uy * s, by - ux * s))
        if i % 4 == 2:
            out.append(line(a[-1][0], a[-1][1], b[-1][0], b[-1][1], 'f'))
    out.append(path(poly(a, False), 'i'))
    out.append(path(poly(b, False), 'i'))


def s_dome():
    """01: a habitat dome, an airlock and a crescent moon."""
    o = [wash('M66 122A54 54 0 0 1 174 122Z')]
    o.append(path('M120 68V122M93 122Q95 84 120 68M147 122Q145 84 120 68M72 98Q120 88 168 98', 'f'))
    o.append(wash('M174 122V104H196Q204 104 204 112V122Z'))
    o.append(circle(190, 113, 4.5, 'f'))
    o.append(path('M120 68V50M112 45Q120 54 128 45', 'i'))
    o.append(circle(120, 43, 1.6, 'd'))
    o.append(path('M12 125Q40 118 66 122M204 122Q218 120 230 125', 'i'))
    o.append(path('M22 136Q32 129 42 136M194 138Q203 132 212 138M92 140Q102 135 112 140M140 134Q146 131 152 134', 'f'))
    o.append(wash('M200 14A17 17 0 1 0 217 31A13.5 13.5 0 0 1 200 14Z', 'a'))
    for x, y in ((40, 36), (72, 22), (150, 24), (226, 66), (26, 74), (104, 40)):
        o.append(circle(x, y, 1.2, 'd'))
    return o


def s_ouroboros():
    """02: a snake with its tail in its mouth."""
    o, R0, N = [], 46.0, 80
    a0 = -math.pi / 2 + 0.55
    sweep = math.tau - 0.72
    outer, inner, mid = [], [], []
    for i in range(N + 1):
        t = i / N
        a = a0 + sweep * t
        w = 7.6 * (1 - t) ** 0.55 + 1.1
        outer.append(polar(R0 + w, a))
        inner.append(polar(R0 - w, a))
        mid.append((polar(R0 + w * 0.15, a), polar(R0 + w, a), t))
    o.append(wash(poly(outer + inner[::-1])))
    o.append(path(poly([polar(R0 - (7.6 * (1 - i / N) ** 0.55 + 1.1) * 0.45, a0 + sweep * i / N) for i in range(N - 6)], False), 'f'))
    for (m, e, t) in mid[2:-8:3]:
        o.append(line(m[0], m[1], e[0], e[1], 'f'))
    hx, hy = polar(R0, -math.pi / 2 + 0.19)
    o.append(wellipse(hx, hy, 15, 10.5, 'a', 11))
    o.append(circle(hx - 2, hy - 3.5, 1.9, 'd'))
    o.append(path(f'M{pt(hx - 14.5, hy - 1.5)}Q{pt(hx - 8, hy + 1.5)} {pt(hx - 2, hy + 2.5)}', 'f'))
    return o


def s_algae():
    """03: a spirulina filament and three chlorella cells."""
    o, pts = [], []
    for i in range(281):
        t = i / 280
        pts.append((26 + 188 * t + 8 * math.sin(t * 7 * math.tau), 56 + 24 * math.cos(t * 7 * math.tau)))
    o.append(path(poly(pts, False), 'i'))
    o.append(path(poly([(x + 2.4, y + 2.4) for x, y in pts[4:-4]], False), 'f'))
    for x, y, r, turn in ((62, 122, 16, 100), (120, 118, 20, -40), (180, 124, 15, 200)):
        o.append(wcircle(x, y, r))
        # the cup-shaped chloroplast, hugging one wall
        o.append(f'<g transform="rotate({turn} {x} {y})">'
                 + wash(f'M{pt(x - r * 0.78, y - r * 0.2)}A{n(r * 0.8)} {n(r * 0.8)} 0 0 0 {pt(x + r * 0.78, y - r * 0.2)}'
                        f'A{n(r * 1.5)} {n(r * 1.5)} 0 0 1 {pt(x - r * 0.78, y - r * 0.2)}Z', 'a')
                 + circle(x, y - r * 0.42, r * 0.2, 'f') + '</g>')
    return o


def s_enzyme():
    """04: an enzyme closing on a ring-shaped molecule."""
    o = [wash('M150 54C150 30 124 20 100 24C70 28 44 46 42 76C40 108 66 136 100 138'
              'C126 140 150 128 150 104C150 96 138 96 128 98C116 100 110 90 110 80'
              'C110 70 116 60 128 62C138 64 150 64 150 54Z')]
    o.append(path('M62 62Q78 52 96 58M58 92Q72 104 90 100M84 78Q92 72 98 80M72 120Q88 126 104 120M108 40Q120 38 130 44', 'f'))
    hx, hy, r = 158.0, 80.0, 19.0
    hexa = [polar(r, math.pi / 6 + i * math.pi / 3, hx, hy) for i in range(6)]
    o.append(wash(poly(hexa), 'a'))
    inner = [polar(r * 0.72, math.pi / 6 + i * math.pi / 3, hx, hy) for i in range(6)]
    for i in (0, 2, 4):
        o.append(line(inner[i][0], inner[i][1], inner[(i + 1) % 6][0], inner[(i + 1) % 6][1], 'f'))
    for i in (0, 2, 5):
        vx, vy = hexa[i]
        a = math.atan2(vy - hy, vx - hx)
        ex, ey = polar(15, a, vx, vy)
        o.append(line(vx, vy, ex, ey, 'i'))
        o.append(circle(ex, ey, 4.2, 'i'))
    o.append(path('M200 56L206 50M206 80H214M200 104L206 110', 'f'))
    return o


def s_headset():
    """05: a head in profile wearing a sensing band."""
    o = [wash('M94 146C94 130 82 122 76 102C66 62 92 26 126 26C150 26 162 44 162 64'
              'L171 86L162 90L163 100L158 104L159 112C158 121 148 124 137 121L136 146')]
    o.append(wash('M161 55Q118 60 74 78L73 92Q118 74 163 68Z', 'a'))
    o.append(circle(149, 62, 4, 'd'))
    o.append(circle(98, 77, 3, 'd'))
    o.append(path('M110 84Q101 91 110 100', 'f'))
    o.append(circle(151, 80, 1.8, 'd'))
    o.append(path('M180 46q4 -14 8 0t8 0t8 0t8 0t8 0', 'i'))
    o.append(path('M182 76q8 8 0 16M190 70q14 14 0 28M198 64q20 20 0 40', 'f'))
    return o


def s_waveform():
    """06: an index drawn as a waveform, with one bar sounding."""
    o = []
    hs = (16, 30, 48, 28, 62, 40, 84, 54, 36, 66, 44, 24, 52, 30, 18)
    base, x0, step, bw = 132, 33, 12, 7
    for i, h in enumerate(hs):
        x = x0 + i * step
        d = f'M{n(x)} {n(base)}V{n(base - h + 3.5)}a3.5 3.5 0 0 1 7 0V{n(base)}Z'
        o.append(wash(d, 'a' if i == 6 else 'w'))
    o.append(path(f'M20 {base}H220', 'i'))
    nx = x0 + 6 * step + bw / 2
    o.append(path(f'M{n(nx + 5)} 34V12q10 2 12 12', 'i'))
    o.append(ellipse(nx, 35, 6, 4.4, 'd', -20))
    o.append(path('M150 30q6 6 0 12M158 24q11 12 0 24', 'f'))
    return o


def s_seedling():
    """07: a seedling rooted in a stack of coins."""
    o = []
    for y in (136, 126, 116):
        o.append(wash(f'M82 {y}a38 9 0 0 0 76 0v-10a38 9 0 0 0 -76 0Z'))
        o.append(path(f'M82 {y - 10}a38 9 0 0 0 76 0', 'i'))
    o.append(path('M104 104q16 5 32 0', 'f'))
    o.append(path('M120 106C118 90 122 76 120 58', 'i'))
    o.append(wash('M120 80C98 80 84 66 80 46C102 46 118 60 120 80Z'))
    o.append(wash('M120 66C140 66 156 52 160 30C138 32 122 46 120 66Z'))
    o.append(path('M120 80Q102 66 84 49M120 66Q138 52 156 34', 'f'))
    o.append(wcircle(120, 54, 5, 'a'))
    return o


def s_lineage():
    """08: lines of ancestors crossing a globe to one point."""
    o = [wcircle(CX, 80, 62)]
    o.append(path('M120 18V142M120 18C92 40 92 120 120 142M120 18C148 40 148 120 120 142'
                  'M120 18C56 36 56 124 120 142M120 18C184 36 184 124 120 142', 'f'))
    o.append(path('M61 62Q120 74 179 62M58 84Q120 94 182 84M66 108Q120 116 174 108', 'f'))
    me = (126, 114)
    p1, p2 = (96, 80), (158, 86)
    for g, par in (((70, 50), p1), ((104, 40), p1), ((146, 40), p2), ((176, 60), p2)):
        mx, my = (g[0] + par[0]) / 2 + (6 if g[0] < 120 else -6), (g[1] + par[1]) / 2 - 6
        o.append(path(f'M{pt(*g)}Q{pt(mx, my)} {pt(*par)}', 'i'))
        o.append(circle(g[0], g[1], 3.4, 'd'))
    for par in (p1, p2):
        mx, my = (par[0] + me[0]) / 2 + (-8 if par[0] < 120 else 8), (par[1] + me[1]) / 2 + 4
        o.append(path(f'M{pt(*par)}Q{pt(mx, my)} {pt(*me)}', 'i'))
        o.append(circle(par[0], par[1], 4.2, 'd'))
    o.append(wcircle(me[0], me[1], 7, 'a'))
    return o


def s_crab():
    """09: a hermit crab carrying a shipping container with a solar panel."""
    o = [wash('M78 52H190V110H78Z')]
    o.append(path(''.join(f'M{x} 56V106' for x in range(90, 186, 10)), 'f'))
    o.append(path('M78 60H190M78 102H190', 'f'))
    o.append(wash('M104 52L116 32H172L160 52Z', 'a'))
    o.append(path('M110 42H166M130 32L118 52M150 32L138 52', 'f'))
    o.append(wcircle(210, 30, 9, 'a'))
    o.append(path('M210 14V10M224 20L227 17M226 34H230M196 20L193 17M222 44L225 47', 'f'))
    # the crab, coming out of the open end
    o.append(wash('M78 70C62 68 50 78 50 92C50 104 62 110 78 108Z'))
    o.append(path('M60 74L54 58M68 71L66 54', 'i'))
    o.append(circle(53.5, 55.5, 3, 'd'))
    o.append(circle(66, 51.5, 3, 'd'))
    o.append(wash('M54 96C40 90 24 96 22 112C28 106 36 106 40 112C34 116 26 118 22 114C28 128 50 126 56 110Z'))
    o.append(wash('M64 106C58 110 52 118 54 128C58 124 62 124 64 128C66 122 70 114 70 108Z'))
    o.append(path('M96 110L88 128L78 138M118 110L112 130L102 142M142 110L140 130L132 144M166 110L168 130L162 144', 'i'))
    o.append(path('M40 150H226', 'f'))
    return o


def s_perfume():
    """10: a perfume bottle with live bacteria in it."""
    o = [wash('M84 74Q84 64 94 64H146Q156 64 156 74V128Q156 140 144 140H96Q84 140 84 128Z')]
    o.append(wash('M108 64V52H132V64Z'))
    o.append(wash('M103 52V40H137V52Z', 'a'))
    o.append(path('M137 46Q160 40 172 52', 'i'))
    o.append(wellipse(186, 62, 15, 11, 'a', 30))
    o.append(path('M198 70Q208 80 204 92M204 92L200 98M204 92L208 98', 'f'))
    o.append(path('M84 86Q120 92 156 86', 'f'))
    for x, y, r in ((102, 104, 20), (130, 100, -35), (116, 122, 70), (140, 124, 10), (98, 126, -20), (124, 112, 0)):
        o.append(f'<rect class="i" x="{n(x - 7)}" y="{n(y - 3)}" width="14" height="6" rx="3" transform="rotate({r} {x} {y})"/>')
    for x, y, r in ((92, 44, 1.6), (82, 38, 1.4), (80, 50, 1.2), (70, 42, 1.4), (66, 54, 1.1), (60, 46, 1.2), (74, 30, 1.1)):
        o.append(circle(x, y, r, 'd'))
    return o


def s_root():
    """11: a root with nodules, beside a nitrogen molecule."""
    o = [path('M14 44H226', 'i')]
    o.append(path('M88 44C88 34 90 26 88 14', 'i'))
    o.append(wash('M88 30C74 30 66 22 64 10C78 10 88 18 88 30Z'))
    o.append(wash('M88 24C100 24 110 16 112 4C98 6 88 12 88 24Z'))
    o.append(path('M88 44C86 70 96 92 92 118C90 130 96 142 102 152', 'i'))
    o.append(path('M88 64C72 70 60 84 46 86M90 86C108 92 116 108 132 110M92 108C80 116 74 130 62 134'
                  'M46 86C38 88 32 96 26 96M132 110C140 112 146 120 152 120', 'i'))
    o.append(path('M60 79L54 70M112 97L120 90M74 124L66 120M94 132L104 130', 'f'))
    for x, y, r in ((70, 74, 7), (52, 88, 6), (104, 92, 7.5), (124, 110, 6), (78, 120, 7), (96, 140, 5.5)):
        o.append(wcircle(x, y, r, 'a'))
        o.append(circle(x - r * 0.3, y - r * 0.3, 1, 'd'))
    o.append(wcircle(174, 92, 13))
    o.append(wcircle(212, 92, 13))
    o.append(path('M187 86H199M187 92H199M187 98H199', 'i'))
    for x, y in ((176, 132), (206, 136)):
        o.append(circle(x, y, 6, 'f') + circle(x + 15, y, 6, 'f'))
        o.append(path(f'M{x + 6} {y - 2}h3M{x + 6} {y + 2}h3', 'f'))
    return o


def s_bee():
    """12: a bee trailing a strand of DNA."""
    o = []
    o.append(wash('M92 70C86 42 112 22 138 26C144 46 124 66 92 70Z', 'a'))
    o.append(wash('M100 72C112 52 142 42 160 50C158 64 132 76 100 72Z', 'a'))
    o.append(path('M94 68Q110 44 136 28M102 71Q128 56 158 51', 'f'))
    o.append(wash('M104 78C122 70 150 74 166 90C150 108 122 110 104 98Z'))
    for d in ('M118 74C124 82 124 96 118 104L128 106C134 96 134 82 128 73Z',
              'M140 76C146 84 146 96 140 104L149 100C153 94 153 86 149 79Z'):
        o.append(path(d, 'd'))
    o.append(path('M166 90L174 91', 'i'))
    o.append(wellipse(90, 84, 16, 14))
    o.append(path('M82 76Q90 72 98 76M80 84Q90 80 100 84', 'f'))
    o.append(wcircle(68, 86, 10))
    o.append(ellipse(64, 84, 3, 4.4, 'd'))
    o.append(path('M62 78Q54 66 46 66M68 76Q64 62 56 58', 'i'))
    o.append(path('M82 96L76 110L80 120M92 98L90 112L96 122M102 97L106 110L114 118', 'i'))
    o.append(wcircle(96, 122, 3.4, 'a'))
    helix(180, 96, 230, 122, 2.5, 7, o)
    return o


def s_kit():
    """13: an open field case with a strand of DNA rising from it."""
    o = [wash('M52 98H188V134Q188 142 180 142H60Q52 142 52 134Z')]
    o.append(wash('M52 98L66 58H202L188 98Z'))
    o.append(path('M70 90L80 66H192L182 90Z', 'f'))
    o.append(path('M52 110H188', 'f'))
    o.append(wash('M106 114h28v10h-28Z', 'a'))
    o.append(path('M72 106v10M168 106v10', 'i'))
    helix(120, 96, 120, 20, 3, 11, o)
    o.append(wash('M150 96V72h12V96', 'a'))
    o.append(path('M148 72h16M150 82h12', 'f'))
    o.append(path('M84 96V74M80 74h8M84 74V62', 'i'))
    return o


def s_coral():
    """14: a branching coral being laid down by a print nozzle."""
    tips = []

    def unit(ang):
        return math.cos(ang), math.sin(ang)

    def inner(x, y, ang, ln, w, depth):
        """The outline of a limb from its left side round to its right, without its base."""
        dx, dy = unit(ang)
        ex, ey = x + dx * ln, y + dy * ln
        if depth == 0:
            tips.append((ex, ey))
            return [(ex + math.cos(ang - math.pi / 2 + j * math.pi / 6) * w / 2,
                     ey + math.sin(ang - math.pi / 2 + j * math.pi / 6) * w / 2) for j in range(7)]
        spread = 0.52 if depth > 1 else 0.44
        cw = w * 0.76
        lx, ly = unit(ang - spread / 2 - math.pi / 2)      # the outside of each elbow
        rx, ry = unit(ang + spread / 2 + math.pi / 2)
        return ([(ex + lx * w / 2, ey + ly * w / 2)]
                + inner(ex, ey, ang - spread, ln * 0.74, cw, depth - 1)
                + [(ex + dx * cw * 0.9, ey + dy * cw * 0.9)]
                + inner(ex, ey, ang + spread, ln * 0.74, cw, depth - 1)
                + [(ex + rx * w / 2, ey + ry * w / 2)])

    trunk = [(102, 146)] + inner(112, 146, -math.pi / 2, 36, 20, 3) + [(122, 146)]
    o = [wash(poly(trunk))]
    o.append(path('M103 138H121M103 131H121M103 124H121M104 117H120', 'f'))
    for x, y in tips:
        o.append(circle(x, y, 2.6, 'a') + circle(x, y, 2.6, 'i'))
    tx, ty = max(tips, key=lambda p: p[0])
    o.append(wash(f'M{n(tx - 9)} {n(ty - 34)}h18v12l-6 10h-6l-6 -10Z', 'a'))
    o.append(path(f'M{n(tx)} {n(ty - 34)}V6M{n(tx - 22)} 6H{n(tx + 22)}', 'i'))
    o.append(circle(tx, ty - 7, 1.8, 'd'))
    o.append(path('M40 148H200', 'i'))
    return o


def s_mito():
    """15: a mitochondrion in section."""
    rx, ry = 86.0, 44.0
    o = [f'<g transform="rotate(-12 120 80)">', wellipse(CX, CY, rx, ry), ellipse(CX, CY, rx - 7, ry - 7, 'f')]

    def edge(x):
        return (ry - 7) * math.sqrt(max(0.0, 1 - (x / (rx - 7)) ** 2))

    for i, x in enumerate(range(-60, 61, 17)):
        s = -1 if i % 2 == 0 else 1
        y0, y1 = CY + s * edge(x), CY + s * edge(x + 7)
        reach = CY - s * 10
        o.append(wash(f'M{n(CX + x)} {n(y0)}V{n(reach)}a3.5 3.5 0 0 {0 if s < 0 else 1} 7 0V{n(y1)}', 'a'))
    for x, y in ((-44, 14), (-12, -22), (22, 24), (52, -8), (-28, -6), (6, 6)):
        o.append(circle(CX + x, CY + y, 1.4, 'd'))
    o.append(circle(CX - 62, CY + 2, 5, 'f'))
    o.append('</g>')
    return o


def s_chromosomes():
    """16: chromosomes with marked positions."""
    o = []
    hs = (112, 104, 94, 86, 76, 68, 58, 48)
    cen = (0.44, 0.38, 0.47, 0.30, 0.42, 0.36, 0.48, 0.34)
    marks = ((0.16, 0.62, 0.86), (0.28, 0.74), (0.12, 0.55, 0.90), (0.66,), (0.22, 0.80), (0.58,), (0.30, 0.76), (0.64,))
    base, w = 140.0, 12.0
    for i, h in enumerate(hs):
        x = 30 + i * 24.5
        top = base - h
        c = top + h * cen[i]

        def arm(y0, y1):
            return (f'M{n(x)} {n(y0 + 6)}a6 6 0 0 1 12 0V{n(y1 - 6)}a6 6 0 0 1 -12 0Z')

        o.append(wash(arm(top, c)) + wash(arm(c, base)))
        for b in (0.2, 0.34, 0.6, 0.72, 0.84):
            y = top + h * b
            if abs(y - c) > 7 and top + 6 < y < base - 6:
                o.append(line(x + 1, y, x + w - 1, y, 'f'))
        for m in marks[i]:
            y = top + h * m
            if abs(y - c) > 5:
                o.append(wcircle(x + w + 5, y, 2.6, 'a'))
    return o


def s_skilltree():
    """17: a tree of skills growing from a flask."""
    o = []
    l1 = ((84, 88), (156, 88))
    l2 = ((56, 56), (104, 56), (136, 56), (184, 56))
    l3 = ((40, 24), (70, 24), (104, 24), (136, 24), (170, 24), (200, 24))
    root = (120, 112)

    def link(a, b):
        return f'M{pt(*a)}C{pt(a[0], (a[1] + b[1]) / 2)} {pt(b[0], (a[1] + b[1]) / 2)} {pt(*b)}'

    for b in l1:
        o.append(path(link(root, b), 'i'))
    for i, b in enumerate(l2):
        o.append(path(link(l1[i // 2], b), 'i'))
    for i, b in enumerate(l3):
        o.append(path(link(l2[(0, 0, 1, 2, 3, 3)[i]], b), 'i'))
    for x, y in l1:
        o.append(wcircle(x, y, 8, 'a'))
    for x, y in l2:
        o.append(wcircle(x, y, 6.5, 'a'))
    for x, y in l3:
        o.append(wcircle(x, y, 5, 'a'))
    o.append(wash('M112 112h16v10l14 24q3 6 -4 6h-36q-7 0 -4 -6l14 -24Z'))
    o.append(path('M109 112h22M104 138h32', 'f'))
    return o


def s_funnel():
    """18: pages dropping through a funnel into an envelope."""
    o = []
    for x, y, r, w in ((70, 10, -14, 'w'), (104, 4, 6, 'w'), (140, 10, 18, 'w')):
        o.append(f'<g transform="rotate({r} {x + 15} {y + 20})">' + wash(f'M{x} {y}h30v40h-30Z', w)
                 + path(f'M{x + 5} {y + 9}h20M{x + 5} {y + 16}h20M{x + 5} {y + 23}h14M{x + 5} {y + 30}h18', 'f') + '</g>')
    o.append(wash('M62 62H178L132 104V118H108V104Z'))
    o.append(path('M74 70H166M84 79H156', 'f'))
    o.append(wash('M108 122h24v8h-24Z', 'a'))
    o.append(wash('M82 134H158V156H82Z'))
    o.append(path('M82 134L120 150L158 134', 'i'))
    return o


def s_worldmap():
    """19: a world map dotted with flasks."""
    rx, ry = 100.0, 56.0
    o = [wellipse(CX, 82, rx, ry)]
    o.append(path(f'M120 {82 - ry}V{82 + ry}', 'f'))
    for k in (0.36, 0.7):
        o.append(ellipse(CX, 82, rx * k, ry, 'f'))
    for dy in (-34, -17, 0, 17, 34):
        hw = rx * math.sqrt(1 - (dy / ry) ** 2)
        o.append(line(CX - hw, 82 + dy, CX + hw, 82 + dy, 'f'))
    for x, y in ((58, 72), (88, 56), (112, 96), (146, 62), (178, 86), (140, 116), (80, 110)):
        o.append(wash(f'M{x - 2.5} {y - 10}h5v5l6 10q1 3 -2 3h-13q-3 0 -2 -3l6 -10Z', 'a'))
    return o


def s_venus():
    """20: Venus, banded with cloud."""
    cx, cy, r = 112.0, 80.0, 58.0
    o = [wcircle(cx, cy, r)]
    o.append(path('M62 52Q100 74 150 36M56 72Q104 92 166 62M56 92Q106 104 168 86M64 112Q112 112 160 108'
                  'M84 34Q104 44 128 26M84 128Q114 124 142 128', 'f'))
    # the night side, hatched
    o.append(path(f'M{n(cx + 18)} {n(cy - r + 3)}Q{n(cx + 46)} {n(cy)} {n(cx + 18)} {n(cy + r - 3)}', 'i'))
    for i in range(-5, 6):
        y = cy + i * 9.5
        x0 = cx + 18 + 14 * (1 - (i / 6.2) ** 2)
        x1 = cx + math.sqrt(max(0.0, r * r - (y - cy) ** 2)) - 1
        if x1 > x0 + 2:
            o.append(line(x0 + 1, y, x1, y, 'f'))
    for x, y in ((196, 32), (214, 70), (202, 118), (226, 142), (184, 148)):
        o.append(circle(x, y, 1.3, 'd'))
    o.append(path('M206 40v10M201 45h10', 'f'))
    return o


def s_felt():
    """21: a felt creature beside a Punnett square."""
    cx, cy = 80.0, 90.0
    fur = [polar(40 if i % 2 == 0 else 33, i * math.tau / 44 + 0.07, cx, cy) for i in range(44)]
    o = [wash(poly(fur))]
    o.append(wash(f'M{n(cx - 24)} {n(cy + 4)}Q{n(cx)} {n(cy + 36)} {n(cx + 24)} {n(cy + 4)}Z', 'a'))
    for s in (-1, 1):
        o.append(wcircle(cx + s * 12, cy - 16, 10.5))
        o.append(circle(cx + s * 9, cy - 14, 3.6, 'd'))
        o.append(path(f'M{n(cx + s * 16)} {n(cy - 38)}Q{n(cx + s * 24)} {n(cy - 60)} {n(cx + s * 34)} {n(cy - 56)}', 'i'))
        o.append(circle(cx + s * 35, cy - 56, 3, 'd'))
    gx, gy, c = 150.0, 50.0, 34.0
    o.append(path(f'M{n(gx)} {n(gy)}h{n(2 * c)}v{n(2 * c)}h{n(-2 * c)}ZM{n(gx + c)} {n(gy)}v{n(2 * c)}M{n(gx)} {n(gy + c)}h{n(2 * c)}', 'i'))
    o.append(path(f'M{n(gx + c / 2 - 5)} {n(gy - 10)}h10M{n(gx + 1.5 * c - 5)} {n(gy - 10)}h10'
                  f'M{n(gx - 10)} {n(gy + c / 2 - 5)}v10M{n(gx - 10)} {n(gy + 1.5 * c - 5)}v10', 'f'))
    for i, (u, v) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
        x, y = gx + c / 2 + u * c, gy + c / 2 + v * c
        tuft = [polar(11 if j % 2 == 0 else 8, j * math.tau / 16, x, y) for j in range(16)]
        o.append(path(poly(tuft), 'i') if i == 3 else wash(poly(tuft), 'a'))
    return o


def s_fly():
    """22: a fly slipping between two chopsticks."""
    o = []
    o.append(wash('M232 30L236 39L122 70L120 66Z'))
    o.append(wash('M236 122L232 131L120 96L122 92Z'))
    # the fly, seen from above, heading left
    o.append(wash('M88 72C84 54 98 42 116 44C122 58 110 72 92 76Z', 'a'))
    o.append(wash('M88 90C84 108 98 120 116 118C122 104 110 90 92 86Z', 'a'))
    o.append(path('M92 72Q102 58 114 47M92 90Q102 104 114 115', 'f'))
    o.append(wellipse(100, 81, 15, 8.5))
    o.append(path('M100 73V89M107 74V88', 'f'))
    o.append(wellipse(78, 81, 9.5, 9))
    o.append(wcircle(64, 81, 6.5))
    o.append(ellipse(62, 75.5, 3.4, 4.2, 'd', -30) + ellipse(62, 86.5, 3.4, 4.2, 'd', 30))
    o.append(path('M74 73L64 60L56 58M82 72L80 58L74 50M74 89L64 102L56 104M82 90L80 104L74 112', 'i'))
    o.append(path('M40 70Q32 81 40 92M30 64Q18 81 30 98', 'f'))
    return o


def s_trex():
    """23: a T. rex in profile, its small arm ringed."""
    o = [wash('M26 62C32 50 44 42 58 40C70 38 80 42 86 50C94 54 102 54 112 54'
              'C130 52 148 54 162 60C186 66 210 78 232 88C210 88 188 88 172 88'
              'C170 98 166 106 160 112L168 130L170 140H144L152 132L146 112'
              'C140 106 138 100 136 96C124 100 112 98 104 92C98 86 96 78 94 72'
              'C84 74 72 76 60 76L32 74C28 70 26 66 26 62Z')]
    o.append(path('M30 66L62 64M34 66l2 4l2 -4l3 4l2 -4l3 4l2 -4l3 4l2 -4l3 4l2 -4', 'f'))
    o.append(circle(62, 51, 2.2, 'd'))
    o.append(circle(33, 58, 1.1, 'd'))
    o.append(wash('M136 96C132 104 126 110 122 114L128 131L110 141H134L136 133L132 116C130 108 127 103 124 100'))
    o.append(path('M112 60Q134 58 160 66M176 72Q198 80 222 86', 'f'))
    o.append(wcircle(97, 94, 11, 'a'))
    o.append(path('M103 86L95 94L100 101M95 94L90 99', 'i'))
    return o


def s_redcar():
    """24: an electric streetcar under its wire."""
    o = [path('M14 22C70 30 170 30 226 22', 'f'), path('M30 24V134M210 24V134', 'f')]
    o.append(path('M112 46L136 27', 'i'))
    o.append(wash('M50 58Q52 46 66 46H174Q188 46 190 58Z', 'a'))
    o.append(wash('M44 58H196Q200 58 200 64V108Q200 114 194 114H46Q40 114 40 108V64Q40 58 44 58Z'))
    o.append(path(''.join(f'M{x} 66h16v20h-16Z' for x in (66, 88, 110, 132, 154)), 'i'))
    o.append(path('M46 66H58V108H46ZM182 66H194V108H182Z', 'i'))
    o.append(path('M62 92H178M62 97H178', 'f'))
    o.append(circle(204, 98, 3.4, 'a') + circle(204, 98, 3.4, 'i'))
    for x in (68, 90, 150, 172):
        o.append(wcircle(x, 120, 8, 'a'))
        o.append(circle(x, 120, 1.8, 'd'))
    o.append(path('M14 129H226', 'i'))
    o.append(path(''.join(f'M{x} 134h9' for x in range(18, 220, 17)), 'f'))
    return o


SUBJECTS = {
    'analog-atlas': (s_dome, 'A habitat dome under a crescent moon'),
    'ouroboros': (s_ouroboros, 'A snake with its tail in its mouth'),
    'algae-week': (s_algae, 'A spirulina filament and three chlorella cells'),
    'warspite': (s_enzyme, 'An enzyme closing on a ring-shaped molecule'),
    'happy-noggin': (s_headset, 'A head wearing a sensing band'),
    'site-as-instrument': (s_waveform, 'An index drawn as a waveform, one bar sounding'),
    'funding-list': (s_seedling, 'A seedling rooted in a stack of coins'),
    'lineage-map': (s_lineage, 'Lines of ancestors crossing a globe to one point'),
    'crab-lab': (s_crab, 'A hermit crab carrying a shipping container'),
    'probiotic-perfume': (s_perfume, 'A perfume bottle with live bacteria in it'),
    'aerobic-nitrogenase': (s_root, 'A root with nodules, beside a nitrogen molecule'),
    'edna-bees': (s_bee, 'A bee trailing a strand of DNA'),
    'de-extinction-kit': (s_kit, 'An open field case with a strand of DNA rising from it'),
    'coral-bioprinting': (s_coral, 'A branching coral under a print nozzle'),
    'artificial-mitochondria': (s_mito, 'A mitochondrion in section'),
    'genome-explorer': (s_chromosomes, 'Chromosomes with marked positions'),
    'skill-tree': (s_skilltree, 'A tree of skills growing from a flask'),
    'paperscraper': (s_funnel, 'Pages dropping through a funnel into an envelope'),
    'biolab-map': (s_worldmap, 'A world map dotted with flasks'),
    'venus-clouds': (s_venus, 'Venus, banded with cloud'),
    'muppet-genetics': (s_felt, 'A felt creature beside a Punnett square'),
    'fly-chopsticks': (s_fly, 'A fly slipping between two chopsticks'),
    'trex-arms': (s_trex, 'A T. rex in profile, its small arm ringed'),
    'us-rail': (s_redcar, 'An electric streetcar under its wire'),
}


DRAW = {'radiolarian': radiolarian, 'cell': cell, 'lattice': lattice,
        'moth': moth, 'colony': colony, 'pod': pod}


def has_subject(slug):
    return slug in SUBJECTS


def caption(slug, category):
    """What the drawing shows, in a few words."""
    return SUBJECTS[slug][1] if slug in SUBJECTS else 'Drawn as ' + FORMS[category][1]


def sample(live):
    """A leaf, for the key: the same drawing with and without its wash."""
    body = (wash('M120 22C166 46 172 108 120 140C68 108 74 46 120 22Z')
            + path('M120 22V150', 'i')
            + path('M120 52Q138 46 150 50M120 52Q102 46 90 50M120 78Q142 70 158 76M120 78Q98 70 82 76'
                   'M120 104Q138 98 152 104M120 104Q102 98 88 104', 'f')
            + wcircle(146, 128, 7, 'a'))
    cls = 'er-plate-art' + (' er-plate-art--live' if live else '')
    return (f'<svg aria-hidden="true" class="{cls}" focusable="false" viewBox="0 0 {W} {H}" '
            f'xmlns="http://www.w3.org/2000/svg">{body}</svg>')


def specimen(category, parts, seed, live, extra_class='', slug=None):
    """The drawing for one experiment, as an inline <svg>.

    The experiment's own subject where it has one; otherwise the form of its
    category, with one part per readout."""
    if slug in SUBJECTS:
        body = ''.join(SUBJECTS[slug][0]())
    else:
        form = FORMS[category][0]
        k = max(1, min(int(parts), 8))
        body = ''.join(DRAW[form](k, random.Random(seed * 7919 + 13)))
    cls = 'er-plate-art' + (' er-plate-art--live' if live else '') + (f' {extra_class}' if extra_class else '')
    return (f'<svg aria-hidden="true" class="{cls}" focusable="false" viewBox="0 0 {W} {H}" '
            f'xmlns="http://www.w3.org/2000/svg">{body}</svg>')


def lens():
    """The hand lens over the opening: one radiolarian under glass. Scenery."""
    R = random.Random(4)
    inner = ''.join(radiolarian(6, R))
    return (f'<svg aria-hidden="true" class="er-lens" focusable="false" viewBox="0 0 320 320" '
            f'xmlns="http://www.w3.org/2000/svg">'
            f'<circle class="g" cx="138" cy="138" r="112"/>'
            f'<g class="er-plate-art er-plate-art--live" transform="translate(-76 -38) scale(1.78)">{inner}</g>'
            f'<circle class="i" cx="138" cy="138" r="112"/><circle class="f" cx="138" cy="138" r="102"/>'
            f'<path class="f" d="M70 92Q92 56 132 48"/>'
            f'<path class="h" d="M222 222L292 292"/><path class="i" d="M213 219L219 213"/>'
            f'</svg>')
