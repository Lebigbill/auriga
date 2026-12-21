import json, numpy as np, glb
from scipy.spatial import cKDTree
np.random.seed(1)
j, acc, img = glb.load('sources/cheval.glb')
prim = j['meshes'][0]['primitives'][0]
R = np.load('meshy_rigid.npy'); FM = acc(prim['indices']).reshape(-1, 3).astype(np.int64)
pr = json.load(open('horse_proc.json'))
Q = np.array(pr['pos']['data']).reshape(-1, 3); FQ = np.array(pr['index']).reshape(-1, 3); J = {k: np.array(v, float) for k, v in pr['J'].items()}
nrm = lambda v: v / np.linalg.norm(v)

def ray_first(V, F, o, d):
    """premier point de sortie d'un rayon (o, d) : intersection la plus proche avec t > 1e-4"""
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    e1, e2 = B - A, C - A; pv = np.cross(d, e2); det = (e1 * pv).sum(1)
    ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    tv = o - A; u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv @ d) * inv if False else (qv * d).sum(1) * inv
    t = (e2 * qv).sum(1) * inv
    m = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4)
    if not m.any(): return None
    return o + d * (t[m].max() if FAR else t[m].min())
FAR = False

def leg_axis(X, sx, front, zmid):
    sel = X[(np.sign(X[:, 0]) == sx) & ((X[:, 2] > zmid) == front)]
    y0 = X[:, 1].min(); low = sel[sel[:, 1] < y0 + 0.03]; c = np.array([(low[:, 0].min() + low[:, 0].max()) / 2, (low[:, 2].min() + low[:, 2].max()) / 2])
    pts = [np.array([c[0], y0, c[1]])]
    for y in np.arange(y0 + 0.04, y0 + 0.74, 0.03):
        s = sel[(sel[:, 1] >= y - 0.015) & (sel[:, 1] < y + 0.015)]
        s = s[np.hypot(s[:, 0] - c[0], s[:, 2] - c[1]) < 0.13]
        if len(s) < 5: continue
        c = np.array([(s[:, 0].min() + s[:, 0].max()) / 2, (s[:, 2].min() + s[:, 2].max()) / 2]); pts.append(np.array([c[0], y, c[1]]))
    P = np.array(pts)
    # lissage
    S = P.copy()
    for _ in range(3): S[1:-1] = (S[:-2] + 2 * S[1:-1] + S[2:]) / 4
    return S

def rings_along(V, F, curve, ts, ndir, up_hint, maxr):
    """points de surface : anneaux de rayons perpendiculaires à la courbe"""
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(curve, axis=0), axis=1))]; out = []
    for t in ts:
        s = t * L[-1]; i = min(np.searchsorted(L, s) - 1, len(curve) - 2); i = max(i, 0); f = (s - L[i]) / max(L[i + 1] - L[i], 1e-9)
        c = curve[i] * (1 - f) + curve[i + 1] * f; a = nrm(curve[i + 1] - curve[i])
        e1 = nrm(up_hint - a * (up_hint @ a)); e2 = np.cross(a, e1)
        for k in range(ndir):
            th = 2 * np.pi * k / ndir; d = np.cos(th) * e1 + np.sin(th) * e2
            p = ray_first(V, F, c, d)
            out.append(p if p is not None and np.linalg.norm(p - c) < maxr else None)
    return out

def head_cut(X): return (X - [0, 1.72, 1.0]) @ nrm(np.array([0, 0.45, 0.89]))

# ---------- 1. tête : alignement rigide (ICP) de la tête Meshy sur la tête du jeu ----------
def ear_tips(X, zmin):
    h = X[(X[:, 2] > zmin) & (X[:, 1] > X[:, 1].max() - 0.12)]
    c = h[:, [0, 2]] - h[:, [0, 2]].mean(0); w, v = np.linalg.eigh(c.T @ c); ax = v[:, -1]; ax = ax if ax[0] > 0 else -ax
    k = c @ ax; out = [h[k > 0][np.argmax(h[k > 0][:, 1])], h[k <= 0][np.argmax(h[k <= 0][:, 1])]]
    return out
def nose_tip(X): h = X[X[:, 2] > X[:, 2].max() - 0.05]; return h.mean(0)
eR, eQ = ear_tips(R, 1.0), ear_tips(Q, 1.0)
mR, mQ = (eR[0] + eR[1]) / 2, (eQ[0] + eQ[1]) / 2; nR, nQ = nose_tip(R), nose_tip(Q)
print('meshy ears', np.round(eR, 3).tolist(), 'nose', nR.round(3)); print('proc ears', np.round(eQ, 3).tolist(), 'nose', nQ.round(3))
def kabsch(A, B, scale=False):
    ca, cb = A.mean(0), B.mean(0); H = (A - ca).T @ (B - cb); U, S, Vt = np.linalg.svd(H); d = np.sign(np.linalg.det(Vt.T @ U.T))
    D = np.diag([1, 1, d]); Rm = Vt.T @ D @ U.T; s = (S * np.diag(D)).sum() / ((A - ca) ** 2).sum() if scale else 1.0
    return Rm, s, cb - s * Rm @ ca
