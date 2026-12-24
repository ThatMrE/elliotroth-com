#!/usr/bin/env python3
"""Build /archive/: everything Elliot has made, on one bench, year by year.

    python3 scripts/build_archive.py            # build from what is on disk
    python3 scripts/build_archive.py --refresh  # re-download elliotroth.me's data
                                                # and re-check every link first

Nothing here is new information. Every item comes from one of two places:

1. This site, as it stands: the back-catalog cards, talks, recordings, prizes
   and press on the homepage, the day jobs, the 43 websites, the numbered
   writing, the books, and the research bench.
2. elliotroth.me's own data files (a snapshot in archive/_src/elliotroth-me/),
   which carry years this site never printed: roles with dates, press,
   awards, talks, teaching and communities.

An item from elliotroth.me makes it onto the page only if it is not marked
needsCheck there, is public, and its link answered 200 the last time
--refresh ran (archive/_src/links.json). A press piece, prize or talk that is
already linked from this site also gets in when its publisher blocks robots
(403/429). Everything held back is listed in archive/_src/held.txt, for Elliot
to fix at the source. The same item from both places is listed once.
"""
import html
import json
import os
import re
import subprocess
import sys
from datetime import date

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_writing as bw  # noqa: E402
import build_research as br  # noqa: E402

ROOT = bw.ROOT
SRC = os.path.join(ROOT, 'archive', '_src')
ME = os.path.join(SRC, 'elliotroth-me')
ME_FILES = ('work', 'artifacts', 'workbench', 'press', 'awards', 'talks', 'teaching', 'writing', 'communities')
LINKS = os.path.join(SRC, 'links.json')
LISTS = os.path.join(SRC, 'site-lists.html')
HELD = os.path.join(SRC, 'held.txt')
esc = bw.esc

# What lies on the bench. Each object holds one or more kinds of item; the
# key is what the filter and the sound use, `home` is where the same things
# live on the site when scripts are off.
OBJECTS = [
    # key, label, kinds, home (where that kind lives without scripts: its page, or its coral on the reef)
    ('build', 'Builds', ('build',), '/#bench'),
    ('experiment', 'Research', ('experiment',), '/research/'),
    ('role', 'Day jobs', ('role',), '/#ventures'),
    ('stage', 'Stages', ('talk', 'teaching'), '/#stages'),
    ('prize', 'Prizes', ('prize',), '/#receipts'),
    ('press', 'Press', ('press',), '/#receipts'),
    ('writing', 'Writing', ('writing',), '/writing/'),
    ('site', 'Websites', ('site',), '/portfolio/websites/'),
    ('community', 'Crews', ('community',), '#undated'),
]
KIND_OBJ = {k: o[0] for o in OBJECTS for k in o[2]}
# the order a year's one-line summary names things in
LEAD = ('role', 'build', 'experiment', 'prize', 'talk', 'press', 'writing', 'teaching', 'site', 'community')
NOUN = {'build': ('build', 'builds'), 'experiment': ('experiment', 'experiments'), 'role': ('job', 'jobs'),
        'talk': ('stage', 'stages'), 'teaching': ('class', 'classes'), 'prize': ('prize', 'prizes'),
        'press': ('press', 'press'), 'writing': ('piece', 'pieces'), 'site': ('site', 'sites'),
        'community': ('crew', 'crews')}
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()


def fail(msg):
    sys.exit(f'build_archive: {msg}')


def norm(url):
    u = (url or '').strip().lower()
    u = re.sub(r'^https?://', '', u)
    u = re.sub(r'^www\.', '', u)
    return u.rstrip('/')


def text(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s or '')).strip()


def section(page, sid):
    m = re.search(r'<section[^>]*id="%s"[^>]*>(.*?)</section>' % sid, page, re.S)
    if not m:
        fail(f'archive/_src/site-lists.html has no section #{sid}')
    return m.group(1)


# ------------------------------------------------------------ refresh

UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'


def curl(url, out='/dev/null'):
    """HTTP status of a URL after redirects (0 when nothing answered). curl, not
    urllib: it reads the proxy and CA settings the way a browser-ish client should,
    and elliotroth.me refuses Python's default user agent."""
    r = subprocess.run(['curl', '-s', '-L', '-o', out, '-m', '25', '--max-redirs', '8', '-A', UA,
                        '-w', '%{http_code}', url], capture_output=True, text=True)
    return int(r.stdout or 0)


