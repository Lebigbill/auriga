# Prépare l'aurige Meshy pour le jeu :
#  1. remet le maillage (pose A de Meshy) dans la pose de repos du jeu : bras le long du corps, jambes droites, pieds vers l'avant ;
#  2. reporte les poids de Meshy (24 os) sur les 17 os du squelette HUMAN du jeu ;
#  3. calcule les articulations (positions de repos) et les repères utiles (mains, yeux, tête) ;
#  4. simplifie le maillage (3 niveaux de détail) et compresse les textures ;
#  5. écrit modeles/<nom>.bin (+ textures).
# Usage : python3 prep_driver.py [sources/aurige_rig.glb] [aurige]   (fichier Meshy, nom des fichiers écrits)
import sys, io, json, struct, subprocess, numpy as np
from PIL import Image
sys.path.insert(0, '.')
import glb

SRC = sys.argv[1] if len(sys.argv) > 1 else 'sources/aurige_rig.glb'
NAME = sys.argv[2] if len(sys.argv) > 2 else 'aurige'
OUT = '../../modeles/' + NAME
j, acc, img = glb.load(SRC)
pr = j['meshes'][0]['primitives'][0]
P = acc(pr['attributes']['POSITION']).astype(np.float64); N = acc(pr['attributes']['NORMAL']).astype(np.float64)
UV = acc(pr['attributes']['TEXCOORD_0']); JI = acc(pr['attributes']['JOINTS_0']).astype(int); W = acc(pr['attributes']['WEIGHTS_0']).astype(np.float64)
F = acc(pr['indices']).reshape(-1, 3).astype(np.uint32)
sk = j['skins'][0]; names = [j['nodes'][k]['name'] for k in sk['joints']]; nid = {n: i for i, n in enumerate(names)}
IBM = acc(sk['inverseBindMatrices']).reshape(-1, 4, 4)
pj = np.array([np.linalg.inv(m.T)[:3, 3] for m in IBM])
# parent de chaque os (hiérarchie des nœuds)
par = [-1] * len(names)
for ni, n in enumerate(j['nodes']):
    for c in n.get('children', []):
        if j['nodes'][c]['name'] in nid and n['name'] in nid: par[nid[j['nodes'][c]['name']]] = nid[n['name']]
nv = len(P); print('verts', nv, 'tris', len(F))

def wsum(bone):  # poids d'un os par sommet
    return (W * (JI == nid[bone])).sum(1)
def tip(bone, base):  # extrémité du membre porté par l'os (doigts, orteils) : moyenne des sommets les plus éloignés
    w = wsum(bone); sel = w > 0.5; d = pj[nid[bone]] - pj[nid[base]]; d /= np.linalg.norm(d)
    pr_ = (P[sel] - pj[nid[bone]]) @ d; k = pr_ > np.percentile(pr_, 97)
    return P[sel][k].mean(0)
hxL, hxR = tip('LeftHand', 'LeftForeArm'), tip('RightHand', 'RightForeArm')

# ----- directions de repos du jeu (HUMAN.J) -----
HJ = {}
for s, k in [(1, 'L'), (-1, 'R')]:
    HJ['ua' + k] = [0.18 * s, 1.425, -0.012]; HJ['fa' + k] = [0.235 * s, 1.155, -0.03]; HJ['hd' + k] = [0.275 * s, 0.905, -0.005]; HJ['hx' + k] = [0.29 * s, 0.82, 0.005]
    HJ['th' + k] = [0.09 * s, 0.93, 0]; HJ['sh' + k] = [0.1 * s, 0.51, 0.012]; HJ['ft' + k] = [0.1 * s, 0.085, -0.025]; HJ['to' + k] = [0.1 * s, 0.02, 0.12]
HJ = {k: np.array(v) for k, v in HJ.items()}
def unit(v): return v / np.linalg.norm(v)
def align(a, b):  # rotation minimale qui amène la direction a sur b
    a, b = unit(a), unit(b); v = np.cross(a, b); c = a @ b; s = np.linalg.norm(v)
    if s < 1e-9: return np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K * ((1 - c) / s ** 2)

R = [np.eye(3) for _ in names]   # rotation (monde) de chaque os
def chain(bones, ends, ours):
    # bones : os Meshy de la chaîne ; ends : extrémité de chaque segment (point Meshy) ; ours : directions du jeu
    acc_R = np.eye(3)
    for b, e, d in zip(bones, ends, ours):
        cur = acc_R @ (e - pj[nid[b]]); acc_R = align(cur, d) @ acc_R; R[nid[b]] = acc_R
