#!/usr/bin/env python3
"""Fetch the library's covers and pack them into two sprite sheets.

    python3 scripts/library_covers.py

Run by hand after an import, then run build_library.py. Unlike the other
scripts this one needs the network and Pillow. A Libby book uses the cover
its loan came with; a Goodreads book asks Open Library, by ISBN and then by
title and author. A book with no cover found is left out, and the room gives
it a plain colour.

It writes assets/library/spines.jpg (small cells, drawn on the spines),
assets/library/covers.jpg (larger cells, shown on the card a spine opens)
and data/library_covers.json: the grid, and for each book its cell and the
colour its edges take. Downloads are kept in .cache/, which is not committed.
"""
import colorsys
import hashlib
import io
import json
import math
import os
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_library as bl  # noqa: E402

CACHE = os.path.join(bl.ROOT, '.cache', 'library-covers')
OUT = os.path.join(bl.ROOT, 'assets', 'library')
SMALL, LARGE = (64, 96), (96, 144)
COLS = 24
AGENT = {'User-Agent': 'library-cover-fetch/1.0'}


def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=30) as r:
            return r.read()
    except Exception:
        return b''


def picture(raw):
    try:
        im = Image.open(io.BytesIO(raw))
        im.load()
        return im.convert('RGB') if im.width > 20 and im.height > 20 else None
    except Exception:
        return None


def find(b):
    """The cover for one book, from the cache or the network."""
    path = os.path.join(CACHE, b['id'] + '.jpg')
    if os.path.exists(path):
        return picture(open(path, 'rb').read())
    urls = [b['cover']] if b.get('cover') else []
    if b.get('isbn'):
        urls.append(f'https://covers.openlibrary.org/b/isbn/{b["isbn"]}-M.jpg?default=false')
    for u in urls:
        im = picture(get(u))
        if im:
            break
    else:
        title = re.sub(r'\([^)]*\)', ' ', b['title']).split(':')[0].strip()
        author = re.split(r',|\band\b', b['author'])[0].strip()
        im = None
        for ask in ({'title': title, 'author': author}, {'q': f'{title} {author.split()[-1] if author else ""}'}):
            q = urllib.parse.urlencode(dict(ask, fields='cover_i', limit=5))
            try:
                docs = json.loads(get('https://openlibrary.org/search.json?' + q) or '{}')['docs']
                cid = next(d['cover_i'] for d in docs if d.get('cover_i'))
                im = picture(get(f'https://covers.openlibrary.org/b/id/{cid}-M.jpg'))
            except (KeyError, StopIteration, ValueError):
                continue
            if im:
                break
    if im:
        im.save(path, quality=88)
    return im


def tone(im):
    """The cover's most telling colour: common, and not grey."""
    small = im.resize((40, 60)).quantize(6).convert('RGB')
    best, score = (128, 128, 128), -1
    for n, (r, g, b) in small.getcolors():
        h, sat, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        s = n * (0.25 + sat) * (0.35 + v)
        if s > score:
            best, score = (r, g, b), s
    h, sat, v = colorsys.rgb_to_hsv(*(c / 255 for c in best))
    r, g, b = colorsys.hsv_to_rgb(h, sat, max(v, 0.45))   # never so dark it sinks into the wall
    return '#%02x%02x%02x' % (round(r * 255), round(g * 255), round(b * 255))


def fit(im, size):
    w, h = size
    k = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * k)), max(h, round(im.height * k))), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def main():
    os.makedirs(CACHE, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    _, order, *_ = bl.load()
    with ThreadPoolExecutor(8) as pool:
        found = list(pool.map(find, order))
    have = [(b, im) for b, im in zip(order, found) if im]
    have.sort(key=lambda x: x[0]['id'])
    rows = max(1, math.ceil(len(have) / COLS))
    books = {}
    for size, name, q in ((SMALL, 'spines.jpg', 74), (LARGE, 'covers.jpg', 72)):
        sheet = Image.new('RGB', (COLS * size[0], rows * size[1]), (12, 12, 20))
        for n, (b, im) in enumerate(have):
            sheet.paste(fit(im, size), ((n % COLS) * size[0], (n // COLS) * size[1]))
            books[b['id']] = [n, tone(im)]
        sheet.save(os.path.join(OUT, name), quality=q, optimize=True, progressive=True)
    with open(bl.COVERS, 'w', encoding='utf-8') as f:
        json.dump({'grid': [COLS, rows], 'books': books}, f, indent=1, sort_keys=True)
        f.write('\n')
    missing = [b['title'] for b, im in zip(order, found) if not im]
    print(f'{len(have)} covers of {len(order)} books; none found for {len(missing)}')
    for t in missing:
        print('  no cover:', t)


if __name__ == '__main__':
    main()
