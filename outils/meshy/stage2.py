import json, struct, numpy as np, glb
from scipy.spatial import cKDTree
from tps import tps_fit, tps_apply
SRC = 'sources/cheval.glb'
j, acc, img = glb.load(SRC); prim = j['meshes'][0]['primitives'][0]
N0 = acc(prim['attributes']['NORMAL']).astype(np.float64)
from filt import clean
R = np.load('meshy_rigid.npy'); C = np.load('corr.npz'); src, dst = clean(C['src'], C['dst'])
M = tps_fit(src, dst, 0.01)
W = tps_apply(M, R)
# normales : jacobienne de la déformation (différences finies)
e = 1e-3; Jc = np.zeros((len(R), 3, 3))
for i in range(3):
    d = np.zeros(3); d[i] = e; Jc[:, :, i] = (tps_apply(M, R + d) - tps_apply(M, R - d)) / (2 * e)
Nw = np.einsum('nji,nj->ni', np.linalg.inv(Jc), N0)  # J^-T n
Nw /= np.linalg.norm(Nw, axis=1, keepdims=True)
np.save('meshy_warp.npy', W); np.save('meshy_warp_n.npy', Nw)
print('jacobien det min %.3f max %.3f' % (np.linalg.det(Jc).min(), np.linalg.det(Jc).max()))
def write(path, P, N):
    b = bytearray(open(SRC, 'rb').read()); L = struct.unpack('<I', b[12:16])[0]; off = 20 + L + 8
    for key, arr in (('POSITION', P), ('NORMAL', N)):
        a = j['accessors'][prim['attributes'][key]]; bv = j['bufferViews'][a['bufferView']]; o = off + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        data = arr.astype(np.float32).tobytes(); b[o:o + len(data)] = data
        a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
    js = json.dumps(j).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
    out = b[:12] + struct.pack('<I', len(js)) + b'JSON' + js + b[20 + L:]
    out[8:12] = struct.pack('<I', len(out)); open(path, 'wb').write(out)
write('controle_cheval_warp.glb', W, Nw)
