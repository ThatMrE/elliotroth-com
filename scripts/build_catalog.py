#!/usr/bin/env python3
"""Render the back catalog in archive/_src/site-lists.html from data/catalog.json.

One record per idea, with the formats it exists in beside it, after Bret
Victor's index ("The Humane Representation of Thought - talk, doc, poster").
The point is that a thing built, a thing written about and a thing talked
about are the same thing seen from three sides.

The cards are not on the homepage any more: the reef and the archive list every
built thing, so the block lives in a source file that the archive and the mind
map read. The script owns exactly one block there: <div class="er-built"> ... </div>. It
refuses to run if it cannot find that block exactly once, and it refuses to
write if any title, blurb or URL present in the old block is missing from the
new one. Run from the repository root:

    python3 scripts/build_catalog.py          # rewrite the block
    python3 scripts/build_catalog.py --check  # report drift, change nothing
"""
import html
import json
import re
import sys

PAGE = 'archive/_src/site-lists.html'  # a source file; the homepage no longer carries the cards
DATA = 'data/catalog.json'
OPEN_TAG = '<div class="er-built">'


def find_block(page):
    """Return (start, end) of the er-built div, matching tags by depth."""
    starts = [m.start() for m in re.finditer(re.escape(OPEN_TAG), page)]
    if len(starts) != 1:
        sys.exit(f'expected exactly one {OPEN_TAG} in {PAGE}, found {len(starts)}')
    i = starts[0]
    depth, k = 0, i
    while k < len(page):
        if page.startswith('<div', k):
            depth += 1
        elif page.startswith('</div>', k):
            depth -= 1
            if depth == 0:
                return i, k + len('</div>')
        k += 1
    sys.exit(f'{OPEN_TAG} is never closed')


def render(records):
    out = [OPEN_TAG]
    for r in records:
        out.append(f'<div class="er-artifact" data-class="{r["class"]}">')
        out.append(f'<p class="er-artifact-meta"><span>{r["year"]}</span>'
                   f'<span>{r["class"]}</span></p>')
        out.append(f'<h3>{r["title"]}</h3>')
        out.append(f'<p>{r["blurb"]}</p>')

        chips = []
        for fmt in r['formats']:
            if fmt == 'press' and r.get('link'):
                chips.append(f'<a href="{r["link"]["url"]}" rel="noopener" '
                             f'target="_blank">press &rarr;</a>')
            elif fmt == 'talk' and r.get('talk'):
                chips.append(f'<a href="{r["talk"]["anchor"]}">talk &rarr;</a>')
            else:
                chips.append(f'<span>{fmt}</span>')
        out.append('<p class="er-formats">' + ''.join(chips) + '</p>')
        out.append('</div>')
    out.append('</div>')
    return '\n'.join(out)


def facts(markup):
    """Every title, blurb and URL in a block, for the no-loss check."""
    return (set(re.findall(r'<h3>(.*?)</h3>', markup, re.S))
            | set(re.findall(r'<p>(?!<span)(.*?)</p>', markup, re.S))
            | set(re.findall(r'href="([^"]+)"', markup)))


def main():
    check = '--check' in sys.argv
    page = open(PAGE, encoding='utf-8').read()
    records = json.load(open(DATA, encoding='utf-8'))

    i, j = find_block(page)
    old, new = page[i:j], render(records)

    lost = facts(old) - facts(new)
    if lost:
        sys.exit('refusing to write, these would be lost:\n  '
                 + '\n  '.join(sorted(repr(x) for x in lost)))

    if old == new:
        print(f'{len(records)} records, block already current')
        return
    if check:
        sys.exit(f'drift: {PAGE} does not match {DATA}. '
                 'Run scripts/build_catalog.py to rewrite it.')

    open(PAGE, 'w', encoding='utf-8').write(page[:i] + new + page[j:])
    print(f'{len(records)} records rendered into {PAGE}')


if __name__ == '__main__':
    main()
