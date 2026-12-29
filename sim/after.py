"""Follow-up, done AFTER the picks were scored. Nothing here changes the score.  python sim/after.py
1. The two crystals that did not converge, with gentler steps between rounds (mixing 0.1 in place of 0.4).
2. Chromium alloys, where all misses are: the same calculation started with chromium pointing against the other metal.
3. Four crystals whose magnetism switches on inside the seven sizes, started strongly magnetic so that every size can stay magnetic.
4. One finished crystal again from nothing, to see whether a second run gives the same energies."""
import json, re, tempfile
from pathlib import Path
import physics
from physics import ROOT, qe_eos

POOL = {d['id']: d for d in json.loads((ROOT / 'data/work/pool.json').read_text())}
plain = physics.qe_input
gentle = lambda t: t.replace('mixing_beta=0.4', 'mixing_beta=0.1').replace('electron_maxstep=150', 'electron_maxstep=400')


def against(t):
    """Starts chromium with the opposite sign."""
    kinds = [x.split()[0] for x in t.split('ATOMIC_SPECIES\n')[1].split('CELL_PARAMETERS')[0].splitlines()]
    n = kinds.index('Cr') + 1
    return t.replace(f'starting_magnetization({n}) = ', f'starting_magnetization({n}) = -')


def strong(t):
    return re.sub(r'(starting_magnetization\(\d+\) = )[\d.]+', r'\g<1>0.8', t)


JOBS = [('gentle', 'CrFe3-221', gentle), ('gentle', 'ZrCo2-227', gentle), ('chromium_against', 'CrCo3-221', lambda t: gentle(against(t))),
        ('chromium_against', 'CrFe3-221', lambda t: gentle(against(t))), ('chromium_against', 'CrFe3-225', lambda t: gentle(against(t))),
        ('chromium_against', 'CrNi3-221', lambda t: gentle(against(t)))] + [('strong_start', i, lambda t: gentle(strong(t))) for i in ('TaCo3-221', 'CrCo3-221', 'TiCo2-227', 'Fe3Ni-221')] + [('again', 'AlNi3-221', lambda t: t)]
saved = ROOT / 'results/after.json'
out = json.loads(saved.read_text()) if saved.exists() else {}
for kind, name, change in JOBS:
    if f'{kind} {name}' in out:
        continue
    physics.qe_input = lambda *a, change=change: change(plain(*a))
    if kind == 'again':
        physics.CACHE = Path(tempfile.mkdtemp())
    try:
        r = qe_eos(POOL[name])
        first = json.loads((ROOT / f'results/qe/{name}.json').read_text())
        n = len(POOL[name]['symbols'])
        r = dict(K=r['K'], moment=r['moment'], rms_meV=r['rms_meV'], first_K=first.get('K'), first_moment=first.get('moment'),
                 energy_minus_first_meV_per_atom=[round(1000 * (a - b) / n, 4) for a, b in zip(r['energies'], first['energies'])] if first.get('energies') and not r.get('retried') else None)
    except Exception as e:
        r = dict(error=f'{type(e).__name__}: {e}'[:200])
    out[f'{kind} {name}'] = r
    saved.write_text(json.dumps(out, indent=1))
    print(kind, name, r, flush=True)
