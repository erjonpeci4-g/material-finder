"""The physics checks.  python sim/campaign.py <lammps|qe> [--part 0/1]
lammps  every candidate and every labelled alloy of the family, seconds each
qe      the candidates in the order results/protocol.json fixed beforehand; each one is saved when done"""
import json, sys, time, traceback
from physics import ROOT, SCALES, lammps_eos, qe_eos

POOL = json.loads((ROOT / 'data/work/pool.json').read_text())


def lammps():
    todo = POOL + json.loads((ROOT / 'data/work/family.json').read_text())
    saved, start = ROOT / 'results/lammps.json', time.time()
    out = {i: x for i, x in json.loads(saved.read_text()).items() if 'error' not in x} if saved.exists() else {}
    for d in (d for d in todo if d['id'] not in out):
        cubic = d['group'] >= 195 and 'above_hull' in d
        try:
            out[d['id']] = {k: round(v, 4) for k, v in lammps_eos(d, relax=not cubic).items()}
        except Exception as e:
            out[d['id']] = dict(error=f'{type(e).__name__}: {e}'[:200])
    (ROOT / 'results/lammps.json').write_text(json.dumps(out, indent=0))
    print(len(out), 'done,', sum('error' in x for x in out.values()), 'failed,', round(time.time() - start), 's')


def qe():
    order, by = json.loads((ROOT / 'results/protocol.json').read_text())['order'], {d['id']: d for d in POOL}
    n, of = (int(x) for x in sys.argv[sys.argv.index('--part') + 1].split('/')) if '--part' in sys.argv else (0, 1)
    folder = ROOT / 'results/qe'
    folder.mkdir(exist_ok=True)
    stop = time.time() + 60 * (float(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 1e6)
    for name in order[n::of]:
        saved = folder / f'{name}.json'
        if saved.exists():
            continue
        if time.time() > stop:
            sys.exit(3)   # more to do, next turn
        try:
            try:
                r = qe_eos(by[name], cores=int(sys.argv[sys.argv.index('--cores') + 1]) if '--cores' in sys.argv else 3)
            except ValueError:  # resting size outside the seven volumes: once more, over a wider range
                r = qe_eos(by[name], scales=(0.88, 0.91) + SCALES + (1.09, 1.12))
                r['widened'] = True
            r.update(id=name)
        except Exception as e:
            r = dict(id=name, error=f'{type(e).__name__}: {e}'[:300])
            traceback.print_exc()
        saved.write_text(json.dumps(r))
        print(name, round(r['K'], 1) if 'K' in r else r['error'], r.get('seconds'), 's', flush=True)


if __name__ == '__main__':
    globals()[sys.argv[1]]()
