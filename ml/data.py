"""Data: read Matbench, name the family, hide it, and list the candidates.

python -m ml.data      writes data/work/*.json and prints the counts
Family: ordered alloys of two or more of 16 common metals. Everything made only of those metals (two or more of
them) is taken out of training, so no alloy the model is asked about has a sister in what it learned from.
"""
import collections, gzip, json, sys, warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings('ignore')
ROOT = Path(__file__).resolve().parent.parent
RAW, WORK = ROOT / 'data/raw', ROOT / 'data/work'
METALS = 'Mg Al Ti Cr Fe Co Ni Cu Zr Mo Pd Ag Ta W Pt Au'.split()


def stream(path):
    """One [structure, value] at a time, so a 1 GB file needs only a few MB of memory."""
    decode, text = json.JSONDecoder().raw_decode, ''
    with gzip.open(path, 'rt', encoding='utf8') as f:
        while '"data"' not in text:
            text += f.read(1 << 20)
        text = text[text.index('[', text.index('"data"')) + 1:]
        while True:
            text = text.lstrip(' ,\n')
            if text.startswith(']'):
                return
            try:
                row, end = decode(text)
            except ValueError:
                more = f.read(1 << 20)
                if not more:
                    raise
                text += more
                continue
            yield row
            text = text[end:]


def elements(s):
    return {x['element'] for site in s['sites'] for x in site['species']}


def in_family(els):
    return len(els) > 1 and set(els) <= set(METALS)


def system(els):
    return '-'.join(sorted(els))


def compact(st):
    return dict(symbols=[x.specie.symbol for x in st], cell=np.round(st.lattice.matrix, 6).tolist(),
                frac=np.round(st.frac_coords % 1, 6).tolist())


def describe(s):
    """Smallest cell, space group, and how many positions could still move without breaking the symmetry."""
    from pymatgen.core import Structure
    from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
    st = Structure.from_dict(s) if isinstance(s, dict) else s
    a = SpacegroupAnalyzer(st, 0.01)
    prim = a.get_primitive_standard_structure()
    return dict(formula=st.composition.reduced_formula, group=a.get_space_group_number(), symbol=a.get_space_group_symbol(),
                density=float(prim.density), volume=float(prim.volume / len(prim)), **compact(prim))


def fixed_by_symmetry(d):
    """True when the average of every site's allowed shifts is zero: then only the cell size can change."""
    from pymatgen.core import Lattice, Structure
    from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
    st = Structure(Lattice(d['cell']), d['symbols'], d['frac'])
    ops = SpacegroupAnalyzer(st, 0.01).get_symmetry_operations()
    for f in st.frac_coords:
        keep = [o.rotation_matrix for o in ops if np.allclose((o.operate(f) - f + .5) % 1 - .5, 0, atol=1e-3)]
        if np.abs(np.mean(keep, axis=0)).max() > 1e-6:
            return False
    return True


def hull_distance(rows):
    """Energy above the hull, eV per atom, from the formation energies in the same open data (pymatgen)."""
    from pymatgen.analysis.phase_diagram import PDEntry, PhaseDiagram
    from pymatgen.core import Composition, Element
    groups = collections.defaultdict(list)
    for i, (s, e) in enumerate(rows):
        groups[system(elements(s))].append(i)
    out = {}
    for name, idx in groups.items():
        els = name.split('-')
        if len(els) != 2:
            continue
        entries = [PDEntry(Composition(x), 0.0) for x in els]
        mine = [PDEntry(Composition(collections.Counter(x['species'][0]['element'] for x in rows[i][0]['sites'])),
                        rows[i][1] * len(rows[i][0]['sites'])) for i in idx]
        pd = PhaseDiagram(entries + mine, [Element(x) for x in els])
        for i, entry in zip(idx, mine):
            out[i] = float(pd.get_e_above_hull(entry, allow_negative=True))
    return out


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    train, family, seen = [], [], {}
    for i, (s, y) in enumerate(stream(RAW / 'matbench_log_kvrh.json.gz')):
        els = elements(s)
        if in_family(els):
            d = dict(describe(s), id=f'k{i}', system=system(els), logk=y)
            family.append(d)
            seen[d['formula'], d['group']] = y
        else:
            cell = s['lattice']['matrix']
            train.append(dict(id=f'k{i}', system=system(els), logk=y, symbols=[x['species'][0]['element'] for x in s['sites']],
                              cell=cell, frac=[x['abc'] for x in s['sites']]))
    rows = [r for r in stream(RAW / 'matbench_mp_e_form.json.gz') if in_family(elements(r[0]))]
    above, pool = hull_distance(rows), {}
    why = collections.Counter()
    for i, (s, e) in enumerate(rows):
        if len(elements(s)) != 2:
            continue
        d = describe(s)
        reason = ('not cubic' if d['group'] < 195 else
                  'more than 6 atoms' if len(d['symbols']) > 6 else 'atoms can shift' if not fixed_by_symmetry(d) else
                  'far from stable' if above[i] > 0.1 else 'candidate')
        # The dataset's own answer, where there is one, is kept only to compare at the very end.
        why[reason] += 1
        if reason != 'candidate':
            continue
        key = f"{d['formula']}-{d['group']}"
        d.update(id=key, system=system(elements(s)), formation=e, above_hull=round(above[i], 4), dataset_logk=seen.get((d['formula'], d['group'])))
        if key not in pool or d['above_hull'] < pool[key]['above_hull']:
            pool[key] = d
    pool = sorted(pool.values(), key=lambda d: d['id'])
    for name, x in dict(train=train, family=family, pool=pool).items():
        (WORK / f'{name}.json').write_text(json.dumps(x))
    counts = dict(train=len(train), family_labelled=len(family), family_binary=sum(d['system'].count('-') == 1 for d in family),
                  pool=len(pool), pool_without_label=sum(d['dataset_logk'] is None for d in pool), screened=dict(why), systems_shared=len({d['system'] for d in train} & {d['system'] for d in family + pool}))
    (ROOT / 'results/data_counts.json').write_text(json.dumps(counts, indent=1))
    print(json.dumps(counts))
    print([d['id'] for d in pool])


if __name__ == '__main__':
    main()
