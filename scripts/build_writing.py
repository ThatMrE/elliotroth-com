#!/usr/bin/env python3
"""Build the writing section of elliotroth.com.

    python3 scripts/build_writing.py

Run it from the repository root after adding or editing anything in
writing/_src/. It reads

    writing/_src/*.md            one file per piece hosted on this site
    writing/_src/elsewhere.json  pieces that live elsewhere: the older Medium
                                 posts and the Substack dispatches
    writing/_src/desk.json       optional: works in progress, shown as
                                 progress bars (see CLAUDE.md)
    writing/_src/books.json      optional: the books (a poem can belong to one; they also fill the book shelves)

and writes plain HTML that is committed like every other page:

    writing/index.html           the zine: counter, start here, the full index
    writing/<slug>/index.html    one page per hosted piece
    writing/feed.xml             RSS, full text
    sitemap.xml                  its /writing/ entries are replaced
    index.html                   the strip between the writing:latest markers
    mind/index.html              the mind map: the writing and the homepage's
                                 back catalog as one graph, and as a list

Standard library only. No build step runs on Netlify; the output is the site.
"""
import datetime as dt
import html
import json
import os
import re
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'writing', '_src')
OUT = os.path.join(ROOT, 'writing')
SITE = 'https://elliotroth.com'
SUBSTACK = 'https://elliotroth.substack.com'


def vt(kind, slug):
    """A view-transition-name unique to this piece or experiment."""
    safe = re.sub(r'[^A-Za-z0-9_-]', '-', slug)
    return f'er-{kind}-{safe}'
WPM = 230

SHELVES = {  # key: (label, one line for the index)
    'essays': ('Essays', 'Arguments, mostly with myself.'),
    'fiction': ('Fiction', 'Short stories, usually from a one-line prompt.'),
    'poetry': ('Poetry', 'Poems from the books. Press play and the vowels pick the notes.'),
    'field-notes': ('Field notes', 'Experiments, builds and the occasional useful list.'),
    'personal': ('Personal', 'Things that happened to me.'),
    'archive': ('Medium archive', 'Older pieces, still on Medium.'),
    'dispatches': ('Dispatches', 'The weekly letter, on Substack.'),
}
REQUIRED = ('no', 'slug', 'title', 'date', 'shelf')
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()


def fail(msg):
    sys.exit('build_writing: ' + msg)


# ------------------------------------------------------------------ sources

def read_piece(path):
    raw = open(path, encoding='utf-8').read()
    m = re.match(r'---\n(.*?)\n---\n', raw, re.S)
    if not m:
        fail(f'{path}: no front matter (a block between two --- lines)')
    meta = {}
    for line in m.group(1).splitlines():
        if line.strip():
            k, _, v = line.partition(':')
            meta[k.strip()] = v.strip()
    meta['body'] = raw[m.end():]
    meta['path'] = path
    meta.setdefault('slug', os.path.splitext(os.path.basename(path))[0])
    return meta


def load():
    pieces = [read_piece(os.path.join(SRC, f)) for f in sorted(os.listdir(SRC))
              if f.endswith('.md') and not f.startswith('_')]  # _template.md and friends are skipped
    pieces = [p for p in pieces if p.get('draft', '').lower() not in ('true', 'yes', '1')]
    elsewhere = json.load(open(os.path.join(SRC, 'elsewhere.json'), encoding='utf-8'))
    books_path = os.path.join(SRC, 'books.json')
    books = json.load(open(books_path, encoding='utf-8')) if os.path.exists(books_path) else []
    by_key = {b['key']: b for b in books}
    taken = {int(p['no']) for p in pieces if p.get('no')} | {e['no'] for e in elsewhere if 'no' in e}
    for p in pieces:  # a new piece without a number gets the next one, written back to its file
        if not p.get('no'):
            p['no'] = str(max(taken) + 1 if taken else 0)
            taken.add(int(p['no']))
            raw = open(p['path'], encoding='utf-8').read()
            open(p['path'], 'w', encoding='utf-8').write(raw.replace('---\n', f'---\nno: {p["no"]}\n', 1))
            print(f'  numbered {os.path.basename(p["path"])} as No. {p["no"]}')
    for p in pieces:
        for k in REQUIRED:
            if not p.get(k):
                fail(f'{p["path"]}: missing "{k}" in front matter')
        if p['shelf'] not in SHELVES or p['shelf'] in ('archive', 'dispatches'):
            fail(f'{p["path"]}: shelf must be one of essays, fiction, poetry, field-notes, personal')
        p['no'] = int(p['no'])
        if p['shelf'] == 'poetry':  # verse keeps its line breaks; no markdown is read inside it
            p['html'], p['verse'] = render_poem(p['body'])
            p['lines'] = len(p['verse'])
            if p.get('book'):
                if p['book'] not in by_key:
                    fail(f'{p["path"]}: book "{p["book"]}" is not a key in writing/_src/books.json')
                p['book'] = by_key[p['book']]
        else:
            p['html'] = render(p['body'], p['slug'])
        p['words'] = count_words(' '.join(p['verse'])) if p['shelf'] == 'poetry' else count_words(p['body'])
    nos = [p['no'] for p in pieces] + [e['no'] for e in elsewhere if 'no' in e]
    dupes = sorted({n for n in nos if nos.count(n) > 1})
    if dupes:
        fail(f'two pieces share a number: {dupes}')
    slugs = [p['slug'] for p in pieces]
    if len(set(slugs)) != len(slugs):
        fail('two pieces share a slug')
    desk_path = os.path.join(SRC, 'desk.json')
    desk = json.load(open(desk_path, encoding='utf-8')) if os.path.exists(desk_path) else []
    return pieces, elsewhere, desk, books


# ----------------------------------------------------------------- markdown

def esc(s):
    return html.escape(s, quote=True)


def inline(text):
    codes = []

    def keep_code(m):
        codes.append(m.group(1))
        return f'\x00{len(codes) - 1}\x00'

    text = re.sub(r'`([^`]+)`', keep_code, text)
    text = text.replace('\\*', '\x01')
    text = esc(text)

    def link(m):
        label, url = m.group(1), m.group(2)
        external = url.startswith('http') and not url.startswith(SITE)
        rel = ' rel="noopener" target="_blank"' if external else ''
        return f'<a href="{url}"{rel}>{label}</a>'

    text = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', link, text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'(?<![\w/])_(?!\s)(.+?)(?<!\s)_(?![\w])', r'<em>\1</em>', text)
    text = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', text)
    text = text.replace('  \n', '<br/>\n').replace('\x01', '*')
    return re.sub(r'\x00(\d+)\x00', lambda m: f'<code>{esc(codes[int(m.group(1))])}</code>', text)


