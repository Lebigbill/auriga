import json, struct, numpy as np
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def load(path):
    b = open(path, 'rb').read(); L = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + L])
    off = 20 + L; BL = struct.unpack('<I', b[off:off + 4])[0]; bin_ = b[off + 8: off + 8 + BL]
    def acc(i):
        a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]; dt = CT[a['componentType']]; n = NC[a['type']]
        o = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride')
        cnt = a['count']; isz = np.dtype(dt).itemsize * n
        if st and st != isz:
            raw = np.frombuffer(bin_, np.uint8, count=st * (cnt - 1) + isz, offset=o)
            arr = np.lib.stride_tricks.as_strided(raw, (cnt, isz), (st, 1)).copy().view(dt).reshape(cnt, n)
        else:
            arr = np.frombuffer(bin_, dt, count=cnt * n, offset=o).reshape(cnt, n)
        if a.get('normalized'): arr = arr.astype(np.float32) / np.iinfo(dt).max
        return arr.copy()
    def img(i):
        im = j['images'][i]; bv = j['bufferViews'][im['bufferView']]; o = bv.get('byteOffset', 0)
        return bin_[o:o + bv['byteLength']], im.get('mimeType')
    return j, acc, img
