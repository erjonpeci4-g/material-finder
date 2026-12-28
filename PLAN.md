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

## Where this stands (28 December 2026, stopped by a usage limit)
Known crystals, Quantum ESPRESSO against WIEN2k: Si +0.1%, Al -2.5%, Cu +0.7%, Ni -1.7%, W +0.3%, Pt +0.4%. Aluminium convergence: cutoff 30 to 50 Ry changes K by 0.03 GPa; k-spacing 0.30 / 0.20 / 0.15 gives 75.6 / 76.2 / 77.0.
Left running, all saved to disk: tungsten convergence (`results/validation.log`), LAMMPS sweep (`results/lammps.log`, `results/lammps.json`), training in the card queue (`results/ml/train-*.log`).
No candidate has been calculated with Quantum ESPRESSO and no picks are frozen yet. The app was only seen with stand-in numbers; `app/data.json` does not exist.

Next, in this order:
1. Check that `net-system-0..4`, `net-random-0..4`, `net-leaked-0..4` exist in `results/ml`; if not, `sh train.sh ml.train system` (then random, leaked). Finished folds are skipped.
2. Choose the k-spacing and cutoff from the tungsten check, set `QE` in `sim/physics.py`, write the choice here.
3. `python -m ml.choose`, then commit `results/protocol.json` BEFORE step 4.
4. `sh run_sim.sh python -u sim/campaign.py qe` (98 crystals, resumable, hours).
5. Add `aluminium` (K and K1 from `results/validation/qe_known.json`) to the app data in `ml/score.py`: the page needs `data.aluminium` and it is not written yet. Then `python -m ml.score`.
6. Tests, README.md, SKILLS.md, the @RESULTS@ / @WRONG@ / @QUESTIONS@ parts of EXPLAIN.md, handoff/, a reproducibility rerun, make_zip.py tried from an empty folder, screenshots compared with DESIGNS.md.
