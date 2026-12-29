"""All numbers in one place: results/summary.json and app/data.json.  python -m ml.score"""
import json
import numpy as np
from scipy.stats import hypergeom, spearmanr
from .choose import GOALS, ensemble, ranking
from .data import ROOT, WORK
from .model import CrystalNet
from .train import OUT, load


def err(p, y):
    """p and y are log10(GPa)."""
    p, y = np.asarray(p, float), np.asarray(y, float)
    return dict(n=len(y), log_error=round(float(np.abs(p - y).mean()), 4), gpa_error=round(float(np.abs(10 ** p - 10 ** y).mean()), 1),
                typical_percent=round(float(np.median(np.abs(10 ** (p - y) - 1)) * 100), 1), rank_match=round(float(spearmanr(p, y)[0]), 3))


def interval(a, b, groups, n=2000):
    """95% range for mean(a) - mean(b), redrawing whole chemical systems."""
    rng, names = np.random.default_rng(0), sorted(set(groups))
    of = {g: np.flatnonzero(np.array(groups) == g) for g in names}
    diff = np.asarray(a) - np.asarray(b)
    s = np.array([diff[of[g]].sum() for g in names])
    c = np.array([len(of[g]) for g in names])
    draws = rng.integers(0, len(names), (n, len(names)))
    return np.percentile(s[draws].sum(1) / c[draws].sum(1), [2.5, 97.5]).round(4).tolist()


def read(kind, split):
    if kind == 'forest':
        z = np.load(OUT / f'forest-{split}.npz')
        return dict(zip(z['id'], zip(z['p'], z['y'])))
    out = {}
    for k in range(5):
        z = np.load(OUT / f'net-{split}-{k}.npz')
        out.update(zip(z['id'], zip(z['p'], z['y'])))
    return out


def splits():
    out = {}
    for kind in ('net', 'forest'):
        s, r = read(kind, 'system'), read(kind, 'random')
        assert set(s) == set(r)
        ids = sorted(s)
        systems = dict(zip(load('train')['id'], load('train')['system']))
        e = {n: np.array([abs(d[i][0] - d[i][1]) for i in ids]) for n, d in (('system', s), ('random', r))}
        out[kind] = dict(random=round(float(e['random'].mean()), 4), honest=round(float(e['system'].mean()), 4),
                         flattery_percent=round(100 * float(1 - e['random'].mean() / e['system'].mean()), 1),
                         difference_range=interval(e['system'], e['random'], [systems[i] for i in ids]), n=len(ids))
    return out


def family():
    d = load('family')
    keep = [i for i, s in enumerate(d['system']) if s.count('-') == 1]
    ids, y, systems = [d['id'][i] for i in keep], d['y'][keep], [d['system'][i] for i in keep]
    mean, _ = ensemble([d['graphs'][i] for i in keep])
    hidden = dict(network=mean, forest=np.load(OUT / 'forest-new.npz')['family'][keep], mixing_rule=np.log10(d['mixture'][keep]))
    out = {k: err(p, y) for k, p in hidden.items()}
    out['network']['better_than_forest_by'] = interval(np.abs(hidden['forest'] - y), np.abs(mean - y), systems)
    out['network']['better_than_mixing_rule_by'] = interval(np.abs(hidden['mixing_rule'] - y), np.abs(mean - y), systems)
    lam = json.loads((ROOT / 'results/lammps.json').read_text())
    ok = [n for n, i in enumerate(ids) if lam[i].get('K', -1) > 0]
    out['lammps'] = dict(err(np.log10([lam[ids[n]]['K'] for n in ok]), y[ok]), failed=len(ids) - len(ok))
    out['network_on_the_same_as_lammps'] = err(mean[ok], y[ok])
    # The same rows, scored the flattering way: relatives of each alloy were allowed into training. One network against one network.
    from .choose import predict
    import torch
    from .features import table
    from .train import MODELS
    single = []
    for k in range(5):
        c = torch.load(MODELS / f'net-{k}.pt', map_location='cpu', weights_only=True)
        m = CrystalNet(table(), c['set']['dim'], c['set']['layers'], c['set']['drop'])
        m.load_state_dict(c['state'])
        m.mean, m.std = c['mean'], c['std']
        single.append(np.abs(predict(m, [d['graphs'][i] for i in keep], 'cpu') - y))
    hidden_one, leaked = np.mean(single, 0), read('net', 'leaked')
    leaked_e = np.array([abs(leaked[i][0] - leaked[i][1]) for i in ids])
    fl = read('forest', 'leaked')
    out['shortcut'] = dict(network_hidden=round(float(hidden_one.mean()), 4), network_random=round(float(leaked_e.mean()), 4),
                           flattery_percent=round(100 * float(1 - leaked_e.mean() / hidden_one.mean()), 1),
                           difference_range=interval(hidden_one, leaked_e, systems),
                           forest_hidden=out['forest']['log_error'], forest_random=round(float(np.mean([abs(fl[i][0] - fl[i][1]) for i in ids])), 4))
    return out


