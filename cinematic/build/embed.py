"""python3 cinematic/build/embed.py [ids]      puts every clip into the model files as ordinary glTF animations, for Blender, Unity, AnimationMixer and others. The clips in cinematic/clips stay the source."""
import glob, json, os, struct, sys
import numpy as np
C = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [C + '/anim', C + '/build']
from glb import Glb
from scipy.spatial.transform import Rotation as Ro
def embed(a, path):
    g = Glb(path); J = g.j; m = json.load(open(f'{C}/maps/{a}.json')); nm = [n.get('name') for n in g.nodes]; J.pop('animations', None)
    ex = J['asset'].setdefault('extras', {}); n0 = ex.setdefault('plain', [J['buffers'][0]['byteLength'], len(J['accessors']), len(J['bufferViews'])]); J['accessors'], J['bufferViews'] = J['accessors'][:n0[1]], J['bufferViews'][:n0[2]]; blob = bytearray(g.bin[:n0[0]])  # clips put in before are taken out first
    hi = g.world[nm.index(m['body'])][1, 3]; J['animations'] = []
    def acc(x, typ, ct, **k):
        while len(blob) % 4: blob.append(0)
        J['bufferViews'].append(dict(buffer=0, byteOffset=len(blob), byteLength=x.nbytes)); blob.extend(x.tobytes()); J['accessors'].append(dict(bufferView=len(J['bufferViews']) - 1, componentType=ct, count=len(x), type=typ, **k)); return len(J['accessors']) - 1
    for p in sorted(glob.glob(f'{C}/clips/{a}/*.json')):
        c = json.load(open(p)); fps = 60 if c['seconds'] < 1.2 or c['action'] in ('jump', 'pounce', 'shake') else 30; n = max(2, round(c['seconds'] * fps)) + 1; T = np.linspace(0, c['seconds'], n).astype(np.float32); ti = acc(T, 'SCALAR', 5126, min=[float(T[0])], max=[float(T[-1])]); A = dict(name=c['action'], samplers=[], channels=[]); at = lambda k: np.stack([np.interp(T, [q[0] for q in k], [q[i] for q in k]) for i in (1, 2, 3)], 1)
        def put(node, out, what): A['samplers'].append(dict(input=ti, output=out, interpolation='LINEAR')); A['channels'].append(dict(sampler=len(A['samplers']) - 1, target=dict(node=node, path=what)))
        for l, k in c['bones'].items():
            if l not in m or m[l] not in nm: continue
            i = nm.index(m[l]); W = g.world[g.parent[i]][:3, :3] if g.parent[i] is not None else np.eye(3); pr = Ro.from_matrix(W / np.linalg.norm(W, axis=0)); q = (pr.inv() * Ro.from_euler('XYZ', at(k)) * pr * Ro.from_quat(g.nodes[i].get('rotation', [0, 0, 0, 1]))).as_quat(); s = np.cumprod(np.r_[1, np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1)]); put(i, acc(np.round(q * s[:, None] * 32767).astype(np.int16), 'VEC4', 5122, normalized=True), 'rotation')
        for l, k in {**c.get('shift', {}), **({'body': c['move']} if 'move' in c and not c.get('face') else {})}.items():
            if l not in m or m[l] not in nm: continue
            i = nm.index(m[l]); W = g.world[g.parent[i]][:3, :3] if g.parent[i] is not None else np.eye(3); put(i, acc((at(k) * hi @ np.linalg.inv(W).T + g.nodes[i].get('translation', [0, 0, 0])).astype(np.float32), 'VEC3', 5126), 'translation')
        J['animations'].append(A)
    while len(blob) % 4: blob.append(0)
    J['buffers'] = [dict(byteLength=len(blob))]; j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(blob)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(blob), 0x004E4942) + bytes(blob)); print(a, len(J['animations']), 'animations', round(os.path.getsize(path) / 1e6, 1), 'MB')
if __name__ == '__main__':
    for a in [q for q in sys.argv[1:]] or ('lion', 'tiger', 'elephant', 'horse', 'fox'):
        for p in (f'{C}/models/{a}.glb', f'{C}/models/lite/{a}.glb'):
            if os.path.exists(p): embed(a, p)
