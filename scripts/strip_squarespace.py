#!/usr/bin/env python3
"""Replace the Squarespace document shell with the static frame.

Reads every HTML page, keeps the content inside <main>, and writes a short
head, the flyer nav, and a footer. Squarespace scripts, the context blob,
and the theme stylesheets are not copied. Already-converted pages (a header
with class er-top) are left alone, so this is safe to run twice.

The generators copy their shell from 404.html. Run this, then the generators,
after any change to the frame.
"""
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = 'https://elliotroth.com'
OG = (SITE + '/assets/content__v1__66d76c5e99577e5a4b2dc8ee__'
      '4575bf6f-d51e-4176-9e44-3387080fa08c__001_d4bb0ba2.jpg')
SCRIPT_RE = re.compile(r'<script\b([^>]*)>(.*?)</script>', re.S)
SECTION_RE = re.compile(
    r'<section\b[^>]*class="[^"]*\bpage-section\b[^"]*"[^>]*>.*?</section>', re.S)
BAD_SRC = ('squarespace', 'sqspcdn', 'polyfiller', 'universal__', 'static__vta',
           'static__versioned', 'website-component', '/@sqs__')
NAV = (
    ('/contact/', 'Work With Me', None),
    ('/writing/', 'Writing', 'writing'),
    ('/research/', 'Research', 'research'),
    ('/music/', 'Music', 'music'),
    ('https://elliotroth.me', 'Portfolio', None),
    ('/community', 'Community', None),
    ('/contact/', 'Contact', 'contact'),
)


def fail(msg):
    sys.exit('strip_squarespace: ' + msg)


def esc(s):
    return html.escape(html.unescape(s or ''), quote=True)


def plain(fragment):
    text = re.sub(r'<[^>]+>', ' ', fragment)
    text = html.unescape(text)
    return re.sub(r'\s+', ' ', text).strip()


def clip(text, limit=180):
    text = re.sub(r'\s+', ' ', text).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(' ', 1)[0].rstrip(',;:')
    return cut + '…'


def attr(tag, name):
    m = re.search(r'\b' + name + r'="([^"]*)"', tag)
    return m.group(1) if m else None


def clean_img(tag, extras):
    parts = []
    for name in ('alt', 'width', 'height', 'src', 'srcset', 'sizes'):
        value = attr(tag, name)
        if value is None and name == 'alt':
            value = ''
        if value is not None:
            parts.append(f'{name}="{value}"')
    parts.extend(f'{key}="{value}"' for key, value in extras)
    return '<img ' + ' '.join(parts) + '>'


def hero_html(block):
    img = re.search(r'<img\b[^>]*class="[^"]*background-image-fx[^"]*"[^>]*>', block)
    if not img:
        fail('hero is missing its photograph')
    photo = clean_img(img.group(0), (
        ('class', 'er-hero-photo'),
        ('fetchpriority', 'high'),
        ('decoding', 'async'),
    ))
    return f'''<section class="er-hero er-hero-band" id="top">
{photo}
<div class="er-hero-copy">
<div class="sqsrte-scaled-text"><h1>Storyteller. <br/><span class="er-acid">Inventor.</span> <br/><span class="er-hot">Community Builder.</span></h1></div>
<p class="er-hero-cta"><a href="/contact/#talks">Book me to speak</a><a href="/contact/#advice">Hire me to consult</a></p>
<p class="er-hero-note"><span class="er-sticker" data-er-availability>Booking now &middot; SF &middot; will travel</span></p>
</div>
</section>'''


def bio_html(block):
    img = re.search(r'<img\b[^>]*data-sqsp-image-block-image[^>]*>', block)
    if not img:
        fail('bio is missing its photograph')
    photo = clean_img(img.group(0), (('decoding', 'async'), ('loading', 'lazy')))
    return f'''<section class="er-section" id="bio">
<div class="er-wrap er-bio-grid">
{photo}
<div>
<p class="er-lede">A degree in biomedical engineering. Kairos and Future Founders fellow.</p>
<p class="er-lede">What I actually care about: solving basic physical needs with simple biological design, and putting the tools of biotechnology in more hands. I live in San Francisco, play music, and go on space analog missions.</p>
<p class="er-actions"><a class="er-btn" href="/contact/">Learn more</a></p>
</div>
</div>
</section>'''


