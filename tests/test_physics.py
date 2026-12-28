import json, sys
from pathlib import Path
import numpy as np, pytest
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'sim'))
import physics as ph

V = 16.5 * np.array(ph.SCALES)


def test_fit_gives_back_a_known_curve():
    r = ph.fit(V, ph.birch(V, -5.0, 16.5, 78 / ph.GPA, 4.5))
    assert abs(r['K'] - 78) < 0.1 and abs(r['V0'] - 16.5) < 1e-3


def test_fit_survives_small_noise():
    noise = np.random.default_rng(0).normal(0, 1e-5, 7)
    assert abs(ph.fit(V, ph.birch(V, -5.0, 16.5, 200 / ph.GPA, 4.5) + noise)['K'] / 200 - 1) < 0.03


@pytest.mark.parametrize('energy', [-(V - 16.5) ** 2, V * 0.1 + (V - 5) ** 2 * 1e-3, ph.birch(V, 0, 22, 80 / ph.GPA, 4.5)])
def test_fit_refuses_a_curve_without_a_resting_size(energy):
    with pytest.raises((ValueError, RuntimeError)):
        ph.fit(V, energy)


def test_scaling_changes_volume_exactly():
    a = ph.atoms_of(ph.CRYSTALS['Si'])
    assert abs(ph.scaled(a, 0.94).get_volume() / a.get_volume() - 0.94) < 1e-9


def saved(name):
    p = ROOT / f'results/validation/{name}.json'
    if not p.exists():
        pytest.skip('run sim/validate.py first')
    return json.loads(p.read_text())


def test_quantum_calculation_matches_reference_on_known_crystals():
    r = saved('qe_known')
    assert len(r) == 6
    for n, x in r.items():
        assert abs(x['K'] / x['known_K'] - 1) < 0.05 and abs(x['V0'] / x['known_V0'] - 1) < 0.01, n


def test_lammps_gives_the_published_silicon_value():
    assert abs(saved('lammps_known')['Si sw']['K'] - 101.4) < 1   # Stillinger-Weber silicon


def test_a_rough_curve_is_noticed(monkeypatch):
    """The real mistake this project made once: one of seven energies 15 meV off made silicon 24% too stiff."""
    seen = []
    def fake(atoms, mesh, ecut, rho, smear, kind):
        seen.append(kind)
        v = atoms.get_volume()
        return dict(volume=v, energy=float(ph.birch(v, -5, 16.5, 78 / ph.GPA, 4.5)) - (0.03 if kind == 'mv' and abs(v / 16.48 - 1) < 0.005 else 0),
                    seconds=0, moment=0)
    monkeypatch.setattr(ph, 'qe_energy', fake)
    r = ph.qe_eos(ph.CRYSTALS['Al'])
    assert r['retried'] and 'gauss' in seen and abs(r['K'] - 78) < 0.5


@pytest.mark.skipif(not (ROOT / 'data/pseudo').exists(), reason='run get_data.sh first')
def test_quantum_input_says_what_we_mean(monkeypatch):
    monkeypatch.setattr(ph, 'PSEUDO', ROOT / 'data/pseudo')
    metal = ph.qe_input(ph.atoms_of(ph.CRYSTALS['Ni']), [8, 8, 8], 40, 8, 0.02, 'o')
    assert "smearing='mv'" in metal and 'nspin=2' in metal and 'ecutrho=320' in metal and '8 8 8 0 0 0' in metal and 'ni_pbe' in metal
    gap = ph.qe_input(ph.atoms_of(ph.CRYSTALS['Si']), [8, 8, 8], 40, 8, 0.02, 'o', 'fixed')
    assert "occupations='fixed'" in gap and 'degauss' not in gap and 'nspin' not in gap


def test_left_handed_cell_becomes_right_handed_without_moving_atoms():
    """Eleven alloys crashed LAMMPS because of this."""
    a = ph.Atoms('AlPt', cell=[[0, 3, 0], [3.5, 0, 0], [0, .4, 4]], scaled_positions=[[0, 0, 0], [.2, .5, .6]], pbc=True)
    b = ph.right_handed(a)
    assert np.linalg.det(a.cell.array) < 0 < np.linalg.det(b.cell.array)
    assert np.allclose(a.positions, b.positions) and np.isclose(a.get_volume(), b.get_volume())
