"""Small reader and writer for the GLB files of this database: plain arrays in, plain arrays out."""
import json, struct
import numpy as np
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)
def quat(q):
    x, y, z, w = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def local(n):
    l = np.eye(4)
    if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
    l[:3, :3] = quat(n.get('rotation', [0, 0, 0, 1])) * np.array(n.get('scale', [1, 1, 1])); l[:3, 3] = n.get('translation', [0, 0, 0]); return l
class Glb:
    def __init__(s, path):
        f = open(path, 'rb').read(); n = struct.unpack('<I', f[12:16])[0]; s.j = json.loads(f[20:20 + n]); s.bin = f[28 + n:]; J = s.j; s.nodes = J['nodes']; s.world = [None] * len(s.nodes); s.parent = [None] * len(s.nodes)
        def walk(i, m, p):
            s.world[i] = m @ local(s.nodes[i]); s.parent[i] = p; [walk(c, s.world[i], i) for c in s.nodes[i].get('children', [])]
        for i in J['scenes'][J.get('scene', 0)]['nodes']: walk(i, np.eye(4), None)
    def acc(s, i):
        a = s.j['accessors'][i]; v = s.j['bufferViews'][a['bufferView']]; t = CT[a['componentType']]; k = NC[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride')
        if st and st != k * t().nbytes: b = np.frombuffer(s.bin, np.uint8, st * (a['count'] - 1) + k * t().nbytes, o); return np.stack([np.frombuffer(b[q * st:q * st + k * t().nbytes].tobytes(), t) for q in range(a['count'])])
        x = np.frombuffer(s.bin, t, a['count'] * k, o).reshape(a['count'], k); return x[:, 0] if k == 1 else x
    def image(s, i): v = s.j['bufferViews'][s.j['images'][i]['bufferView']]; o = v.get('byteOffset', 0); return s.bin[o:o + v['byteLength']]
    def prim(s, mesh, p):
        q = s.j['meshes'][mesh]['primitives'][p]; return {**{k: s.acc(v) for k, v in q['attributes'].items()}, 'f': s.acc(q['indices']).reshape(-1, 3).astype(np.int64)}
class Out:
    """collects arrays, images, materials and nodes and writes one GLB"""
    def __init__(s, copyright): s.blob = bytearray(); s.J = dict(asset=dict(version='2.0', generator='animals_database/cinematic/build', copyright=copyright), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], skins=[], materials=[], textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)], accessors=[], bufferViews=[]); s.ext = set()
    def view(s, b, target=None):
        while len(s.blob) % 4: s.blob.append(0)
        s.J['bufferViews'].append(dict(buffer=0, byteOffset=len(s.blob), byteLength=len(b), **({'target': target} if target else {}))); s.blob.extend(b); return len(s.J['bufferViews']) - 1
    def acc(s, x, typ, norm=False, mm=False, target=34962):
        x = np.ascontiguousarray(x); ct = {v: k for k, v in CT.items()}[x.dtype.type]; a = dict(bufferView=s.view(x.tobytes(), target), componentType=ct, count=len(x), type='VEC3' if typ == 'N3' else typ)
        if typ == 'N3': s.J['bufferViews'][-1]['byteStride'] = 4; s.ext.add('KHR_mesh_quantization')
        if norm: a['normalized'] = True
        if mm: a['min'], a['max'] = np.atleast_1d(x.min(0)).tolist(), np.atleast_1d(x.max(0)).tolist()
        s.J['accessors'].append(a); return len(s.J['accessors']) - 1
    def texture(s, data, mime='image/jpeg', name=''): s.J['images'].append(dict(bufferView=s.view(data), mimeType=mime, name=name)); s.J['textures'].append(dict(source=len(s.J['images']) - 1, sampler=0)); return len(s.J['textures']) - 1
    def material(s, **m): s.ext |= set(m.get('extensions', {})); s.J['materials'].append(m); return len(s.J['materials']) - 1
    def prim(s, v, n, f, W, mat, uv=None, col=None, morph=None):
        """W: (joint indices, weights) 4 per point, or one joint for all"""
        fl = lambda x: np.asarray(x, np.float32); v = fl(v); jn, w = W if isinstance(W, tuple) else (np.tile([W, 0, 0, 0], (len(v), 1)), np.tile([1., 0, 0, 0], (len(v), 1)))
        q = np.floor(w * 255 + .5); q[:, 0] += 255 - q.sum(1); jn = np.where(q > 0, jn, 0)
        n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); at = dict(POSITION=s.acc(v, 'VEC3', mm=True), NORMAL=s.acc(np.c_[np.round(n * 127), np.zeros(len(n))].astype(np.int8), 'N3', norm=True), JOINTS_0=s.acc(jn.astype(np.uint8), 'VEC4'), WEIGHTS_0=s.acc(q.astype(np.uint8), 'VEC4', norm=True))
        if uv is not None: at['TEXCOORD_0'] = s.acc(fl(uv), 'VEC2')
        if col is not None: c = np.clip(col, 0, 1); at['COLOR_0'] = s.acc(np.c_[np.round(c * 255), np.full(len(c), 255)].astype(np.uint8), 'VEC4', norm=True)
        i = f.ravel(); i = i.astype(np.uint16 if len(v) < 65535 else np.uint32); return dict(attributes=at, indices=s.acc(i, 'SCALAR', target=34963), material=mat)
    def write(s, path):
        while len(s.blob) % 4: s.blob.append(0)
        s.J['buffers'] = [dict(byteLength=len(s.blob))]
        if s.ext: s.J['extensionsUsed'] = sorted(s.ext); s.J['extensionsRequired'] = ['KHR_mesh_quantization']
        j = json.dumps({k: v for k, v in s.J.items() if v != []}, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(s.blob)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(s.blob), 0x004E4942) + bytes(s.blob))
