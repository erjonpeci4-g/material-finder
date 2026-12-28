"""How hard is a crystal to squeeze? Energy against volume, then a Birch-Murnaghan fit.

Runs inside the container (sim/Dockerfile). Two independent calculators:
  lammps_eos  LAMMPS with a published classical potential, seconds for hundreds of crystals
  qe_eos      Quantum ESPRESSO (density functional theory, PBE), minutes for each crystal
Every energy is saved the moment it is done, so a stopped run goes on from where it was.
"""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from ase import Atoms
from ase.data import atomic_masses, atomic_numbers
from scipy.optimize import curve_fit

ROOT = Path(__file__).resolve().parent.parent
PSEUDO, EAM = Path('/tmp/pseudo'), Path('/tmp/eam')   # copies inside the container: the shared folder is slow to read
for here, there in ((ROOT / 'data/pseudo', PSEUDO), (ROOT / 'data/eam', EAM)):
    if here.exists() and not there.exists() and Path('/installed.txt').exists():
        shutil.copytree(here, there)
CACHE = ROOT / 'results/energies'
RY, GPA = 13.605693122994, 160.21766208
SCALES = (0.94, 0.96, 0.98, 1.0, 1.02, 1.04, 1.06)
MAGNETIC = {'Fe': 0.4, 'Co': 0.3, 'Ni': 0.2, 'Cr': 0.4}
QE = dict(ecut=40, rho=8, kspace=0.20, smear=0.02, kind='mv')
ROUGH = 1.0   # meV per atom: a curve further than this from smooth is not trusted


def birch(v, e0, v0, b0, b1):
    x = (v0 / v) ** (2 / 3)
    return e0 + 9 * v0 * b0 / 16 * ((x - 1) ** 3 * b1 + (x - 1) ** 2 * (6 - 4 * x))


def fit(volumes, energies):
    """Volumes in cubic angstrom, energies in eV. Raises when the curve is not a clean bowl."""
    v, e = np.array(volumes), np.array(energies)
    a, b, c = np.polyfit(v, e, 2)
    if a <= 0:
        raise ValueError('energy has no minimum here')
    v0 = -b / (2 * a)
    p, _ = curve_fit(birch, v, e, p0=(e.min(), v0, 2 * a * v0, 4.5), maxfev=20000)
    left = birch(v, *p) - e
    if not v.min() < p[1] < v.max():
        raise ValueError('the minimum is outside the volumes tried')
    return dict(V0=float(p[1]), K=float(p[2] * GPA), K1=float(p[3]), rms_meV=float(1000 * np.sqrt((left ** 2).mean())))


def atoms_of(d):
    return Atoms(d['symbols'], cell=d['cell'], scaled_positions=d['frac'], pbc=True)


def scaled(atoms, s):
    a = atoms.copy()
    a.set_cell(a.cell * s ** (1 / 3), scale_atoms=True)
    return a


def right_handed(atoms):
    """LAMMPS needs right-handed axes. A left-handed cell is the same crystal with its first two axes named the other way round."""
    if np.linalg.det(atoms.cell.array) > 0:
        return atoms
    return Atoms(atoms.get_chemical_symbols(), cell=atoms.cell.array[[1, 0, 2]], scaled_positions=atoms.get_scaled_positions()[:, [1, 0, 2]], pbc=True)


def kmesh(atoms, spacing):
    return [max(1, int(np.ceil(np.linalg.norm(b) * 2 * np.pi / spacing))) for b in atoms.cell.reciprocal()]


