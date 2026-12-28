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
