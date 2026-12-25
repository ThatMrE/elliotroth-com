#!/usr/bin/env python3
"""Build the reef that opens the homepage: everything on the site, sorted by
subject, as a coral reef.

    python3 scripts/build_reef.py          # rewrite the reef block in index.html
    python3 scripts/build_reef.py --check  # print what landed where, write nothing

The script owns exactly one block in index.html, between the reef:start and
reef:end comments, and the two lines in its head that load the reef's
stylesheet and script. It refuses to run unless each marker appears once.

The things are the archive's own items (scripts/build_archive.py), so the
reef has no list of its own: add work anywhere on the site, rebuild, and it
grows. reef/_src/reef.json holds the corals (topics) and the rules that put
an item on one. Each coral is a subject; each fish is one item, and its
species is the kind of thing it is.

The block is complete without scripts: every coral is a card whose things
unfold as links. assets/er-reef.js draws the water over that when it can.

Run it last: it reads the archive's items, which are read from the rest of
the homepage, the writing and the research.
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
PAGE = os.path.join(ROOT, 'index.html')
START, END = '<!-- reef:start -->', '<!-- reef:end -->'
HEAD = ('<link href="/assets/er-reef.css" rel="stylesheet"/>\n'
        '<script src="/assets/er-reef.js" type="module"></script>')
esc = bw.esc
FORMS = ('branch', 'fan', 'brain', 'table', 'tube')
BODIES = ('ochre', 'olive', 'violet', 'rust', 'rose', 'lemon', 'lavender')  # real reef colours
COLOURS = BODIES + ('cream', 'sky')  # tips may be pale; a pale body reads as a bleached coral
SHOWN = 6  # things listed before the fold of a coral's card

# One species per object on the archive's bench: body colour, stripe colour
# (or none), length and height relative to the plainest fish.
SPECIES = {  # after real reef fish
    'build': ('lemon', '', 1.0, 1.0),            # yellow tang
    'experiment': ('rust', 'cream', 0.9, 0.8),   # clownfish
    'role': ('silver', '', 1.5, 1.15),           # snapper
    'stage': ('sky', 'lemon', 1.0, 1.5),         # blue tang
    'prize': ('lemon', 'ink', 1.1, 1.0),         # butterflyfish
    'press': ('silver', 'ink', 0.8, 0.9),        # sergeant major
    'writing': ('violet', 'lemon', 1.25, 0.7),   # royal gramma
    'site': ('sky', '', 0.65, 0.9),              # blue chromis
    'community': ('rose', 'cream', 0.9, 1.1),    # anthias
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


def block(topics, reef):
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
            # folded, so the homepage is short without scripts; the script unfolds it where there is room
            f'<details class="er-reef-things"><summary>The {len(things)} things</summary>'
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
    # The headline, the two buttons and the sticker are the old hero's, word for word.
    return f'''<section class="er-reef" id="reef">
<div class="er-reef-stage">
<canvas aria-hidden="true" class="er-reef-canvas"></canvas>
</div>
<div class="er-reef-flow">
<header class="er-reef-intro">
<div class="er-reef-card er-reef-card--intro">
<div class="sqsrte-scaled-text"><h1>Storyteller. <br/><span class="er-reef-a">Inventor.</span> <br/><span class="er-reef-b">Community Builder.</span></h1></div>
<p class="er-lede">Everything I do, grown into one reef. Each coral is a subject. Each fish is one thing I built, wrote, said or won. Scroll to swim.</p>
<p class="er-hero-cta"><a href="/contact/#talks">Book me to speak</a><a href="/contact/#advice">Hire me to consult</a></p>
<p class="er-hero-note"><span class="er-sticker" data-er-availability>Booking now &middot; SF &middot; will travel</span></p>
<p class="er-zine-count"><span><b>{total}</b> fish</span><span><b>{len(topics)}</b> corals</span><span><b>{sum(1 for s in species if counts[s])}</b> species</span></p>
<nav aria-label="Corals"><ul class="er-reef-nav">{nav}</ul></nav>
<p class="er-eyebrow er-reef-key">Who lives here</p>
<ul class="er-reef-legend">{legend}</ul>
<p class="er-reef-skip"><a href="#whoami">Skip the reef</a></p>
</div>
</header>
{chr(10).join(cards)}
<footer class="er-reef-outro">
<div class="er-reef-card">
<p class="er-eyebrow">Surfacing</p>
<p class="er-reef-note">Sorted by my own groupings first, then by the words in each title. One on the wrong coral? <a href="/feedback/">Tell me</a>. For the same things in date order, open <a href="/archive/">the archive</a>.</p>
</div>
</footer>
</div>
<button aria-pressed="false" class="er-reef-pause" hidden type="button">Pause the water</button>
<script id="er-reef-data" type="application/json">{blob}</script>
</section>'''


def install(html):
    """Put the block between its markers in index.html, and its two lines in the head."""
    page = open(PAGE, encoding='utf-8').read()
    for mark in (START, END):
        if page.count(mark) != 1:
            fail(f'index.html must hold {mark} exactly once (found {page.count(mark)})')
    i, j = page.index(START) + len(START), page.index(END)
    if i > j:
        fail('the reef markers in index.html are the wrong way round')
    rest = page[:i] + page[j:]
    ids = re.findall(r'\bid="([^"]+)"', html)
    clash = sorted(set(ids) & set(re.findall(r'\bid="([^"]+)"', rest)) | {x for x in ids if ids.count(x) > 1})
    if clash:
        fail(f'these ids would appear twice on the homepage: {", ".join(clash)}. Rename the coral.')
    page = page[:i] + '\n' + html + '\n' + page[j:]
    if '/assets/er-reef.js' not in page:
        frame = '<link href="/assets/er-frame.css" rel="stylesheet"/>'
        if page.count(frame) != 1:
            fail('cannot find where to load the reef in the head of index.html')
        page = page.replace(frame, frame + '\n' + HEAD)
    bw.write('index.html', page)


def sitemap():
    """The reef has no address of its own any more: /reef/ redirects to the homepage."""
    path = os.path.join(ROOT, 'sitemap.xml')
    t = open(path, encoding='utf-8').read()
    cut = re.sub(r'  <url>\s*<loc>' + re.escape(bw.SITE) + r'/reef/</loc>.*?</url>\n', '', t, flags=re.S)
    if cut != t:
        bw.write('sitemap.xml', cut)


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
    install(block(topics, reef))
    sitemap()
    sizes = ', '.join(f'{t["key"]} {len(reef[t["key"]])}' for t in topics)
    print(f'built the reef: {sum(len(v) for v in reef.values())} fish on {len(topics)} corals ({sizes})')


if __name__ == '__main__':
    main()
