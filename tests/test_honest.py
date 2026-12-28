"""The checks on ourselves: nothing leaks, the choice came first, cheating is caught."""
import json
from pathlib import Path
import numpy as np, pytest
from ml.choose import GOALS, ranking
from ml.data import METALS, ROOT, WORK, fixed_by_symmetry, in_family, system
from ml.train import folds, load

need = pytest.mark.skipif(not (WORK / 'train.pkl').exists(), reason='run ml.data and ml.prepare first')


@need
def test_no_metal_mix_is_shared_with_training():
    train = set(load('train')['system'])
    for name in ('family', 'pool'):
        assert not train & set(load(name)['system'])
    assert not any(in_family(s.split('-')) for s in train)


@need
def test_honest_folds_never_split_a_system_and_random_ones_do():
    d = load('train')
    s = np.array(d['system'])
    shared = {k: sum(len(set(s[a]) & set(s[b])) for a, b in folds(k, d)) for k in ('system', 'random')}
    assert shared['system'] == 0 and shared['random'] > 100


def test_family_rule():
    assert in_family({'Ni', 'Al'}) and not in_family({'Al'}) and not in_family({'Ni', 'O'}) and len(METALS) == 16
    assert system({'Ni', 'Al'}) == system({'Al', 'Ni'})


def test_only_crystals_whose_atoms_cannot_shift():
    assert all(fixed_by_symmetry(d) for d in json.loads((WORK / 'pool.json').read_text())[:12])
    loose = dict(symbols=['Fe', 'Si'], cell=(4.5 * np.eye(3)).tolist(), frac=[[.13, .13, .13], [.84, .84, .84]])
    assert not fixed_by_symmetry(loose)


def test_ranking_follows_the_wish():
    pool = [dict(id='heavy', density=20, symbols=['W']), dict(id='light', density=2, symbols=['Mg']), dict(id='gold', density=19, symbols=['Au'])]
    k = dict(heavy=300, light=50, gold=310)
    assert ranking(k, pool, 'hard') == ['gold', 'heavy', 'light']
    assert ranking(k, pool, 'light')[0] == 'light'
    assert 'gold' not in ranking(k, pool, 'cheap')


@pytest.mark.skipif(not (ROOT / 'results/summary.json').exists(), reason='run ml.score first')
def test_scorer_passes_perfect_picks_and_fails_wrong_ones():
    c = json.loads((ROOT / 'results/summary.json').read_text())['checks']
    for g, w in c['wishes'].items():
        best = set(w['best'])
        assert all(i in best for i in w['true_order'][:10]), g       # a perfect picker gets 10 of 10
        assert not any(i in best for i in w['true_order'][-10:]), g  # the worst picker gets 0
        assert len(best) == round(w['allowed'] / 5)


def test_app_page_and_data_are_served():
    import threading, urllib.request, sys
    sys.path.insert(0, str(ROOT))
    import serve as site
    s = site.server(0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{s.server_address[1]}'
    assert b'Material Finder' in urllib.request.urlopen(base + '/').read()
    with pytest.raises(urllib.error.HTTPError):
        urllib.request.urlopen(base + '/../PLAN.md')
    s.shutdown()
