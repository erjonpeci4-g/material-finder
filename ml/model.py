"""CrystalNet: a small graph network in plain PyTorch. Atoms are points, close neighbours are lines."""
import torch
from torch import nn

from .features import CUT, STEPS


def pool(x, idx, n):
    out = x.new_zeros(n, x.shape[1]).index_add_(0, idx, x)
    return out / torch.bincount(idx, minlength=n).clamp(min=1)[:, None].to(x.dtype)


class Layer(nn.Module):
    """Each atom listens to its neighbours; a gate decides how much of each message counts."""
    def __init__(self, dim, edge):
        super().__init__()
        self.message = nn.Sequential(nn.Linear(2 * dim + edge, 2 * dim), nn.SiLU(), nn.Linear(2 * dim, 2 * dim))
        self.norm = nn.LayerNorm(dim)

    def forward(self, x, i, j, e):
        gate, value = self.message(torch.cat([x[i], x[j], e], 1)).chunk(2, 1)
        return x + self.norm(pool(gate.sigmoid() * value, i, len(x)))


class CrystalNet(nn.Module):
    def __init__(self, facts, dim=96, layers=3, drop=0.1):
        super().__init__()
        self.register_buffer('facts', torch.as_tensor(facts))
        self.register_buffer('centres', torch.linspace(1.5, CUT, STEPS))
        self.start = nn.Linear(self.facts.shape[1], dim)
        self.layers = nn.ModuleList(Layer(dim, 2 * STEPS) for _ in range(layers))
        self.end = nn.Sequential(nn.Linear(2 * dim + 1, dim), nn.SiLU(), nn.Dropout(drop), nn.Linear(dim, 1))

    def forward(self, b):
        x = self.start(self.facts[b['z']])
        size = torch.exp(b['g'][b['crystal'][b['i']], 0]) ** (1 / 3)
        # Distances twice: in angstrom, and as a multiple of the average atom's size.
        e = torch.cat([torch.exp(-((r[:, None] - self.centres) / 0.15) ** 2) for r in (b['r'], b['r'] / size * 2.5)], 1)
        for layer in self.layers:
            x = layer(x, b['i'], b['j'], e)
        n = len(b['g'])
        top = x.new_full((n, x.shape[1]), -1e4).scatter_reduce_(0, b['crystal'][:, None].expand_as(x), x, 'amax')
        return self.end(torch.cat([pool(x, b['crystal'], n), top, b['g'] - 2.8], 1))[:, 0]


def collate(graphs, device='cpu'):
    import numpy as np
    n = np.array([len(g['z']) for g in graphs])
    shift = np.concatenate([[0], n.cumsum()[:-1]])
    m = [len(g['i']) for g in graphs]
    cat = lambda k: np.concatenate([g[k] for g in graphs])
    off = np.repeat(shift, m)
    b = dict(z=cat('z'), i=cat('i') + off, j=cat('j') + off, r=cat('r'), g=np.stack([g['g'] for g in graphs]),
             crystal=np.repeat(np.arange(len(graphs)), n))
    return {k: torch.as_tensor(v, dtype=torch.long if v.dtype.kind == 'i' else torch.float32, device=device) for k, v in b.items()}


class Shelf:
    """All crystals laid end to end in memory; any batch is picked out by position, with no loop over crystals."""
    def __init__(self, graphs, device):
        all_ = collate(graphs, device)
        self.z, self.r, self.g = all_['z'], all_['r'], all_['g']
        self.n = torch.tensor([len(x['z']) for x in graphs], device=device)
        self.m = torch.tensor([len(x['i']) for x in graphs], device=device)
        self.n0, self.m0 = self.n.cumsum(0) - self.n, self.m.cumsum(0) - self.m
        self.i, self.j = all_['i'], all_['j']

    @staticmethod
    def spans(start, length):
        new = length.cumsum(0) - length
        return torch.arange(int(length.sum()), device=start.device) + torch.repeat_interleave(start - new, length), new

    def batch(self, pick):
        n, m = self.n[pick], self.m[pick]
        atoms, new = self.spans(self.n0[pick], n)
        lines, _ = self.spans(self.m0[pick], m)
        move = torch.repeat_interleave(new - self.n0[pick], m)
        return dict(z=self.z[atoms], i=self.i[lines] + move, j=self.j[lines] + move, r=self.r[lines], g=self.g[pick],
                    crystal=torch.repeat_interleave(torch.arange(len(pick), device=pick.device), n))
