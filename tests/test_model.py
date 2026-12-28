import numpy as np, torch
from ml.features import graph, table
from ml.model import CrystalNet, Shelf, collate

NIAL = dict(symbols=['Ni', 'Al'], cell=(2.89 * np.eye(3)).tolist(), frac=[[0, 0, 0], [.5, .5, .5]])
AL = dict(symbols=['Al'], cell=(4.04 / 2 * (1 - np.eye(3))).tolist(), frac=[[0, 0, 0]])


def net():
    torch.manual_seed(0)
    return CrystalNet(table()).eval()


def test_batches_match_one_by_one():
    gs, m = [graph(NIAL), graph(AL), graph(NIAL)], net()
    b = Shelf(gs, 'cpu').batch(torch.tensor([2, 1]))
    one = torch.cat([m(collate([gs[2]])), m(collate([gs[1]]))])
    assert torch.allclose(m(b), one, atol=1e-5)


def test_same_crystal_drawn_differently_gives_same_answer():
    turn, _ = np.linalg.qr(np.random.default_rng(0).normal(size=(3, 3)))
    other = dict(symbols=['Al', 'Ni'], cell=(np.array(NIAL['cell']) @ turn).tolist(), frac=[[.7, .7, .7], [.2, .2, .2]])
    double = dict(symbols=['Ni', 'Al'] * 2, cell=(np.array(NIAL['cell']) * [[1], [1], [2]]).tolist(),
                  frac=[[0, 0, 0], [.5, .5, .25], [0, 0, .5], [.5, .5, .75]])
    m = net()
    a = m(collate([graph(NIAL)]))
    assert torch.allclose(a, m(collate([graph(other)])), atol=1e-4)
    assert torch.allclose(a, m(collate([graph(double)])), atol=1e-4)
