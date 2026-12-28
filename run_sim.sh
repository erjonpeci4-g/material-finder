#!/bin/sh
# One command for anything inside the simulator container: no network, 3 cores, 2.5 GB.
# sh run_sim.sh python sim/validate.py
here=$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))
MSYS_NO_PATHCONV=1 exec docker run --rm --init --name "material-finder-${SIM_NAME:-sim}" --network none --cpus "${SIM_CPUS:-3}" --memory 2500m --shm-size 512m -v "$here:/work" -w /work material-finder-sim "$@"
