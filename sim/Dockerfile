# Quantum ESPRESSO, LAMMPS and ASE, pinned. CPU only.
FROM mambaorg/micromamba:2.3.2-ubuntu24.04
USER root
RUN micromamba install -y -n base -c conda-forge \
    python=3.12 "qe=7.6=mpi_openmpi_*" "lammps=2025.07.22=cpu_py312*mpi_openmpi_6" ase=3.26.0 \
    && micromamba list -n base > /installed.txt && micromamba clean -afy
ENV PATH=/opt/conda/bin:$PATH OMP_NUM_THREADS=1 \
    OMPI_ALLOW_RUN_AS_ROOT=1 OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1
WORKDIR /work
