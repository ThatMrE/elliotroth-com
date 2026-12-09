---
exp: 16
title: Genome Explorer
category: n-of-1
status: prototype
year: 2026
line: My own whole genome, 37.5 million variants, turned into a chromosome map I can read myself. Every dot is clickable, down to the paper it comes from.
readouts: subject = 1 (me) | variants = 37.5M | pipeline = offline, on my machine | shared copy = encrypted, passphrase only | examples here = synthetic
---

## What it is

I sequenced my own genome and, instead of trusting a report someone else controls, I built the tool to read it. The raw file goes in. An interactive map of all 22 chromosomes comes out, every variant a dot I can hover, click open, and chase down to the paper it rests on.

## What it does

- A chromosome map. Hover a variant for the short version, click it for the full read and the citations, click a category to pull up every variant in it.
- Pharmacogenomics. How my body is likely to handle common drugs, by the same star-allele rules a pharmacist uses.
- Polygenic scores. Where I sit on the curve for a trait, worked out from published weights.
- Protective alleles. A cross-check against the Church lab list of protective and gene-therapy-target variants, with each claim held up against the primary literature instead of taken on faith.
- A second genome. Drop one in and it models the carrier overlap and the risk a child would inherit.

## How it is built

Plain Python, no cloud, nothing handed to a third party. It streams the file into a local index, annotates it against the public reference databases, and renders a self-contained viewer. When I share a read-out, it is encrypted in the browser first: the host only ever holds the ciphertext, and nothing opens without a passphrase that never leaves the page.

## What does not exist

- No diagnosis. This is imputed consumer data, and the rare, serious variants are the ones it calls least reliably.
- No clinic-grade result. Anything worth acting on has to be confirmed on a proper test.
- No data published here. Nothing on this page is a real call from my genome. Every example is synthetic.

## Not advice

This is the record of a tool I built for myself. It is not medical advice, not a diagnosis, and not something to point at anyone else's genome without the same care. A genome is permanent and it is yours. I wanted to treat mine that way.