def refresh():
    """Download elliotroth.me/data/*.json and check every link in them, and
    every outbound link the homepage already carries. Needs the network."""
    import tempfile
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(ME, exist_ok=True)
    for f in ME_FILES:
        with tempfile.NamedTemporaryFile(suffix='.json') as tmp:
            code = curl(f'https://elliotroth.me/data/{f}.json', tmp.name)
            if code != 200:
                fail(f'elliotroth.me/data/{f}.json answered {code}; the snapshot is unchanged')
            data = json.load(open(tmp.name, encoding='utf-8'))
        if isinstance(data, list):  # what elliotroth.me marks private never lands in this repo
            data = [d for d in data if not isinstance(d, dict) or d.get('visibility', 'public') == 'public']
        json.dump(data, open(os.path.join(ME, f + '.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    urls = sorted({it['url'] for f in ME_FILES for it in load_me(f) if it.get('url')}
                  | {i['url'] for i in from_this_site() if i['url'].startswith('http')})
    before = json.load(open(LINKS, encoding='utf-8'))['status'] if os.path.exists(LINKS) else {}
    with ThreadPoolExecutor(max_workers=12) as pool:
        status = dict(zip(urls, pool.map(curl, urls)))
    import time
    for u in [u for u in urls if status[u] == 429]:  # rate-limited, not dead: one slow retry,
        time.sleep(2)                                  # then the last answer we had
        status[u] = curl(u)
        if status[u] == 429 and before.get(u) not in (None, 429):
            status[u] = before[u]
    for u in urls:
        if status[u] != 200:
            print(f'  {status[u]} {u}')
    json.dump({'checked': date.today().isoformat(), 'status': status},
              open(LINKS, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(f'  checked {len(urls)} links, {sum(1 for c in status.values() if c == 200)} answered 200')


# ------------------------------------------------------------ the sources

def load_me(f):
    path = os.path.join(ME, f + '.json')
    if not os.path.exists(path):
        fail(f'missing {path}; run with --refresh')
    return json.load(open(path, encoding='utf-8'))


def from_this_site():
    """Every dated (and undated) thing this site already states, with its link."""
    # The lists that used to be homepage sections: day jobs, built things, talks,
    # recordings, prizes, press. The reef and this archive are where they show now.
    page = open(LISTS, encoding='utf-8').read()
    items = []

    for a in bw.catalog():
        # the blurb is the one sentence the homepage card carried; it is shown here now
        items.append(dict(kind='build', year=a['year'], title=a['title'], url=a['url'], note=a['cls'],
                          blurb=a.get('blurb', ''), src='site'))

    talks = section(page, 'speaking')
    for m in re.finditer(r'<li class="er-gig"><span class="er-gig-year">(\d{4})</span>'
                         r'<span class="er-gig-body">(.*?)</span></li>', talks, re.S):
        body = m.group(2)
        name = text(re.search(r'<b>(.*?)</b>', body, re.S).group(1))
        link = re.search(r'href="([^"]+)"', body)
        sub = re.search(r'<span class="er-gig-sub">(.*?)</span>', body, re.S)
        also = re.search(r'<span class="er-gig-note">(.*?)</span>', body, re.S)
        url = html.unescape(link.group(1)) if link else ''
        items.append(dict(kind='talk', year=m.group(1), title=name, url=url,
                          note=text(sub.group(1)) if sub else '', src='site'))
        for y in re.findall(r'\d{4}', text(also.group(1)) if also else ''):
            items.append(dict(kind='talk', year=y, title=name, url=url, note=f'again in {m.group(1)}', src='site'))
    media = re.search(r'<ul class="er-media">(.*?)</ul>', talks, re.S)
    for m in re.finditer(r'<li><a href="([^"]+)"[^>]*>(.*?)</a><span class="er-media-meta">(.*?)</span></li>',
                         media.group(1) if media else '', re.S):
        meta = text(m.group(3))
        y = re.search(r'(\d{4})$', meta)
        outlet = re.sub(r',?\s*\d{4}$', '', meta)
        items.append(dict(kind='talk', year=y.group(1) if y else '', title=text(m.group(2)),
                          url=html.unescape(m.group(1)), note=('recording' + (f' · {outlet}' if outlet else '')),
                          src='site'))
    prizes = re.search(r'<ul class="er-pills er-pills--prizes">(.*?)</ul>', talks, re.S)
    for m in re.finditer(r'<li><a href="([^"]+)"[^>]*><b>(.*?)</b>(.*?)<span class="er-pill-year">(\d{4})</span>',
                         prizes.group(1) if prizes else '', re.S):
        role = text(m.group(3)).strip(' —-').strip()
        items.append(dict(kind='prize', year=m.group(4), title=text(m.group(2)), url=html.unescape(m.group(1)),
                          note=role.lower(), src='site'))
    press = re.search(r'<ul class="er-pills er-pills--press">(.*?)</ul>', talks, re.S)
    for m in re.finditer(r'<li><a href="([^"]+)"[^>]*>(.*?)</a></li>', press.group(1) if press else '', re.S):
        items.append(dict(kind='press', year='', title=text(m.group(2)), url=html.unescape(m.group(1)),
                          note='', src='site'))

    for m in re.finditer(r'<li><b>(.*?)</b><span>(.*?)</span></li>', section(page, 'roles'), re.S):
        items.append(dict(kind='role', year='', title=text(m.group(1)), url='', note=text(m.group(2)), src='site'))

    sites = open(os.path.join(ROOT, 'portfolio', 'websites', 'index.html'), encoding='utf-8').read()
    for m in re.finditer(r'<div class="er-site">\s*<h3>(.*?)</h3>\s*<p>(.*?)</p>\s*'
                         r'<a class="er-url" href="([^"]+)"', sites, re.S):
        items.append(dict(kind='site', year='', title=text(m.group(1)), url=html.unescape(m.group(3)),
                          note=re.sub(r'^https?://', '', html.unescape(m.group(3))).rstrip('/'), src='site'))

    pieces, elsewhere, _desk, books = bw.load()
    for b in books:
        if not b.get('published'):  # still being written: no year yet, so it waits in the undated drawer
            items.append(dict(kind='writing', year='', title=b['title'], url=b.get('site', '/writing/#books'),
                              note=f'{b.get("kind", "book")} · {b.get("status", "in progress")}', src='site'))
            continue
        n = sum(1 for p in pieces if isinstance(p.get('book'), dict) and p['book']['key'] == b['key'])
        note = f'book of {b.get("kind", "poems")}' + (f' · {n} on the site' if n else '')
        items.append(dict(kind='writing', year=bw.book_year(b), title=b['title'], url='/writing/#books',
                          note=note, src='site'))
    for p in pieces:
        if isinstance(p.get('book'), dict):
            continue  # a book's poems are the book
        items.append(dict(kind='writing', year=p['date'][:4], title=p['title'], url=f'/writing/{p["slug"]}/',
                          note=f'{bw.num(p["no"])} · {bw.SHELVES[p["shelf"]][0].lower()}', src='site'))
    dispatches = {}
    for e in elsewhere:
        if e.get('shelf') == 'dispatches':
            dispatches.setdefault(e['date'][:4], []).append(e)
            continue
        items.append(dict(kind='writing', year=e['date'][:4], title=e['title'], url=e['url'],
                          note=f'{bw.num(e["no"])} · {e.get("origin", "elsewhere").lower()}', src='site'))
    for y, ds in dispatches.items():
        items.append(dict(kind='writing', year=y, title=f'{len(ds)} weekly dispatches',
                          url='https://elliotroth.substack.com', note='Substack', src='site'))

    _cats, exps = br.load()
    for p in exps:
        items.append(dict(kind='experiment', year=str(p['year']), title=p['title'], url=f'/research/{p["slug"]}/',
                          note=f'{br.code(p)} · {br.STATUS[p["status"]][0]}', src='site'))
    return items


def month(s):
    if not s:
        return 'now'
    y, _, m = str(s).partition('-')
    return f'{MONTHS[int(m) - 1]} {y}' if m else y


def from_elliotroth_me():
    """elliotroth.me's records, as candidates. The gatekeeping happens in merge()."""
    items = []
    for w in load_me('work'):
        items.append(dict(kind='role', year=str(w['start'])[:4], title=w['org'], url=w.get('url') or '',
                          note=f'{w["role"]} · {month(w["start"])} – {month(w["end"])}',
                          check=w.get('needsCheck'), src='me', own=True))
    for a in load_me('artifacts'):
        items.append(dict(kind='build', year=str(a['year']), title=a['name'], url=a.get('url') or '',
                          note=f'{a["class"]} · {a["org"]}', check=a.get('needsCheck'), src='me', own=True))
    for w in load_me('workbench'):
        if w.get('visibility') != 'public':
            continue
        items.append(dict(kind='site', year=str(w['year']), title=w['name'], url=w.get('url') or '',
                          note=w['kind'], src='me', own=True))
    for p in load_me('press'):
        items.append(dict(kind='press', year=str(p['year'] or ''), title=p['title'], url=p.get('url') or '',
                          note=f'{p["outlet"]} · {p["type"]}', check=p.get('needsCheck'), src='me'))
    for a in load_me('awards'):
        items.append(dict(kind='prize', year=str(a['year'] or ''), title=a['title'], url=a.get('url') or '',
                          note=a['kind'], check=a.get('needsCheck'), src='me'))
    for t in load_me('talks'):
        years = t.get('years') or [t['year']]
        first = max(y for y in years if y) if any(years) else None
        for y in years:
            items.append(dict(kind='talk', year=str(y or ''), title=t['title'], url=t.get('url') or '',
                              note=t['venue'] + (f' · again in {first}' if y and first and y != first else ''),
                              check=t.get('needsCheck'), src='me'))
    for t in load_me('teaching'):
        items.append(dict(kind='teaching', year='', title=t['title'], url=t.get('url') or '', note=t['role'],
                          check=t.get('needsCheck'), src='me', own=True))
    for w in load_me('writing'):
        items.append(dict(kind='writing', year=str(w['year'] or ''), title=w['title'], url=w.get('url') or '',
                          note=w['outlet'], check=w.get('needsCheck'), src='me', own=True))
    for c in load_me('communities'):
        items.append(dict(kind='community', year='', title=c['name'], url=c.get('url') or '', note='',
                          check=c.get('needsCheck'), src='me', own=True))
    return items


STOP = {'with', 'from', 'that', 'this', 'your', 'into', 'about', 'elliot', 'roth', 'spira', 'annual', 'the'}


def words(s):
    return {w for w in re.findall(r'[a-z0-9]+', s.lower()) if len(w) >= 3 and w not in STOP}


def same_thing(a, b):
    """The same talk, prize or press piece, named a little differently on each site."""
    if a['kind'] != b['kind'] or (a['year'] and b['year'] and a['year'] != b['year']):
        return False
    if a['url'] and b['url'] and norm(a['url']) == norm(b['url']):
        return True
    x, y = words(a['title']), words(b['title'] + ' ' + b.get('note', ''))
    return bool(x) and len(x & y) >= max(1, (len(x) + 1) // 2)


def merge(site, me):
    """The site's own items first, then elliotroth.me's where they add something.
    Returns (kept, held)."""
    status = json.load(open(LINKS, encoding='utf-8'))['status'] if os.path.exists(LINKS) else {}
    site_urls = {norm(i['url']) for i in site if i['url']}
    kept, held = [], []
    seen = {}

    def key(i):
        return (i['kind'], i['year'], norm(i['url']) or i['title'].lower())

    # A site item without a year takes the year elliotroth.me gives the same link
    # (press) or the same organisation (day jobs), and the richer note with it.
    me_by_url = {norm(i['url']): i for i in me if i['url'] and not i.get('check')}
    me_roles = {i['title'].lower(): i for i in me if i['kind'] == 'role' and not i.get('check')}
    dead_here = []
    for i in site:
        code = status.get(i['url'])
        if i['url'].startswith('http') and code is not None and code not in (200, 403, 429):
            dead_here.append((dict(i), f'link on this site answered {code or "nothing"}'))
            i['url'] = ''
    for i in site:
        twin = None
        if not i['year'] and i['kind'] == 'press':
            twin = me_by_url.get(norm(i['url']))
        if not i['year'] and i['kind'] == 'role':
            first = i['title'].lower().split()[0]
            twin = next((r for t, r in me_roles.items() if t.split()[0] == first), None)
        if twin:
            i.update(year=twin['year'], title=twin['title'] if i['kind'] == 'press' else i['title'],
                     url=i['url'] or twin['url'], note=twin['note'] if i['kind'] == 'role' else twin['note'])
            twin['merged'] = True
        if key(i) in seen:
            continue
        seen[key(i)] = i
        kept.append(i)

    for i in me:
        if i.get('merged') or any(same_thing(i, s) for s in site):
            continue
        why = ''
        code = status.get(i['url']) if i['url'] else None
        on_site = norm(i['url']) in site_urls
        if i.get('check'):
            why = 'marked needsCheck on elliotroth.me'
        elif i['url'] and code != 200 and not (on_site and code in (403, 429)):
            if i.get('own') and code in (403, 429):
                pass  # his own page behind a robot wall (Medium): it stays, link and all
            elif i.get('own') and code is not None:
                i['url'] = ''  # his own role, class or crew stays; the dead link goes
            else:
                why = f'link answered {code or "nothing"}' if code is not None else 'link never checked'
        elif not i['url'] and not i.get('own'):
            why = 'no link'
        if why:
            held.append((i, why))
            continue
        k = key(i)
        if k in seen or (i['url'] and any(norm(i['url']) == norm(s['url']) and s['year'] == i['year']
                                          for s in kept)):
            continue
        seen[k] = i
        kept.append(i)
    seen_dead = set()
    for i, why in dead_here:
        if norm(i['url']) not in seen_dead:
            seen_dead.add(norm(i['url']))
            held.append((i, why))
    return kept, held, status


# ------------------------------------------------------------ the page

BENCH = {
    # one drawing per object, in a 120 x 150 box whose floor is y=140
    'build': '<path d="M48 22h24M52 22v34L30 118a8 8 0 0 0 7 12h46a8 8 0 0 0 7-12L68 56V22"/>'
             '<path class="er-bench-fill" d="M40 100h40l10 18a8 8 0 0 1-7 12H37a8 8 0 0 1-7-12z"/>'
             '<circle cx="56" cy="88" r="3"/><circle cx="66" cy="76" r="2"/>',
    'experiment': '<path d="M34 140h56M46 140v-12h30v12M60 128V96M52 96l30-52M74 32l14 8-10 18-14-8zM64 96h24"/>'
                  '<path d="M44 76a26 26 0 0 0 30 44"/><circle class="er-bench-fill" cx="86" cy="96" r="6"/>',
    'role': '<path d="M42 10l18 40 18-40"/><rect x="34" y="50" width="52" height="80" rx="4"/>'
            '<circle class="er-bench-fill" cx="60" cy="78" r="12"/><path d="M46 104h28M50 116h20"/>',
    'stage': '<path d="M60 140V96M40 140h40M60 96a18 18 0 0 1-18-18"/>'
             '<rect class="er-bench-fill" x="48" y="24" width="24" height="46" rx="12"/>'
             '<path d="M42 64a18 18 0 0 0 36 0M48 40h24M48 52h24"/>',
    'prize': '<path d="M46 84l-12 52 14-8 10 12 4-50M74 84l12 52-14-8-10 12-4-50"/>'
             '<circle class="er-bench-fill" cx="60" cy="62" r="26"/><circle cx="60" cy="62" r="14"/>',
    'press': '<path d="M22 46h66v84H30a8 8 0 0 1-8-8z"/><path d="M88 62h12v60a8 8 0 0 1-8 8"/>'
             '<rect class="er-bench-fill" x="32" y="58" width="22" height="18"/>'
             '<path d="M62 60h18M62 72h18M32 88h48M32 100h48M32 112h34"/>',
    'writing': '<rect x="28" y="30" width="62" height="100" rx="3"/><path d="M40 30v100"/>'
               '<path class="er-bench-fill" d="M66 30h12v34l-6-6-6 6z"/><path d="M50 82h30M50 94h30M50 106h22"/>'
               '<path d="M96 38l10 10-38 56-14 4 4-14z"/>',
    'site': '<rect x="20" y="28" width="80" height="66" rx="6"/>'
            '<rect class="er-bench-fill" x="30" y="38" width="60" height="44" rx="2"/>'
            '<path d="M50 94l-6 22h32l-6-22M34 128h52v12H34z"/>',
    'community': '<ellipse cx="60" cy="112" rx="44" ry="18"/><path d="M16 112v12a44 18 0 0 0 88 0v-12"/>'
                 '<circle class="er-bench-fill" cx="44" cy="110" r="5"/><circle class="er-bench-fill" cx="64" cy="106" r="4"/>'
                 '<circle class="er-bench-fill" cx="78" cy="116" r="6"/><circle class="er-bench-fill" cx="56" cy="120" r="3"/>',
}


def swell(width, top=240, depth=6, step=60):
    """The bench stands in water: one line of small waves under it, as a closed shape."""
    d, x, up = [f'M0 {top}'], 0, True
    while x < width:
        d.append(f'q{step / 2:g} {-depth if up else depth} {step} 0')
        x += step
        up = not up
    return ''.join(d) + f'V{top + 12}H0Z'


def bench(counts):
    slots, w = [], 120
    gap = 12
    x = 18
    for key, label, kinds, home in OBJECTS:
        n = counts.get(key, 0)
        if not n:
            continue
        slots.append(f'<a class="er-bench-obj" data-obj="{key}" href="{home}" transform="translate({x} 40)" '
                     f'aria-label="{esc(label)}: {n} on the archive">'
                     f'<rect class="er-bench-hit" x="0" y="0" width="120" height="190" fill="#000" fill-opacity="0" pointer-events="all"/>'
                     f'<g class="er-bench-art">{BENCH[key]}</g>'
                     f'<rect class="er-bench-tag" x="4" y="158" width="112" height="30" rx="15"/>'
                     f'<text class="er-bench-label" x="60" y="178">{esc(label.upper())} {n}</text></a>')
        x += w + gap
    width = x + 6
    return (f'<svg class="er-bench-svg" viewBox="0 0 {width} 260" role="group" aria-label="The bench: '
            f'pick something up to see where it shows up" style="min-width:{width * 0.62:.0f}px">'
            f'<path class="er-bench-top" d="M0 230H{width}"/>'
            f'<path class="er-bench-edge" d="{swell(width)}"/>'
            + ''.join(slots) + '</svg>')


def item_li(i):
    ext = i['url'].startswith('http')
    attrs = ' rel="noopener" target="_blank"' if ext else ''
    mark = ' &#8599;' if ext else ''
    name = f'<a href="{esc(i["url"])}"{attrs}>{esc(i["title"])}{mark}</a>' if i['url'] else f'<b>{esc(i["title"])}</b>'
    tag = NOUN[i['kind']][0] if i['kind'] != 'talk' else 'stage'
    note = f'<span class="er-arc-note">{esc(i["note"])}</span>' if i.get('note') else ''
    if i.get('blurb'):
        note += f'<span class="er-arc-note er-arc-blurb">{esc(i["blurb"])}</span>'
    return (f'<li class="er-arc-item" data-obj="{KIND_OBJ[i["kind"]]}"><span class="er-arc-k er-arc-k--{KIND_OBJ[i["kind"]]}">'
            f'{tag}</span><span class="er-arc-t">{name}{note}</span></li>')


def counts_line(group):
    c = {}
    for i in group:
        c[i['kind']] = c.get(i['kind'], 0) + 1
    parts = []
    for k in LEAD:
        if k in c:
            one, many = NOUN[k]
            parts.append(f'<span data-obj="{KIND_OBJ[k]}">{c[k]} {one if c[k] == 1 else many}</span>')
    return ''.join(parts)


def theme(group):
    """Raspuzzi's line: the first few things that year, then how many more."""
    order = sorted(group, key=lambda i: LEAD.index(i['kind']))
    names = []
    for pool in ([i for i in order if i['kind'] != 'writing'], [i for i in order if i['kind'] == 'writing']):
        for i in pool:
            if len(names) < 3 and i['title'] not in names:
                names.append(i['title'])
    more = len(group) - len(names)
    return esc(', '.join(names)) + (f' <span class="er-arc-more">+ {more} more</span>' if more > 0 else '')


SCRIPT = r"""(function(){
var root=document.querySelector('.er-arc');if(!root)return;
var objs=[].slice.call(root.querySelectorAll('.er-bench-obj'));
var years=[].slice.call(root.querySelectorAll('.er-arc-year'));
var readout=root.querySelector('.er-arc-showing'),reset=root.querySelector('.er-arc-reset');
var dlg=root.querySelector('.er-arc-share'),shareBtn=root.querySelector('.er-arc-share-btn');
var shareLink=root.querySelector('.er-arc-share-link'),shareWhat=root.querySelector('.er-arc-share-what');
var shareCopy=root.querySelector('.er-arc-share-copy'),shareNative=root.querySelector('.er-arc-share-native');
var now='';
function label(key){var o=objs.filter(function(x){return x.dataset.obj===key;})[0];return o?o.dataset.label:key;}
function flash(btn,msg){var was=btn.textContent;btn.textContent=msg;setTimeout(function(){btn.textContent=was;},1600);}
function copy(text,btn){
 function fb(){if(shareLink){shareLink.focus();shareLink.select();}flash(btn,'Press Ctrl+C');}
 try{navigator.clipboard.writeText(text).then(function(){flash(btn,'Link copied');},fb);}catch(e){fb();}}
function ring(key){var s=window.erShow;if(!key||!s||!s.sound||!s.synth)return;
 /* one note per year that holds this thing, newest first; more of it that year, higher the note */
 var t=0;years.forEach(function(y){var n=y.querySelectorAll('.er-arc-item[data-obj="'+key+'"]').length;
  if(n){s.synth.tone(s.synth.freq(Math.min(14,2+n)),{at:t,dur:.22,vel:.24,wave:'triangle'});t+=.11;}});}
function pick(key,quiet){now=(key===now)?'':key;var items=0,with_=0;
 objs.forEach(function(o){o.setAttribute('aria-pressed',String(o.dataset.obj===now));});
 years.forEach(function(y){var n=0;[].slice.call(y.querySelectorAll('.er-arc-item')).forEach(function(li){
   var on=!now||li.dataset.obj===now;li.hidden=!on;if(on)n++;});
  y.hidden=!n;if(n){items+=n;with_++;}if(now)y.open=n>0&&n<=40;
  [].slice.call(y.querySelectorAll('.er-arc-counts [data-obj]')).forEach(function(c){c.hidden=!!now&&c.dataset.obj!==now;});});
 if(!now)years.forEach(function(y,i){y.open=i===0;});
 readout.textContent=now?(items+' '+(objs.filter(function(o){return o.dataset.obj===now;})[0].dataset.label)+' across '+with_+(with_===1?' drawer':' drawers')):'';
 reset.hidden=!now;if(!quiet)ring(now);}
objs.forEach(function(o){o.setAttribute('role','button');o.setAttribute('aria-pressed','false');
 o.addEventListener('click',function(e){e.preventDefault();pick(o.dataset.obj);});
 o.addEventListener('keydown',function(e){if(e.key===' '){e.preventDefault();pick(o.dataset.obj);}});});
reset.addEventListener('click',function(){pick(now);});
if(dlg&&shareBtn){
 shareBtn.addEventListener('click',function(){
  var url=location.origin+location.pathname+(now?'#'+now:'');
  shareWhat.textContent=now?('Opens the bench with '+label(now)+' picked out.'):'Opens the whole bench, newest first.';
  shareLink.value=url;shareNative.hidden=!(navigator.share&&/^https?:/.test(url));
  if(dlg.showModal){dlg.showModal();shareLink.select();}else{copy(url,shareBtn);}});
 shareCopy.addEventListener('click',function(){copy(shareLink.value,shareCopy);});
 shareNative.addEventListener('click',function(){navigator.share({title:'Elliot Roth — the archive',text:shareWhat.textContent,url:shareLink.value})['catch'](function(){});});}
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&now&&!(dlg&&dlg.open))pick(now,true);});
var h=(location.hash||'').slice(1);if(objs.some(function(o){return o.dataset.obj===h;}))pick(h,true);
document.documentElement.classList.add('er-arc-live');
})();"""


def page(kept, status):
    years = {}
    undated = []
    for i in kept:
        (years.setdefault(i['year'], []) if i['year'] else undated).append(i)
    counts = {}
    for i in kept:
        counts[KIND_OBJ[i['kind']]] = counts.get(KIND_OBJ[i['kind']], 0) + 1
    order = sorted(years, reverse=True)
    rows = []
    for n, y in enumerate(order):
        group = sorted(years[y], key=lambda i: (LEAD.index(i['kind']), i['title'].lower()))
        rows.append(f'<details class="er-arc-year" id="y{y}"{" open" if n == 0 else ""}>'
                    f'<summary><span class="er-arc-y">{y}</span><span class="er-arc-theme">{theme(group)}</span>'
                    f'<span class="er-arc-counts">{counts_line(group)}</span><span class="er-arc-open" aria-hidden="true">open &darr;</span></summary>'
                    f'<ul class="er-arc-items">{"".join(item_li(i) for i in group)}</ul></details>')
    if undated:
        group = sorted(undated, key=lambda i: (LEAD.index(i['kind']), i['title'].lower()))
        rows.append(f'<details class="er-arc-year er-arc-year--undated" id="undated">'
                    f'<summary><span class="er-arc-y">No year</span><span class="er-arc-theme">On the site without a date. '
                    f'Send me the years and they move up the bench.</span>'
                    f'<span class="er-arc-counts">{counts_line(group)}</span><span class="er-arc-open" aria-hidden="true">open &darr;</span></summary>'
                    f'<ul class="er-arc-items">{"".join(item_li(i) for i in group)}</ul></details>')
    labels = {o[0]: o[1].lower() for o in OBJECTS}
    svg = bench(counts)
    for k, v in labels.items():
        svg = svg.replace(f'data-obj="{k}" href=', f'data-obj="{k}" data-label="{v}" href=', 1)
    span = f'{order[-1]}&ndash;{order[0]}' if order else ''
    checked = status and json.load(open(LINKS, encoding='utf-8')).get('checked', '')
    body = f'''<section class="er-section er-section--first er-arc" id="archive">
<div class="er-wrap">
<div class="er-head">
<p class="er-eyebrow">The archive &middot; {span}</p>
<h1 class="er-h2">Everything on the bench.</h1>
<p class="er-lede">Jobs, builds, stages, prizes, press, writing and the crews I ran with. Newest first. Pick something up to see where it turns up.</p>
</div>
<p class="er-zine-count"><span><b>{len(kept)}</b> things</span><span><b>{len(order)}</b> years</span><span><b>{len(undated)}</b> undated</span></p>
<div class="er-bench" aria-describedby="er-bench-hint">{svg}</div>
<p class="er-bench-swipe" aria-hidden="true">Slide the bench &rarr;</p>
<p class="er-bench-hint" id="er-bench-hint"><span class="er-arc-showing" aria-live="polite"></span> <button class="er-filter er-arc-reset" type="button" hidden>Put it back</button> <button class="er-filter er-arc-share-btn" type="button">Share this view</button></p>
<dialog class="er-arc-share">
<form method="dialog">
<p class="er-eyebrow">Share</p>
<h2 class="er-arc-share-h">A link to the bench.</h2>
<p class="er-arc-share-what"></p>
<label class="er-arc-share-field">Link<input class="er-arc-share-link mono" readonly/></label>
<p class="er-arc-share-note">The link opens the bench where you left it. The filter rides in the link; the open drawers do not.</p>
<div class="er-arc-share-row">
<button class="er-btn er-arc-share-copy" type="button">Copy link</button>
<button class="er-btn er-btn--ghost er-arc-share-native" type="button" hidden>Share&hellip;</button>
<button class="er-btn er-btn--ghost" value="close">Close</button>
</div>
</form>
</dialog>
<div class="er-arc-years">
{chr(10).join(rows)}
</div>
<p class="er-note">Built from this site and from the records on <a href="https://elliotroth.me" rel="noopener" target="_blank">elliotroth.me</a>. A thing from there shows up here once its link answers{f" (last checked {checked})" if checked else ""}. Anything missing or wrong? <a href="/feedback/">Tell me</a>.</p>
</div>
</section>'''
    desc = 'Everything Elliot Roth has built, run, said and written, on one bench, year by year.'
    h = bw.page('Archive', desc, '/archive/', body, script=SCRIPT,
                scripts=('/assets/vendor/d3-7.9.0.min.js', '/assets/er-show.js'))
    return h.replace(' aria-current="page"', '')


def sitemap():
    path = os.path.join(ROOT, 'sitemap.xml')
    t = open(path, encoding='utf-8').read()
    t = re.sub(r'  <url>\s*<loc>' + re.escape(bw.SITE) + r'/archive/</loc>.*?</url>\n', '', t, flags=re.S)
    block = (f'  <url>\n    <loc>{bw.SITE}/archive/</loc>\n    <changefreq>monthly</changefreq>\n'
             f'    <priority>0.6</priority>\n  </url>\n')
    bw.write('sitemap.xml', t.replace('</urlset>', block + '</urlset>'))


def main():
    if '--refresh' in sys.argv:
        refresh()
    kept, held, status = merge(from_this_site(), from_elliotroth_me())
    bw.write('archive/index.html', page(kept, status))
    sitemap()
    lines = [f'{i["kind"]:<10} {i["year"] or "----"}  {i["title"]}  <{i["url"] or "no link"}>  -- {why}'
             for i, why in sorted(held, key=lambda h: (h[1], h[0]['kind'], h[0]['year']))]
    open(HELD, 'w', encoding='utf-8').write(
        '# Held back from /archive/. Fix these on elliotroth.me (or tell the site),\n'
        '# then run scripts/build_archive.py --refresh.\n' + '\n'.join(lines) + '\n')
    print(f'built the archive: {len(kept)} things, {len(held)} held back (archive/_src/held.txt)')


if __name__ == '__main__':
    main()