def image_size(path):
    """(width, height) of a PNG, GIF or JPEG on disk, or None."""
    try:
        with open(path, 'rb') as f:
            head = f.read(26)
            if head[:8] == b'\x89PNG\r\n\x1a\n':
                return struct.unpack('>II', head[16:24])
            if head[:6] in (b'GIF87a', b'GIF89a'):
                return struct.unpack('<HH', head[6:10])
            if head[:2] == b'\xff\xd8':
                f.seek(2)
                while True:
                    marker, = struct.unpack('>H', f.read(2))
                    size, = struct.unpack('>H', f.read(2))
                    if 0xFFC0 <= marker <= 0xFFCF and marker not in (0xFFC4, 0xFFC8, 0xFFCC):
                        h, w = struct.unpack('>xHH', f.read(5))
                        return w, h
                    f.seek(size - 2, 1)
    except (OSError, struct.error):
        return None
    return None


def figure(alt, src, cap):
    capt = f'<figcaption>{inline(cap)}</figcaption>' if cap else ''
    if src.endswith('.mp4'):
        poster = src[:-4] + '.jpg'
        has_poster = os.path.exists(os.path.join(ROOT, poster.lstrip('/')))
        return (f'<figure class="er-fig er-fig--clip"><video autoplay="" loop="" muted="" playsinline="" preload="metadata"'
                + (f' poster="{poster}"' if has_poster else '')
                + f' src="{src}"' + (f' aria-label="{esc(alt)}"' if alt else '') + f'></video>{capt}</figure>')
    size = image_size(os.path.join(ROOT, src.lstrip('/'))) if src.startswith('/') else None
    dims = f' width="{size[0]}" height="{size[1]}"' if size else ''
    return f'<figure class="er-fig"><img alt="{esc(alt)}" decoding="async" loading="lazy" src="{src}"{dims}/>{capt}</figure>'


def render(md, slug=''):
    out = []
    for block in re.split(r'\n\s*\n', md.strip()):
        b = block.strip('\n')
        if not b.strip():
            continue
        m = re.fullmatch(r'!\[([^\]]*)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)', b.strip())
        if m:
            out.append(figure(m.group(1), m.group(2), m.group(3)))
            continue
        m = re.fullmatch(r'\[Video\]\((https://www\.youtube-nocookie\.com/embed/[^)\s]+)\)', b.strip())
        if m:
            out.append(f'<figure class="er-fig"><div class="er-video"><iframe allow="encrypted-media; picture-in-picture" '
                       f'allowfullscreen="" loading="lazy" referrerpolicy="strict-origin-when-cross-origin" '
                       f'src="{esc(m.group(1))}" title="Video"></iframe></div></figure>')
            continue
        if b.lstrip().startswith('<'):
            out.append(b)
            continue
        if re.fullmatch(r'\s*(-{3,}|\*{3,})\s*', b):
            out.append('<hr/>')
            continue
        m = re.match(r'(#{2,4}) (.*)', b)
        if m and '\n' not in b:
            n = min(len(m.group(1)), 3)
            out.append(f'<h{n}>{inline(m.group(2).strip())}</h{n}>')
            continue
        lines = b.split('\n')
        if all(l.startswith('>') for l in lines):
            inner = '\n'.join(re.sub(r'^> ?', '', l) for l in lines)
            out.append(f'<blockquote>{render(inner, slug)}</blockquote>')
            continue
        if all(re.match(r'[-*] ', l) for l in lines):
            out.append('<ul>' + ''.join(f'<li>{inline(l[2:])}</li>' for l in lines) + '</ul>')
            continue
        if all(re.match(r'\d+\. ', l) for l in lines):
            items = [re.sub(r'^\d+\. ', '', l) for l in lines]
            out.append('<ol>' + ''.join(f'<li>{inline(i)}</li>' for i in items) + '</ol>')
            continue
        out.append(f'<p>{inline(b)}</p>')
    return '\n'.join(out)


def render_poem(text):
    """Verse, set the way the book sets it. A blank line ends a stanza; every other
    line break is kept. Leading spaces indent a line. Inside a line, a run of two or
    more spaces is a gap as wide as those spaces (a tab stop on the page). A stanza
    whose first line is [right] is set flush right, and a line that starts with
    [spread] is spread across the whole measure at its gaps.
    Returns (html, the lines as plain text, gaps closed up)."""
    stanzas, verse = [], []
    for block in re.split(r'\n[ \t]*\n', text.strip('\n')):
        lines = [l.rstrip().expandtabs(4) for l in block.split('\n') if l.strip()]
        right = bool(lines) and lines[0].strip() == '[right]'
        lines = lines[1:] if right else lines
        if not lines:
            continue
        out = []
        for l in lines:
            if l.startswith('[spread] '):
                parts = [p for p in re.split(r'\s{2,}', l[len('[spread] '):].strip()) if p]
                out.append('<span class="er-line er-line--spread">'
                           + ' '.join(f'<span>{esc(p)}</span>' for p in parts) + '</span>')
                verse.append(' '.join(parts))
                continue
            lead = len(l) - len(l.lstrip(' '))
            body = re.sub(r' {2,}', lambda m: f'\x00{len(m.group(0))}\x00', l.strip())
            body = re.sub(r'\x00(\d+)\x00', lambda m: f'<span class="er-gap" style="width:{int(m.group(1)) * 0.27:.2f}em"> </span>',
                          esc(body))
            out.append(f'<span class="er-line">{" " * lead}{body}</span>')
            verse.append(re.sub(r'\s+', ' ', l.strip()))
        cls = 'er-stanza er-stanza--right' if right else 'er-stanza'
        stanzas.append(f'<p class="{cls}">' + '<br/>\n'.join(out) + '</p>')
    return '<div class="er-poem">\n' + '\n'.join(stanzas) + '\n</div>', verse


def count_words(md):
    t = re.sub(r'!\[[^\]]*\]\([^)]*\)|\[Video\]\([^)]*\)', ' ', md)
    t = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', t)
    return len(re.findall(r"[\w’'-]+", t))


# -------------------------------------------------------------------- dates

def parse_date(s):
    parts = [int(x) for x in s.split('-')]
    return dt.date(parts[0], parts[1] if len(parts) > 1 else 1, parts[2] if len(parts) > 2 else 1)


def book_when(b):
    """When a book is from, in words. A book written long before it came out (allograft:
    written 2015, published 2024) carries `written` as well, and says both."""
    if b.get('written') and b['written'] != b['published']:
        return f'written {long_date(b["written"])}, out {long_date(b["published"])}'
    return long_date(b['published'])


