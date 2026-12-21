---
exp: 21
title: Muppet Genomics Lab
category: commons
status: live
year: 2026
line: Felt has a genome. A 3D lab where you breed puppet creatures with real Mendelian rules, and a field guide that treats the Muppets as one family tree.
readouts: genes = 9 | founders = 5 | characters to cross = 25 | lineages = 5 | mutation rate = 8% | servers = 0
links: Enter the lab > https://muppet-genetics.netlify.app/ | Breed in 3D > https://muppet-genetics.netlify.app/lab/ | The field guide > https://muppet-genetics.netlify.app/field-guide/ | The code > https://github.com/ThatMrE/muppet-genetics
---

## What it is

A joke that turned into a genetics teaching toy. Every creature in the 3D lab is a genome: nine genes, from head plan and colour to covering, eyes, mouth and temperament. Each gene is a pair of alleles. Pick two parents, breed them, and the child gets one allele from each. Founder alleles dominate. Colour blends. A recessive sincerity allele hides under every temperament until two copies meet. Each allele passed down has an 8% chance to mutate.

The Punnett square for every gene sits beside the child, so you can see the odds before the roll and the result after. Keep a child, breed it again, and the pedigree rides along in the link.

The field guide is the other half. It reads the Muppets, Sesame Street, Fraggle Rock, Dinosaurs and The Dark Crystal as one lineage: a phylogeny, a germline of the performers who carried each character, and a cross lab where any two of 25 characters can be bred, kept and bred again across generations.

## How it is built

Static pages, no server, no build step. The creatures are rendered in the browser with Three.js: felt sheen, shell-texture fur, a hinged jaw. A genome is a short key in the URL, so a creature is a link. On phones it renders lighter and pauses when it is off screen.

## What it is not

- Not real genetics. Mendel's rules are real. The genes are invented.
- Not canon. Canon notes appear only where a pairing exists on screen. Everything else is extrapolated.
- Not affiliated with or endorsed by The Muppets Studio, Disney, Sesame Workshop or The Jim Henson Company. A fan project.
