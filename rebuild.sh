#!/bin/sh
# The whole result from the open data: download, train, freeze the picks, calculate, score. Finished parts are kept and skipped,
# so it can be stopped and started again. To start from nothing, move the results folder away first.
# Needs Docker, Python 3.13, a graphics card (about half an hour of training) and about 8 hours of quantum calculations on 3 cores.
set -e
cd "$(dirname "$0")"
[ -d .venv ] || python -m venv .venv
PY=.venv/Scripts/python.exe; [ -f $PY ] || PY=.venv/bin/python
$PY -m pip --version >/dev/null 2>&1 && $PY -m pip install -q -r requirements-train.txt
sh get_data.sh
docker image inspect material-finder-sim >/dev/null 2>&1 || docker build -t material-finder-sim sim
[ -f data/eam/metals16.eam.alloy ] || sh run_sim.sh sh sim/make_eam.sh
$PY -m ml.data && $PY -m ml.prepare
for s in system random leaked; do $PY -m ml.train $s; $PY -m ml.baseline $s; done
sh run_sim.sh python sim/campaign.py lammps
[ -f results/protocol.json ] || $PY -m ml.choose
sh run_checks.sh
$PY -m ml.score
$PY -m ml.doubt
$PY -m pytest -q tests