def book_year(b):
    """The year a book hangs on in the mind map and the archive: the year it was written,
    where that is known, so it sits with its own poems."""
    return (b.get('written') or b['published'])[:4]


def long_date(s):
    parts = s.split('-')
    if len(parts) == 1:
        return parts[0]
    if len(parts) == 2:
        return f'{MONTHS[int(parts[1]) - 1]} {parts[0]}'
    return f'{int(parts[2])} {MONTHS[int(parts[1]) - 1]} {parts[0]}'


def short_date(s):
    parts = s.split('-')
    return parts[0] if len(parts) == 1 else f'{MONTHS[int(parts[1]) - 1]} {parts[0]}'


def num(n):
    return f'no. {int(n):03d}'


def excerpt(p, limit=150):
    """An explicit excerpt, else the dek, else the prompt, else the opening of the first paragraph."""
    if p.get('excerpt'):
        return p['excerpt']
    if p.get('dek'):
        return p['dek']
    if p.get('prompt'):
        return 'Prompt: ' + p['prompt']
    if p.get('shelf') == 'poetry':  # a poem is quoted by its first two lines
        return ' / '.join(p['verse'][:2])
    for para in re.findall(r'<p>(.*?)</p>', p['html'], re.S):
        text = html.unescape(re.sub(r'<[^>]+>', '', para)).strip()
        if len(text) > 40:
            return text if len(text) <= limit else text[:limit].rsplit(' ', 1)[0].rstrip(',;:') + '\u2026'
    return ''


def minutes(words):
    return max(1, round(words / WPM))


# -------------------------------------------------------------------- shell

def shell():
    """Head and foot of the site, taken from 404.html so the header, nav,
    footer, theme CSS and the flyer layer match every other page."""
    page = open(os.path.join(ROOT, '404.html'), encoding='utf-8').read()
    i, j = page.index('<main '), page.index('</main>') + len('</main>')
    return page[:i], page[j:]


HEAD, FOOT = shell()


def page(title, desc, path, body, kind='website', extra_head='', script='', body_class='', scripts=()):
    url = SITE + path
    full = f'{title} — Elliot Roth' if title else 'Elliot Roth'
    h = HEAD
    h = re.sub(r'<title>.*?</title>', f'<title>{esc(full)}</title>', h, count=1)
    for attr in ('property="og:title"', 'itemprop="name"', 'name="twitter:title"'):
        h = re.sub(r'<meta content="[^"]*" ' + re.escape(attr) + '/>', f'<meta content="{esc(full)}" {attr}/>', h)
    for attr in ('property="og:url"', 'itemprop="url"', 'name="twitter:url"'):
        h = re.sub(r'<meta content="[^"]*" ' + re.escape(attr) + '/>', f'<meta content="{url}" {attr}/>', h)
    h = re.sub(r'<meta content="[^"]*" property="og:type"/>', f'<meta content="{kind}" property="og:type"/>', h)
    for attr in ('name="description"', 'property="og:description"', 'name="twitter:description"'):
        h = re.sub(r'<meta content="[^"]*" ' + re.escape(attr) + '/>',
                   f'<meta content="{esc(desc)}" {attr}/>', h)
    h = re.sub(r'<link href="[^"]*" rel="canonical"/>', f'<link href="{url}" rel="canonical"/>', h, count=1)
    h = h.replace('<link href="/assets/er-custom.css" rel="stylesheet"/>',
                  '<link href="/assets/er-custom.css" rel="stylesheet"/>\n'
                  f'<link href="{SITE}/writing/feed.xml" rel="alternate" title="Elliot Roth: writing" type="application/rss+xml"/>'
                  + extra_head, 1)
    if path.startswith('/writing'):
        h = h.replace('<a href="/writing/">Writing</a>',
                      '<a aria-current="page" href="/writing/">Writing</a>', 1)
    if body_class:
        h = h.replace('<body class="', f'<body class="{body_class} ', 1)
    main = (f'<main class="container" id="page" role="main">\n<article class="sections er-zine" id="sections">\n'
            f'{body}\n</article>\n</main>')
    tags = ''.join(f'\n<script defer="" src="{src}"></script>' for src in scripts)
    return h + main + tags + (f'\n<script>{script}</script>' if script else '') + FOOT


def write(path, text):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'w', encoding='utf-8') as f:
        f.write(text)


# The sign-up form for the weekly letter. It is a plain GET to Substack's own
# subscribe page, which opens with the address filled in; the reader presses
# Subscribe there. No script, no embed, and this site never sees the address.
# One per page (the field's id), and it replaces a "subscribe on Substack"
# link rather than sitting beside one.
LETTER = f'''<form action="{SUBSTACK}/subscribe" class="er-letter" method="get" rel="noopener" target="_blank">
<label for="er-letter-email">Your email</label>
<div class="er-letter-row">
<input autocomplete="email" id="er-letter-email" inputmode="email" name="email" placeholder="you@example.com" required type="email">
<button class="er-btn" type="submit">Subscribe</button>
</div>
<p class="er-letter-note">This opens Substack with your address filled in. Press Subscribe there to finish.</p>
</form>'''

SUBSCRIBE = f'''<section class="er-section er-zine-sub" id="subscribe">
<div class="er-wrap er-wrap--read">
<p class="er-eyebrow">Get the next one</p>
<p class="er-zine-sub-line">New pieces go up here first. The weekly letter goes out on Substack.</p>
{LETTER}
<div class="er-actions">
<a class="er-btn er-btn--ghost" href="/writing/feed.xml">RSS</a>
<a class="er-btn er-btn--ghost" href="/writing/">Back to the zine</a>
</div>
</div>
</section>'''

# under reduced motion the looping clips stop where they are
PAUSE_SCRIPT = ("(function(){var m=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)');"
                "function f(){document.querySelectorAll('.er-fig video').forEach(function(v){"
                "if(m&&m.matches){v.pause();v.removeAttribute('autoplay');v.controls=true;}});}"
                "f();if(m&&m.addEventListener)m.addEventListener('change',f);})();")


# -------------------------------------------------------------------- pages

