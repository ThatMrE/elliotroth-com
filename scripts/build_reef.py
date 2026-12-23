#!/usr/bin/env python3
"""Build /reef/: everything on the site, sorted by subject, as a coral reef.

    python3 scripts/build_reef.py          # write reef/index.html
    python3 scripts/build_reef.py --check  # print what landed where, write nothing

The things are the archive's own items (scripts/build_archive.py), so the
reef has no list of its own: add work anywhere on the site, rebuild, and it
grows. reef/_src/reef.json holds the corals (topics) and the rules that put
an item on one. Each coral is a subject; each fish is one item, and its
species is the kind of thing it is.

The page is complete without scripts: every coral is a section with its
things as links. assets/er-reef.js draws the water over that when it can.
"""
import html
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_writing as bw  # noqa: E402
import build_research as br  # noqa: E402
import build_archive as ba  # noqa: E402

ROOT = bw.ROOT
CFG = os.path.join(ROOT, 'reef', '_src', 'reef.json')
esc = bw.esc
FORMS = ('branch', 'fan', 'brain', 'table', 'tube')
COLOURS = ('seafoam', 'coral', 'sand', 'lilac', 'gold')  # the reef's own calm palette
BODIES = ('seafoam', 'coral', 'lilac', 'gold')  # a pale coral reads as a bleached one
SHOWN = 6  # things listed before the fold of a coral's card

# One species per object on the archive's bench: body colour, stripe colour
# (or none), length and height relative to the plainest fish.
SPECIES = {
    'build': ('gold', '', 1.0, 1.0),
    'experiment': ('gold', 'coral', 0.9, 0.8),
    'role': ('sand', '', 1.5, 1.15),
    'stage': ('coral', '', 1.0, 1.5),
    'prize': ('coral', 'gold', 1.1, 1.0),
    'press': ('sand', 'coral', 0.8, 0.9),
    'writing': ('sand', 'seafoam', 1.25, 0.7),
    'site': ('seafoam', 'sand', 0.65, 0.9),
    'community': ('lilac', 'sand', 0.9, 1.1),
}


def fail(msg):
    sys.exit(f'build_reef: {msg}')


def site_groups():
    """Website title -> the group Elliot filed it under on /portfolio/websites/."""
    page = open(os.path.join(ROOT, 'portfolio', 'websites', 'index.html'), encoding='utf-8').read()
    groups, cur = {}, None
    for m in re.finditer(r'<(h[23])[^>]*>(.*?)</\1>', page, re.S):
        t = html.unescape(re.sub(r'<[^>]+>', '', m.group(2))).strip()
        if m.group(1) == 'h2':
            cur = t
        elif cur:
            groups[t] = cur
    return groups


def load():
    cfg = json.load(open(CFG, encoding='utf-8'))
    topics = cfg['topics']
    keys = [t['key'] for t in topics]
    if len(set(keys)) != len(keys):
        fail('two corals share a key')
    for t in topics:
        if t.get('form') not in FORMS:
            fail(f'{t["key"]}: form must be one of {", ".join(FORMS)}')
        if t.get('colour') not in BODIES:
            fail(f'{t["key"]}: colour must be one of {", ".join(BODIES)}')
        if t.get('tip') not in COLOURS:
            fail(f'{t["key"]}: tip must be one of {", ".join(COLOURS)}')
        t['_match'] = [re.compile(p, re.I) for p in t.get('match', [])]
    return cfg, topics


