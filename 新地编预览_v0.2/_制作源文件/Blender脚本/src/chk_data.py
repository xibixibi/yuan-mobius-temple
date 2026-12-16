# 核对数据：道具/藏点/巡逻点离玩家走得到的地面有多远
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from level_data import *
w = np.load('out/walk.npz')['seen']; import math
def near(x, s, z, dz=1.9): d = np.hypot(w[:, 0] - x, w[:, 1] - s); ok = (w[:, 2] <= z + .5) & (w[:, 2] >= z - dz); d = np.where(ok, d, 99); i = int(d.argmin()); return float(d[i]), w[i]
for k, (n, x, s, z) in ITEMS.items():
    d, p = near(x, s, z)
    if d > 1.0: print('ITEM 远', k, n, 'd=%.2f' % d, p)
for r, n, x, s, z in HIDES:
    d, p = near(x, s, z, .6)
    if d > 1.1: print('HIDE 远', r, n, 'd=%.2f' % d, p)
for r, x, s, z in LAMPS:
    d, p = near(x, s, z, .6); print('LAMP', r, 'd=%.2f' % d)
d, p = near(*FINAL, .6); print('FINAL d=%.2f' % d)
Z = dict(up=8, low=0, deep=None)
for nm, P in (('MAIN_UP', MAIN_UP), ('MAIN_UP2', MAIN_UP2), ('MAIN_LOW', MAIN_LOW), ('MAIN_DEEP', MAIN_DEEP), ('FIRST_UP', FIRST_UP), ('FIRST_LOW', FIRST_LOW), ('BRANCH_LOW', BRANCH_LOW)):
    bad = []
    for (a, b, c), (d_, e, f) in zip(P, P[1:]):
        n = max(1, int(math.dist((a, b), (d_, e)) / .25))
        for i in range(n + 1): t = i / n; q = near(a + (d_ - a) * t, b + (e - b) * t, c + (f - c) * t, .8); (q[0] > .32) and bad.append((round(a + (d_ - a) * t, 1), round(b + (e - b) * t, 1), round(q[0], 2)))
    print('PATH', nm, 'bad', len(bad), bad[:6])
for who, lay, P, _ in PATROL:
    bad = []; C = P + P[:1] if len(P) > 2 else P
    for (a, b), (d_, e) in zip(C, C[1:]):
        n = max(1, int(math.dist((a, b), (d_, e)) / .25))
        for i in range(n + 1): t = i / n; x, s = a + (d_ - a) * t, b + (e - b) * t; z = 8 if lay == 'up' else (0 if lay == 'low' else (-9 if s < 33 else -5.5)); q = near(x, s, z, .6); (q[0] > .32) and bad.append((round(x, 1), round(s, 1), round(q[0], 2)))
    print('PATROL', who, lay, P[0], 'bad', len(bad), bad[:5])
