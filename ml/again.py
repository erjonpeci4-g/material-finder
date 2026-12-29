"""Does a second run agree? Trains fold 0 of the honest split again and compares it with the saved one.  python -m ml.again
Tolerance, set beforehand: the test error may differ by at most 0.002 in log10(GPa)."""
import json, sys
import numpy as np
import torch
from .train import OUT, fit, folds, load, predict

TOLERANCE = 0.002

if __name__ == '__main__':
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    d = load('train')
    tr, te = folds('system', d)[0]
    old = np.load(OUT / 'net-system-0.npz')
    assert list(old['id']) == list(np.array(d['id'])[te]), 'the split changed'
    p = predict(fit(d, tr, device, seed=0), [d['graphs'][i] for i in te], device)
    a, b = (float(np.abs(x - old['y']).mean()) for x in (old['p'], p))
    out = dict(first=round(a, 5), second=round(b, 5), same_numbers=bool(np.array_equal(p, old['p'])),
               typical_change=round(float(np.median(np.abs(p - old['p']))), 5), tolerance=TOLERANCE, agrees=abs(a - b) <= TOLERANCE)
    (OUT.parent / 'repeat_training.json').write_text(json.dumps(out, indent=1))
    print(out)
    sys.exit(not out['agrees'])
