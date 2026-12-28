#!/bin/sh
# Downloads the open data and potentials, checks them, and puts them where the code expects them. About 185 MB.
# "sh get_data.sh physics" gets only the 13 MB the quantum checks need.
set -e
cd "$(dirname "$0")" && mkdir -p data/raw data/pseudo
get() { [ -f "data/raw/$2" ] || curl -fL "$1" -o "data/raw/$2"; echo "$3  data/raw/$2" | sha256sum -c -; }
get https://www.physics.rutgers.edu/gbrv/all_pbe_UPF_v1.5.tar.gz gbrv_pbe_upf_v1.5.tar.gz 4ebfeaa4c9d916c1ac2da6e89ec888fdffce096714f1956db01fea5ec9c9e4f0
for e in cu ag au ni pd pt al fe mo ta w mg co ti zr cr si; do
  tar -xzf data/raw/gbrv_pbe_upf_v1.5.tar.gz -C data/pseudo $(tar -tzf data/raw/gbrv_pbe_upf_v1.5.tar.gz | grep -E "^(\./)?${e}_pbe")
done
[ "$1" = physics ] && exit
get https://ml.materialsproject.org/projects/matbench_log_kvrh.json.gz matbench_log_kvrh.json.gz 44b113ddb7e23aa18731a62c74afa7e5aa654199e0db5f951c8248a00955c9cd
get https://ml.materialsproject.org/projects/matbench_mp_e_form.json.gz matbench_mp_e_form.json.gz dedcb1d4ba2e3e50dbdd45ba5bc647a00e9c2bcf8f8bf556dc8e92caa39eb21f