def place(items, cfg, topics):
    """Put every item on one coral. Returns {key: [items]} in topic order."""
    groups = site_groups()
    cats = {f'/research/{p["slug"]}/': p['category'] for p in br.load()[1]}
    skip = set(cfg.get('exclude_site_groups', []))
    reef = {t['key']: [] for t in topics}
    for i in items:
        group = groups.get(i['title']) if i['kind'] == 'site' else None
        if group in skip:
            continue
        cat = cats.get(i['url']) if i['kind'] == 'experiment' else None
        words = f'{i["title"]} {i.get("note", "")}'
        home = (next((t for t in topics if cat and cat in t.get('research', ())), None)
                or next((t for t in topics if group and group in t.get('sites', ())), None)
                or next((t for t in topics if any(r.search(words) for r in t['_match'])), None)
                or next((t for t in topics if i['kind'] in t.get('kinds', ())), None))
        if not home:
            fail(f'nothing in reef.json claims "{i["title"]}" ({i["kind"]}). Add a rule for it.')
        reef[home['key']].append(i)
    for key, things in reef.items():
        if not things:
            fail(f'the coral "{key}" has nothing on it. Remove it or fix its rules.')
        things.sort(key=lambda i: (-(int(i['year']) if i['year'] else 0), i['title'].lower()))
    return reef


def obj(i):
    return ba.KIND_OBJ[i['kind']]


def thing_li(i, n):
    ext = i['url'].startswith('http')
    attrs = ' rel="noopener" target="_blank"' if ext else ''
    name = (f'<a href="{esc(i["url"])}"{attrs}>{esc(i["title"])}{" &#8599;" if ext else ""}</a>'
            if i['url'] else f'<b>{esc(i["title"])}</b>')
    tag = 'stage' if i['kind'] == 'talk' else ba.NOUN[i['kind']][0]
    meta = f'{tag} &middot; {esc(i["year"])}' if i['year'] else tag
    return (f'<li data-f="{n}"><span aria-hidden="true" class="er-reef-fish er-reef-fish--{obj(i)}"></span>'
            f'<span class="er-reef-t">{name}<span class="er-reef-meta">{meta}</span></span></li>')


def tally(things):
    c = {}
    for i in things:
        c[i['kind']] = c.get(i['kind'], 0) + 1
    parts = []
    for k in ba.LEAD:
        if k in c:
            one, many = ba.NOUN[k]
            if k == 'talk':
                one, many = 'stage', 'stages'
            parts.append(f'{c[k]} {one if c[k] == 1 else many}')
    return ', '.join(parts)


