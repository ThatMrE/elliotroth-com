#!/usr/bin/env python3
"""Build the research section of elliotroth.com.

    python3 scripts/build_research.py

Run it from the repository root after editing anything in research/_src/:

    research/_src/<slug>.md             one experiment: front matter + a short body
    research/_src/<slug>.sections.html  optional: whole page bands used instead of the body
    research/_src/categories.json       the categories, in display order

It writes research/index.html (a naturalist's field notebook: every experiment
drawn as a specimen and labelled, filterable by category) and
research/<slug>/index.html, and replaces the /research/ entries in sitemap.xml.
The drawings come from research_plates.py: each experiment has its own, of the
thing it is about, washed in colour if its status runs today. The shell, Markdown and helpers come from build_writing.py, so
the pages match the rest of the site. Standard library only; the output is
committed and Netlify runs no build.

Front matter: exp (number), title, category, status, year, line, readouts
("label = value | label = value"), links ("Label > url | Label > url") and,
when there is a draft to point at, paper_title, paper_url, paper_note and
paper_kind (defaults to "paper in draft").
"""
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_writing as bw  # noqa: E402
import research_plates as plates  # noqa: E402

ROOT, SITE, esc = bw.ROOT, bw.SITE, bw.esc
SRC = os.path.join(ROOT, 'research', '_src')
STATUS = {  # key: (label, is something running or usable today)
    'live': ('live', True),
    'design': ('design stage', False),
    'written up': ('written up', False),
    'screen': ('first screen', False),
    'prototype': ('prototype', False),
    'list': ('open list', False),
    'proposal': ('proposal', False),
}
REQUIRED = ('exp', 'title', 'category', 'status', 'year', 'line')


def fail(msg):
    sys.exit('build_research: ' + msg)


def pairs(text, sep):
    out = []
    for part in (text or '').split('|'):
        if part.strip():
            a, _, b = part.partition(sep)
            out.append((a.strip(), b.strip()))
    return out


def load():
    cats = json.load(open(os.path.join(SRC, 'categories.json'), encoding='utf-8'))
    keys = [c['key'] for c in cats]
    exps = []
    for f in sorted(os.listdir(SRC)):
        if not f.endswith('.md') or f.startswith('_'):
            continue
        p = bw.read_piece(os.path.join(SRC, f))
        for k in REQUIRED:
            if not p.get(k):
                fail(f'{f}: missing "{k}" in front matter')
        if p['category'] not in keys:
            fail(f'{f}: category must be one of {", ".join(keys)}')
        if p['status'] not in STATUS:
            fail(f'{f}: status must be one of {", ".join(STATUS)}')
        p['exp'] = int(p['exp'])
        p['cat'] = cats[keys.index(p['category'])]
        p['readouts'] = pairs(p.get('readouts'), '=')
        p['links'] = pairs(p.get('links'), '>')
        sections = os.path.join(SRC, p['slug'] + '.sections.html')
        p['sections'] = open(sections, encoding='utf-8').read() if os.path.exists(sections) else ''
        p['html'] = bw.render(p['body'], p['slug']) if p['body'].strip() else ''
        if not p['sections'] and not p['html']:
            fail(f'{f}: needs a body or a {p["slug"]}.sections.html')
        exps.append(p)
    exps.sort(key=lambda p: p['exp'])
    nos = [p['exp'] for p in exps]
    if len(set(nos)) != len(nos):
        fail('two experiments share a number')
    return cats, exps


def code(p):
    return f'exp-{p["exp"]:02d}'


def link(label, url, cls=''):
    ext = url.startswith('http')
    attrs = ' rel="noopener" target="_blank"' if ext else ''
    c = f' class="{cls}"' if cls else ''
    return f'<a{c} href="{esc(url)}"{attrs}>{esc(label)}{" &#8599;" if ext else ""}</a>'


def status(p):
    label, on = STATUS[p['status']]
    return f'<span class="er-exp-status{" er-exp-status--on" if on else ""}">{label}</span>'