def portfolio_intro_html():
    return '''<section class="er-section er-section--first er-hero-band er-port-intro" id="top">
<div class="er-wrap">
<h1 class="er-h2">I’ve built everything from living beverages to brain computer interfaces</h1>
<p class="er-hero-cta er-hero-cta--center"><a href="#websites-band">43 websites &rarr;</a><a href="#gallery">The photos &darr;</a></p>
</div>
</section>'''


def gallery_html(block):
    imgs = re.findall(r'<img\b[^>]*>', block)
    if len(imgs) < 2:
        fail('portfolio gallery lost its photographs')
    figures = []
    for tag in imgs:
        figures.append('<figure>' + clean_img(tag, (
            ('decoding', 'async'), ('loading', 'lazy'))) + '</figure>')
    return ('<section class="er-section" id="gallery">\n<div class="er-wrap">\n'
            '<h2 class="er-h2">The photos</h2>\n<div class="er-gallery">\n'
            + '\n'.join(figures) + '\n</div>\n</div>\n</section>')


def contact_html(block):
    style = re.search(r'<style>.*?</style>', block, re.S)
    form = re.search(r'<form\b.*?</form>', block, re.S)
    script = re.search(r'<script>.*?</script>', block, re.S)
    if not (style and form and script and 'data-netlify="true"' in form.group(0)):
        fail('contact form did not survive the shell swap')
    alts = '\n'.join(re.findall(r'<p class="er-contact-alt">.*?</p>', block, re.S))
    return f'''<section class="er-section" id="book">
<div class="er-wrap er-wrap--read">
<h2 class="er-hero-head">Tell me the date.</h2>
{style.group(0)}
{form.group(0)}
{alts}
</div>
</section>
{script.group(0)}'''


def rewrite_sections(inner):
    def one(match):
        block = match.group(0)
        if 'Storyteller' in block:
            return hero_html(block)
        if 'biomedical engineering' in block:
            return bio_html(block)
        if 'living beverages' in block:
            return portfolio_intro_html()
        if 'id="gallery"' in block or 'gallery-section' in block:
            return gallery_html(block)
        if 'id="contact-form"' in block or 'Tell me the date' in block:
            return contact_html(block)
        fail('unrecognised Squarespace section: ' + plain(block)[:140])
    return SECTION_RE.sub(one, inner)


def keep_script(attrs, body):
    src = re.search(r'\bsrc="([^"]+)"', attrs)
    if src:
        return not any(token in src.group(1) for token in BAD_SRC)
    if 'application/ld+json' in attrs or 'application/json' in attrs:
        return False
    if 'SQUARESPACE' in body or body.lstrip().startswith('Static'):
        return False
    return bool(body.strip())


def script_tags(region):
    kept = []
    for match in SCRIPT_RE.finditer(region):
        if keep_script(match.group(1), match.group(2)):
            kept.append(match.group(0))
    return kept


def url_for(path):
    rel = path.relative_to(ROOT).as_posix()
    if rel == 'index.html':
        return SITE + '/'
    if rel.endswith('/index.html'):
        return SITE + '/' + rel[:-len('index.html')]
    return SITE + '/' + rel


def section_key(url):
    path = url[len(SITE):]
    if path.startswith('/writing'):
        return 'writing'
    if path.startswith('/research'):
        return 'research'
    if path.startswith('/music'):
        return 'music'
    if path.startswith('/portfolio'):
        return 'portfolio'
    if path.startswith('/contact') or path.startswith('/feedback'):
        return 'contact'
    return None


def header(current):
    links = []
    for href, label, key in NAV:
        mark = ' aria-current="page"' if key and key == current else ''
        rel = ' rel="noopener"' if href.startswith('http') else ''
        links.append(f'<a{mark} href="{href}"{rel}>{label}</a>')
    links.append('<a class="er-nav-social" href="https://x.com/thatmre" rel="noopener">X</a>')
    links.append('<a class="er-nav-social" href="https://www.linkedin.com/in/thatmre" rel="noopener">LinkedIn</a>')
    return '''<header class="er-top">
<a class="er-brand" href="/">Elliot Roth</a>
<details class="er-menu">
<summary>Menu</summary>
<nav class="er-nav" aria-label="Primary">
''' + '\n'.join(links) + '''
</nav>
</details>
</header>'''