def page(topics, reef):
    total = sum(len(v) for v in reef.values())
    labels = {o[0]: o[1] for o in ba.OBJECTS}
    species = [o[0] for o in ba.OBJECTS]
    counts = {s: 0 for s in species}
    fish, cards, n = [], [], 0
    for ti, t in enumerate(topics):
        things = reef[t['key']]
        rows = []
        for i in things:
            rows.append(thing_li(i, n))
            fish.append([ti, species.index(obj(i))])
            counts[obj(i)] += 1
            n += 1
        more = ''
        if len(rows) > SHOWN + 2:
            rest = len(rows) - SHOWN
            more = (f'<details class="er-reef-more"><summary>{rest} more</summary>'
                    f'<ul class="er-reef-list">{"".join(rows[SHOWN:])}</ul></details>')
            rows = rows[:SHOWN]
        cards.append(
            f'<section class="er-reef-topic" data-topic="{ti}" id="{esc(t["key"])}">\n<div class="er-reef-card">'
            f'<p class="er-eyebrow">Coral {ti + 1:02d} of {len(topics):02d}</p>'
            f'<h2 class="er-reef-h">{esc(t["label"])}</h2>'
            f'<p class="er-reef-count"><b>{len(things)}</b> fish: {tally(things)}</p>'
            # open, so the list is there without scripts; on a phone the script folds it to a caption
            f'<details class="er-reef-things" open><summary>The {len(things)} things</summary>'
            f'<ul class="er-reef-list">{"".join(rows)}</ul>{more}</details></div>\n</section>')
    nav = ''.join(f'<li><a href="#{esc(t["key"])}"><b>{esc(t["label"])}</b> '
                  f'<span class="er-pill-year">{len(reef[t["key"]])}</span></a></li>' for t in topics)
    legend = ''.join(f'<li><span aria-hidden="true" class="er-reef-fish er-reef-fish--{s}"></span>'
                     f'{esc(labels[s])} <span class="er-reef-meta">{counts[s]}</span></li>'
                     for s in species if counts[s])
    data = {
        'topics': [dict(key=t['key'], label=t['label'], form=t['form'], colour=t['colour'], tip=t['tip'],
                        n=len(reef[t['key']])) for t in topics],
        'species': [dict(key=s, body=SPECIES[s][0], stripe=SPECIES[s][1], long=SPECIES[s][2],
                         tall=SPECIES[s][3]) for s in species],
        'fish': fish,
    }
    blob = json.dumps(data, separators=(',', ':')).replace('</', '<\\/')
    body = f'''<section class="er-reef" id="reef">
<div class="er-reef-stage">
<canvas aria-hidden="true" class="er-reef-canvas"></canvas>
</div>
<div class="er-reef-flow">
<header class="er-reef-intro">
<div class="er-reef-card er-reef-card--intro">
<p class="er-eyebrow">The reef</p>
<h1 class="er-h2">Everything I do, <span class="er-reef-a">grown into</span> <span class="er-reef-b">one reef.</span></h1>
<p class="er-lede">Each coral is a subject. Each fish is one thing I built, wrote, said or won, and it lives on the coral it belongs to. Scroll to swim.</p>
<p class="er-zine-count"><span><b>{total}</b> fish</span><span><b>{len(topics)}</b> corals</span><span><b>{sum(1 for s in species if counts[s])}</b> species</span></p>
<nav aria-label="Corals"><ul class="er-reef-nav">{nav}</ul></nav>
<p class="er-eyebrow er-reef-key">Who lives here</p>
<ul class="er-reef-legend">{legend}</ul>
</div>
</header>
{chr(10).join(cards)}
<footer class="er-reef-outro">
<div class="er-reef-card">
<p class="er-eyebrow">Surfacing</p>
<p class="er-reef-note">The fish are sorted by Elliot&rsquo;s own groupings first, then by the words in their titles. One on the wrong coral? <a href="/feedback/">Tell me</a>. For the same things in date order, open <a href="/archive/">the archive</a>.</p>
</div>
</footer>
</div>
<button aria-pressed="false" class="er-reef-pause" hidden type="button">Pause the water</button>
<script id="er-reef-data" type="application/json">{blob}</script>
</section>'''
    desc = (f'Everything Elliot Roth does, sorted by subject and grown into one coral reef: '
            f'{total} things on {len(topics)} corals.')
    head = ('\n<link href="/assets/er-reef.css" rel="stylesheet"/>'
            '\n<script src="/assets/er-reef.js" type="module"></script>')
    h = bw.page('The reef', desc, '/reef/', body, extra_head=head)
    h = h.replace(' aria-current="page"', '')
    return h.replace('<article class="sections er-zine" id="sections">', '<article class="sections er-reefpage" id="sections">')


def sitemap():
    path = os.path.join(ROOT, 'sitemap.xml')
    t = open(path, encoding='utf-8').read()
    t = re.sub(r'  <url>\s*<loc>' + re.escape(bw.SITE) + r'/reef/</loc>.*?</url>\n', '', t, flags=re.S)
    block = (f'  <url>\n    <loc>{bw.SITE}/reef/</loc>\n    <changefreq>monthly</changefreq>\n'
             f'    <priority>0.7</priority>\n  </url>\n')
    bw.write('sitemap.xml', t.replace('</urlset>', block + '</urlset>'))


def main():
    cfg, topics = load()
    kept, _held, _status = ba.merge(ba.from_this_site(), ba.from_elliotroth_me())
    reef = place(kept, cfg, topics)
    if '--check' in sys.argv:
        for t in topics:
            print(f'\n## {t["label"]} ({len(reef[t["key"]])})')
            for i in reef[t['key']]:
                print(f'  {i["kind"]:<10} {i["year"] or "----"}  {i["title"]}')
        return
    bw.write('reef/index.html', page(topics, reef))
    sitemap()
    sizes = ', '.join(f'{t["key"]} {len(reef[t["key"]])}' for t in topics)
    print(f'built the reef: {sum(len(v) for v in reef.values())} fish on {len(topics)} corals ({sizes})')


if __name__ == '__main__':
    main()
