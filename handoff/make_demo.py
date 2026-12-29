"""Writes handoff/demo.json from the saved results.  python handoff/make_demo.py"""
import json
from pathlib import Path
R = Path(__file__).resolve().parent.parent
read = lambda f: json.loads((R / f).read_text())
s, app, doubt = read('results/summary.json'), read('app/data.json'), read('results/doubt.json')
by = {d['id']: d for d in app['pool']}
c = s['checks']
out = dict(
    note='Real results. Bulk modulus (resistance to squeezing) in GPa. Confirmed = in the best fifth of all allowed mixes in the quantum physics calculation; blind picking gets about 2 of 10. 98 mixes were calculated, 96 finished; the two others count as not confirmed and have physics = null. Every mix made only of the 16 metals was removed from training, the pure metals stayed. Both the training data and the check are calculations, not measurements. The network does not beat the random forest or simple averaging at picking.',
    confirmed_of_10={g: w['confirmed'] for g, w in c['wishes'].items()},
    typical_error_percent=dict(against_physics_check={m: v['typical_percent'] for m, v in c['distance_from_physics'].items()},
                               hidden_labelled_alloys={m: s['family'][m]['typical_percent'] for m in ('network', 'forest', 'mixing_rule', 'lammps')}),
    leakage=dict(random_split_flatters_percent=s['splits']['net']['flattery_percent'], relatives_in_training_flatter_percent=s['family']['shortcut']['flattery_percent']),
    failed=c['failed'], if_doubtful_checks_differ=doubt['scores'],
    picks={g: [dict(formula=by[i]['formula'], id=i, network=round(by[i]['ai'], 1), physics=by[i]['physics'], dataset=by[i]['known'], confirmed=i in app['best'][g]) for i in ids] for g, ids in app['picks'].items()},
    all_mixes=[dict(formula=d['formula'], id=d['id'], network=round(d['ai'], 1), averaging=d['mix'], lammps=d['fast'], physics=d['physics'], dataset=d['known']) for d in app['pool']])
(R / 'handoff/demo.json').write_text(json.dumps(out, indent=1))
