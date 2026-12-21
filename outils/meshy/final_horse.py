import json, struct, subprocess, io, numpy as np, glb
from scipy.spatial import cKDTree
from PIL import Image
from tps import tps_fit, tps_apply
from filt import clean
OUT = '../../modeles/'
SRC = 'sources/cheval.glb'
j, acc, img = glb.load(SRC); prim = j['meshes'][0]['primitives'][0]
UV = acc(prim['attributes']['TEXCOORD_0']).astype(np.float64); F = acc(prim['indices']).reshape(-1, 3).astype(np.int64)
R = np.load('meshy_rigid.npy'); W = np.load('meshy_warp.npy').copy(); Nw = np.load('meshy_warp_n.npy').copy(); dt = np.load('det.npy')
pr = json.load(open('horse_proc.json'))
Q = np.array(pr['pos']['data']).reshape(-1, 3); NQ = np.array(pr['nor']['data']).reshape(-1, 3); FQ = np.array(pr['index']).reshape(-1, 3)
SI = np.array(pr['si']['data']).reshape(-1, 4).astype(int); SW = np.array(pr['sw']['data']).reshape(-1, 4)
COL = np.array(pr['col']['data']).reshape(-1, pr['col']['size']); AO = np.array(pr['ao']['data']).reshape(-1)
nb = len(pr['defs'])
# ---------- soudure par position (sommets dupliqués aux coutures UV) ----------
key = np.round(W * 1e5).astype(np.int64); _, wid, inv = np.unique(np.round(R * 1e6).astype(np.int64), axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
NW = inv.max() + 1
def welded_neighbors():
    E = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; E = inv[E]; E = np.r_[E, E[:, ::-1]]; E = np.unique(E, axis=0)
    return E
E = welded_neighbors()
def relax(P, mask_w, it=12, a=0.6):
    Pw = np.zeros((NW, 3)); np.add.at(Pw, inv, P); cnt = np.bincount(inv, minlength=NW)[:, None]; Pw /= cnt
    for _ in range(it):
        s = np.zeros((NW, 3)); c = np.zeros(NW); np.add.at(s, E[:, 0], Pw[E[:, 1]]); np.add.at(c, E[:, 0], 1)
        avg = s / np.maximum(c, 1)[:, None]; Pw[mask_w] += a * (avg[mask_w] - Pw[mask_w])
    return Pw[inv]
def welded_normals(P):
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); n = np.zeros((NW, 3))
    for k in range(3): np.add.at(n, inv[F[:, k]], fn)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; return n[inv]
# 1) zones repliées : on dilate le masque puis on relâche
bad_w = np.zeros(NW, bool); bad_w[inv[dt < 0.35]] = True
for _ in range(2):
    m = bad_w.copy(); m[E[bad_w[E[:, 0]], 1]] = True; bad_w = m
W = relax(W, bad_w); Nr = welded_normals(W); bad = bad_w[inv]; Nw[bad] = Nr[bad]; print('sommets relâchés', bad.sum())
# 2) queue : la partie pendante est plaquée contre la croupe (les crins simulés la remplacent)
def ray_hit(V, Fc, o, d):
    A, B, C = V[Fc[:, 0]], V[Fc[:, 1]], V[Fc[:, 2]]; e1, e2 = B - A, C - A; pv = np.cross(d, e2); det = e1 @ np.zeros(3) if False else (e1 * pv).sum(1)
    ok = np.abs(det) > 1e-12; iv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - A; u = (tv * pv).sum(1) * iv; qv = np.cross(tv, e1); v = (qv * d).sum(1) * iv; t = (e2 * qv).sum(1) * iv
    m = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0); return t[m].min() if m.any() else None
dq, _ = cKDTree(Q).query(W)
tail = (np.abs(W[:, 0]) < 0.13) & (W[:, 2] < -0.85) & (W[:, 1] > 0.8) & (W[:, 1] < 1.4) & (dq > 0.012)
FQs = FQ[(Q[FQ].mean(1)[:, 2] < -0.6)]
moved = 0
for i in np.where(tail)[0]:
    t = ray_hit(Q, FQs, W[i], np.array([0, 0, 1.0]))
    if t is not None and t < 0.4: W[i, 2] += t - 0.004; moved += 1
