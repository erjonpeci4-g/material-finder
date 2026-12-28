cd /tmp; python - <<P
import sys; sys.path.insert(0,"/work/sim")
from physics import *
a=atoms_of(CRYSTALS["Al"]); open("in","w").write(qe_input(a,[8,8,8],40,8,.02,"/tmp/o"))
P
run(){ rm -rf o; s=$(date +%s%N); env "$@" timeout 25 pw.x -in in > out 2>&1 & sleep 2; for p in $(ls /proc | grep -E '^[0-9]+$'); do [ "$(cat /proc/$p/comm 2>/dev/null)" = pw.x ] && grep -E "Threads" /proc/$p/status; done; wait; e=$(date +%s%N); echo "$* $(( (e-s)/1000000 )) ms"; grep -E "PWSCF  .*CPU|Threads|threads" out; }
run A=1
run OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GOTO_NUM_THREADS=1
grep -iE "openblas|blas|mkl|openmpi |fftw" /installed.txt
