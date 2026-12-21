import json, numpy as np
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
C = np.load('corr.npz'); src, dst = C['src'], C['dst']
# dédoublonnage
_, u = np.unique(np.round(src, 4), axis=0, return_index=True); src, dst = src[np.sort(u)], dst[np.sort(u)]
def tps_fit(X, Y, lam):
    n = len(X); K = np.linalg.norm(X[:, None] - X[None], axis=2); K += lam * np.eye(n)
    P = np.c_[np.ones(n), X]; A = np.zeros((n + 4, n + 4)); A[:n, :n] = K; A[:n, n:] = P; A[n:, :n] = P.T
    b = np.zeros((n + 4, 3)); b[:n] = Y; W = np.linalg.solve(A, b); return X, W
def tps_apply(M, Z, chunk=4000):
    X, W = M; n = len(X); out = []
    for i in range(0, len(Z), chunk):
        z = Z[i:i + chunk]; K = np.linalg.norm(z[:, None] - X[None], axis=2)
        out.append(K @ W[:n] + np.c_[np.ones(len(z)), z] @ W[n:])
    return np.vstack(out)
if __name__ == '__main__':
    R = np.load('meshy_rigid.npy'); pr = json.load(open('horse_proc.json')); Q = np.array(pr['pos']['data']).reshape(-1, 3)
    for lam in (0.0, 0.01, 0.05):
        M = tps_fit(src, dst, lam); Wd = tps_apply(M, R)
        d, _ = cKDTree(Q).query(Wd); fit = np.linalg.norm(tps_apply(M, src) - dst, axis=1)
        print('lam', lam, 'fit res med %.4f max %.4f' % (np.median(fit), fit.max()), '| surf dist med %.4f p90 %.4f p99 %.4f' % (np.median(d), np.percentile(d, 90), np.percentile(d, 99)))
    M = tps_fit(src, dst, 0.01); Wd = tps_apply(M, R); np.save('meshy_warp.npy', Wd)
    def draw(name, sets, axes=(2,1), rng=((-1.3,1.7),(-0.1,2.4)), W=900):
        H = int(W * (rng[1][1]-rng[1][0]) / (rng[0][1]-rng[0][0])); im = Image.new('RGB', (W, H), 'white'); dr = ImageDraw.Draw(im)
        for X, col in sets:
            u = ((X[:,axes[0]] - rng[0][0]) / (rng[0][1]-rng[0][0]) * W).astype(int); v = (H - (X[:,axes[1]] - rng[1][0]) / (rng[1][1]-rng[1][0]) * H).astype(int)
            for a, b in zip(u[::2], v[::2]): dr.point((a, b), fill=col)
        im.save(name)
    draw('w_side.png', [(Q, (40,120,255)), (Wd, (230,60,30))])
    draw('w_front.png', [(Q, (40,120,255)), (Wd, (230,60,30))], axes=(0,1), rng=((-0.7,0.7),(-0.1,2.4)), W=420)
    draw('w_top.png', [(Q, (40,120,255)), (Wd, (230,60,30))], axes=(2,0), rng=((-1.3,1.7),(-0.5,0.5)), W=900)
