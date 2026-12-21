import numpy as np
from scipy.spatial import cKDTree
from tps import tps_fit, tps_apply
def clean(src, dst, r=0.07, tol=0.035):
    _, u = np.unique(np.round(src, 4), axis=0, return_index=True); src, dst = src[np.sort(u)], dst[np.sort(u)]
    D = dst - src; T = cKDTree(src); keep = np.ones(len(src), bool)
    for i, nb in enumerate(T.query_ball_point(src, r)):
        nb = [k for k in nb if k != i]
        if len(nb) >= 3 and np.linalg.norm(D[i] - np.median(D[nb], axis=0)) > tol: keep[i] = False
    return src[keep], dst[keep]
if __name__ == '__main__':
    R = np.load('meshy_rigid.npy'); W0 = None; C = np.load('corr.npz')
    src, dst = clean(C['src'], C['dst']); print('gardées', len(src), 'sur', len(C['src']))
    M = tps_fit(src, dst, 0.01); W = tps_apply(M, R); e = 1e-3; Jc = np.zeros((len(R), 3, 3))
    for i in range(3):
        d = np.zeros(3); d[i] = e; Jc[:, :, i] = (tps_apply(M, R + d) - tps_apply(M, R - d)) / (2 * e)
    dt = np.linalg.det(Jc); bad = dt < 0.2; print('bad', bad.sum(), 'det min %.2f' % dt.min())
    B = W[bad]
    if len(B):
        from collections import Counter
        print(Counter([tuple(np.round(b / 0.25) * 0.25) for b in B]).most_common(8))
