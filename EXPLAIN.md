# Material Finder, explained from zero

## What it does
Mix two metals and the atoms can line up in a regular pattern. That pattern is a crystal, and every mix has its own stiffness. Finding the stiffness normally takes a slow physics calculation or a laboratory. This project trains a neural network to guess it in a blink, lets the network pick its ten best out of 98 mixes it has never seen, and then runs the slow calculation on all 98 to see whether the picks were right.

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
2. **No relatives in the training data.** All 350 labelled crystals made only of these 16 metals were removed before training. If the network had seen one mix of nickel and aluminium, guessing another would prove little.
3. **The shortcut was measured.** The usual way is to split the data at random. I ran both ways to show how much better the random way makes a model look.
4. **The rules came first.** The picks, the comparison groups and the meaning of "confirmed" were saved in Git before the first candidate was calculated.
5. **Rivals.** A random draw, a simple average of the two pure metals, a random forest and LAMMPS all had to pick ten as well.

@RESULTS@

## What went wrong
- **Silicon came out 24% too stiff.** One of seven energies was slightly off. It repeated exactly, so it was not noise. The setting I used for spreading electrons over energy levels is made for metals, and silicon is a semiconductor. I fixed silicon, and added a rule that rejects any curve that is not smooth.
- **My simplest rival had no value for zirconium**, which would have made it look worse than it is. I gave it better numbers.
- **LAMMPS was slow for a silly reason:** it read a 17 MB file through a slow shared folder for every energy.
@WRONG@

## What it does not show
- The training values are quantum calculations made with the same theory as my check. Agreement means the network can stand in for that calculation. It does not mean a real piece of metal behaves that way.
- Being hard to squeeze is not the same as being strong, tough or scratch-proof.
- Nothing says these mixes can be made or are useful. Some are only close to stable.
- The network is told the size of each crystal, which came from an earlier calculation. For a brand new mix that size would have to be found first.
- Magnetic mixes were calculated with all atoms pointing the same way. Some, especially with chromium, may prefer another order.

@QUESTIONS@
