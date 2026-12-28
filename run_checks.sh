#!/bin/sh
# All 98 physics checks, in turns of about 85 minutes. Finished crystals are kept, so it can be stopped and started again.
cd "$(dirname "$0")" || exit 1
while :; do
  SIM_NAME=checks sh run_sim.sh python -u sim/campaign.py qe --minutes 85 >> results/qe.log 2>&1
  code=$?
  [ $code -eq 3 ] || exit $code
done
