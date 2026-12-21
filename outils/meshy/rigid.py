import json, numpy as np, glb
from PIL import Image, ImageDraw
j, acc, img = glb.load('sources/cheval.glb')
p = j['meshes'][0]['primitives'][0]; P = acc(p['attributes']['POSITION']).astype(np.float64)
pr = json.load(open('horse_proc.json')); Q = np.array(pr['pos']['data']).reshape(-1, 3)
def withers(X):
    y0 = X[:,1].min(); 
    hoof = X[X[:,1] < y0 + 0.03*(X[:,1].max()-y0)]; zf = hoof[hoof[:,2] > hoof[:,2].mean()][:,2].mean(); zh = hoof[hoof[:,2] < hoof[:,2].mean()][:,2].mean()
    # dos : point haut du tronc entre les sabots (hors encolure)
    s = X[(X[:,2] > zh) & (X[:,2] < zf)]
    return y0, zf, zh, s[:,1].max()
y0, zf, zh, wy = withers(P); qy0, qzf, qzh, qwy = withers(Q)
print('meshy', y0, zf, zh, wy, 'proc', qy0, qzf, qzh, qwy)
s = (qwy - qy0) / (wy - y0); s2 = (qzf - qzh) / (zf - zh); print('scale by height', s, 'by hoof spacing', s2)
S = (s + s2) / 2
R = (P - [0, y0, (zf + zh) / 2]) * S + [0, qy0, (qzf + qzh) / 2]
np.save('meshy_rigid.npy', R); print('scale used', S)
def draw(name, sets, axes=(2,1), rng=((-1.3,1.7),(-0.1,2.4)), W=900):
    H = int(W * (rng[1][1]-rng[1][0]) / (rng[0][1]-rng[0][0])); im = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(im)
    for X, col in sets:
        u = ((X[:,axes[0]] - rng[0][0]) / (rng[0][1]-rng[0][0]) * W).astype(int); v = (H - (X[:,axes[1]] - rng[1][0]) / (rng[1][1]-rng[1][0]) * H).astype(int)
        for a, b in zip(u[::2], v[::2]): d.point((a, b), fill=col)
    im.save(name)
draw('ov_side.png', [(Q, (40,120,255)), (R, (230,60,30))])
draw('ov_front.png', [(Q, (40,120,255)), (R, (230,60,30))], axes=(0,1), rng=((-0.7,0.7),(-0.1,2.4)), W=420)
