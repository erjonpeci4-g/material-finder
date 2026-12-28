"""The simple model to beat: a random forest on a plain table of facts, under the same folds.  python -m ml.baseline <split>"""
import sys, time
import numpy as np
from joblib import dump
from sklearn.ensemble import RandomForestRegressor
from .train import MODELS, OUT, folds, load, rows

if __name__ == '__main__':
    split = sys.argv[1]
    d, start = rows(split), time.time()
    p = np.zeros(len(d['y']))
    OUT.mkdir(parents=True, exist_ok=True)
    for tr, te in folds(split, d):
        f = RandomForestRegressor(200, max_features=0.33, min_samples_leaf=1, n_jobs=3, random_state=0).fit(d['flat'][tr], d['y'][tr])
        p[te] = f.predict(d['flat'][te])
        if split == 'system':
            for name in ('family', 'pool'):
                x = load(name)
                key = f'forest_{name}'
                globals()[key] = globals().get(key, 0) + f.predict(x['flat']) / 5
    np.savez(OUT / f'forest-{split}.npz', id=np.array(d['id']), y=d['y'], p=p)
    if split == 'system':
        # Saved without a score: the family is only scored once, by ml.score, after PLAN.md is frozen.
        np.savez(OUT / 'forest-new.npz', family=globals()['forest_family'], pool=globals()['forest_pool'])
    if split != 'leaked':
        print(split, 'error', np.abs(p - d['y']).mean().round(4), 'log10(GPa)', round(time.time() - start), 's', flush=True)
    else:
        print('leaked done, scored later')