def description_for(text, inner, title):
    found = re.search(r'<meta content="([^"]*)" name="description"/>', text)
    desc = html.unescape(found.group(1)).strip() if found else ''
    if title.startswith('Not found'):
        return 'That page moved, or never existed.'
    if desc:
        return desc
    lede = re.search(r'<p class="er-lede">(.*?)</p>', inner, re.S)
    if lede:
        return clip(plain(lede.group(1)))
    return clip(plain(title))


def body_class(text):
    match = re.search(r'<body\b([^>]*)>', text)
    extra = []
    if match:
        classes = re.search(r'class="([^"]*)"', match.group(1))
        if classes:
            extra = [c for c in classes.group(1).split() if c.startswith('er-') and c not in ('er-site', 'er-doc')]
    return ' '.join(['er-doc'] + extra)


def sprite_from(text):
    match = re.search(r'<svg aria-hidden="true" class="er-sprite".*?</svg>', text, re.S)
    return match.group(0) if match else ''


# Whole-page apps with their own document. Framing one keeps only its first
# <main> and drops its stylesheet, which broke the Lineage Map on 21 Dec 2026.
# The map's page comes from the Family-tree repo (`node build.mjs --site`).
APPS = ('research/lineage-map/map/index.html',
        'research/fly-chopsticks/play/index.html',
        'research/us-rail/map/index.html')


def convert(path, sprite):
    if path.relative_to(ROOT).as_posix() in APPS:
        return None
    text = path.read_text(encoding='utf-8')
    if 'class="er-top"' in text:
        return None
    start = text.find('<main')
    if start < 0:
        return None
    open_end = text.find('>', start)
    close = text.find('</main>', open_end)
    if close < 0:
        fail(f'{path}: no </main>')
    inner = text[open_end + 1:close]
    inner = re.sub(r'<footer\b[^>]*>.*?</footer>', '', inner, flags=re.S)
    inner = rewrite_sections(inner)
    if path.as_posix().endswith('/contact/index.html'):
        inner = inner.replace(
            '<h2 class="er-h2">Tell me what you&rsquo;re building.</h2>',
            '<h1 class="er-h2">Tell me what you&rsquo;re building.</h1>', 1)

    title = plain(re.search(r'<title>(.*?)</title>', text, re.S).group(1))
    kind = 'website'
    og = re.search(r'<meta content="([^"]*)" property="og:type"/>', text)
    if og:
        kind = og.group(1)
    url = url_for(path)
    desc = description_for(text, inner, title)
    alts = '\n'.join(re.findall(r'<link href="[^"]*" rel="alternate"[^>]*/>', text))
    jsonld = ''
    if path.name == 'index.html' and path.parent == ROOT:
        jsonld = '''<script type="application/ld+json">{"@context":"https://schema.org","@type":"Person","name":"Elliot Roth","url":"https://elliotroth.com/","sameAs":["https://x.com/thatmre","https://www.linkedin.com/in/thatmre","https://github.com/ThatMrE","https://instagram.com/thatmre","https://elliotroth.me","https://elliotroth.substack.com","https://biopunk.community","https://haus.fund","https://cellsius.org"]}</script>'''

    tail = []
    seen = set()
    for tag in script_tags(text[:start]) + script_tags(text[close + len('</main>'):]):
        key = re.search(r'\bsrc="([^"]+)"', tag)
        key = key.group(1) if key else tag
        if key in seen:
            continue
        seen.add(key)
        tail.append(tag)

    doc = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{esc(title)}</title>