def piece_page(p, total, prev, nxt):
    shelf = SHELVES[p['shelf']][0]
    mins = minutes(p['words'])
    dek = f'<p class="er-specimen-dek">{inline(p["dek"])}</p>' if p.get('dek') else ''
    prompt = (f'<aside class="er-prompt"><span class="er-prompt-k">Prompt</span>'
              f'<p>{inline(p["prompt"])}</p></aside>') if p.get('prompt') else ''
    poem = p['shelf'] == 'poetry'
    length = (f'{p["lines"]} lines &middot; {p["words"]:,} words' if poem
              else f'{mins} min &middot; {p["words"]:,} words')
    origin = ''
    if poem and isinstance(p.get('book'), dict):
        b = p['book']
        buy = (f' <a href="{esc(b["buy"])}" rel="noopener" target="_blank">The whole book is on {esc(b.get("store", "sale"))}</a>.'
               if b.get('buy') else '')
        origin = (f'<aside class="er-origin">From <a href="/writing/#books">{esc(b["title"])}</a>, '
                  f'a book of poems, {book_when(b)}.{buy}</aside>')
    elif p.get('origin_url'):
        origin = (f'<aside class="er-origin">First published on <a href="{esc(p["origin_url"])}" rel="noopener" '
                  f'target="_blank">{esc(p.get("origin", "the web"))}</a>, {long_date(p["date"])}.</aside>')
    tags = ''
    if p.get('tags'):
        tags = '<ul class="er-zine-tags">' + ''.join(
            f'<li>{esc(t.strip())}</li>' for t in p['tags'].split(',') if t.strip()) + '</ul>'

    def step(q, rel):
        if not q:
            return ''
        if rel == 'prev':
            return (f'<a href="/writing/{q["slug"]}/" rel="prev"><span class="er-pager-k">&larr; {num(q["no"])}</span>'
                    f'<span class="er-pager-t">{esc(q["title"])}</span></a>')
        return (f'<a href="/writing/{q["slug"]}/" rel="next"><span class="er-pager-k">{num(q["no"])} &rarr;</span>'
                f'<span class="er-pager-t">{esc(q["title"])}</span></a>')

    body = f'''<section class="er-section er-section--light er-section--first er-zine-page" id="top">
<div class="er-wrap er-wrap--read">
<nav aria-label="Breadcrumb" class="er-zine-crumb"><a href="/writing/">the zine</a> <span aria-hidden="true">/</span> <a href="/writing/#{p['shelf']}">{shelf.lower()}</a></nav>
<header class="er-specimen-card">
<p class="er-label"><span>entry {num(p['no'])} <span class="er-zine-of">of {total + 1}</span></span><span>class: {shelf.lower()}</span></p>
<h1 class="er-specimen-title" style="view-transition-name: {vt('writing', p['slug'])}">{esc(p['title'])}</h1>
{dek}
<p class="er-label"><span>observed {long_date(p['date']).lower()}</span><span>{length}</span></p>
</header>
{prompt}
<div class="er-prose{' er-prose--poem' if poem else ''}">
{p['html']}
</div>
{origin}
{tags}
<nav aria-label="More writing" class="er-pager">{step(prev, 'prev')}{step(nxt, 'next')}</nav>
<aside class="er-sub-card">
<p class="er-label"><span>get the next one</span></p>
<p>New pieces go up here first. The weekly letter goes out on Substack.</p>
{LETTER}
<p class="er-sub-links"><a href="/writing/feed.xml">rss</a> <span aria-hidden="true">&middot;</span> <a href="/writing/">every entry</a></p>
</aside>
</div>
</section>'''
    desc = excerpt(p) or p['title']
    return page(p['title'], desc, f'/writing/{p["slug"]}/', body, kind='article', script=PAUSE_SCRIPT,
                body_class='er-dark-hero', scripts=('/assets/er-show.js',) if poem else ())


def row(e, total):
    """One line of the index, for a hosted piece or a linked one."""
    if e.get('shelf') == 'dispatches':
        no, no_key = f'd. {e["dispatch"]:02d}', 1000 + e['dispatch']
    else:
        no, no_key = num(e['no']), e['no']
    hosted = 'slug' in e
    href = f'/writing/{e["slug"]}/' if hosted else e['url']
    attrs = '' if hosted else ' rel="noopener" target="_blank"'
    words = e.get('words') or 0
    length = f'{minutes(words)} min' if words else ''
    where = '' if hosted else f'<span class="er-zine-away">{esc(e["origin"])} &#8599;</span>'
    year = e['date'][:4]
    ex = excerpt(e) if hosted else ''
    ex_html = f'<span class="er-zine-ex">{esc(ex)}</span>' if ex else ''
    return (f'<li class="er-zine-row" data-shelf="{e["shelf"]}" data-date="{e["date"]}" data-words="{words}" '
            f'data-no="{no_key}" data-year="{year}">'
            f'<span class="er-zine-no">{no}</span>'
            f'<span class="er-zine-tt"><a class="er-zine-t" href="{esc(href)}"{attrs}>{esc(e["title"])}</a>{ex_html}</span>'
            f'<span class="er-zine-shelf">{SHELVES[e["shelf"]][0]}</span>'
            f'<span class="er-zine-when">{short_date(e["date"])}</span>'
            f'<span class="er-zine-len">{length}{where}</span></li>')


INDEX_SCRIPT = r"""(function(){
var list=document.querySelector('.er-zine-list');if(!list)return;
var rows=[].slice.call(list.querySelectorAll('.er-zine-row'));
var shelf='pieces',sort='new';
function key(r){return r.dataset.date+'~'+(+r.dataset.no+10000);}
function draw(){
 var show=rows.filter(function(r){var s=r.dataset.shelf;return shelf==='all'||(shelf==='pieces'?s!=='dispatches':s===shelf);});
 show.sort(function(a,b){
  if(sort==='long')return b.dataset.words-a.dataset.words;
  if(sort==='short')return (+a.dataset.words||1e9)-(+b.dataset.words||1e9);
  var x=key(a),y=key(b);return sort==='old'?(x<y?-1:x>y?1:0):(x<y?1:x>y?-1:0);});
 list.innerHTML='';var yr='';
 show.forEach(function(r){
  if(sort==='new'||sort==='old'){if(r.dataset.year!==yr){yr=r.dataset.year;var h=document.createElement('li');h.className='er-zine-year';h.textContent=yr;h.setAttribute('aria-hidden','true');list.appendChild(h);}}
  list.appendChild(r);});
 var c=document.querySelector('.er-zine-shown');if(c)c.textContent=show.length;}
document.querySelectorAll('[data-zine-shelf]').forEach(function(b){b.addEventListener('click',function(){
 shelf=b.dataset.zineShelf;document.querySelectorAll('[data-zine-shelf]').forEach(function(x){x.setAttribute('aria-pressed',String(x===b));});draw();});});
document.querySelectorAll('[data-zine-sort]').forEach(function(b){b.addEventListener('click',function(){
 sort=b.dataset.zineSort;document.querySelectorAll('[data-zine-sort]').forEach(function(x){x.setAttribute('aria-pressed',String(x===b));});draw();});});
var h=(location.hash||'').slice(1);var pre=document.querySelector('[data-zine-shelf="'+h+'"]');if(pre)shelf=h,pre.click();else draw();
document.documentElement.classList.add('er-zine-live');})();"""


