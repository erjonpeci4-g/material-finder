# Material Finder

Choose what you want from a mix of two metals. A neural network ranks 98 crystals it was never trained on, you can turn and squeeze the best ones, and a quantum physics calculation shows which picks were right.

![The ten picks under pistons](handoff/shots/start.png)

## Start
Needs Python 3.9 or newer. Nothing to install or download.

```
python start.py
```

It opens http://127.0.0.1:8045. The page shows real results that were calculated beforehand.

## Results
A pick is **confirmed** when the physics calculation puts it in the best fifth of all allowed mixes. The picks and this rule were [saved in Git](PLAN.md) before any candidate was calculated. Blind picking gets about 2 of 10.

| Who picked ten | Hard to squeeze | Hard but light | Hard, no precious metals | Typical error of its guesses |
|---|---|---|---|---|
| **Neural network** | 9 | 7 | 8 | **4.2%** |
| Random forest | **10** | **9** | 8 | 6.6% |
| Average of the two pure metals, no AI | 9 | 6 | 8 | 9.9% |
| LAMMPS, a fast simulation | 6 | 4 | 6 | 14.6% |
| Random draw | 1 | 1 | 2 | |

- The network clearly beats chance. **It does not beat the simpler methods at picking.** Its advantage is closer numbers.
- Every one of its misses contains chromium.
- On 293 labelled alloys kept out of training, its typical error is 3.9% (random forest 6.3%, averaging 10.7%, LAMMPS 15.5%).
- Letting related alloys into training makes the network's error look 13% smaller. A random split of the full dataset makes it look 4% smaller.
- Two of 98 calculations did not converge and count as not confirmed. Finished later with gentler settings, they would not change the score.
- The confirmation of Co₃Ta is uncertain: this check gives 244 GPa, the open dataset 147. Without it the network has 8 of 10 for "hard".

**What agreement does not prove.** The training values are calculations made with the same theory as the check. Agreement means the network can stand in for that calculation. It says nothing certain about real metal, and nothing here is claimed to be a new material.

## How it works
1. **pymatgen** finds cubic two-metal crystals whose atoms are held in place by symmetry, and builds each crystal's neighbour graph.
2. **PyTorch**: a graph network predicts the bulk modulus (resistance to squeezing). It is trained on 10,637 crystals, with every mix made only of the 16 metals removed. The pure metals stay in.
3. **ASE** changes the size of each crystal in seven steps.
4. **LAMMPS** and **Quantum ESPRESSO** calculate the energy at each size. The curve gives the bulk modulus.

Both simulators were first compared with published values. Quantum ESPRESSO is within 2.5% of the WIEN2k reference for silicon, aluminium, copper, nickel, tungsten and platinum.

## Run the calculations
Needs Docker, and Git Bash on Windows. The container has no network and uses 3 cores and 2.5 GB.

```
docker build -t material-finder-sim sim
sh get_data.sh physics
sh run_sim.sh sh sim/make_eam.sh
sh run_sim.sh python sim/validate.py qe
sh run_checks.sh
```

`validate.py` repeats the known crystals. `run_checks.sh` calculates all 98 candidates at about 4 minutes each, and can be stopped and continued. Finished results are kept: move `results/qe` and `results/energies` away to start from nothing.

## Rebuild everything
From the repository, not the zip. Needs Docker, Python 3.13 and a graphics card, and downloads about 185 MB of data plus the packages.

```
sh rebuild.sh
```

It downloads, trains, freezes the picks, runs the calculations, scores them and runs the tests. Finished parts are kept. A second training run gave a test error of 0.0612 against 0.0620 (allowed difference 0.002), so it agrees but is not identical. Repeating one quantum check from nothing gave the same energies.

## Credits
- Data: Matbench (Dunn et al. 2020), built from the Materials Project (de Jong et al. 2015).
- Pseudopotentials: GBRV v1.5 (Garrity et al. 2014), GPL 3, downloaded by the script.
- Metal potential: Zhou, Johnson and Wadley 2004, with chromium from Lin et al. 2008, made by the tool that comes with LAMMPS. The files in `data/eam` are from LAMMPS, GPL 2.
- Quantum ESPRESSO, LAMMPS, ASE, pymatgen, PyTorch. Font: Anybody, SIL Open Font License.

[EXPLAIN.md](EXPLAIN.md) tells the whole story in plain words. PLAN.md, in the repository, has the decisions and licences.
