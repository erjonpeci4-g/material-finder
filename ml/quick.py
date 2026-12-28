"""Settings, chosen only on validation crystals taken from inside fold 0's training part (grouped by system).
python -m ml.quick <name=value>...   one setting per run, appended to results/ml/tuning.jsonl"""
import json, sys, time
import numpy as np
from sklearn.model_selection import GroupShuffleSplit
from .train import OUT, fit, folds, load, predict

change = {k: float(v) if '.' in v or 'e-' in v else int(v) for k, v in (a.split('=') for a in sys.argv[1:])}
d = load('train')
tr, _ = folds('system', d)[0]
a, b = next(GroupShuffleSplit(1, test_size=0.15, random_state=1).split(tr, groups=np.array(d['system'])[tr]))
t = time.time()
m = fit(d, tr[a], 'cuda', **change)
p = predict(m, [d['graphs'][i] for i in tr[b]], 'cuda')
row = dict(change=change, error=round(float(np.abs(p - d['y'][tr[b]]).mean()), 4), seconds=round(time.time() - t))
OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / 'tuning.jsonl', 'a') as f:
    f.write(json.dumps(row) + '\n')
print(row)
