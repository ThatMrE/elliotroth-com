#!/usr/bin/env python3
"""Build /library/: a reading room drawn from Elliot's Goodreads shelves.

    python3 scripts/build_library.py --import path/to/goodreads_library_export.csv
    python3 scripts/build_library.py --libby path/to/libbytimeline-all-loans.csv
    python3 scripts/build_library.py

--import reads a Goodreads export and rewrites the "books" in
data/library.json; --libby reads a Libby loan timeline and rewrites its
"loans". Either one then builds; the bare form rebuilds from the JSON. The
exports stay out of the repo: Goodreads carries reviews and private notes,
Libby carries cover addresses and the names of the libraries, and none of
that is copied.

A loan is a book read, at Elliot's word, and a loan still running is a book
being read. A loan of a book Goodreads already holds adds only its date; a
book Goodreads has as to-read moves to read. A Libby book has no page
count, and sits in the year it was last borrowed.

The room is an inline SVG, so it is whole without scripts. What is data and
what is scenery: a spine wears its book's cover, its thickness is the page
count, and its place is when it was read (newest first, top shelf, left to
right). A spine's height, the desk, the lamp and the rug stand for nothing.

Covers come from scripts/library_covers.py, which needs the network and
Pillow and is run by hand after an import. It writes two sprite sheets into
assets/library/ and data/library_covers.json; this script only reads them.
Ratings are not imported and are not shown.
"""
import csv
import datetime
import hashlib
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_writing as bw  # noqa: E402

ROOT = bw.ROOT
SITE = bw.SITE
esc = bw.esc
DATA = os.path.join(ROOT, 'data', 'library.json')
COVERS = os.path.join(ROOT, 'data', 'library_covers.json')
SHEET = '/assets/library/spines.jpg'
# a book with no cover still gets a colour, from the flyer's own
PLAIN = ('#f2ff3d', '#ff2d6f', '#f5f2e8', '#c4004a', '#b9c400', '#8a0038')
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()


def fail(msg):
    sys.exit(f'build_library: {msg}')


# ------------------------------------------------------------------ import

def clean(v):
    """Goodreads wraps ISBNs as ="0123456789" so spreadsheets keep the zeros."""
    v = (v or '').strip()
    m = re.fullmatch(r'="?([^"]*)"?', v)
    return ' '.join((m.group(1) if m else v).split())


def number(v):
    try:
        return max(0, int(float(clean(v))))
    except ValueError:
        return 0


def day(v):
    """2024/03/15 -> 2024-03-15; anything else -> ''."""
    m = re.fullmatch(r'(\d{4})[/-](\d{1,2})[/-](\d{1,2})', clean(v))
    return f'{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}' if m else ''