def readouts(p):
    if not p['readouts']:
        return ''
    return '<dl class="er-readouts">' + ''.join(
        f'<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in p['readouts']) + '</dl>'


def plate(p, cls=''):
    """The experiment drawn as a specimen: its own subject, in colour if its status runs today."""
    return plates.specimen(p['category'], len(p['readouts']) or 1, p['exp'], STATUS[p['status']][1], cls,
                           slug=p['slug'])


def shell(title, desc, path, body, script=''):
    """A page in the site shell, with Research as the current nav item."""
    h = bw.page(title, desc, path, body, script=script)
    h = h.replace(' aria-current="page"', '')
    h = h.replace('<a href="/research/">Research</a>',
                  '<a aria-current="page" href="/research/">Research</a>', 1)
    return h.replace('<article class="sections er-zine" id="sections">', '<article class="sections er-lab" id="sections">')


def paper(p):
    if not p.get('paper_url'):
        return ''
    note = f'<p class="er-paper-note">{esc(p["paper_note"])}</p>' if p.get('paper_note') else ''
    return f'''<aside class="er-paper">
<p class="er-label"><span>{esc(p.get('paper_kind', 'paper in draft'))}</span><span>not peer reviewed</span></p>
<p class="er-paper-t">{link(p['paper_title'], p['paper_url'])}</p>
{note}
</aside>'''


def exp_page(p, prev, nxt):
    actions = ''.join(link(label, url, 'er-btn' if i == 0 else 'er-btn er-btn--ghost')
                      for i, (label, url) in enumerate(p['links']))
    body_band = p['sections'] or f'''<section class="er-section er-section--light" id="notes">
<div class="er-wrap er-wrap--read">
<div class="er-prose">
{p['html']}
</div>
</div>
</section>'''

    def step(q, rel):
        if not q:
            return ''
        arrow = (f'&larr; {code(q)}' if rel == 'prev' else f'{code(q)} &rarr;')
        return (f'<a href="/research/{q["slug"]}/" rel="{rel}"><span class="er-pager-k">{arrow}</span>'
                f'<span class="er-pager-t">{esc(q["title"])}</span></a>')

    body = f'''<section class="er-section er-section--tint er-section--first er-exp-head" id="top">
<div class="er-wrap">
<nav aria-label="Breadcrumb" class="er-lab-crumb"><a href="/research/">research</a> <span aria-hidden="true">/</span> <a href="/research/#{p['category']}">{esc(p['cat']['label'].lower())}</a></nav>
<figure class="er-plate er-plate--head" style="view-transition-name: {bw.vt('plate', p['slug'])}">{plate(p)}<figcaption>Plate {p['exp']:02d}. {esc(plates.caption(p['slug'], p['category']))}. <a href="/research/#key">How to read it</a></figcaption></figure>
<p class="er-exp-tag"><span>{code(p)}</span><span>{esc(p['cat']['label'].lower())}</span><span>{esc(p['year'])}</span>{status(p)}</p>
<h1 class="er-h2" style="view-transition-name: {bw.vt('exp', p['slug'])}">{esc(p['title'])}</h1>
<p class="er-lede">{bw.inline(p['line'])}</p>
{readouts(p)}
<div class="er-actions">{actions}</div>
</div>
</section>
{body_band}
<section class="er-section er-section--light er-exp-foot" id="more">
<div class="er-wrap er-wrap--read">
{paper(p)}
<nav aria-label="More experiments" class="er-pager">{step(prev, 'prev')}{step(nxt, 'next')}</nav>
<p class="er-sub-links"><a href="/research/">every experiment</a> <span aria-hidden="true">&middot;</span> <a href="/contact/">tell me where I am wrong</a></p>
</div>
</section>'''
    return shell(p['title'], p['line'], f'/research/{p["slug"]}/', body)


INDEX_SCRIPT = r"""(function(){
var cards=[].slice.call(document.querySelectorAll('.er-exp'));if(!cards.length)return;
var chips=[].slice.call(document.querySelectorAll('[data-lab-cat]'));
function show(cat){
 var n=0;cards.forEach(function(c){var on=cat==='all'||c.dataset.cat===cat;c.hidden=!on;if(on)n++;});
 chips.forEach(function(b){b.setAttribute('aria-pressed',String(b.dataset.labCat===cat));});
 var s=document.querySelector('.er-lab-shown');if(s)s.textContent=n;}
chips.forEach(function(b){b.addEventListener('click',function(){show(b.dataset.labCat);});});
var h=(location.hash||'').slice(1);if(chips.some(function(b){return b.dataset.labCat===h;})){show(h);var c=document.getElementById('bench');if(c)c.scrollIntoView();}
document.documentElement.classList.add('er-lab-live');
})();"""


def index_page(cats, exps):
    used = [c for c in cats if any(p['category'] == c['key'] for p in exps)]
    for c in used:
        if c['key'] not in plates.FORMS:
            fail(f'category "{c["key"]}" has no specimen form in research_plates.py')
    chips = (f'<button aria-pressed="true" class="er-filter" data-lab-cat="all" type="button">Everything ({len(exps)})</button>'
             + ''.join(f'<button aria-pressed="false" class="er-filter" data-lab-cat="{c["key"]}" type="button">'
                       f'{esc(c["label"])} ({sum(1 for p in exps if p["category"] == c["key"])})</button>' for c in used))
    cards = []
    for p in exps:
        draft = f'<span class="er-exp-draft">{esc(p.get("paper_kind", "paper in draft"))}</span>' if p.get('paper_url') else ''
        cards.append(f'''<a class="er-exp er-exp--plate" data-cat="{p['category']}" href="/research/{p['slug']}/">
<span class="er-plate">{plate(p)}<span class="er-plate-no">Plate {p['exp']:02d}</span></span>
<span class="er-exp-tag"><span>{code(p)}</span><span>{esc(p['cat']['label'].lower())}</span><span>{esc(p['year'])}</span>{status(p)}</span>
<span class="er-exp-t">{esc(p['title'])}</span>
<span class="er-exp-line">{esc(p['line'])}</span>
{readouts(p).replace('<dl', '<span').replace('</dl>', '</span>').replace('<div>', '<span>').replace('</div>', '</span>').replace('<dt>', '<b>').replace('</dt>', '</b>').replace('<dd>', '<i>').replace('</dd>', '</i>')}
{draft}
</a>''')
    # the key: the habitats, and what the colour means
    def tally(c):
        k = sum(1 for p in exps if p['category'] == c['key'])
        return f'{k} experiment' + ('' if k == 1 else 's')

    key = ''.join(
        f'<li id="{c["key"]}"><b>{esc(c["label"])}</b> <span>{esc(c["line"])}</span> '
        f'<span class="er-key-form">{tally(c)}</span></li>' for c in used)
    plain = [p for p in exps if not plates.has_subject(p['slug'])]
    for p in plain:
        print(f"  note: {p['slug']} has no drawing of its own in research_plates.py; it shows its habitat's form")
    fallback = (' A plate without its own drawing yet shows the form of its habitat.' if plain else '')
    drafts = [p for p in exps if p.get('paper_url')]
    papers = ''
    if drafts:
        rows = ''.join(
            f'<li><span class="er-map-k">{code(p)} &middot; {esc(p["cat"]["label"].lower())}</span> '
            f'{link(p["paper_title"], p["paper_url"])}'
            + (f'<span class="er-paper-note">{esc(p["paper_note"])}</span>' if p.get('paper_note') else '') + '</li>'
            for p in drafts)
        papers = f'''<section class="er-section er-section--light" id="papers">
<div class="er-wrap">
<p class="er-eyebrow">Loose pages</p>
<h2 class="er-h2">Drafts to read. Not peer reviewed, not finished.</h2>
<ul class="er-papers">{rows}</ul>
</div>
</section>'''
    live = sum(1 for p in exps if STATUS[p['status']][1])
    body = f'''<section class="er-section er-section--tint er-section--first er-field-top" id="research">
<div class="er-wrap">
<div class="er-field-open">
<div class="er-head">
<p class="er-eyebrow">Research &middot; field notebook</p>
<h1 class="er-h2">Field notes, <span class="er-hot">kept in the open.</span></h1>
<p class="er-lede">Open notebooks, published as they go. Everything here ships with its data, its method and its gaps. Take it, fork it, tell me where I am wrong.</p>
</div>
{plates.lens()}
</div>
<p class="er-zine-count"><span><b>{len(exps)}</b> experiments</span><span><b>{len(used)}</b> habitats</span><span><b>{live}</b> live</span><span><b>{len(drafts)}</b> drafts to read</span></p>
</div>
</section>
<section class="er-section er-section--light er-field-key" id="key">
<div class="er-wrap">
<p class="er-eyebrow">The key</p>
<h2 class="er-h2">How to read a plate.</h2>
<p class="er-lede">I drew every experiment as a specimen: the thing it is about. Washed in colour, it runs today. In outline, it does not yet.</p>
<div class="er-key-marks">
<figure class="er-plate er-plate--mark">{plates.sample(True)}<figcaption>In colour: live today</figcaption></figure>
<figure class="er-plate er-plate--mark">{plates.sample(False)}<figcaption>In outline: not running yet</figcaption></figure>
</div>
<p class="er-key-note">Nothing in a drawing is counted or measured. Only the colour is data.{fallback}</p>
<p class="er-eyebrow er-key-habitats">The habitats</p>
<ul class="er-key">{key}</ul>
</div>
</section>
<section class="er-section" id="bench">
<div class="er-wrap">
<p class="er-eyebrow">The cabinet</p>
<h2 class="er-h2">Every specimen, labelled.</h2>
<div aria-label="Habitat" class="er-filters er-lab-tools" role="group">{chips}</div>
<p aria-live="polite" class="er-lab-showing">Showing <span class="er-lab-shown">{len(exps)}</span></p>
<div class="er-exps">
{chr(10).join(cards)}
</div>
</div>
</section>
{papers}'''
    desc = 'Open experiments by Elliot Roth: what each one is, what exists, and what is still missing.'
    return shell('Research', desc, '/research/', body, script=INDEX_SCRIPT)


def sitemap(exps):
    path = os.path.join(ROOT, 'sitemap.xml')
    text = open(path, encoding='utf-8').read()
    text = re.sub(r'  <url>\s*<loc>' + re.escape(SITE) + r'/research/[^<]*</loc>.*?</url>\n', '', text, flags=re.S)
    add = [('/research/', '0.8')] + [(f'/research/{p["slug"]}/', '0.6') for p in exps]
    block = ''.join(f'  <url>\n    <loc>{SITE}{u}</loc>\n    <changefreq>monthly</changefreq>\n'
                    f'    <priority>{pr}</priority>\n  </url>\n' for u, pr in add)
    bw.write('sitemap.xml', text.replace('</urlset>', block + '</urlset>'))


def main():
    cats, exps = load()
    for i, p in enumerate(exps):
        bw.write(f'research/{p["slug"]}/index.html',
                 exp_page(p, exps[i - 1] if i else None, exps[i + 1] if i + 1 < len(exps) else None))
    bw.write('research/index.html', index_page(cats, exps))
    sitemap(exps)
    print(f'built the field notebook and {len(exps)} experiment pages')


if __name__ == '__main__':
    main()
