"""Turns the crystals into model inputs once, so training never waits for them.  python -m ml.prepare"""
import json, pickle
from .data import WORK
from .features import flat, graph, mixture, pure_metals


def main():
    import numpy as np
    pure = pure_metals(json.loads((WORK / 'train.json').read_text()))
    print({k: (round(v[0]), round(v[1], 1)) for k, v in pure.items()})
    for name in ('train', 'family', 'pool'):
        rows = json.loads((WORK / f'{name}.json').read_text())
        out = dict(id=[d['id'] for d in rows], system=[d['system'] for d in rows], y=np.array([d.get('logk', np.nan) for d in rows]),
                   formula=['-'.join(sorted(d['symbols'])) for d in rows], graphs=[graph(d) for d in rows], flat=np.array([flat(d) for d in rows]),
                   mixture=np.array([mixture(d, pure) if pure.keys() >= set(d['symbols']) else np.nan for d in rows]) if name != 'train' else None)
        with open(WORK / f'{name}.pkl', 'wb') as f:
            pickle.dump(out, f)
        print(name, len(rows), 'lines per atom', np.mean([len(g['i']) / len(g['z']) for g in out['graphs']]).round(2), flush=True)


if __name__ == '__main__':
    main()