def desk_section(desk):
    if not desk:
        return ''
    bars = []
    for d in desk:
        pct = max(0, min(100, int(d.get('percent', 0))))
        note = f'<span class="er-desk-note">{esc(d["note"])}</span>' if d.get('note') else ''
        bars.append(f'<li class="er-desk-item"><span class="er-desk-t">{esc(d["title"])}</span>{note}'
                    f'<span class="er-desk-bar" role="progressbar" aria-label="{esc(d["title"])}" aria-valuemin="0" '
                    f'aria-valuemax="100" aria-valuenow="{pct}"><span style="width:{pct}%"></span></span>'
                    f'<span class="er-desk-pct">{pct}%</span></li>')
    return f'''<section class="er-section er-section--tint" id="desk">
<div class="er-wrap">
<p class="er-eyebrow">On the desk</p>
<h2 class="er-h2">What I&rsquo;m writing now.</h2>
<ul class="er-desk">{''.join(bars)}</ul>
</div>
</section>'''


def book_card(b, pieces, full=True):
    """One card on the merch table. A book that is out has `published` and usually `buy`;
    a book still being written has `status` and `site` instead. `list` is an on-site
    signup, same tab. `full` adds the contents list (the /writing/ index); the homepage
    shelf leaves it out."""
    here = sorted([p for p in pieces if p.get('book') is b], key=lambda p: p['no'])
    when = book_when(b).lower() if b.get('published') else esc(b.get('status', 'in progress'))
    long_title = max(len(w) for w in b['title'].split()) > 9
    sub = f'<p class="er-book-sub">{esc(b["subtitle"])}</p>' if b.get('subtitle') else ''
    line = (f'<p class="er-book-line">{"<br/>".join(esc(l) for l in b["line"].split(chr(10)))}</p>'
            if b.get('line') else '')
    poems = ''
    if here:
        first = f'<span><a href="/writing/{here[0]["slug"]}/">start at the first &rarr;</a></span>'
        count = f'<span>{len(here)} {"poem" if len(here) == 1 else "poems"}, all here</span>'
        poems = f'<p class="er-label">{count}{first}</p>'
        if full:
            links = ''.join(f'<li><a href="/writing/{p["slug"]}/">{esc(p["title"])}</a></li>' for p in here)
            poems += f'<details class="er-book-toc"><summary>Contents</summary><ol class="er-book-poems">{links}</ol></details>'
    out = []
    if b.get('buy'):
        out.append(f'<a href="{esc(b["buy"])}" rel="noopener" target="_blank">get the book on '
                   f'{esc(b.get("store", "sale").lower())} &#8599;</a>')
    if b.get('site'):
        out.append(f'<a href="{esc(b["site"])}" rel="noopener" target="_blank">{esc(b.get("cta", "see the book"))} &#8599;</a>')
    if b.get('list'):
        # cta labels the external site when there is one; the on-site list gets its own words
        label = 'join the list' if b.get('site') else b.get('cta', 'join the list')
        out.append(f'<a href="{esc(b["list"])}">{esc(label)}</a>')
    links_out = f'<p class="er-sub-links">{"".join(out)}</p>' if out else ''
    return f"""<article class="er-book">
<p class="er-label"><span>{esc(b.get('kind', 'book'))}</span><span>{when}</span></p>
<h3 class="er-book-t{' er-book-t--long' if long_title else ''}">{esc(b['title'])}</h3>
{sub}
{line}
{poems}
{links_out}
</article>"""


def books_grid(books):
    """Four books sit two by two on a wide screen, so the fourth isn't left alone on a row."""
    return 'er-books er-books--pairs' if len(books) % 2 == 0 and len(books) > 2 else 'er-books'


def books_heading(books):
    """Counts only what books.json says: how many books, how many are out."""
    words = {1: 'One', 2: 'Two', 3: 'Three', 4: 'Four', 5: 'Five', 6: 'Six'}
    n, out = len(books), len([b for b in books if b.get('published')])
    count = f'{words.get(n, n)} {"book" if n == 1 else "books"}'
    if out == n:
        return f'{count} of poems.' if all(b.get('kind', 'poems') == 'poems' for b in books) else f'{count}.'
    w = lambda k: str(words.get(k, k)).lower() if k else 'none'
    return f'{count}. {w(out).capitalize()} out, {w(n - out)} on the way.'


# The launch list sits under the books on /writing/ only. Netlify Forms,
# form-name "writing-list", same honeypot and fetch-submit as /contact/ and
# /feedback/. Without JS the form posts and Netlify serves its confirmation page.
LIST_FORM = '''<div class="er-list" id="writing-list">
<p class="er-label"><span>the list</span><span>book news</span></p>
<h3 class="er-list-t" id="writing-list-title">Hear when it opens.</h3>
<p class="er-list-line">One email for aphelion and the trilogy. I write when the Kickstarter opens.</p>
<form class="er-list-form" id="writing-list-form" name="writing-list" method="POST" action="/writing/" data-netlify="true" netlify-honeypot="bot-field" aria-labelledby="writing-list-title">
<input type="hidden" name="form-name" value="writing-list"/>
<div class="er-list-hp" aria-hidden="true">
<label>Leave this field empty <input name="bot-field" tabindex="-1" autocomplete="off"/></label>
</div>
<div class="er-list-row">
<div class="er-list-field">
<label for="writing-list-email">Email</label>
<input id="writing-list-email" name="email" type="email" autocomplete="email" inputmode="email" spellcheck="false" required=""/>
</div>
<button class="er-btn" type="submit">Put me on the list</button>
</div>
<p class="er-list-status" id="writing-list-status" role="status" aria-live="polite" hidden=""></p>
</form>
</div>
<script>
/* Send without leaving the page. Without JS the form posts normally and
   Netlify serves its own confirmation page. */
(function () {
  var form = document.getElementById('writing-list-form');
  if (!form || !window.fetch || !window.FormData || !window.URLSearchParams) return;
  var status = document.getElementById('writing-list-status');
  var button = form.querySelector('button[type="submit"]');
  form.addEventListener('submit', function (event) {
    event.preventDefault();
    button.disabled = true;
    status.hidden = false;
    status.className = 'er-list-status';
    status.textContent = 'Sending\\u2026';
    fetch('/writing/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams(new FormData(form)).toString()
    }).then(function (response) {
      if (!response.ok) throw new Error('HTTP ' + response.status);
      form.reset();
      form.classList.add('er-list-form--sent');
      status.className = 'er-list-status er-list-status--ok';
      status.textContent = 'You are on the list. I will write when it opens.';
      status.tabIndex = -1;
      status.focus();
    })['catch'](function () {
      status.className = 'er-list-status er-list-status--err';
      status.textContent = 'That didn\\u2019t send. Try again in a minute.';
      button.disabled = false;
    });
  });
})();
</script>'''


