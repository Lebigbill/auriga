# écrit t/m/aurige_pose.glb : le GLB Meshy avec les positions et normales de drv_posed.npz (contrôle visuel)
import json, struct, numpy as np, glb
SRC='sources/aurige_rig.glb'
j, acc, img = glb.load(SRC); prim = j['meshes'][0]['primitives'][0]
d=np.load('drv_posed.npz'); P=d['P']; N=d['N']
b = bytearray(open(SRC, 'rb').read()); L = struct.unpack('<I', b[12:16])[0]; off = 20 + L + 8
for key, arr in (('POSITION', P), ('NORMAL', N)):
    a = j['accessors'][prim['attributes'][key]]; bv = j['bufferViews'][a['bufferView']]; o = off + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    data = arr.astype(np.float32); b[o:o + data.nbytes] = data.tobytes()
    a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
js = json.dumps(j).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
out = b[:12] + struct.pack('<I', len(js)) + b'JSON' + js + b[20 + L:]
out[8:12] = struct.pack('<I', len(out)); open('controle_aurige_pose.glb', 'wb').write(out)
