#!/bin/sh
# Builds the 16-metal alloy potential with the tool LAMMPS ships (Zhou, Johnson and Wadley 2004; Cr: Lin 2008).
cd /work/data/eam && python create_eam.py -n Mg Al Ti Cr Fe Co Ni Cu Zr Mo Pd Ag Ta W Pt Au -nr 4000 -nrho 4000 && mv *.eam.alloy metals16.eam.alloy; ls -la