tail_w = np.zeros(NW, bool); tail_w[inv[tail]] = True
W = relax(W, tail_w, it=6, a=0.5); Nt = welded_normals(W); Nw[tail] = Nt[tail]
print('queue plaquée', moved, 'sommets')
# 3) transfert des poids et des masques depuis le cheval du jeu (k plus proches, normales compatibles)
T = cKDTree(Q); d, ix = T.query(W, k=10)
agree = (NQ[ix] * Nw[:, None, :]).sum(2) > 0.25
w = np.where(agree, 1 / (d + 0.004) ** 2, 0); w[~agree.any(1)] = 1 / (d[~agree.any(1)] + 0.004) ** 2
w /= w.sum(1, keepdims=True)
dense = np.zeros((len(W), nb))
for k in range(10):
    for c in range(4): np.add.at(dense, (np.arange(len(W)), SI[ix[:, k], c]), w[:, k] * SW[ix[:, k], c])
top = np.argsort(-dense, axis=1)[:, :4]; tw = np.take_along_axis(dense, top, 1); tw /= tw.sum(1, keepdims=True)
q = np.floor(tw * 255 + 0.5).astype(int); q[:, 0] += 255 - q.sum(1)
col = (w[:, :, None] * COL[ix]).sum(1); ao = (w * AO[ix]).sum(1)
# 4) niveaux de détail (meshoptimizer)
W.astype(np.float32).tofile('pos.bin'); F.astype(np.uint32).tofile('idx.bin')
print(subprocess.run(['node', 'lod.js', 'pos.bin', 'idx.bin', '0.3', '0.1'], capture_output=True, text=True).stdout)
L1 = np.fromfile('lod_0.bin', np.uint32); L2 = np.fromfile('lod_1.bin', np.uint32)
# 5) écriture du binaire
nv = len(W)
hdr = struct.pack('<4sIIII', b'AUR1', nv, F.size, L1.size, L2.size)
parts = [hdr, W.astype(np.float32).tobytes(), np.clip(np.round(Nw * 32767), -32767, 32767).astype(np.int16).tobytes(),
         np.clip(np.round(UV * 65535), 0, 65535).astype(np.uint16).tobytes(), top.astype(np.uint8).tobytes(), q.astype(np.uint8).tobytes(),
         np.clip(np.round(col * 255), 0, 255).astype(np.uint8).tobytes(), np.clip(np.round(ao * 255), 0, 255).astype(np.uint8).tobytes()]
blob = b''.join(parts); blob += b'\0' * ((4 - len(blob) % 4) % 4)
blob += F.astype(np.uint16).tobytes() + L1.astype(np.uint16).tobytes() + L2.astype(np.uint16).tobytes()
import os; os.makedirs(OUT, exist_ok=True); open(OUT + 'cheval.bin', 'wb').write(blob); print('cheval.bin', len(blob))
# 6) textures
mat = j['materials'][0]
def tex(i): data, mime = img(j['textures'][i]['source']); return Image.open(io.BytesIO(data))
bc = tex(mat['pbrMetallicRoughness']['baseColorTexture']['index']).convert('RGB')
nm = tex(mat['normalTexture']['index']).convert('RGB'); mr = tex(mat['pbrMetallicRoughness']['metallicRoughnessTexture']['index']).convert('RGB')
bc.resize((2048, 2048), Image.LANCZOS).save(OUT + 'cheval_couleur.jpg', quality=86, optimize=True, progressive=True)
nm.resize((1024, 1024), Image.LANCZOS).save(OUT + 'cheval_normale.jpg', quality=92, optimize=True)
r = mr.split()[1].resize((512, 512), Image.LANCZOS); Image.merge('RGB', (r, r, r)).save(OUT + 'cheval_rugosite.jpg', quality=88)
# statistiques de la robe (pour recolorer : luminance moyenne du corps et des extrémités noires)
a = np.asarray(bc.resize((256, 256)), np.float64) / 255; lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
lum = lin @ [0.2126, 0.7152, 0.0722]; used = a.sum(2) > 0.02
pts = used & (lum < 0.02); body = used & (lum > 0.04)
print('lum corps %.4f extrémités %.4f couleur corps' % (lum[body].mean(), lum[pts].mean()), lin[body].mean(0).round(4))
print('rugosité moyenne', np.asarray(r).mean() / 255)