def books_section(books, pieces):
    if not books:
        return ''
    cards = [book_card(b, pieces) for b in books]
    cards.append(LIST_FORM)  # under the books, before the cut-up
    # the poem randomizer: er-show.js deals a cut-up from these lines (see "the cut-up" there)
    verse = [{'no': p['no'], 't': p['title'], 'u': f'/writing/{p["slug"]}/', 'lines': p['verse']}
             for p in sorted(pieces, key=lambda p: p['no']) if p['shelf'] == 'poetry']
    if len(verse) > 1:
        data = json.dumps(verse, ensure_ascii=False).replace('</', '<\\/')
        cards.append(f'<article class="er-book er-cut" id="randomizer"></article>\n'
                     f'<script id="er-poem-data" type="application/json">{data}</script>')
    return f"""<section class="er-section er-section--tint" id="books">
<div class="er-wrap">
<p class="er-eyebrow">The books</p>
<h2 class="er-h2">{books_heading(books)}</h2>
<div class="{books_grid(books)}">{''.join(cards)}</div>
</div>
</section>"""


def index_page(pieces, elsewhere, desk, books=()):
    entries = [dict(p) for p in pieces] + elsewhere
    numbered = [e for e in entries if e.get('shelf') != 'dispatches']
    dispatches = [e for e in entries if e.get('shelf') == 'dispatches']
    total = max(e['no'] for e in numbered)
    words_here = sum(p['words'] for p in pieces)
    start = sorted([p for p in pieces if p.get('start_here')], key=lambda p: int(p['start_here']))
    cards = ''.join(
        f'''<a class="er-zine-card" href="/writing/{p['slug']}/">
<span class="er-zine-card-k">{num(p['no'])} &middot; {SHELVES[p['shelf']][0].lower()}</span>
<span class="er-zine-card-t">{esc(p['title'])}</span>
<span class="er-zine-card-m">{short_date(p['date'])} &middot; {minutes(p['words'])} min</span>
</a>''' for p in start)
    start_html = f'''<section class="er-section er-section--tint" id="start-here">
<div class="er-wrap">
<p class="er-eyebrow">Start here</p>
<h2 class="er-h2">If you read three.</h2>
<div class="er-zine-cards">{cards}</div>
</div>
</section>''' if start else ''

    counts = {k: sum(1 for e in entries if e['shelf'] == k) for k in SHELVES}
    chips = [('pieces', 'Everything', len(numbered))] + [(k, SHELVES[k][0], counts[k]) for k in SHELVES if counts[k]]
    chip_html = ''.join(f'<button aria-pressed="{str(k == "pieces").lower()}" class="er-filter" data-zine-shelf="{k}" '
                        f'type="button">{label} ({n})</button>' for k, label, n in chips)
    sorts = [('new', 'Newest'), ('old', 'Oldest'), ('long', 'Longest'), ('short', 'Shortest')]
    sort_html = ''.join(f'<button aria-pressed="{str(k == "new").lower()}" class="er-filter" data-zine-sort="{k}" '
                        f'type="button">{label}</button>' for k, label in sorts)

    rows, year = [], None  # the no-script list: newest first, grouped by year, everything in it
    for e in sorted(entries, key=lambda e: (e['date'], e.get('no', e.get('dispatch', -1))), reverse=True):
        if e['date'][:4] != year:
            year = e['date'][:4]
            rows.append(f'<li aria-hidden="true" class="er-zine-year">{year}</li>')
        rows.append(row(e, total))
    wave_json = json.dumps([{'no': e['no'], 't': e['title'], 'w': e.get('words') if 'slug' in e else 0,
                             'here': 'slug' in e, 'u': f'/writing/{e["slug"]}/' if 'slug' in e else e['url']}
                            for e in numbered], ensure_ascii=False).replace('</', '<\\/')
    shelves = ''.join(f'<li id="{k}"><b>{SHELVES[k][0]}</b> <span>{SHELVES[k][1]}</span></li>'
                      for k in SHELVES if counts[k])

    body = f'''<section class="er-section er-section--first" id="zine">
<div class="er-wrap">
<p class="er-eyebrow">The zine</p>
<h1 class="er-h2">Things I wrote down.</h1>
<p class="er-lede">Essays, short fiction, poems, field notes from experiments run on myself, and the odd confession. Every piece has a number, oldest first. The newer ones live here in full; the older ones are still on Medium, and the weekly letter is on Substack.</p>
<div aria-hidden="true" class="er-wave"></div>
<script id="er-zine-data" type="application/json">{wave_json}</script>
<p class="er-zine-count"><span><b>{len(numbered)}</b> pieces</span><span><b>{len(pieces)}</b> on this site</span><span><b>{words_here:,}</b> words here</span><span><b>{len(dispatches)}</b> dispatches</span></p>
<div class="er-actions"><a class="er-btn er-btn--ghost" href="/mind/">See it as a map</a></div>
</div>
</section>
{desk_section(desk)}
{start_html}
{books_section(books, pieces)}
<section class="er-section er-section--light" id="index">
<div class="er-wrap">
<p class="er-eyebrow">The index</p>
<h2 class="er-h2">Every piece, numbered.</h2>
<ul class="er-zine-shelves">{shelves}</ul>
<div aria-label="Shelf" class="er-filters er-zine-tools" role="group">{chip_html}</div>
<div aria-label="Order" class="er-filters er-zine-tools er-zine-tools--sort" role="group">{sort_html}</div>
<p aria-live="polite" class="er-zine-showing">Showing <span class="er-zine-shown">{len(entries)}</span></p>
<ol class="er-zine-list">
{chr(10).join(rows)}
</ol>
</div>
</section>
{SUBSCRIBE}'''
    desc = 'Essays, short fiction, poems, field notes and personal pieces by Elliot Roth, numbered oldest first.'
    return page('Writing', desc, '/writing/', body, script=INDEX_SCRIPT,
                scripts=('/assets/vendor/d3-7.9.0.min.js', '/assets/er-show.js'))


