"""Builds dist/material-finder.zip: the app with its ready-made results, and the code of the physics checks.  python make_zip.py"""
import zipfile
from pathlib import Path

HERE = Path(__file__).parent
FILES = ['start.py', 'serve.py', 'README.md', 'EXPLAIN.md', 'PLAN.md', 'handoff/shots/start.png', 'app/page.html', 'app/page.js', 'app/data.json', 'app/icon.svg', 'app/fonts/anybody.ttf', 'app/fonts/OFL.txt', 'results/summary.json',
         'results/protocol.json', 'run_sim.sh', 'run_checks.sh', 'get_data.sh', 'sim/Dockerfile', 'sim/physics.py', 'sim/campaign.py', 'sim/validate.py', 'sim/after.py', 'sim/make_eam.sh',
         'data/work/pool.json', 'data/eam/create_eam.py', 'data/eam/EAM_code', 'data/eam/eamDatabase.py', 'data/eam/Si.sw', 'data/eam/Si.tersoff']
out = HERE / 'dist/material-finder.zip'
out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in FILES:
        z.write(HERE / f, f'material-finder/{f}')
print(out, f'{out.stat().st_size / 1024:.0f} KB')