for k, side in [('L', 'Left'), ('R', 'Right')]:
    chain([side + 'Arm', side + 'ForeArm', side + 'Hand'], [pj[nid[side + 'ForeArm']], pj[nid[side + 'Hand']], hxL if k == 'L' else hxR],
          [HJ['fa' + k] - HJ['ua' + k], HJ['hd' + k] - HJ['fa' + k], HJ['hx' + k] - HJ['hd' + k]])
    chain([side + 'UpLeg', side + 'Leg', side + 'Foot'], [pj[nid[side + 'Leg']], pj[nid[side + 'Foot']], pj[nid[side + 'ToeBase']]],
          [HJ['sh' + k] - HJ['th' + k], HJ['ft' + k] - HJ['sh' + k], HJ['to' + k] - HJ['ft' + k]])
    R[nid[side + 'ToeBase']] = R[nid[side + 'Foot']]
# FK : positions posées des articulations (les os sans rotation propre héritent de celle du parent)
pp = pj.copy(); done = [False] * len(names)
def fk(i):
    if done[i]: return
    if par[i] >= 0:
        fk(par[i])
        if np.allclose(R[i], np.eye(3)) and not names[i].startswith(('Left', 'Right')) or names[i].endswith('Shoulder'): R[i] = R[par[i]]
        pp[i] = pp[par[i]] + R[par[i]] @ (pj[i] - pj[par[i]])
    done[i] = True
for i in range(len(names)): fk(i)
# skinning linéaire vers la pose de repos du jeu
P2 = np.zeros_like(P); N2 = np.zeros_like(N)
for k in range(4):
    b = JI[:, k]; w = W[:, k][:, None]
    Rb = np.stack([R[i] for i in range(len(names))])[b]
    P2 += w * (np.einsum('nij,nj->ni', Rb, P - pj[b]) + pp[b]); N2 += w * np.einsum('nij,nj->ni', Rb, N)
N2 /= np.linalg.norm(N2, axis=1, keepdims=True)
def tipP(t, side): # extrémité posée
    b = nid[side + 'Hand']; return pp[b] + R[b] @ (t - pj[b])
hxL2, hxR2 = tipP(hxL, 'Left'), tipP(hxR, 'Right')
toL2 = pp[nid['LeftToeBase']]; toR2 = pp[nid['RightToeBase']]

# ----- squelette du jeu, positions Meshy -----
OURS = ['pelvis', 'spine', 'chest', 'neck', 'head', 'uaL', 'faL', 'hdL', 'uaR', 'faR', 'hdR', 'thL', 'shL', 'ftL', 'thR', 'shR', 'ftR']
SRCJ = {'pelvis': 'Hips', 'spine': 'Spine02', 'chest': 'Spine01', 'neck': 'neck', 'head': 'Head', 'uaL': 'LeftArm', 'faL': 'LeftForeArm', 'hdL': 'LeftHand',
        'uaR': 'RightArm', 'faR': 'RightForeArm', 'hdR': 'RightHand', 'thL': 'LeftUpLeg', 'shL': 'LeftLeg', 'ftL': 'LeftFoot', 'thR': 'RightUpLeg', 'shR': 'RightLeg', 'ftR': 'RightFoot'}
MAP = {'Hips': 'pelvis', 'Spine02': 'spine', 'Spine01': 'chest', 'Spine': 'chest', 'neck': 'neck', 'Head': 'head', 'head_end': 'head', 'headfront': 'head',
       'LeftShoulder': 'chest', 'RightShoulder': 'chest', 'LeftArm': 'uaL', 'LeftForeArm': 'faL', 'LeftHand': 'hdL', 'RightArm': 'uaR', 'RightForeArm': 'faR', 'RightHand': 'hdR',
       'LeftUpLeg': 'thL', 'LeftLeg': 'shL', 'LeftFoot': 'ftL', 'LeftToeBase': 'ftL', 'RightUpLeg': 'thR', 'RightLeg': 'shR', 'RightFoot': 'ftR', 'RightToeBase': 'ftR'}
