"""Would the score change if the doubtful calculations had come out differently?  python -m ml.doubt
Uses the follow-up in results/after.json. The frozen score in results/summary.json stays as it is."""
import json, sys
from .choose import GOALS, ranking
from .data import ROOT, WORK
sys.path.insert(0, str(ROOT / 'sim'))
from physics import fit


def score(good, pool, picks):
    out = {}
    for g, (_, allowed) in GOALS.items():
        have = [d for d in pool if d['id'] in good and allowed(d)]
        best = set(ranking(good, have, g)[:round(sum(1 for d in pool if allowed(d)) / 5)])
        out[g] = {m: sum(i in best for i in ids) for m, ids in picks[g].items()}
    return out


if __name__ == '__main__':
    pool, picks = json.loads((WORK / 'pool.json').read_text()), json.loads((ROOT / 'results/protocol.json').read_text())['picks']
    after = json.loads((ROOT / 'results/after.json').read_text())
    qe = {d['id']: json.loads((ROOT / f"results/qe/{d['id']}.json").read_text()) for d in pool}
    good = {i: r['K'] for i, r in qe.items() if 'K' in r}
    # Magnetism that is absent in the smallest size and present in the largest: the seven energies mix two states of the metal.
    mixed = sorted(i for i, r in qe.items() if 'K' in r and min(map(abs, r['moment'])) < 0.2 and max(map(abs, r['moment'])) > 0.5)
    finished = dict(good, **{k.split()[1]: after[k]['K'] for k in ('gentle CrFe3-221', 'gentle ZrCo2-227')})
    t = qe['TaCo3-221']
    still = fit(t['volumes'][:5], t['energies'][:5])   # the five sizes without magnetism
    known = next(10 ** d['dataset_logk'] for d in pool if d['id'] == 'TaCo3-221')
    # Each of them again from the five neighbouring sizes that are most alike in magnetism around the resting size.
    def one_state(r):
        m = [abs(x) for x in r['moment']]
        a = min(range(3), key=lambda a: max(m[a:a + 5]) - min(m[a:a + 5]))
        return fit(r['volumes'][a:a + 5], r['energies'][a:a + 5])['K']
    one = {i: one_state(qe[i]) for i in mixed}
    drop = lambda k, ids: {i: v for i, v in k.items() if i not in ids}
    out = dict(magnetism_switches_on={i: dict(all_seven=round(good[i], 1), five_sizes=round(one[i], 1)) for i in mixed}, TaCo3=dict(all_seven=t['K'], five_without_magnetism=still, dataset=known), scores={
        'as scored': score(good, pool, picks),
        'two failures finished with gentler steps': score(finished, pool, picks),
        'and TaCo3 from the five sizes without magnetism': score(dict(finished, **{'TaCo3-221': still['K']}), pool, picks),
        'and every crystal whose magnetism switches on, from five sizes': score(dict(finished, **one), pool, picks),
        'and TaCo3 at the dataset value': score(dict(finished, **{'TaCo3-221': known}), pool, picks),
        'and TaCo3 counted as failed': score(drop(finished, ['TaCo3-221']), pool, picks),
        'and all crystals whose magnetism switches on counted as failed': score(drop(finished, mixed), pool, picks)})
    (ROOT / 'results/doubt.json').write_text(json.dumps(out, indent=1))
    for n, s in out['scores'].items():
        print(n, s)
    print(out['magnetism_switches_on'], out['TaCo3'])
