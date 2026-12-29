# Material Finder: plan, decisions and results

**Purpose.** Pick what you want from a metal alloy; a model ranks 98 crystals it was never shown, and a quantum physics calculation says whether the ranking was right.

## Why this property and this family
- **Property: how hard a crystal is to squeeze** (bulk modulus, in GPa). Anyone can picture it, the open data has 10,987 values, and both simulators can calculate it directly: change the size of the crystal a little, see how much the energy goes up.
- **Family: ordered alloys of two metals out of 16** (Mg Al Ti Cr Fe Co Ni Cu Zr Mo Pd Ag Ta W Pt Au), cubic, at most 6 atoms in the repeating unit, every atom held in place by symmetry. Then the only thing that can change is the size, so one crystal needs seven small quantum calculations and nothing else.
- LAMMPS decided the 16 metals: a published potential covers exactly these and any mixture of them (Zhou, Johnson and Wadley 2004; chromium from Lin 2008). Its 17th metal, lead, is left out because it is toxic.

## Existing work, and what is different here
- Active learning over 2.7 million crystals found 632 predicted above 400 GPa, checked with quantum calculations (Materials Horizons 2025, D5MH00195A).
- Bayesian optimisation with MEGNet (arXiv 2104.10242), and the Brgoch group's search for superhard materials (2018), which also measured samples in a press.
- Universal potentials benchmarked on elastic properties (arXiv 2510.22999); MatFold (Witman and Schindler 2025) on honest splits; the Matbench leaderboard, whose best error on this data is 0.049.
- These are far bigger. The difference here is small and specific: a comparison group and a pass rule written down before the checks, the shortcut split measured next to the honest one, a no-AI rule and a cheap simulator in the same race, and an app a person without a science background can use. Nothing here is claimed to be a new material or a first.

## Data and tools
| What | Source | Size | Licence |
|---|---|---|---|
| matbench_log_kvrh, 10,987 crystals with K | ml.materialsproject.org | 4 MB | Matbench repo: MIT. Built from Materials Project data |
| matbench_mp_e_form, 132,752 crystals with formation energy | ml.materialsproject.org | 167 MB | same |
| GBRV v1.5 pseudopotentials | physics.rutgers.edu/gbrv | 13 MB | GNU GPL 3 |
| EAM alloy potential, made by LAMMPS's `tools/eam_database` | github.com/lammps/lammps, stable_22Jul2025 | small | GPL 2 |
| WIEN2k reference values (Delta project) | github.com/molmod/DeltaCodesDFT | small | LGPL 2.1 |
| Quantum ESPRESSO 7.6, LAMMPS 2025.07.22, ASE 3.26 | conda-forge, in Docker | about 1 GB | GPL 2, GPL 2, LGPL |
| pymatgen 2025.10.7, PyTorch 2.11 | PyPI | | MIT, BSD |

The Materials Project terms page refused automated reading, so its CC BY 4.0 licence is from general knowledge, not checked here. The raw files are not in this repo.

## How leakage was ruled out
- Every crystal made only of the 16 metals (two or more of them) is removed from training: 350 labelled crystals. Pure metals stay. Chemical systems shared between training and candidates or family test: 0.
- Settings are chosen on validation crystals inside the training part of fold 0, grouped by chemical system.
- The family test (293 labelled two-metal alloys) is scored once, after the settings are fixed.

## The rules of the check, written 28 December 2026 before any candidate was calculated
1. **Three wishes:** *hard* (highest K), *light* (highest K divided by density), *cheap* (highest K with no platinum, palladium, gold or silver).
2. **Who picks:** the network, a random forest, the no-AI mixing rule (average of the two pure metals), and a random draw (seed 2026). Ten picks each, per wish, frozen in `results/protocol.json` and committed before the quantum calculations start.
3. **Physics check:** Quantum ESPRESSO, PBE, seven sizes from 94% to 106% of the volume, Birch-Murnaghan fit, same settings for all, settings taken from the convergence check on known crystals.
4. **Confirmed** means: the crystal is in the best fifth of all candidates allowed for that wish, ranked by the physics check. The whole pool is calculated, so a random pick is confirmed 20% of the time on average.
5. A calculation that fails counts as not confirmed for whoever picked it.
6. Main number: confirmed picks out of 10 for *hard*, network against random. Also reported: the other wishes, forest and mixing rule, and how far each predicted K is from the calculated one.
7. **What agreement does not prove.** The training values are themselves quantum calculations with the same theory (PBE). Agreement shows the network learned to stand in for that calculation on alloys it never saw. It does not show that the real metal behaves this way, that it can be made, or that it is useful.