def import_csv(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    if not rows or 'Exclusive Shelf' not in rows[0] or 'Book Id' not in rows[0]:
        fail(f'{path} does not look like a Goodreads library export')
    books, seen = [], set()
    for r in rows:
        bid, title = clean(r.get('Book Id')), clean(r.get('Title'))
        if not bid.isdigit() or not title or bid in seen:
            continue
        seen.add(bid)
        books.append({
            'id': bid,
            'title': title,
            'author': clean(r.get('Author')),
            'shelf': clean(r.get('Exclusive Shelf')) or 'to-read',
            'isbn': clean(r.get('ISBN13')) or clean(r.get('ISBN')),
            'pages': number(r.get('Number of Pages')),
            'read': day(r.get('Date Read')),
            'added': day(r.get('Date Added')),
            'year': number(r.get('Original Publication Year')) or number(r.get('Year Published')),
        })
    if not books:
        fail(f'{path} holds no books')
    lib = stored()
    lib.update({'source': 'Goodreads library export',
                'exported': datetime.date.fromtimestamp(os.path.getmtime(path)).isoformat(),
                'books': books})
    store(lib)
    print(f'imported {len(books)} books into data/library.json')


def stored():
    return json.load(open(DATA, encoding='utf-8')) if os.path.exists(DATA) else {}


def store(lib):
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    with open(DATA, 'w', encoding='utf-8') as f:
        json.dump(lib, f, ensure_ascii=False, indent=1)
        f.write('\n')


def tidy(title):
    """Libby's title without its packaging: 'Saga (2012), Volume 4',
    'Red Rising, Part 1 of 2', 'Don Quixote, with eBook'."""
    t = re.sub(r'\s*\(\d{4}\)', '', title)
    t = re.sub(r',?\s+(?:Part|Volume) \d+ of \d+$', '', t)
    t = re.sub(r',\s+with eBook$', '', t)
    return ' '.join(t.split())


def key(title, author):
    """What makes two records the same book: the title up to its subtitle,
    and the first author's surname."""
    t = re.sub(r'\([^)]*\)', ' ', tidy(title).lower())
    first = re.split(r',|\band\b', author.lower())[0]
    t = t.replace(' by ' + ' '.join(first.split()), ' ')
    t = t.split(':')[0].replace('vol.', 'volume ')
    t = ' '.join(re.sub(r'[^a-z0-9]+', ' ', t).split())
    t = t[4:] if t.startswith('the ') else t
    last = re.sub(r'[^a-z ]+', '', first).split()
    return t, (last[-1] if last else '')


def import_libby(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    if not rows or not {'title', 'author', 'timestamp', 'activity'} <= set(rows[0]):
        fail(f'{path} does not look like a Libby loan timeline')
    loans = {}
    for r in rows:
        title = tidy(clean(r.get('title')))
        if not title or clean(r.get('activity')) != 'Borrowed':
            continue
        try:
            at = datetime.datetime.strptime(clean(r['timestamp']), '%B %d, %Y %H:%M').date().isoformat()
        except ValueError:
            continue
        author = ', '.join(a.strip() for a in clean(r.get('author')).split(',')[:2])
        k = key(title, author)
        e = loans.setdefault(k, {'title': title, 'author': author, 'borrowed': at, 'current': False,
                                 'cover': clean(r.get('cover'))})
        e['borrowed'] = max(e['borrowed'], at)
        e['current'] = e['current'] or bool(clean(r.get('details')))
    if not loans:
        fail(f'{path} holds no loans')
    lib = stored()
    lib['loans'] = sorted(loans.values(), key=lambda e: (e['borrowed'], e['title']), reverse=True)
    lib['loans_to'] = max(e['borrowed'] for e in lib['loans'])
    store(lib)
    print(f'imported {len(lib["loans"])} Libby titles into data/library.json')


def load():
    if not os.path.exists(DATA):
        fail('data/library.json is missing. Run with --import <goodreads_library_export.csv> first.')
    lib = stored()
    books = lib.get('books') or []
    have = {}
    for b in books:
        b['borrowed'] = b['cover'] = ''
        have.setdefault(key(b['title'], b['author']), b)
    for e in lib.get('loans') or []:
        k = key(e['title'], e['author'])
        b = have.get(k)
        if b:
            b['borrowed'] = e['borrowed']
            b['cover'] = e.get('cover', '')
            if b['shelf'] == 'to-read':
                b['shelf'] = 'read'
            continue
        b = {'id': 'L' + hashlib.md5('|'.join(k).encode()).hexdigest()[:10], 'title': e['title'],
             'author': e['author'], 'shelf': 'currently-reading' if e['current'] else 'read',
             'pages': 0, 'read': '', 'added': '', 'year': 0, 'borrowed': e['borrowed'],
             'cover': e.get('cover', '')}
        have[k] = b
        books.append(b)
    if not books:
        fail('data/library.json holds no books')
    newest = lambda b: (b['read'] or b['borrowed'] or b['added'] or '', b['id'])  # noqa: E731
    read = sorted((b for b in books if b['shelf'] == 'read'), key=newest, reverse=True)
    desk = sorted((b for b in books if b['shelf'] == 'currently-reading'), key=newest, reverse=True)
    holds = sorted((b for b in books if b['shelf'] == 'to-read'),
                   key=lambda b: (b['added'] or '', b['id']), reverse=True)
    other = [b for b in books if b['shelf'] not in ('read', 'currently-reading', 'to-read')]
    order = desk + read + holds + other
    covers = json.load(open(COVERS, encoding='utf-8')) if os.path.exists(COVERS) else {}
    lib['grid'] = covers.get('grid') or [1, 1]
    for i, b in enumerate(order):
        b['i'] = i
        b['cell'], b['tone'] = (covers.get('books') or {}).get(b['id'], [-1, ''])
        if not b['tone']:
            b['tone'] = PLAIN[int(hashlib.md5(b['id'].encode()).hexdigest()[:4], 16) % len(PLAIN)]
    return lib, order, desk, read, holds, other


# -------------------------------------------------------------------- room
#
# Room units. The floor is W by D; the two walls stand on x = 0 (left on
# screen) and y = 0 (right on screen) and meet at the far corner. The viewer
# looks from +x, +y, so the faces that show are the top, the +x and the +y.

W = D = 100.0
PX = 4.2            # screen pixels to a unit
CX = math.cos(math.radians(30))
DEPTH = 6.0         # how far a book stands out from the wall
GAP = 2.0           # the corner both walls keep clear
PITCH = 15.0        # shelf to shelf
FOOT = 7.0          # floor to the lowest shelf
L_LEFT = D - DEPTH - GAP
L_RIGHT = W - DEPTH - GAP
ROW = L_LEFT + L_RIGHT
DESK = 12           # how many books the desk takes


def pt(x, y, z):
    return (x - y) * CX * PX, (x + y) * 0.5 * PX - z * PX


class Canvas:
    def __init__(self, grid=(1, 1)):
        self.grid = grid
        self.out = []
        self.box = [1e9, 1e9, -1e9, -1e9]

    def d(self, pts):
        s = []
        for k, p in enumerate(pts):
            sx, sy = pt(*p)
            b = self.box
            b[0], b[1], b[2], b[3] = min(b[0], sx), min(b[1], sy), max(b[2], sx), max(b[3], sy)
            s.append(('M' if k == 0 else 'L') + f'{sx:.1f} {sy:.1f}')
        return ''.join(s) + 'Z'

    def face(self, pts, cls):
        self.out.append(f'<path class="{cls}" d="{self.d(pts)}"/>')

    def solid(self, x0, x1, y0, y1, z0, z1, cls):
        """A box: its +y face, its +x face, then its top."""
        self.face([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], cls + ' fy')
        self.face([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], cls + ' fx')
        self.face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], cls + ' ft')

    def book(self, b, x0, x1, y0, y1, z0, z1, spine, flat=False):
        """One book. spine is 'x' when the spine is the +x face, else 'y'.
        The cover goes on the spine, or on the top of a book lying flat."""
        fx = [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]
        fy = [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
        top = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        front, side = (fx, fy) if spine == 'x' else (fy, fx)
        tone = b['tone']
        dark = '#' + ''.join(f'{int(int(tone[i:i + 2], 16) * 0.6):02x}' for i in (1, 3, 5))
        art = ''
        if b['cell'] >= 0:
            # the unit square, carried onto the face: top left, then right, then down
            if flat:
                tl, tr, bl = (x0, y0, z1), (x1, y0, z1), (x0, y1, z1)
            elif spine == 'x':
                tl, tr, bl = (x1, y1, z1), (x1, y0, z1), (x1, y1, z0)
            else:
                tl, tr, bl = (x0, y1, z1), (x1, y1, z1), (x0, y1, z0)
            (ox, oy), (rx, ry), (dx, dy) = pt(*tl), pt(*tr), pt(*bl)
            cols, rows = self.grid
            art = (f'<g clip-path="url(#er-lib-u)" transform="matrix({rx - ox:.2f} {ry - oy:.2f} {dx - ox:.2f} '
                   f'{dy - oy:.2f} {ox:.1f} {oy:.1f})"><image height="{rows}" href="{SHEET}" '
                   f'preserveAspectRatio="none" width="{cols}" x="{-(b["cell"] % cols)}" y="{-(b["cell"] // cols)}"/></g>')
        lid, edge = (top, side + front) if flat else (front, side + top)
        self.out.append(f'<g class="b" data-i="{b["i"]}"><title>{esc(b["title"])}, {esc(b["author"])}</title>'
                        f'<path d="{"".join(self.d(f) for f in (edge[:4], edge[4:]))}" fill="{dark}"/>'
                        f'<path d="{self.d(lid)}" fill="{tone}"/>{art}</g>')


def bump(b, lo, hi):
    """A spine's height: steady for a given book, and standing for nothing."""
    n = int(hashlib.md5(b['id'].encode()).hexdigest()[:6], 16) / 0xffffff
    return lo + n * (hi - lo)


def thick(b):
    return 0.7 + min(max(b['pages'] or 280, 60), 1000) / 1000 * 2.3


def room(desk, read, holds, grid):
    c = Canvas(grid)
    natural = sum(thick(b) for b in read) or 1.0
    room_len = ROW * 0.96
    # wide spines, so a cover can be read: as many rows as that takes, up to eight
    rows = min(8, max(2, math.ceil(natural * 3.0 / room_len)))
    k = min(3.2, rows * room_len / natural)
    if k < 0.55:
        k = 0.55
        rows = math.ceil(natural * k / room_len)
    top = FOOT + rows * PITCH + 4

    # floor and walls
    c.face([(0, 0, 0), (W, 0, 0), (W, D, 0), (0, D, 0)], 'floor')
    c.face([(0, 0, 0), (0, D, 0), (0, D, top), (0, 0, top)], 'wall wl')
    c.face([(0, 0, 0), (W, 0, 0), (W, 0, top), (0, 0, top)], 'wall wr')
    ring = [(54 + 30 * math.cos(a / 24 * math.pi), 56 + 30 * math.sin(a / 24 * math.pi), 0) for a in range(48)]
    c.face(ring, 'rug')

    # shelves, top row first; within a row, left wall then right wall
    slots = [[] for _ in range(rows)]
    r, s = 0, 0.0
    for b in read:
        t = thick(b) * k
        if s < L_LEFT < s + t:
            s = L_LEFT
        if s + t > ROW:
            r, s = r + 1, 0.0
        if r >= rows:
            break
        slots[r].append((b, s, t))
        s += t
    for r in range(rows):
        z = FOOT + (rows - 1 - r) * PITCH
        c.solid(0, DEPTH + 1, DEPTH + GAP, D, z - 1.2, z, 'board')
        c.solid(DEPTH + GAP, W, 0, DEPTH + 1, z - 1.2, z, 'board')
        left = [x for x in slots[r] if x[1] < L_LEFT]
        right = [x for x in slots[r] if x[1] >= L_LEFT]
        for b, s, t in reversed(left):          # far corner first
            y1 = D - s
            c.book(b, 0, DEPTH, y1 - t, y1, z, z + bump(b, 8.4, 12.6), 'x')
        for b, s, t in right:
            x0 = DEPTH + GAP + (s - L_LEFT)
            c.book(b, x0, x0 + t, 0, DEPTH, z, z + bump(b, 8.4, 12.6), 'y')

    # the desk: what is being read now lies on it
    for lx, ly in ((40, 44), (68, 44), (40, 64), (68, 64)):
        c.solid(lx, lx + 2, ly, ly + 2, 0, 15, 'leg')
    c.solid(38, 72, 42, 68, 15, 17, 'desk')
    c.out.append('<g class="lamp">')
    c.solid(41, 42.2, 45, 46.2, 17, 31, 'leg')
    lx, ly = pt(41.6, 45.6, 33.5)
    c.out.append(f'<circle class="glow" cx="{lx:.1f}" cy="{ly:.1f}" r="{10 * PX:.0f}"/>'
                 f'<circle class="bulb" cx="{lx:.1f}" cy="{ly:.1f}" r="{2.6 * PX:.1f}"/></g>')
    z = {}
    for n, b in enumerate(desk[:DESK]):
        pile = n % 3
        x0, y0 = 47 + pile * 8.2, 47 + (pile % 2) * 4
        t = thick(b) * 0.9
        base = z.get(pile, 17)
        c.book(b, x0, x0 + 6.4, y0, y0 + 9.6, base, base + t, 'y', flat=True)
        z[pile] = base + t

    # the holds cart: the newest of what is waiting
    shown = 0
    c.solid(60, 96, 84, 91, 1.5, 3, 'cart')
    x = 61.0
    for b in holds:
        t = thick(b) * min(k, 2.6)
        if x + t > 95:
            break
        c.book(b, x, x + t, 84.6, 90.4, 3, 3 + bump(b, 8.4, 12.6), 'y')
        x += t
        shown += 1
    c.solid(60, 61, 84, 91, 0, 16, 'cart')
    c.solid(95, 96, 84, 91, 0, 16, 'cart')

    x0, y0, x1, y1 = c.box
    pad = 14
    vb = f'{x0 - pad:.0f} {y0 - pad:.0f} {x1 - x0 + 2 * pad:.0f} {y1 - y0 + 2 * pad:.0f}'
    placed = sum(len(x) for x in slots)
    return vb, '\n'.join(c.out), placed, shown


# -------------------------------------------------------------------- page

def when(d):
    if not d:
        return ''
    y, m, _ = d.split('-')
    return f'{MONTHS[int(m) - 1]} {y}'


def dated(b):
    """When it was read, or failing that when it was last borrowed."""
    return when(b['read']) or (f'borrowed {when(b["borrowed"])}' if b['borrowed'] else '')


def row(b):
    bits = [esc(b['author'])] if b['author'] else []
    if b['shelf'] != 'to-read' and dated(b):
        bits.append(dated(b))
    if b['pages']:
        bits.append(f'{b["pages"]:,} pages')
    name = esc(b['title'])
    if b['id'].isdigit():
        name = f'<a href="https://www.goodreads.com/book/show/{b["id"]}" rel="noopener">{name}</a>'
    else:
        name = f'<b>{name}</b>'
    return f'<li data-i="{b["i"]}">{name} <span class="er-lib-by">{" &middot; ".join(bits)}</span></li>'


def drawer(label, books, opened=False):
    return (f'<details class="er-lib-drawer"{" open" if opened else ""}><summary><b>{esc(label)}</b> '
            f'<span>{len(books)}</span></summary>\n<ul class="er-lib-list">\n'
            + '\n'.join(row(b) for b in books) + '\n</ul></details>')


def page(lib, order, desk, read, holds, other):
    vb, art, placed, shown = room(desk, read, holds, lib['grid'])
    years = {}
    for b in read:
        years.setdefault((b['read'] or b['borrowed'])[:4] or 'No date', []).append(b)
    in_years = sorted((y for y in years if y != 'No date'), reverse=True)

    cards = [('All-time', f'{len(read):,}', 'books read')]
    if in_years and in_years[0] == max(lib.get('exported') or '', lib.get('loans_to') or '')[:4]:
        y = in_years[0]
        pages = sum(b['pages'] for b in years[y])
        known = all(b['pages'] for b in years[y])
        cards.insert(0, (f'Read in {y}', f'{len(years[y]):,}', f'{pages:,} pages' if known else 'so far'))
    by = {}
    for b in read:
        if b['author']:
            by[b['author']] = by.get(b['author'], 0) + 1
    if by:
        name, n = max(by.items(), key=lambda kv: (kv[1], kv[0]))
        if n > 1:
            cards.append(('Most read', name, f'{n} books'))
    paged = [b for b in read if b['pages']]
    if paged:
        big = max(paged, key=lambda b: b['pages'])
        cards.append(('Longest', big['title'], f'{big["pages"]:,} pages'))
    stat = ''.join(f'<div class="er-lib-stat"><dt>{esc(a)}</dt><dd><b>{esc(v)}</b><span>{esc(n)}</span></dd></div>'
                   for a, v, n in cards)

    drawers = []
    if desk:
        drawers.append(drawer('On the desk', desk, True))
    first = not desk
    for y in in_years:
        drawers.append(drawer(f'Read in {y}', years[y], first))
        first = False
    if 'No date' in years:
        drawers.append(drawer('Read, no date kept', years['No date']))
    if holds:
        drawers.append(drawer('On hold', holds))
    groups = {}
    for b in other:
        groups.setdefault(b['shelf'], []).append(b)
    for name in sorted(groups):
        drawers.append(drawer(f'Shelf: {name}', groups[name]))

    notes = []
    if placed < len(read):
        notes.append(f'The shelves hold the {placed:,} most recent of {len(read):,}; the rest are in the catalog.')
    if len(desk) > DESK:
        notes.append(f'The desk holds the newest {DESK} of {len(desk):,} I am reading.')
    if holds:
        notes.append(f'The cart holds the newest {shown:,} of {len(holds):,} on hold.' if shown < len(holds)
                     else f'The cart holds all {len(holds):,} on hold.')
    slim = [[b['title'], b['author'], b['shelf'], b['cell'], b['pages'],
             '' if b['shelf'] == 'to-read' else dated(b), b['id'] if b['id'].isdigit() else ''] for b in order]
    data = json.dumps(slim, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    loans = bool(lib.get('loans'))
    lede = ('My Goodreads shelves and my Libby loans as a reading room. ' if loans else
            'My Goodreads history as a reading room. ') + (
        'A spine is a book, wearing its cover. Its thickness is how long it is.')
    src = f'Built from my {lib.get("source", "Goodreads export")} of {lib.get("exported", "")}'
    if loans:
        notes.append('A book from Libby sits in the year I last borrowed it.')
        src += f' and my Libby loans up to {lib.get("loans_to", "")}'
    src += '. Linked titles go to Goodreads.'
    label = (f'A drawing of a reading room. {len(read):,} books stand on two walls of shelves, '
             f'{min(len(desk), DESK):,} lie on the desk and {shown:,} wait on a cart. Every book is listed in the catalog below.')
    body = f'''<section class="er-section er-section--tint er-section--first" id="library">
<div class="er-wrap">
<div class="er-head">
<p class="er-eyebrow">Library</p>
<h1 class="er-h2">Every book I have read, <span class="er-hot">on one set of shelves.</span></h1>
<p class="er-lede">{esc(lede)}</p>
</div>
<p class="er-zine-count"><span><b>{len(desk):,}</b> on the desk</span><span><b>{len(read):,}</b> on the shelves</span><span><b>{len(holds):,}</b> on hold</span></p>
</div>
</section>
<section class="er-section er-lib-roomband" id="room">
<div class="er-wrap">
<figure class="er-lib-room">
<svg aria-label="{esc(label)}" class="er-lib-svg" data-grid="{lib['grid'][0]} {lib['grid'][1]}" role="img" viewBox="{vb}" xmlns="http://www.w3.org/2000/svg">
<defs><clipPath id="er-lib-u"><rect height="1" width="1"/></clipPath><radialGradient id="er-lib-glow"><stop offset="0" stop-color="#f2ff3d" stop-opacity=".5"/><stop offset="1" stop-color="#f2ff3d" stop-opacity="0"/></radialGradient></defs>
{art}
</svg>
<div aria-live="polite" class="er-lib-card" hidden=""></div>
</figure>
<p class="er-lib-note">Newest reads start top left. Thickness is page count, where I have one. A book with no cover to show gets a plain colour. A spine's height, the desk lamp and the rug stand for nothing. {" ".join(notes)}</p>
<dl class="er-lib-stats">{stat}</dl>
</div>
</section>
<section class="er-section er-section--light" id="catalog">
<div class="er-wrap">
<p class="er-eyebrow">Card catalog</p>
<h2 class="er-h2">Everything in the room.</h2>
<p class="er-lib-find" hidden=""><label for="er-lib-q">Search title or author</label><input autocomplete="off" id="er-lib-q" type="search"/><span aria-live="polite" class="er-lib-hits"></span></p>
<div class="er-lib-drawers">
{chr(10).join(drawers)}
</div>
<p class="er-lib-src">{esc(src)}</p>
</div>
</section>
<script id="er-lib-data" type="application/json">{data}</script>'''
    desc = (f'Elliot Roth\'s reading room: {len(read):,} books read, {len(desk):,} on the desk '
            f'and {len(holds):,} on hold, drawn from his Goodreads shelves.')
    h = bw.page('Library', desc, '/library/', body,
                extra_head='\n<link href="/assets/er-library.css" rel="stylesheet"/>',
                scripts=('/assets/er-library.js',))
    h = h.replace(' aria-current="page"', '')
    h = h.replace('<a href="/library/">Library</a>', '<a aria-current="page" href="/library/">Library</a>', 1)
    return h.replace('<article class="sections er-zine" id="sections">', '<article class="sections er-lib" id="sections">')


def sitemap():
    path = os.path.join(ROOT, 'sitemap.xml')
    text = open(path, encoding='utf-8').read()
    text = re.sub(r'  <url>\s*<loc>' + re.escape(SITE) + r'/library/</loc>.*?</url>\n', '', text, flags=re.S)
    block = (f'  <url>\n    <loc>{SITE}/library/</loc>\n    <changefreq>monthly</changefreq>\n'
             f'    <priority>0.6</priority>\n  </url>\n')
    bw.write('sitemap.xml', text.replace('</urlset>', block + '</urlset>'))


def main():
    for flag, run in (('--import', import_csv), ('--libby', import_libby)):
        if flag in sys.argv:
            i = sys.argv.index(flag)
            if i + 1 >= len(sys.argv):
                fail(f'{flag} needs the path to the export')
            run(sys.argv[i + 1])
    lib, order, desk, read, holds, other = load()
    bw.write('library/index.html', page(lib, order, desk, read, holds, other))
    sitemap()
    print(f'built the library: {len(desk)} on the desk, {len(read)} read, {len(holds)} on hold')


if __name__ == '__main__':
    main()
