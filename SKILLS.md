# Skills shown, where they are, and what each one changed

| Skill | Where | Measured effect |
|---|---|---|
| Checking a simulator before trusting it | `sim/validate.py`, `results/validation/` | Quantum ESPRESSO within 2.5% of WIEN2k reference values on six known crystals. LAMMPS gives 101.5 GPa for silicon, published about 101.4 |
| Convergence study | `sim/validate.py`, `results/validation/qe_alloy_settings.json` | A cheaper cutoff looked fine on pure metals and failed on a magnetic alloy, so 40 Ry was used in place of 30 |
| Quantum ESPRESSO (density functional theory) | `sim/physics.py` (`qe_eos`), `sim/campaign.py` | 98 candidates, 96 finished, 23.6 core-hours, saved after every energy and resumable |
| LAMMPS | `sim/physics.py` (`lammps_eos`) | 98 candidates and 350 labelled alloys. As a rival it had 6 of 10 confirmed picks |
| ASE | `sim/physics.py` | One definition of each crystal and its seven sizes for both simulators |
| pymatgen | `ml/data.py`, `ml/features.py` | Found the 98 crystals whose atoms are fixed by symmetry, and built every neighbour graph |
| PyTorch graph network, written from its parts | `ml/model.py`, `ml/train.py` | Typical error on alloys it never saw: 3.9%, against 6.3% for a random forest and 10.7% for averaging the metals |
| Ruling out leakage | `ml/data.py`, `tests/test_honest.py` | 350 mixes made only of the 16 metals taken out of training, pure metals kept. A test fails if one chemical system is shared |
| Measuring what leakage does | `ml/train.py` (`leaked`, `random`), `ml/score.py` | Error looks 13% smaller with relatives in training, 4% smaller with a random split of everything |
| Choosing before checking | `results/protocol.json`, commit `c796379` | Picks, rivals and pass rule fixed before the first candidate was calculated |
| Strong baselines | `ml/baseline.py`, `ml/choose.py` | They showed that the network does not pick better than a random forest or an average |
| Testing the grader | `tests/test_honest.py` | Perfect picks score 10 of 10, the worst picks 0 of 10 |
| Finding out why a number is wrong | `ROUGH` in `sim/physics.py`, `tests/test_physics.py` | Silicon 24% too stiff: found the cause, fixed it, and rough curves are now rejected |
| Testing a doubtful result | `sim/after.py`, `ml/doubt.py` | One confirmed pick is magnetic at large sizes. Refitted, the score holds. If that pick is wrong, 9 becomes 8 |
| Reproducible runs | `rebuild.sh`, `sim/Dockerfile`, `ml/again.py` | Second training: 0.0612 against 0.0620. Second quantum check: same energies |

## Tried, and no help
- **The network for making the shortlist.** Simple averaging picks as well.
- **A larger network** (160 in place of the default width) and **longer training** (80 rounds): no better on validation crystals.
- **Reversing chromium's magnetism** to explain the misses: the calculations went back to the same answer.
- **Linked processes inside one quantum calculation**: slower than separate calculations side by side on this laptop.
