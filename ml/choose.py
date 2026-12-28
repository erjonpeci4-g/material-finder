"""Ranks the 98 candidates and freezes who gets checked, before any physics is run.  python -m ml.choose

Writes results/protocol.json. It refuses to overwrite one that exists: the choice is made once."""
import json
import numpy as np
import torch
from .data import ROOT, WORK
from .features import table
from .model import CrystalNet
from .train import MODELS, OUT, load, predict

PRECIOUS = {'Pt', 'Pd', 'Au', 'Ag'}
TOP, SEED = 10, 2026


def ensemble(graphs):
    """Five networks, each trained without a different fifth of the data. Returns their mean and spread."""
    ps = []
    for k in range(5):
        c = torch.load(MODELS / f'net-{k}.pt', map_location='cpu', weights_only=True)
        m = CrystalNet(table(), c['set']['dim'], c['set']['layers'], c['set']['drop'])
        m.load_state_dict(c['state'])
        m.mean, m.std = c['mean'], c['std']
        ps.append(predict(m, graphs, 'cpu'))
    return np.mean(ps, 0), np.std(ps, 0)


GOALS = {  # name: (score from K in GPa and density, who may take part)
    'hard': (lambda k, d: k, lambda d: True),
    'light': (lambda k, d: k / d['density'], lambda d: True),
    'cheap': (lambda k, d: k, lambda d: not PRECIOUS & set(d['symbols'])),
}


def ranking(k, pool, goal):
    score, allowed = GOALS[goal]
    return sorted((d['id'] for d in pool if allowed(d)), key=lambda i: -score(k[i], next(d for d in pool if d['id'] == i)))


def main():
    out = ROOT / 'results/protocol.json'
    if out.exists():
        raise SystemExit('The protocol is already frozen.')
    pool, x = json.loads((WORK / 'pool.json').read_text()), load('pool')
    mean, spread = ensemble(x['graphs'])
    lam = json.loads((ROOT / 'results/lammps.json').read_text())
    k = {
        'net': dict(zip(x['id'], (10 ** mean).round(2).tolist())),
        'forest': dict(zip(x['id'], (10 ** np.load(OUT / 'forest-new.npz')['pool']).round(2).tolist())),
        'mixture': dict(zip(x['id'], x['mixture'].round(2).tolist())),
        'lammps': {d['id']: round(lam[d['id']]['K'], 2) for d in pool if lam[d['id']].get('K', -1) > 0},
    }
    assert all(np.isfinite(v) for m in k.values() for v in m.values())
    picks = {g: {m: ranking(k[m], [d for d in pool if d['id'] in k[m]], g)[:TOP] for m in k} for g in GOALS}
    rng = np.random.default_rng(SEED)
    for g in GOALS:
        allowed = sorted(ranking(k['net'], pool, g))
        picks[g]['random'] = sorted(rng.choice(allowed, TOP, replace=False).tolist())
    first = [i for g in GOALS for m in ('net', 'random', 'mixture', 'forest', 'lammps') for i in picks[g][m]]
    order = list(dict.fromkeys(first + rng.permutation([d['id'] for d in pool]).tolist()))
    out.write_text(json.dumps(dict(top=TOP, seed=SEED, predicted=k, spread=dict(zip(x['id'], spread.round(4).tolist())), picks=picks,
                                   checked_first=len(dict.fromkeys(first)), order=order), indent=1))
    print({g: v['net'] for g, v in picks.items()}, len(dict.fromkeys(first)))


if __name__ == '__main__':
    main()
