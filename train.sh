#!/bin/sh
# Any training command through the shared graphics card queue: sh train.sh ml.train system
cd "$(dirname "$0")" && exec python ../gpu.py material-finder "$(pwd -W 2>/dev/null || pwd)/.venv/Scripts/python.exe" -m "$@"
