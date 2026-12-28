"""How long, and how much do cheaper settings change? On alloys that are NOT candidates, before the settings are fixed.
python sim/timing.py <id> ..."""
import json, sys
from physics import ROOT, qe_eos

rows = {d['id']: d for d in json.loads((ROOT / 'data/work/family.json').read_text())}
for i in sys.argv[1:]:
    for change in (dict(ecut=30, kspace=0.20), dict(ecut=40, kspace=0.20)):
        out = ROOT / 'results/validation/qe_alloy_settings.json'
        done = json.loads(out.read_text()) if out.exists() else []
        try:
            r = qe_eos(rows[i], **change)
        except (RuntimeError, ValueError) as e:
            print(i, change, e, flush=True)
            continue
        done.append(dict(crystal=rows[i]['formula'], atoms=len(rows[i]['symbols']), change=change, K=round(r['K'], 2), V0=round(r['V0'], 3), rough=round(r['rms_meV'], 2),
                         mesh=r['mesh'], moment=r['moment'][3], retried=r.get('retried', False), core_seconds=round(r['seconds'])))
        out.write_text(json.dumps(done, indent=1))
        print(done[-1], flush=True)
