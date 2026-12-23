---
exp: 20
title: Venus cloud evidence
category: off-world
status: written up
year: 2026
line: I reran the main claimed signs of life in Venus's clouds on their own public data. None holds up. Four real puzzles stay open, and none of them needs life.
readouts: claims rerun = 5 | survive as detections = 0 | open questions = 10 | data = public archives only
links: Walk through the clouds > https://venus-cloud-evidence.netlify.app/ | The ten open questions > https://venus-cloud-evidence.netlify.app/#open | Findings summary > https://github.com/ThatMrE/venus-upper-atmo/blob/main/reports/Findings%20summary.md | Short review > https://github.com/ThatMrE/venus-upper-atmo/blob/main/reports/Venus%20cloud%20biosignatures%20and%20life%20detection.md | Test rules, written before I looked > https://github.com/ThatMrE/venus-upper-atmo/blob/main/organics_lines/PREREGISTRATION.md | The code and data > https://github.com/ThatMrE/venus-upper-atmo | Preprint source > https://github.com/ThatMrE/venus-upper-atmo/blob/main/reports/Venus%20clouds%20preprint.md
paper_title: Venus's clouds show anomalies, not life: a reanalysis of public data
paper_url: https://venus-cloud-evidence.netlify.app/venus_clouds_preprint.pdf
paper_kind: preprint in draft
paper_note: PDF, 79 pages. Not peer reviewed. Put together with AI help; every number traces to a script in the repo.
---

## What it is

A rerun of the main claims of life in the Venus clouds, using only public data: the 1978 Pioneer Venus probe, ALMA, the JCMT, MESSENGER, Venus Express, iSHELL and the VLA. For most tests I committed the test and its pass rule to the repository before I looked at the data. I call those registered. Anything I found after looking is labelled post hoc, a lead and not a result.

## What I found

- **Phosphine inside the clouds.** The 1978 mass-34 signal fits hydrogen sulfide as well as phosphine. Telling them apart needs 4 to 7 times the instrument's resolution.
- **Phosphine above the clouds.** In the 2019 ALMA data, the original method makes false three-sigma features in 30 to 80% of spectra at places where no line can be. In 692 JCMT spectra from 2017 to 2025, no campaign passes my registered rule.
- **Glycine.** The signal is 0.2 to 3.4 times the noise, in the wrong direction, against a claimed 16.7.
- **Why they failed.** Each claim leaned on a choice made after seeing the data, like how to remove the baseline. With structured noise, choices like that make false features.
- **The 1978 phosphorus is real.** It behaves like phosphorus in cloud particles broken up by the inlet, not like phosphine gas. Intact phosphoric acid is ruled out.

## What is still open

Four puzzles survive: SO2 vanishes inside the clouds, something unknown absorbs ultraviolet light, nobody knows what the large particles are, and the phosphorus carrier has no name. Chemistry without life could explain all four. None is solved. The walkthrough lists ten open questions, each with a bounty for the lab, telescope or spacecraft test that would answer it.

## What does not exist yet

- No peer review. The preprint, the review and the findings summary are drafts.
- No new measurement of SO2 or water below the clouds after 2019. My three routes (iSHELL, VIRTIS-H and the VLA) each failed their own checks, so I stopped.
- No oxygen value at 60 to 70 km. The archive spectra were not good enough.
- No lab work. The cheapest next steps are lab tests in concentrated sulfuric acid, and none has run.