# initialisation : oreilles (2), milieu, bout du nez
A0 = np.array([eR[0], eR[1], nR]); B0 = np.array([eQ[0], eQ[1], nQ])
Rm, s, t = kabsch(A0, B0, True)
headQ = Q[head_cut(Q) > 0.03]; treeQ = cKDTree(headQ)
for it in range(40):
    TR = (s * (Rm @ R.T)).T + t
    sel = head_cut(TR) > 0.06
    src = R[sel]; dst_d, dst_i = treeQ.query(TR[sel]); keep = dst_d < np.percentile(dst_d, 80)
    Rm, s, t = kabsch(src[keep], headQ[dst_i[keep]], True)
print('tête : échelle %.3f, résidu médian %.4f' % (s, np.median(dst_d)))
headT = lambda X: (s * (Rm @ X.T)).T + t
hsel = np.where(head_cut(headT(R)) > 0.13)[0]
hsamp = hsel[np.random.choice(len(hsel), min(220, len(hsel)), replace=False)]
src_pts = list(R[hsamp]); dst_pts = list(headT(R[hsamp]))
# os de la tête (nuque) côté Meshy : image inverse du point du jeu
pollR = np.linalg.solve(s * Rm, J['head'] - t)
print('nuque Meshy', pollR.round(3))

# ---------- 2. jambes ----------
zmR = (R[:, 2].min() + R[:, 2].max()) / 2 * 0 + (np.median(R[R[:, 1] < 0.05][:, 2])) ; zmQ = np.median(Q[Q[:, 1] < 0.05][:, 2])
for sx in (1, -1):
    for front in (True, False):
        aR, aQ = leg_axis(R, sx, front, zmR), leg_axis(Q, sx, front, zmQ)
        n = min(len(aR), len(aQ)); aR, aQ = aR[:n], aQ[:n]
        ts = np.linspace(0.03, 0.85, 11)
        rR = rings_along(R, FM, aR, ts, 8, np.array([0, 0, 1.0]), 0.16); rQ = rings_along(Q, FQ, aQ, ts, 8, np.array([0, 0, 1.0]), 0.16)
        for a, b in zip(rR, rQ):
            if a is not None and b is not None: src_pts.append(a); dst_pts.append(b)
        src_pts.append(aR[0]); dst_pts.append(aQ[0]); src_pts.append(aR[-1]); dst_pts.append(aQ[-1])
        print('jambe', sx, 'avant' if front else 'arrière', 'sabot', aR[0].round(3), '->', aQ[0].round(3), 'haut', aR[-1].round(3), '->', aQ[-1].round(3))

# ---------- 3. tronc ----------
def torso_y(X):
    m = X[(np.abs(X[:, 0]) < 0.06) & (np.abs(X[:, 2]) < 0.15)]; return (m[:, 1].max() + m[m[:, 1] > 0.5][:, 1].min()) / 2
yR, yQ = torso_y(R), torso_y(Q); print('axe du tronc', yR, yQ)
FAR = True
for z in np.linspace(-0.7, 0.55, 10):
    for k in range(14):
        th = 2 * np.pi * k / 14; d = np.array([np.cos(th), np.sin(th), 0])
        FAR = d[1] > -0.3
        a = ray_first(R, FM, np.array([0, yR, z]), d); b = ray_first(Q, FQ, np.array([0, yQ, z]), d)
        if a is not None and b is not None and np.linalg.norm(a - [0, yR, z]) < 0.6 and np.linalg.norm(b - [0, yQ, z]) < 0.6: src_pts.append(a); dst_pts.append(b)
FAR = False

# ---------- 4. encolure ----------
cQ = np.array([J['neck0'], J['neck1'], J['neck2'], J['head']])
ch = cQ[-1] - cQ[0]; cR0, cR3 = J['neck0'], pollR; chR = cR3 - cR0
# même courbure relative : repère (corde, normale dorsale)
def frame(cv): a = nrm(cv); b = nrm(np.cross(np.array([1.0, 0, 0]), a)); return a, b
aQ_, bQ_ = frame(ch); aR_, bR_ = frame(chR); r = np.linalg.norm(chR) / np.linalg.norm(ch)
cR = np.array([cR0 + ((p - cQ[0]) @ aQ_) * r * aR_ + ((p - cQ[0]) @ bQ_) * r * bR_ for p in cQ])
def dense(c): return np.array([c[i] * (1 - f) + c[i + 1] * f for i in range(len(c) - 1) for f in np.linspace(0, 1, 8, endpoint=False)] + [c[-1]])
ts = np.linspace(0.18, 0.55, 5)
rR = rings_along(R, FM, dense(cR), ts, 10, np.array([0, 0, -1.0]), 0.4); rQ = rings_along(Q, FQ, dense(cQ), ts, 10, np.array([0, 0, -1.0]), 0.4)
for a, b in zip(rR, rQ):
    if a is not None and b is not None: src_pts.append(a); dst_pts.append(b)

src = np.array(src_pts); dst = np.array(dst_pts); print('correspondances', len(src))
np.savez('corr.npz', src=src, dst=dst, Rm=Rm, s=s, t=t)