## Setup check: what went wrong and what it taught
- **Silicon came out 24% too stiff on the first try.** One of seven energies sat 15 meV below the curve. The run repeated exactly, so it was not noise: the two neighbouring sizes had settled on different Fermi levels. Cold smearing is made for metals; silicon has a gap, so that level is not unique. Fixed by using fixed occupations for silicon. For the candidates (all metals), any curve rougher than 1 meV per atom is now rejected and redone with plain Gaussian smearing (`sim/physics.py`, `ROUGH`), and a test replays the mistake.
- LAMMPS read a 17 MB potential through the Windows folder for every energy. Copying it into the container once and keeping one session per crystal took a run from minutes to seconds.
- Splitting one quantum calculation over three linked processes was slower than three separate calculations side by side, because the laptop was shared.
- The mixing rule had no value for zirconium in the element table. It now uses the pure metals from the training data (same theory), which also makes it a stronger rival.

## Settings of the physics check, fixed before the first candidate
Cutoff 40 Ry (320 Ry for the charge), k-spacing 0.20 per angstrom, cold smearing 0.02 Ry, seven sizes.
- Tungsten: coarser sampling (0.30) changes K by +1.7%, finer (0.15) by -0.1%. So 0.20 it is.
- Cheaper cutoffs looked safe on aluminium and tungsten (30 Ry changes K by 0.0% and 0.5%). Tried on three alloys that are not candidates, 30 Ry failed on the magnetic one, AlCo3: energies jump by up to 10 meV, the same jumps with two smearing methods. At 40 Ry they are smooth to 0.1 meV. Checking only the pure metals would have missed this.
- About 4 minutes per crystal on three cores.
- LAMMPS also picks ten per wish, frozen with the others.
- Eleven non-cubic alloys of the family first crashed LAMMPS because their axes were left-handed. Fixed, with a test. Two still fail and are counted as failed.

## Results, scored once on 28 December 2026
The picks were committed as `c796379` before any candidate was calculated. All numbers: `results/summary.json`.

| Confirmed of 10 | Network | Forest | Averaging | LAMMPS | Random | Chance |
|---|---|---|---|---|---|---|
| hard (98 allowed, best 20) | 9 | 10 | 9 | 6 | 1 | 2 |
| light (98, best 20) | 7 | 9 | 6 | 4 | 1 | 2 |
| cheap (55, best 11) | 8 | 8 | 8 | 6 | 2 | 2 |

| Typical error | Network | Forest | Averaging | LAMMPS |
|---|---|---|---|---|
| Against the physics check, 96 crystals | 4.2% | 6.6% | 9.9% | 14.6% |
| Against the dataset, 293 hidden alloys | 3.9% | 6.3% | 10.7% | 15.5% |

- The network beats chance (blind picking does this well about once in a million for *hard*). It does not beat the forest or the average at picking. Its numbers are closer; the 95% range of that gain on the 293 alloys excludes zero.
- The random draw was a little unlucky: 2 of 10 is what blind picking gives on average.
- Physics check against the dataset, 67 crystals with both: typically 1.7% apart.
- Flattery: random split 3.9% (network) and 6.3% (forest) on 10,637 crystals; relatives in training 13.4% on the family.
- Misses: CrCo3, CrFe3 (two forms) and CrNi3. All contain chromium and all were guessed too high.
- Failed calculations: CrFe3-221 and ZrCo2-227, counted as not confirmed (rule 5).

## Follow-up, done after scoring. It does not change the score
`sim/after.py`, `ml/doubt.py`, `results/after.json`, `results/doubt.json`.
- Both failures finished with gentler steps: CrFe3 100 GPa (the network said 220) and ZrCo2 147. Scores stay the same.
- Chromium started pointing against the other metal went back to the same energies, within 0.001 meV per atom. Orders that need a larger cell were not tried.
- Six crystals become magnetic inside the seven sizes. The worst is TaCo3: 244 GPa here, 147 in the dataset. Fitted only on the five sizes without magnetism it gives 249 with a far smoother curve. Fitting all six from five sizes leaves every score the same.
- A strongly magnetic start did not finish for TaCo3 and gave a rough curve for CrCo3, so those two stay open. If TaCo3 is wrong or left out, *hard* becomes network 8, forest 9, average 9, LAMMPS 6.
- If all six were counted as failed, *hard* would be network 5, forest 6, average 7, LAMMPS 8. That is a harsh reading, because five of the six curves are fine around the resting size, but it shows how much of the top depends on cobalt alloys.
- One finished crystal (AlNi3) calculated again from nothing: same energies.
- Training repeated: 0.06121 against 0.06195, tolerance 0.002 set beforehand.

## Where this stands (29 December 2026)
Finished: app, checks, follow-up, tests, documents, handoff, zip. `sh rebuild.sh` runs everything. It was tested on 29 December with the trained networks and the quantum results kept (10 minutes): same scores, 20 tests passed. The training and the quantum part were each repeated separately, for one network and one crystal, not in one run from nothing.
Not done: magnetic orders in larger cells, and any laboratory comparison. Nobody outside the project has tried the app yet.