def checks():
    pool, prot = json.loads((WORK / 'pool.json').read_text()), json.loads((ROOT / 'results/protocol.json').read_text())
    qe = {d['id']: json.loads((ROOT / f"results/qe/{d['id']}.json").read_text()) for d in pool if (ROOT / f"results/qe/{d['id']}.json").exists()}
    good = {i: r['K'] for i, r in qe.items() if r.get('K', -1) > 0}
    out = dict(pool=len(pool), calculated=len(qe), failed=sorted(i for i, r in qe.items() if i not in good), wishes={})
    k = prot['predicted']
    for g, (score, allowed) in GOALS.items():
        have = [d for d in pool if d['id'] in good and allowed(d)]
        n = sum(1 for d in pool if allowed(d))
        best = set(ranking(good, have, g)[:round(n / 5)])
        who = prot['picks'][g]
        hits = {m: sum(i in best for i in ids) for m, ids in who.items()}
        out['wishes'][g] = dict(allowed=n, best_fifth=len(best), chance_percent=round(100 * len(best) / n, 1),
                                confirmed=hits,
                                luck={m: float(f'{hypergeom.sf(h - 1, n, len(best), prot["top"]):.2g}') for m, h in hits.items()},  # chance that blind picking does this well or better
                                network_missed=[i for i in who['net'] if i not in best], true_order=ranking(good, have, g), best=sorted(best))
    ids = sorted(good)
    truth = np.log10([good[i] for i in ids])
    out['distance_from_physics'] = {m: err(np.log10([k[m][i] for i in ids if i in k[m]]), [t for t, i in zip(truth, ids) if i in k[m]]) for m in k}
    lab = [d for d in pool if d['dataset_logk'] is not None and d['id'] in good]
    out['physics_against_dataset'] = err(np.log10([good[d['id']] for d in lab]), [d['dataset_logk'] for d in lab])
    new = [d['id'] for d in pool if d['dataset_logk'] is None and d['id'] in good]
    out['network_on_unlabelled'] = err(np.log10([k['net'][i] for i in new]), np.log10([good[i] for i in new]))
    app = dict(pool=[dict({x: d[x] for x in ('id', 'formula', 'group', 'symbols', 'cell', 'frac', 'density', 'volume', 'above_hull')},
                          ai=k['net'][d['id']], spread=prot['spread'][d['id']], mix=k['mixture'][d['id']], fast=round(k['lammps'].get(d['id'], 0), 1) or None,
                          physics=round(good[d['id']], 1) if d['id'] in good else None, slope=round(qe[d['id']]['K1'], 2) if d['id'] in good else None,
                          known=round(10 ** d['dataset_logk'], 1) if d['dataset_logk'] is not None else None) for d in pool],
               picks={g: prot['picks'][g]['net'] for g in GOALS}, best={g: out['wishes'][g]['best'] for g in GOALS})
    return out, app


if __name__ == '__main__':
    c, app = checks()
    out = dict(splits=splits(), family=family(), checks=c)
    (ROOT / 'results/summary.json').write_text(json.dumps(out, indent=1))
    al = json.loads((ROOT / 'results/validation/qe_known.json').read_text())['Al']
    app['aluminium'] = dict(K=round(al['K'], 1), K1=round(al['K1'], 2))
    app['score'] = {g: w['confirmed'] for g, w in c['wishes'].items()}
    app['off'] = {m: v['typical_percent'] for m, v in c['distance_from_physics'].items()}
    (ROOT / 'app/data.json').write_text(json.dumps(app))
    print(json.dumps(out, indent=1))
