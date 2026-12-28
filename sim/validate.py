"""Before trusting anything new: known crystals, with a convergence check.  python sim/validate.py <qe|converge|lammps>
Known values: all-electron WIEN2k with the same PBE theory (Delta project, data/raw/wien2k.txt, copied in KNOWN),
and published experiment or potential values for LAMMPS."""
import glob, json, sys
from physics import CRYSTALS, ROOT, lammps_eos, qe_eos

KNOWN = {'Si': (20.4530, 88.545), 'Al': (16.4796, 78.077), 'Cu': (11.9511, 141.335), 'Ni': (10.8876, 200.368),
         'W': (16.1394, 301.622), 'Pt': (15.6420, 248.711)}   # volume per atom in cubic angstrom, K in GPa


def save(name, data):
    (ROOT / 'results/validation').mkdir(parents=True, exist_ok=True)
    (ROOT / f'results/validation/{name}.json').write_text(json.dumps(data, indent=1))


def qe():
    out = {}
    for n, (v, k) in KNOWN.items():
        r = qe_eos(CRYSTALS[n])
        r['V0'] /= len(CRYSTALS[n]['symbols'])
        out[n] = dict(r, known_V0=v, known_K=k, off_percent=round(100 * (r['K'] / k - 1), 2))
        print(n, round(r['V0'], 3), v, round(r['K'], 1), k, f"{out[n]['off_percent']}%", r['seconds'], 's', flush=True)
        save('qe_known', out)


def converge():
    out = []
    for n in ('Si', 'Al', 'W'):
        for change in (dict(), dict(ecut=30), dict(ecut=50), dict(ecut=60), dict(kspace=0.25), dict(kspace=0.20), dict(kspace=0.11), dict(smear=0.01)):
            r = qe_eos(CRYSTALS[n], **change)
            out.append(dict(crystal=n, change=change, K=round(r['K'], 2), V0=round(r['V0'], 4), mesh=r['mesh'][0], seconds=r['seconds']))
            print(out[-1], flush=True)
            save('qe_convergence', out)


def lammps():
    folder = glob.glob('/opt/conda/share/lammps/potentials')[0]
    out = {}
    for n in CRYSTALS:
        for style, pot in ([('sw', 'Si.sw'), ('tersoff', 'Si.tersoff')] if n == 'Si' else [('eam/alloy', None)]):
            r = lammps_eos(CRYSTALS[n], style, pot and f'{folder}/{pot}')
            r['V0'] /= len(CRYSTALS[n]['symbols'])
            wider = lammps_eos(CRYSTALS[n], style, pot and f'{folder}/{pot}', scales=(0.97, 0.98, 0.99, 1, 1.01, 1.02, 1.03))
            out[f'{n} {style}'] = dict(r, K_narrow=wider['K'], known_V0=KNOWN[n][0], known_K=KNOWN[n][1])
            print(n, style, {k: round(v, 3) for k, v in out[f'{n} {style}'].items()}, flush=True)
    save('lammps_known', out)


if __name__ == '__main__':
    globals()[sys.argv[1]]()
