---
exp: 18
title: PaperScraper3000
category: instruments
status: live
year: 2026
line: It reads the week's new biology preprints, ranks them against what you care about, and mails you the ten that matter.
readouts: reads = bioRxiv | ranks with = Claude | digest = top ten, every Monday
links: Set it running > https://unique-madeleine-e18686.netlify.app/ | The code > https://github.com/ThatMrE/paperscraper3000
---

## What it is

A reader for bioRxiv. You give it the categories and the topics you follow; it scans the new preprints over the last 7, 14 or 30 days, has Claude rank them by relevance, and builds a newsletter of the top ten. It can copy the digest out or mail it, and it offers a Monday-morning subscription.

## What it is not

- The ranking is a language model's judgment of relevance, not a measure of quality or truth. It sorts the pile; it does not referee it.
- It reads bioRxiv only, so it misses work posted elsewhere or already in journals.
