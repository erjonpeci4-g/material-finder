"""Trains and scores the models under three splits.  python -m ml.train <random|system|leaked> [--fold 0]

system  folds by chemical system: all Al-Ni-O crystals sit in one fold. These five models are the ones the app uses.
random  folds by row, the usual shortcut. Same rows, same settings: the difference is what the shortcut hides.
leaked  random folds over everything with the metal family put back: how good the family score would have looked.
Every fold is saved, so a stopped run goes on from the next one.
"""
import json, math, pickle, sys, time
from pathlib import Path

import numpy as np
import torch
from sklearn.model_selection import GroupKFold, KFold

from .data import ROOT, WORK
from .features import table
from .model import CrystalNet, Shelf, collate

SET = dict(epochs=60, batch=128, lr=3e-3, decay=1e-2, dim=96, layers=3, drop=0.1, seed=7)
OUT = ROOT / 'results/ml'
if (OUT / 'tuning.jsonl').exists():   # the setting with the lowest validation error wins, whatever it is (see ml/quick.py)
    tried = [json.loads(x) for x in (OUT / 'tuning.jsonl').read_text().splitlines()]
    BEST = min((x for x in tried if x['change']['epochs'] >= 40), key=lambda x: x['error'], default=dict(change={}))['change']
else:
    BEST = {}
MODELS = ROOT / 'models'


def load(name):
    with open(WORK / f'{name}.pkl', 'rb') as f:
        return pickle.load(f)


def rows(split):
    a, b = load('train'), load('family')
    if split != 'leaked':
        return a
    return {k: (a[k] + b[k] if isinstance(a[k], list) else np.concatenate([a[k], b[k]])) for k in ('id', 'system', 'y', 'graphs', 'flat')}


def folds(split, d):
    x = np.arange(len(d['y']))
    if split == 'system':
        return list(GroupKFold(5, shuffle=True, random_state=0).split(x, groups=d['system']))
    return list(KFold(5, shuffle=True, random_state=0).split(x))


def predict(model, graphs, device):
    model.eval()
    with torch.no_grad():
        return torch.cat([model(collate(graphs[i:i + 512], device)) for i in range(0, len(graphs), 512)]).cpu().numpy() * model.std + model.mean


def fit(d, idx, device, seed=0, **change):
    s = {**SET, **(change or BEST)}
    torch.manual_seed(s['seed'] + seed)
    rng = np.random.default_rng(s['seed'] + seed)
    model = CrystalNet(table(), s['dim'], s['layers'], s['drop']).to(device)
    model.mean, model.std = float(d['y'][idx].mean()), float(d['y'][idx].std())
    y = torch.tensor((d['y'] - model.mean) / model.std, dtype=torch.float32, device=device)
    batches = max(1, len(idx) // s['batch'])
    shelf, idx = Shelf(d['graphs'], device), np.asarray(idx)
    opt = torch.optim.AdamW(model.parameters(), s['lr'], weight_decay=s['decay'])
    plan = torch.optim.lr_scheduler.OneCycleLR(opt, s['lr'], total_steps=s['epochs'] * batches, pct_start=0.15)
    for epoch in range(s['epochs']):
        model.train()
        order, total = torch.as_tensor(rng.permutation(idx), device=device), 0.0
        for b in range(batches):
            pick = order[b * s['batch']:(b + 1) * s['batch']]
            loss = nn_loss(model(shelf.batch(pick)), y[pick])
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
            opt.step()
            plan.step()
            total += loss.detach()
        if not math.isfinite(float(total)):
            raise RuntimeError(f'training blew up in epoch {epoch}')
    return model


def nn_loss(p, y):
    return torch.nn.functional.smooth_l1_loss(p, y, beta=0.2)


def main():
    split = sys.argv[1]
    only = [int(sys.argv[sys.argv.index('--fold') + 1])] if '--fold' in sys.argv else range(5)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    d = rows(split)
    OUT.mkdir(parents=True, exist_ok=True)
    MODELS.mkdir(exist_ok=True)
    for k, (tr, te) in enumerate(folds(split, d)):
        done = OUT / f'net-{split}-{k}.npz'
        if k not in only or done.exists():
            continue
        start = time.time()
        model = fit(d, tr, device, seed=k)
        p = predict(model, [d['graphs'][i] for i in te], device)
        if split == 'system':
            torch.save(dict(state=model.state_dict(), mean=model.mean, std=model.std, set={**SET, **BEST}), MODELS / f'net-{k}.pt')
        np.savez(done, id=np.array(d['id'])[te], y=d['y'][te], p=p)
        print(f'{split} fold {k}: error {np.abs(p - d["y"][te]).mean():.4f} in log10(GPa), {time.time() - start:.0f} s', flush=True)


if __name__ == '__main__':
    main()
