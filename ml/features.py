"""What the models are told about a crystal: its elements (measured facts from pymatgen) and who sits next to whom."""
import warnings

import numpy as np

warnings.filterwarnings('ignore')
FACTS = ('X', 'atomic_radius', 'atomic_mass', 'molar_volume', 'melting_point', 'bulk_modulus', 'youngs_modulus',
         'thermal_conductivity', 'density_of_solid', 'mendeleev_no')
CUT, NEAR, STEPS = 6.0, 12, 32
_facts = {}


def element(symbol):
    """Facts about one element; a missing one is NaN here and becomes 0 plus a flag."""
    if symbol not in _facts:
        from pymatgen.core import Element
        e = Element(symbol)
        row = []
        for f in FACTS:
            try:
                row.append(float(getattr(e, f)))
            except (TypeError, ValueError, AttributeError):
                row.append(np.nan)
        s, p, d, f = (sum(n for _, l, n in e.full_electronic_structure[-6:] if l == q) if e.Z > 2 else 0 for q in 'spdf')
        _facts[symbol] = np.array(row + [e.row, e.group, s, p, d, f], float)
    return _facts[symbol]


def table():
    """One row per element 1..100, scaled, for the network."""
    from pymatgen.core import Element
    raw = np.array([element(Element.from_Z(z).symbol) for z in range(1, 101)])
    raw[:, 5:9] = np.log(np.clip(raw[:, 5:9], 1e-3, None))
    mean, std = np.nanmean(raw, 0), np.nanstd(raw, 0) + 1e-9
    x = (raw - mean) / std
    return np.concatenate([np.nan_to_num(x), np.isnan(x).astype(float)], 1).astype(np.float32)


def volume_per_atom(d):
    return abs(np.linalg.det(np.array(d['cell']))) / len(d['symbols'])


def neighbours(d):
    """The NEAR closest atoms of every atom, and any others exactly as close: from, to, distance."""
    from pymatgen.core import Lattice, Structure
    st = Structure(Lattice(d['cell']), d['symbols'], d['frac'])
    for r in (CUT, 9.0, 14.0):
        i, j, _, dist = st.get_neighbor_list(r)
        if len(i) and np.bincount(i, minlength=len(st)).min() >= min(NEAR, 1 if r > 13 else NEAR):
            break
    order = np.lexsort((dist, i))
    i, j, dist = i[order], j[order], dist[order]
    first, last = np.searchsorted(i, i), np.searchsorted(i, i, 'right') - 1
    keep = dist <= dist[np.minimum(first + NEAR - 1, last)] + 0.01  # equal distances stay together
    return i[keep], j[keep], dist[keep]


def graph(d):
    from pymatgen.core import Element
    i, j, r = neighbours(d)
    v = volume_per_atom(d)
    return dict(z=np.array([Element(s).Z - 1 for s in d['symbols']]), i=i, j=j, r=r.astype(np.float32), g=np.array([np.log(v)], np.float32))


def flat(d):
    """Plain table row for the forest: averages and spread of the element facts, size and packing."""
    x = np.array([element(s) for s in d['symbols']])
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        parts = [np.nanmean(x, 0), np.nanstd(x, 0), np.nanmin(x, 0), np.nanmax(x, 0)]
    v = volume_per_atom(d)
    _, _, r = neighbours(d)
    return np.nan_to_num(np.concatenate(parts + [[v, np.log(v), r.min(), r.mean(), len(set(d['symbols']))]]), nan=-1)


GROUND = {**dict.fromkeys('Al Ni Cu Pd Ag Pt Au'.split(), 225), **dict.fromkeys('Cr Fe Mo Ta W'.split(), 229), **dict.fromkeys('Mg Ti Co Zr'.split(), 194)}


def pure_metals(train):
    """K and volume per atom of each pure metal in its everyday structure, from the training crystals: {symbol: (K, volume)}."""
    from pymatgen.core import Lattice, Structure
    from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
    out = {'W': (301.6, 16.14)}  # no plain tungsten in the data: same theory, Delta project's WIEN2k value
    for d in train:
        s = d['symbols'][0]
        if len(set(d['symbols'])) == 1 and s in GROUND and len(d['symbols']) <= 2:
            if SpacegroupAnalyzer(Structure(Lattice(d['cell']), d['symbols'], d['frac']), 0.01).get_space_group_number() == GROUND[s]:
                out[s] = (10 ** d['logk'], volume_per_atom(d))
    return out


def mixture(d, pure):
    """The no-AI rule: average the stiffness of the pure metals, weighted by the room each takes (Hill average)."""
    k, v = np.array([pure[s] for s in d['symbols']]).T
    w = v / v.sum()
    return float(((w * k).sum() + 1 / (w / k).sum()) / 2)