def qe_input(atoms, mesh, ecut, rho, smear, out, kind='mv'):
    kinds = sorted(set(atoms.get_chemical_symbols()))
    spin = [k for k in kinds if k in MAGNETIC]
    files = {k: next(p.name for p in PSEUDO.iterdir() if p.name.lower().startswith(k.lower() + '_pbe')) for k in kinds}
    mag = ''.join(f'  starting_magnetization({kinds.index(k) + 1}) = {MAGNETIC[k]}\n' for k in spin)
    return (f"&CONTROL\n  calculation='scf'\n  prefix='x'\n  outdir='{out}'\n  pseudo_dir='{PSEUDO}'\n  disk_io='nowf'\n/\n"
            f"&SYSTEM\n  ibrav=0\n  nat={len(atoms)}\n  ntyp={len(kinds)}\n  ecutwfc={ecut}\n  ecutrho={ecut * rho}\n" +
            # Cold smearing ('mv') suits metals. In a crystal with a gap its Fermi level is not unique and energies jump, so silicon
            # uses fixed occupations.
            ("  occupations='fixed'\n" if kind == 'fixed' else f"  occupations='smearing'\n  smearing='{kind}'\n  degauss={smear}\n") + (f'  nspin=2\n{mag}' if spin else '') +
            f"/\n&ELECTRONS\n  conv_thr={1e-8 * len(atoms)}\n  mixing_beta=0.4\n  electron_maxstep=150\n/\n"
            'ATOMIC_SPECIES\n' + ''.join(f'{k} {atomic_masses[atomic_numbers[k]]:.3f} {files[k]}\n' for k in kinds) +
            'CELL_PARAMETERS angstrom\n' + ''.join('%.10f %.10f %.10f\n' % tuple(v) for v in atoms.cell) +
            'ATOMIC_POSITIONS crystal\n' + ''.join('%s %.10f %.10f %.10f\n' % (s, *f) for s, f in
                                                    zip(atoms.get_chemical_symbols(), atoms.get_scaled_positions())) +
            'K_POINTS automatic\n%d %d %d 0 0 0\n' % tuple(mesh))


def qe_energy(atoms, mesh, ecut=40, rho=8, smear=0.02, kind='mv'):
    """Total energy in eV. The cache key is the full input, so a changed setting is never mistaken for an old one."""
    text = qe_input(atoms, mesh, ecut, rho, smear, '/tmp/out', kind)
    key = hashlib.sha256(text.encode()).hexdigest()[:20]
    CACHE.mkdir(parents=True, exist_ok=True)
    saved = CACHE / f'{key}.json'
    if saved.exists():
        return json.loads(saved.read_text())
    work, start = Path(tempfile.mkdtemp()), time.time()
    (work / 'in').write_text(text.replace('/tmp/out', str(work / 'out')))
    done = subprocess.run(['pw.x', '-in', 'in'], cwd=work, capture_output=True, text=True)
    log = done.stdout
    if 'convergence has been achieved' not in log:
        (CACHE / f'{key}.failed.log').write_text(log[-4000:] + done.stderr[-2000:])
        shutil.rmtree(work, ignore_errors=True)
        raise RuntimeError(f'Quantum ESPRESSO did not converge, see {key}.failed.log')
    row = dict(formula=atoms.get_chemical_formula(), volume=atoms.get_volume(), mesh=mesh, ecut=ecut, smear=smear, kind=kind,
               energy=float(re.findall(r'^!\s+total energy\s+=\s+(\S+)', log, re.M)[-1]) * RY,
               force=max([float(x) for x in re.findall(r'Total force =\s+(\S+)', log)] or [0.0]),
               moment=float((re.findall(r'total magnetization\s+=\s+(\S+)', log) or [0])[-1]), seconds=round(time.time() - start, 1))
    saved.write_text(json.dumps(row))
    shutil.rmtree(work, ignore_errors=True)
    return row


def qe_eos(d, scales=SCALES, cores=3, **settings):
    q = {**QE, **settings, **({'kind': 'fixed'} if d.get('gap') else {})}
    atoms = atoms_of(d)
    mesh = kmesh(atoms, q['kspace'])
    # One core per size, several sizes at once: on a busy laptop that beats splitting one size over linked processes.
    with ThreadPoolExecutor(cores) as many:
        rows = list(many.map(lambda s: qe_energy(scaled(atoms, s), mesh, q['ecut'], q['rho'], q['smear'], q['kind']), scales))
    out = fit([r['volume'] for r in rows], [r['energy'] for r in rows])
    if out['rms_meV'] / len(atoms) > ROUGH:
        if q['kind'] != 'mv':
            raise RuntimeError(f"rough curve: {out['rms_meV'] / len(atoms):.1f} meV per atom")
        return dict(qe_eos(d, scales, cores, **{**settings, 'kind': 'gauss', 'smear': 0.01}), retried=True)
    return dict(out, mesh=mesh, moment=[r['moment'] for r in rows], seconds=sum(r['seconds'] for r in rows),
                volumes=[r['volume'] for r in rows], energies=[r['energy'] for r in rows])