def catalog():
    """The back catalog, one dict per .er-artifact card. The cards live in a source
    file now (archive/_src/site-lists.html), not on the homepage."""
    text = open(os.path.join(ROOT, 'archive', '_src', 'site-lists.html'), encoding='utf-8').read()
    out = []
    for m in re.finditer(r'<div class="er-artifact" data-class="([a-z]+)">(.*?)</div>', text, re.S):
        meta = re.findall(r'<span>(.*?)</span>', m.group(2))
        title = re.search(r'<h3>(.*?)</h3>', m.group(2), re.S)
        link = re.search(r'<a href="([^"]+)"', m.group(2))
        blurb = re.search(r'</h3>\s*<p>(.*?)</p>', m.group(2), re.S)
        if title and meta and re.fullmatch(r'\d{4}', meta[0].strip()):
            out.append({'year': meta[0].strip(), 'cls': m.group(1),
                        'title': html.unescape(re.sub(r'<[^>]+>', '', title.group(1))).strip(),
                        'blurb': html.unescape(re.sub(r'<[^>]+>', '', blurb.group(1))).strip() if blurb else '',
                        'url': html.unescape(link.group(1)) if link else ''})
    return out


def mind_page(pieces, elsewhere, books):
    """The mind map. Nothing here is new information: every node is a piece from the
    index, a book from books.json or a card from the homepage's back catalog, and
    every link is a shared year, shelf, book or class. er-show.js draws the graph
    from the JSON; the list under it is the same thing for readers without scripts."""
    built = catalog()
    books = [b for b in books if b.get('published')]  # a book still being written has no year to hang on
    numbered = sorted([dict(p) for p in pieces] + [e for e in elsewhere if e.get('shelf') != 'dispatches'],
                      key=lambda e: e['no'])
    nodes, links, years = [], [], {}

    def year(y):
        if y not in years:
            years[y] = {'pieces': [], 'built': [], 'books': []}
        return 'y' + y

    shelves_used, classes_used = [], []
    for b in books:
        y = book_year(b)
        links.append(['k:' + b['key'], year(y)])
        links.append(['k:' + b['key'], 's:poetry'])
        years[y]['books'].append(b)
        nodes.append({'id': 'k:' + b['key'], 'k': 'book', 't': b['title'], 'u': b.get('buy', ''), 'x': True,
                      'y': y, 's': 'book of poems, ' + book_when(b)})
    for e in numbered:
        y, hosted = e['date'][:4], 'slug' in e
        nid = f'p{e["no"]}'
        book = e.get('book') if isinstance(e.get('book'), dict) else None
        if book:
            links.append([nid, 'k:' + book['key']])
        else:
            links.append([nid, year(y)])
            links.append([nid, 's:' + e['shelf']])
        if e['shelf'] not in shelves_used:
            shelves_used.append(e['shelf'])
        year(y)
        years[y]['pieces'].append(e)
        nodes.append({'id': nid, 'k': 'piece', 't': e['title'], 'no': e['no'], 'y': y, 'book': bool(book),
                      'u': f'/writing/{e["slug"]}/' if hosted else e['url'], 'x': not hosted,
                      'here': hosted, 'w': e.get('words') or 0, 's': SHELVES[e['shelf']][0].lower()})
    for i, a in enumerate(built):
        links.append([f'b{i}', year(a['year'])])
        links.append([f'b{i}', 'c:' + a['cls']])
        if a['cls'] not in classes_used:
            classes_used.append(a['cls'])
        years[a['year']]['built'].append(a)
        nodes.append({'id': f'b{i}', 'k': 'build', 't': a['title'], 'u': a['url'], 'x': True, 'y': a['year'],
                      's': a['cls'], 'c': a['cls']})
    if books and 'poetry' not in shelves_used:
        shelves_used.append('poetry')
    for k in SHELVES:
        if k in shelves_used:
            nodes.append({'id': 's:' + k, 'k': 'shelf', 't': SHELVES[k][0], 's': 'a shelf in the zine'})
    for c in classes_used:
        nodes.append({'id': 'c:' + c, 'k': 'class', 't': c, 'c': c, 's': 'a kind of thing I built'})
    for y in sorted(years):
        nodes.append({'id': 'y' + y, 'k': 'year', 't': y, 'y': y, 's': 'a year'})
    data = json.dumps({'nodes': nodes, 'links': links}, ensure_ascii=False).replace('</', '<\\/')

    def item(kind, title, url, external):
        attrs = ' rel="noopener" target="_blank"' if external else ''
        mark = ' &#8599;' if external else ''
        name = f'<a href="{esc(url)}"{attrs}>{esc(title)}{mark}</a>' if url else esc(title)
        return f'<li><span class="er-map-k">{kind}</span> {name}</li>'

    rows = []
    for y in sorted(years):
        g, items = years[y], []
        items += [item('book of poems', b['title'], b.get('buy', ''), True) for b in g['books']]
        items += [item(f'built &middot; {esc(a["cls"])}', a['title'], a['url'], True) for a in g['built']]
        for e in g['pieces']:
            hosted = 'slug' in e
            items.append(item(f'{num(e["no"])} &middot; {SHELVES[e["shelf"]][0].lower()}', e['title'],
                              f'/writing/{e["slug"]}/' if hosted else e['url'], not hosted))
        rows.append(f'<div class="er-map-year"><dt>{y}</dt><dd><ul>{"".join(items)}</ul></dd></div>')

    body = f'''<section class="er-section er-section--first" id="map">
<div class="er-wrap">
<p class="er-eyebrow">The mind map</p>
<h1 class="er-h2">How it connects.</h1>
<p class="er-zine-count"><span><b>{len(numbered)}</b> pieces</span><span><b>{len(built)}</b> builds</span><span><b>{len(books)}</b> books</span><span><b>{len(years)}</b> years</span></p>
<div class="er-map"></div>
<script id="er-map-data" type="application/json">{data}</script>
</div>
</section>
<section class="er-section er-section--light" id="list">
<div class="er-wrap">
<p class="er-eyebrow">The same thing, as a list</p>
<h2 class="er-h2">Year by year.</h2>
<dl class="er-map-years">
{chr(10).join(rows)}
</dl>
<div class="er-actions"><a class="er-btn" href="/writing/">The zine</a><a class="er-btn er-btn--ghost" href="/archive/#build">Things I built</a><a class="er-btn er-btn--ghost" href="/archive/">The whole archive</a></div>
</div>
</section>'''
    desc = 'A map of everything Elliot Roth has written and built, connected by year and by kind.'
    return page('Mind map', desc, '/mind/', body, scripts=('/assets/vendor/d3-7.9.0.min.js', '/assets/er-show.js'))


