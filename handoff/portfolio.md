# Material Finder

**One line:** choose what you want from a mix of two metals; a neural network ranks 98 crystals it was never trained on, and a quantum physics calculation shows which picks were right.

**Repository (private):** https://github.com/erjonpeci4-g/material-finder

## Three numbers

| Number | Comparison | Material Finder | How it was measured |
|---|---|---|---|
| Picks confirmed, "hard to squeeze" | about 2 of 10 for blind picking (this random draw: 1) | **9 of 10** | Picks saved in Git first, then 98 mixes calculated with Quantum ESPRESSO. 96 finished, the other two count as not confirmed. Confirmed = best fifth |
| Typical error on alloys it never saw | 6.3% random forest, 10.7% averaging the two metals | **3.9%** | 293 labelled alloys. Every mix made only of the 16 metals was removed from training, the pure metals stayed. Scored once |
| What the usual shortcut hides | | **13%** | How much smaller the same error looks when related alloys are allowed into training |

## Say this next to the numbers
- **The network does not pick better than simple methods.** Random forest 10 of 10, averaging the two metals 9 of 10. Its advantage is closer numbers. Never show "9 of 10" without this.
- Other wishes: 7 of 10 for "hard but light", 8 of 10 for "no precious metals".
- The check is a calculation, and the training data are calculations of the same kind. It is not a laboratory test, and no new material is claimed.
- Every miss contains chromium. Two of 98 calculations did not finish and count as not confirmed.
- One confirmed pick (Co₃Ta) is uncertain. If it is wrong, 9 becomes 8.

## Built with
PyTorch (graph network), pymatgen, ASE, LAMMPS, Quantum ESPRESSO, scikit-learn, Docker, plain HTML and canvas. Data: Matbench, built from the Materials Project.

## Size and speed
- Zip: 0.5 MB (`dist/material-finder.zip`, made by `make_zip.py`). Python 3.9 or newer, nothing to install or download.
- Quantum calculations: 23.6 core-hours for 98 crystals, about 4 minutes each on 3 cores while the laptop was shared. Training: about 12 minutes for the five networks on an RTX 4050 laptop card.

## Files here
- `demo.json`: real results, with every pick and miss and all 98 mixes. Made by `make_demo.py`.
- `shots/` (1600x1000): `start`, `squeezed`, `crystal`, `proof`, `list`, and `phone`.
