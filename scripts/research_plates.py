#!/usr/bin/env python3
"""Specimen drawings for the research section.

Every experiment is drawn as a naturalist's specimen, as inline SVG, by
build_research.py. Nothing here is hand-drawn per experiment and nothing is
invented: a drawing is made from three facts the experiment already carries.

    form    its category        off-world a radiolarian, n-of-1 a single cell,
                                molecules a ring lattice, instruments a moth,
                                commons a colony, proposals a pod
    colour  its status          washed in colour if it runs today, outline if not
    parts   its readouts        one spine, vacuole, ring, wing spot, daughter
                                colony or pea for each readout on its label

The rest (a tilt, a curl, how long a wing is) is seeded from the experiment
number so two drawings of one form are not the same picture. It stands for
nothing, and the page says so.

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


DRAW = {'radiolarian': radiolarian, 'cell': cell, 'lattice': lattice,
        'moth': moth, 'colony': colony, 'pod': pod}


def specimen(category, parts, seed, live, extra_class=''):
    """The drawing for one experiment, as an inline <svg>."""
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