def feed(pieces):
    items = []
    for p in sorted(pieces, key=lambda p: p['date'], reverse=True):
        d = parse_date(p['date'])
        pub = dt.datetime(d.year, d.month, d.day, 12, tzinfo=dt.timezone.utc).strftime('%a, %d %b %Y %H:%M:%S +0000')
        body = re.sub(r'(src|poster|href)="/', rf'\1="{SITE}/', p['html'])
        items.append(f'''<item>
<title>{esc(p['title'])}</title>
<link>{SITE}/writing/{p['slug']}/</link>
<guid isPermaLink="true">{SITE}/writing/{p['slug']}/</guid>
<pubDate>{pub}</pubDate>
<category>{SHELVES[p['shelf']][0]}</category>
<description>{esc(p.get('dek') or p['title'])}</description>
<content:encoded><![CDATA[{body.replace(']]>', ']]]]><![CDATA[>')}]]></content:encoded>
</item>''')
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">
<channel>
<title>Elliot Roth: writing</title>
<link>{SITE}/writing/</link>
<atom:link href="{SITE}/writing/feed.xml" rel="self" type="application/rss+xml"/>
<description>Essays, short fiction, poems, field notes and personal pieces.</description>
<language>en-us</language>
{chr(10).join(items)}
</channel>
</rss>
'''


def sitemap(pieces):
    path = os.path.join(ROOT, 'sitemap.xml')
    text = open(path, encoding='utf-8').read()
    text = re.sub(r'  <url>\s*<loc>' + re.escape(SITE) + r'/writing/[^<]*</loc>.*?</url>\n', '', text, flags=re.S)
    text = re.sub(r'  <url>\s*<loc>' + re.escape(SITE) + r'/mind/</loc>.*?</url>\n', '', text, flags=re.S)
    add = ([('/writing/', '0.8'), ('/mind/', '0.5')]
           + [(f'/writing/{p["slug"]}/', '0.6') for p in sorted(pieces, key=lambda p: p['no'])])
    block = ''.join(f'  <url>\n    <loc>{SITE}{u}</loc>\n    <changefreq>monthly</changefreq>\n'
                    f'    <priority>{pr}</priority>\n  </url>\n' for u, pr in add)
    write('sitemap.xml', text.replace('</urlset>', block + '</urlset>'))


def homepage_strip(pieces):
    path = os.path.join(ROOT, 'index.html')
    text = open(path, encoding='utf-8').read()
    start, end = '<!-- writing:latest -->', '<!-- /writing:latest -->'
    if start not in text:
        return
    # prose only: a poem's date is its book's, so a book would take all three cards at once
    latest = sorted([p for p in pieces if p['shelf'] != 'poetry'], key=lambda p: (p['date'], p['no']), reverse=True)[:3]
    cards = ''.join(f'''<a class="er-zine-card" href="/writing/{p['slug']}/">
<span class="er-zine-card-k">{num(p['no'])} &middot; {SHELVES[p['shelf']][0].lower()}</span>
<span class="er-zine-card-t">{esc(p['title'])}</span>
<span class="er-zine-card-m">{short_date(p['date'])} &middot; {minutes(p['words'])} min</span>
</a>''' for p in latest)
    block = f'''{start}
<section class="er-section" id="zine">
<div class="er-wrap">
<div class="er-head">
<p class="er-eyebrow">The zine</p>
<h2 class="er-h2">Latest writing.</h2>
<p class="er-lede">What I&rsquo;ve been writing down. Essays, short fiction, field notes.</p>
</div>
<div class="er-zine-cards">{cards}</div>
<div class="er-actions"><a class="er-btn er-btn--ghost" href="/writing/">Every piece</a><a class="er-btn er-btn--ghost" href="/mind/">The mind map</a></div>
</div>
</section>
{end}'''
    i, j = text.index(start), text.index(end) + len(end)
    write('index.html', text[:i] + block + text[j:])


def homepage_books(books, pieces):
    """The homepage's book shelf, between the <!-- books:shelf --> markers: the same cards
    as /writing/#books without the contents lists. No markers, no section."""
    path = os.path.join(ROOT, 'index.html')
    text = open(path, encoding='utf-8').read()
    start, end = '<!-- books:shelf -->', '<!-- /books:shelf -->'
    if start not in text or not books:
        return
    cards = ''.join(book_card(b, pieces, full=False) for b in books)
    block = f"""{start}
<section class="er-section er-section--tint" id="books">
<div class="er-wrap">
<div class="er-head">
<p class="er-eyebrow">The books</p>
<h2 class="er-h2">{books_heading(books)}</h2>
</div>
<div class="{books_grid(books)}">{cards}</div>
<div class="er-actions"><a class="er-btn er-btn--ghost" href="/writing/#books">Read the poems</a></div>
</div>
</section>
{end}"""
    i, j = text.index(start), text.index(end) + len(end)
    write('index.html', text[:i] + block + text[j:])


def homepage_letter():
    """The homepage's sign-up form, between the <!-- letter:form --> markers. No markers, no form."""
    path = os.path.join(ROOT, 'index.html')
    text = open(path, encoding='utf-8').read()
    start, end = '<!-- letter:form -->', '<!-- /letter:form -->'
    if start not in text:
        return
    block = f"""{start}
<div class="er-elsewhere er-letter-band" id="letter">
<p class="er-eyebrow">The weekly letter</p>
<p class="er-letter-line">It goes out on Substack.</p>
{LETTER}
</div>
{end}"""
    i, j = text.index(start), text.index(end) + len(end)
    write('index.html', text[:i] + block + text[j:])


def main():
    pieces, elsewhere, desk, books = load()
    order = sorted(pieces, key=lambda p: p['no'])
    total = max([p['no'] for p in pieces] + [e['no'] for e in elsewhere if 'no' in e])
    for i, p in enumerate(order):
        prev = order[i - 1] if i else None
        nxt = order[i + 1] if i + 1 < len(order) else None
        write(f'writing/{p["slug"]}/index.html', piece_page(p, total, prev, nxt))
    write('writing/index.html', index_page(pieces, elsewhere, desk, books))
    write('writing/feed.xml', feed(pieces))
    write('mind/index.html', mind_page(pieces, elsewhere, books))
    sitemap(pieces)
    homepage_strip(pieces)
    homepage_books(books, pieces)
    homepage_letter()
    known = {p['slug'] for p in pieces} | {'_src'}
    for d in sorted(os.listdir(OUT)):
        if os.path.isdir(os.path.join(OUT, d)) and d not in known:
            print(f'  note: writing/{d}/ has no source in writing/_src/ any more; delete it if that is intended')
    print(f'built {len(pieces)} pages, the index, the feed and the sitemap. Next free number: No. {total + 1}')


if __name__ == '__main__':
    main()
