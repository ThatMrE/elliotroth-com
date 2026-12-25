---
exp: 22
title: Chopsticks vs. fly brain
category: instruments
status: live
year: 2026
line: Try to pinch a fly out of the air with chopsticks. The fly dodges with a small model of its own escape circuit, and you watch that circuit fire.
readouts: ommatidia = 48 | time step = 2 ms | flight speed = about a tenth of real | connectome neurons used = 0
links: Play it > /research/fly-chopsticks/play/
---

## What it is

A game in the browser. You hold the chopsticks. The fly is flown by a toy model of the circuit a real fly uses to get away from things that loom at it.

- **The fly sees you.** A ring of 48 ommatidia looks out in every direction except a blind spot behind it. Only the chopsticks cast a shadow on it.
- **It reacts to change, not to things.** An OFF channel passes what just got darker. Neighbouring pairs compare timing to tell which way an edge moves, in the style of the fly's T5 cells.
- **Looming is edges moving apart.** LPLC2-style detectors fire when edges spread outward on both sides of a point. An LC4-style drive adds how fast things are darkening.
- **One neuron decides.** Both feed a giant fiber, a leaky integrator with a threshold. When it spikes, the fly bolts toward the quietest part of its visual field.
- **You see all of it.** Beside the arena the eye, the detectors and the giant fiber's voltage run live. After each snap the page says how many milliseconds in the fiber fired.

So the way to win is the way it works on a real fly. Move slowly, match its speed, then snap.

## What is built, and what is not

- **Built:** the game and the model, in one page of plain JavaScript. No libraries, no server.
- **Not built:** a simulation of the fly connectome. This is a hand-written toy of one pathway, a few dozen units. It uses none of the mapped neurons or their wiring.
- **Not measured:** nothing here was fitted to recordings. The weights were tuned by hand until the game was hard but winnable. The time constants are plausible, not sourced.
- **Not real:** the fly lives in a flat plane and flies at about a tenth of real speed, so a person has a chance.
- **Checked only by bots.** In test runs a perfectly aimed, speed-matched snap caught the fly a bit over half the time, and a sloppy one about one time in six. The runs were short and the numbers moved between them. I have not counted how people do.

Built with Claude in one sitting.