def lammps_eos(d, style='eam/alloy', potential=None, scales=SCALES, relax=False):
    """Same squeeze with LAMMPS. The volumes are centred on LAMMPS's own resting size, found first."""
    from lammps import lammps
    atoms, kinds = atoms_of(d), sorted(set(d['symbols']))
    potential = potential or EAM / 'metals16.eam.alloy'
    rep = [max(1, int(np.ceil(14 / x))) for x in atoms.cell.lengths()]
    atoms = right_handed(atoms.repeat(rep))
    std, turn = atoms.cell.standard_form()
    atoms.set_cell(std, scale_atoms=True)
    if min(abs(np.linalg.det(atoms.cell.array)), 1) < 1e-3:
        raise ValueError('flat cell')

    c = atoms.cell.array
    L = lammps(cmdargs=['-log', 'none', '-screen', 'none'])
    L.commands_list(['units metal', 'atom_style atomic', 'boundary p p p', 'box tilt large',
                     f'region b prism 0 {c[0, 0]} 0 {c[1, 1]} 0 {c[2, 2]} {c[1, 0]} {c[2, 0]} {c[2, 1]}',
                     f'create_box {len(kinds)} b'])
    atoms.wrap()
    L.create_atoms(len(atoms), None, [kinds.index(x) + 1 for x in atoms.get_chemical_symbols()], atoms.positions.flatten().tolist())
    if L.get_natoms() != len(atoms):
        raise RuntimeError('atoms were lost')
    L.commands_list([f'mass {i + 1} {atomic_masses[atomic_numbers[k]]}' for i, k in enumerate(kinds)] +
                    [f'pair_style {style}', f'pair_coeff * * {potential} {" ".join(kinds)}'])

    def energy(s):
        m = c * s ** (1 / 3)
        L.command(f'change_box all x final 0 {m[0, 0]} y final 0 {m[1, 1]} z final 0 {m[2, 2]} '
                  f'xy final {m[1, 0]} xz final {m[2, 0]} yz final {m[2, 1]} remap units box')
        L.command('minimize 1e-12 1e-10 500 5000' if relax else 'run 0')
        return atoms.get_volume() * s, L.get_thermo('pe')
    centre = 1.0
    for _ in range(6):
        rows = [energy(centre * s) for s in (0.92, 0.96, 1.0, 1.04, 1.08)]
        best = int(np.argmin([e for _, e in rows]))
        if best in (1, 2, 3):
            a2, b2, _ = np.polyfit([v for v, _ in rows], [e for _, e in rows], 2)
            centre = -b2 / (2 * a2) / atoms.get_volume()
            break
        centre *= (0.92, 0, 0, 0, 1.08)[best]
    rows = [energy(centre * s) for s in scales]
    L.close()
    n = len(atoms) / len(d['symbols'])
    return fit([v / n for v, _ in rows], [e / n for _, e in rows])


CRYSTALS = {
    'Si': dict(gap=True, symbols=['Si'] * 2, frac=[[0, 0, 0], [.25] * 3], cell=(5.47 / 2 * (1 - np.eye(3))).tolist()),
    'Al': dict(symbols=['Al'], frac=[[0, 0, 0]], cell=(4.04 / 2 * (1 - np.eye(3))).tolist()),
    'Cu': dict(symbols=['Cu'], frac=[[0, 0, 0]], cell=(3.63 / 2 * (1 - np.eye(3))).tolist()),
    'Ni': dict(symbols=['Ni'], frac=[[0, 0, 0]], cell=(3.52 / 2 * (1 - np.eye(3))).tolist()),
    'Pt': dict(symbols=['Pt'], frac=[[0, 0, 0]], cell=(3.97 / 2 * (1 - np.eye(3))).tolist()),
    'W': dict(symbols=['W'], frac=[[0, 0, 0]], cell=(3.18 / 2 * (np.ones((3, 3)) - 2 * np.eye(3))).tolist()),
}