<meta content="{esc(desc)}" name="description"/>
<meta content="{esc(title)}" property="og:title"/>
<meta content="{esc(title)}" itemprop="name"/>
<meta content="{esc(title)}" name="twitter:title"/>
<meta content="Elliot Roth" property="og:site_name"/>
<meta content="{esc(url)}" property="og:url"/>
<meta content="{esc(url)}" itemprop="url"/>
<meta content="{esc(url)}" name="twitter:url"/>
<meta content="{esc(kind)}" property="og:type"/>
<meta content="{esc(desc)}" property="og:description"/>
<meta content="{esc(desc)}" name="twitter:description"/>
<meta content="summary_large_image" name="twitter:card"/>
<meta content="{OG}" property="og:image"/>
<meta content="{OG}" name="twitter:image"/>
<meta content="Elliot Roth" property="og:image:alt"/>
<link href="{esc(url)}" rel="canonical"/>
<link href="/favicon.svg" rel="icon" type="image/svg+xml"/>
<link href="/assets/er-custom.css" rel="stylesheet"/>
<link href="/assets/er-frame.css" rel="stylesheet"/>
{alts}
{jsonld}
</head>
<body class="{body_class(text)}">
<a class="er-skip" href="#page">Skip to content</a>
{header(section_key(url))}
<main id="page">
{inner.strip()}
</main>
<footer class="er-foot">
<p>Questions? <a href="/contact/">Say hi.</a></p>
</footer>
{sprite}
{chr(10).join(tail)}
<script>
(function () {{
  var menu = document.querySelector('.er-menu');
  if (!menu || !window.matchMedia) return;
  var wide = window.matchMedia('(min-width: 980px)');
  function sync() {{ if (wide.matches) menu.open = true; }}
  sync();
  if (wide.addEventListener) wide.addEventListener('change', sync);
}})();
</script>
</body>
</html>
'''
    path.write_text(doc, encoding='utf-8')
    return len(text), len(doc)


def delete_runtime():
    corpus = []
    for path in ROOT.rglob('*'):
        if not path.is_file() or '.git' in path.parts:
            continue
        if path.suffix.lower() in {'.html', '.css', '.js', '.py', '.xml', '.json', '.md', '.toml'}:
            corpus.append(path.read_text(encoding='utf-8', errors='ignore'))
    blob = '\n'.join(corpus)
    removed = 0
    for path in (ROOT / 'assets').iterdir():
        name = path.name
        if not path.is_file():
            continue
        runtime = (name.startswith(('@sqs__', 'universal__', 'static__', 'website-component-definition__'))
                   or name.startswith('css2_'))
        if runtime and name not in blob:
            removed += path.stat().st_size
            path.unlink()
    return removed


def main():
    index = (ROOT / 'index.html').read_text(encoding='utf-8')
    sprite = sprite_from(index)
    if 'er-i-play' not in sprite:
        fail('icon sprite is missing from index.html')
    pages = [p for p in ROOT.rglob('*.html') if '_src' not in p.parts and '.git' not in p.parts]
    changed = 0
    before = after = 0
    for path in sorted(pages):
        result = convert(path, sprite)
        if result:
            changed += 1
            before += result[0]
            after += result[1]
            print(f'  {path.relative_to(ROOT)}  {result[0]} -> {result[1]}')
    removed = delete_runtime()
    print(f'converted {changed} pages, {before} -> {after} bytes, removed {removed} bytes of runtime')
    sample = (ROOT / 'index.html').read_text(encoding='utf-8')
    for needle in ('Storyteller.', 'er-built', 'writing:latest', 'books:shelf',
                   'class="er-top"', 'SQUARESPACE_CONTEXT', 'sqspcdn'):
        present = needle in sample
        if needle in ('SQUARESPACE_CONTEXT', 'sqspcdn'):
            if present:
                fail('index still references ' + needle)
        elif not present:
            fail('index lost ' + needle)
    contact = (ROOT / 'contact' / 'index.html').read_text(encoding='utf-8')
    if 'data-netlify="true"' not in contact or 'name="contact"' not in contact:
        fail('contact form missing')
    feedback = (ROOT / 'feedback' / 'index.html').read_text(encoding='utf-8')
    if 'name="feedback"' not in feedback:
        fail('feedback form missing')
    gallery = (ROOT / 'portfolio' / 'index.html').read_text(encoding='utf-8')
    if gallery.count('<figure>') < 2 or 'living beverages' not in gallery:
        fail('portfolio gallery missing')
    lineage = (ROOT / 'research' / 'lineage-map' / 'map' / 'index.html').read_text(encoding='utf-8')
    if 'window.LM_WORLD' not in lineage:
        fail('lineage map script missing')


if __name__ == '__main__':
    main()