Jo = {o: pp[nid[SRCJ[o]]].copy() for o in OURS}
# symétrie parfaite gauche/droite (moyenne des deux côtés), colonne sur l'axe
for o in OURS:
    if o.endswith('L'):
        a, b = Jo[o], Jo[o[:-1] + 'R']; m = np.array([(a[0] - b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2])
        Jo[o] = m; Jo[o[:-1] + 'R'] = m * [-1, 1, 1]
    elif not o.endswith('R'): Jo[o][0] = 0
hx = (hxL2 + hxR2 * [-1, 1, 1]) / 2; to = (toL2 + toR2 * [-1, 1, 1]) / 2
Jo['hxL'] = hx; Jo['hxR'] = hx * [-1, 1, 1]; Jo['toL'] = to; Jo['toR'] = to * [-1, 1, 1]
ob = np.array([OURS.index(MAP[n]) for n in names])
B4 = ob[JI]; Wm = np.zeros((nv, len(OURS)))
for k in range(4): np.add.at(Wm, (np.arange(nv), B4[:, k]), W[:, k])
top = np.argsort(-Wm, axis=1)[:, :4]; tw = np.take_along_axis(Wm, top, 1); tw /= tw.sum(1, keepdims=True)
wq = np.round(tw * 255).astype(int); wq[:, 0] += 255 - wq.sum(1)

# ----- poings fermés : Meshy n'a pas d'os de doigts ; on replie les doigts (sauf le pouce) autour d'un axe, côté paume -----
# repère de la main : a = poignet → bout des doigts, b = normale de la paume (vers le corps), w = largeur, vers le pouce (+z)
grip = {}
CURL, T0 = 4.0, 0.115       # angle total d'enroulement (rad) et distance poignet → articulations des doigts
for k, s in [('L', 1), ('R', -1)]:
    wh = Wm[:, OURS.index('hd' + k)]; sel = wh > 0.02
    hd_, hx_ = Jo['hd' + k], Jo['hx' + k]; a = unit(hx_ - hd_)
    H = P2[wh > 0.5]; c = H.mean(0); _, _, Vt = np.linalg.svd(H - c)
    b = Vt[2] - a * (Vt[2] @ a); b = unit(b); b = b if b[0] * s < 0 else -b          # paume tournée vers l'axe du corps
    w = np.cross(a, b); w = w if w[2] > 0 else -w
    K = hd_ + a * T0 + b * ((H - hd_) @ b).mean()                                     # ligne des articulations, au milieu de l'épaisseur
    d = P2 - K; sa, sn, sq = d @ a, d @ b, d @ w
    fl = (H - hd_) @ a; L = fl.max() - T0                                              # longueur des doigts
    r = L / CURL
    ta0 = (P2 - hd_) @ a                                                              # le pouce : en avant des doigts (w > 4 cm), avant leur base
    thumb = np.clip((sq - 0.033) / 0.012, 0, 1) * np.clip((0.145 - ta0) / 0.015, 0, 1)
    m = sel & (sa > 0)
    f = (wh * (1 - thumb))[m]
    phi = np.minimum(sa[m], L) / r
    Cc = K + b * r
    rr = (r - sn[m])[:, None]
    newp = Cc - np.outer(np.cos(phi), b) * rr + np.outer(np.sin(phi), a) * rr + np.outer(sq[m], w)
    P2[m] = P2[m] * (1 - f[:, None]) + newp * f[:, None]
    # normales : tournées de phi autour de w
    nn = N2[m]; na, nb, nw = nn @ a, nn @ b, nn @ w
    cph, sph = np.cos(phi), np.sin(phi)
    rot = np.outer(na * cph - nb * sph, a) + np.outer(na * sph + nb * cph, b) + np.outer(nw, w)
    rot = rot * f[:, None] + nn * (1 - f[:, None]); N2[m] = rot / np.linalg.norm(rot, axis=1, keepdims=True)
    # pouce : replié plus doucement, à partir de sa base, pour venir se poser sur les doigts
    Kt = hd_ + a * 0.045 + b * ((H - hd_) @ b).mean(); dt_ = P2 - Kt; ta, tn, tq = dt_ @ a, dt_ @ b, dt_ @ w
    mt = sel & (ta > 0) & (thumb > 0)
    Lt = max(float(ta[mt].max()), 1e-3); rt = Lt / 1.05; ft = (wh * thumb)[mt]
    ph2 = ta[mt] / rt; rr2 = (rt - tn[mt])[:, None]
    newt = Kt + b * rt - np.outer(np.cos(ph2), b) * rr2 + np.outer(np.sin(ph2), a) * rr2 + np.outer(tq[mt], w)
    P2[mt] = P2[mt] * (1 - ft[:, None]) + newt * ft[:, None]
    nn = N2[mt]; na, nb, nw = nn @ a, nn @ b, nn @ w; c2, s2 = np.cos(ph2), np.sin(ph2)
    rot = np.outer(na * c2 - nb * s2, a) + np.outer(na * s2 + nb * c2, b) + np.outer(nw, w)
    rot = rot * ft[:, None] + nn * (1 - ft[:, None]); N2[mt] = rot / np.linalg.norm(rot, axis=1, keepdims=True)
    grip[k] = (Cc + b * 0.0).round(4).tolist()
    print('main', k, 'b', b.round(2), 'w', w.round(2), 'doigts', round(float(L), 3), 'rayon', round(float(r), 3), 'poing', np.round(Cc, 3), 'sommets pliés', int(m.sum()))

# ----- repères de la tête : yeux, sommet, calotte -----
hw = Wm[:, OURS.index('head')]; H = P2[hw > 0.6]
top_y = H[:, 1].max(); front = H[:, 2].max()
band = H[(H[:, 1] > top_y - 0.16) & (H[:, 1] < top_y - 0.10)]
eye = np.array([0, top_y - 0.125, band[:, 2].max() - 0.025])
cap = H[H[:, 1] > top_y - 0.11]
hb = {'min': cap.min(0).round(4).tolist(), 'max': cap.max(0).round(4).tolist()}
print('head top', top_y, 'front', front, 'eye', eye.round(3), 'cap bbox', hb)
for o in OURS + ['hxL', 'toL']: print(f'{o:7s}', np.round(Jo[o], 3))
print('mesh bbox', P2.min(0).round(3), P2.max(0).round(3))

# ----- niveaux de détail -----
P2.astype(np.float32).tofile('pos.bin'); F.astype(np.uint32).tofile('idx.bin')
print(subprocess.run(['node', 'lod.js', 'pos.bin', 'idx.bin', '0.3', '0.1'], capture_output=True, text=True).stdout)
L1 = np.fromfile('lod_0.bin', np.uint32); L2 = np.fromfile('lod_1.bin', np.uint32)

# ----- écriture -----
meta = {'J': {k: np.round(v, 4).tolist() for k, v in Jo.items()}, 'eye': eye.round(4).tolist(), 'cap': hb, 'top': round(float(top_y), 4), 'grip': grip}
mj = json.dumps(meta).encode(); mj += b' ' * (-len(mj) % 4)
n0, n1, n2 = F.size, L1.size, L2.size
nq = np.clip(np.round(N2 * 32767), -32767, 32767).astype(np.int16)
uq = np.clip(np.round(UV * 65535), 0, 65535).astype(np.uint16)
parts = [b'AURD', struct.pack('<IIIII', len(mj), nv, n0, n1, n2), mj,
         P2.astype(np.float32).tobytes(), nq.tobytes(), uq.tobytes(), top.astype(np.uint8).tobytes(), wq.astype(np.uint8).tobytes()]
blob = b''.join(parts); blob += b'\0' * (-len(blob) % 4)
blob += F.astype(np.uint16).tobytes() + L1.astype(np.uint16).tobytes() + L2.astype(np.uint16).tobytes()
open(OUT + '.bin', 'wb').write(blob); print(NAME + '.bin', len(blob))
mat = j['materials'][0]; pbr = mat['pbrMetallicRoughness']
def tex(i): data, mime = img(j['textures'][i]['source']); return Image.open(io.BytesIO(data))
col = tex(pbr['baseColorTexture']['index']).convert('RGB'); print('base', col.size)
col.resize((2048, 2048), Image.LANCZOS).save(OUT + '_couleur.jpg', quality=84, optimize=True, progressive=True)
nrm = tex(mat['normalTexture']['index']).convert('RGB'); print('normal', nrm.size)
nrm.resize((1024, 1024), Image.LANCZOS).save(OUT + '_normale.jpg', quality=88, optimize=True)
mr = tex(pbr['metallicRoughnessTexture']['index']).convert('RGB'); print('mr', mr.size, np.array(mr)[..., 1].mean() / 255, np.array(mr)[..., 2].mean() / 255)
Image.fromarray(np.array(mr)[..., 1]).resize((512, 512), Image.LANCZOS).save(OUT + '_rugosite.jpg', quality=88)
np.savez(NAME + '_posed.npz', P=P2, N=N2, F=F, UV=UV, top=top, tw=tw)
