# Material Finder, explained from zero

## What it does
Mix two metals and the atoms can line up in a regular pattern. That pattern is a crystal, and every mix has its own stiffness. Finding the stiffness normally takes a slow physics calculation or a laboratory. This project trains a neural network to guess it in a blink, lets the network pick its ten best out of 98 mixes it has never seen, and then runs the slow calculation on all 98 (two did not finish) to see whether the picks were right.

The property is the **bulk modulus**: how hard a material pushes back when squeezed from every side. The unit is GPa. Aluminium is about 78, tungsten about 300.

## The tools, and why each was needed
- **pymatgen** reads crystals and understands their symmetry. It found which mixes are cubic with every atom pinned in place, who sits next to whom (the network's input), and which mixes are close to stable.
- **PyTorch** is where the network is built and trained. It is a *graph network*: atoms are points, close neighbours are joined by lines, and each atom repeatedly "listens" to its neighbours before the whole crystal gives one number.
- **ASE** holds a crystal in Python and changes its size, so the same crystal goes to both simulators in exactly the same shape.
- **LAMMPS** is the fast simulator. It treats atoms like balls joined by springs whose strength comes from a published formula. Seconds per crystal, but only as good as the formula.
- **Quantum ESPRESSO** is the accurate one. It solves the quantum equations for the electrons (a method called density functional theory). Minutes per crystal. This is the judge.

Both simulators are used the same way: make the crystal a little smaller and a little larger (seven sizes), record the energy each time, and look at the bowl-shaped curve. A steep bowl means hard to squeeze.

## How it was kept honest
1. **Known answers first.** Silicon, aluminium, copper, nickel, tungsten and platinum were calculated and compared with published values before anything new.
2. **No relatives in the training data.** All 350 labelled mixes made only of these 16 metals were removed before training. The pure metals stayed in: 33 crystals such as plain nickel or plain tungsten. If the network had seen one mix of nickel and aluminium, guessing another would prove little.
3. **The shortcut was measured.** The usual way is to split the data at random. I ran both ways to show how much better the random way makes a model look.
4. **The rules came first.** The picks, the comparison groups and the meaning of "confirmed" were saved in Git before the first candidate was calculated.
5. **Rivals.** A random draw, a simple average of the two pure metals, a random forest and LAMMPS all had to pick ten as well.

## What came out
The calculation was run on 98 mixes, about 24 processor-hours in total. 96 finished; the other two count as not confirmed. A pick counts as confirmed when it lands in the best fifth, so blind picking gets about 2 of 10.

| Who picked | Hard to squeeze | Hard but light | Hard, no precious metals | Its guesses are typically off by |
|---|---|---|---|---|
| The network | **9 of 10** | 7 of 10 | 8 of 10 | **4%** |
| Random forest (simpler AI) | 10 of 10 | 9 of 10 | 8 of 10 | 7% |
| Averaging the two metals (no AI) | 9 of 10 | 6 of 10 | 8 of 10 | 10% |
| LAMMPS | 6 of 10 | 4 of 10 | 6 of 10 | 15% |
| Random draw | 1 of 10 | 1 of 10 | 2 of 10 | no guess |

**What this means.** The network is far better than chance, but it did not pick better than the two simpler methods. Tungsten and tantalum are hard to squeeze, and a simple average already knows that. What the network adds is a closer number for each mix. If you only need a shortlist, the simple methods are enough. Saying so is part of the result.

**The shortcut.** On the 293 labelled mixes of these metals, letting relatives into the training data makes the network's error look 13% smaller. On the whole dataset a random split makes it look 4% smaller.

## What went wrong
- **Silicon came out 24% too stiff.** One of seven energies was slightly off. It repeated exactly, so it was not noise. The setting I used for spreading electrons over energy levels is made for metals, and silicon is a semiconductor. I fixed silicon, and added a rule that rejects any curve that is not smooth.
- **My simplest rival had no value for zirconium**, which would have made it look worse than it is. I gave it better numbers.
- **LAMMPS was slow for a silly reason:** it read a 17 MB file through a slow shared folder for every energy.
- **Eleven mixes crashed LAMMPS**, because it needs a crystal's axes in a certain order and theirs were mirrored. Nine now work; two still fail and are counted as failed.
- **A cheap setting looked safe and was not.** It gave good answers for pure aluminium and tungsten, then failed on a magnetic mix of aluminium and cobalt. I tried it on mixes before the real check, so it was caught in time.
- **Two of the 98 calculations did not finish.** The rule written beforehand says that counts against whoever picked them. With gentler settings both finished later, and the score would have been the same.
- **All the network's misses contain chromium.** Its guesses there were too high. I restarted those calculations with chromium's magnetism reversed. They settled back to the same answer, so the starting point was not the reason.
- **One confirmed pick is uncertain.** Cobalt and tantalum (Co₃Ta) turns magnetic when it is stretched. My value is 244, the dataset says 147. Using only the five sizes without magnetism gives 249, so the pick stands. A restart with strong magnetism never finished. If that pick were wrong, the network would have 8 of 10.

## What it does not show
- The training values are quantum calculations made with the same theory as my check. Agreement means the network can stand in for that calculation. It does not mean a real piece of metal behaves that way.
- Being hard to squeeze is not the same as being strong, tough or scratch-proof.
- Nothing says these mixes can be made or are useful. Some are only close to stable.
- The network is told the size of each crystal, which came from an earlier calculation. For a brand new mix that size would have to be found first.
- Magnetic mixes were calculated with all atoms pointing the same way. Some, especially with chromium, may prefer another order.

## Ten questions you may be asked
1. **What did you build?** A search for metal mixes that are hard to squeeze. A network ranks 98 crystals it never saw, and a quantum calculation checks them. 96 of the 98 finished.
2. **Did the AI win?** Against chance, clearly: 9 of 10 against about 2. Against simple methods, no, not at picking. Its numbers were closer: 4% off against 7% and 10%.
3. **What is data leakage, and where was the risk?** When the test is secretly easier because the training data holds near-copies. Here that means other mixes of the same metals. I removed all 350 of them, kept only the pure metals, and a test checks that no mix is left.
4. **How much does a random split flatter?** 4% on the whole dataset, 13% on this family. The size depends on how many close relatives there are.
5. **Why keep a baseline if you have a network?** Without the simple average I would have claimed that 9 of 10 was the network's doing.
6. **Why write the rules first?** Otherwise I could choose the pass mark that makes my picks look good. The Git history shows the picks were saved before the first candidate was calculated.
7. **Why two simulators?** LAMMPS is quick but uses a fixed formula for the forces. Quantum ESPRESSO is slow but works from the electrons. LAMMPS is a rival in the race, Quantum ESPRESSO is the judge.
8. **How do you know the judge is right?** Six known crystals came out within 2.5% of published reference values. I also changed the accuracy settings until the answer stopped moving.
9. **Does this prove the materials are real or useful?** No. It compares a network with a calculation, and the training data came from the same kind of calculation. Only a laboratory can answer that.
10. **Can someone repeat it?** Versions, seeds and downloads are fixed. Repeating one physics check from nothing gave the same energies. Repeating the training gave an error of 0.0612 against 0.0620, inside the 0.002 I allowed, but not identical numbers.
