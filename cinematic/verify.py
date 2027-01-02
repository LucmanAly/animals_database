"""Measures clips on the real skin, played exactly as play.js plays them (straight lines between keys). Works for the first models and the new ones.
python3 cinematic/verify.py [ANIMAL] [--json OUT]
slide: how far the touching patch of a sole creeps over the ground during one contact, in % of body height. sink: deepest point under the ground. float: how far the lowest planted foot hangs in the air.
jerk: largest jump of joint speed between two frames at 60 fps (rad/s). seam: jump of joint speed where a loop closes. stretch: share of skin edges longer than 1.8 x (or shorter than 0.4 x) rest."""
import glob, json, os, sys
import numpy as np
C = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(C); sys.path[:0] = [C + '/anim', C + '/build']
from engine import euler, mv, vec
from glb import Glb
IDS = ('lion', 'tiger', 'elephant', 'horse', 'fox', 'bear', 'zebra', 'sheep', 'cow', 'goat')
class Body:
    def __init__(s, a, ver):
        g = Glb(f'{R}/test_models/{a}.glb' if ver == 'old' else f'{C}/models/{a}.glb'); m = json.load(open(f'{R}/maps/{a}{"_rig" if a == "elephant" else ""}.json' if ver == 'old' else f'{C}/maps/{a}.json')); nm = [n.get('name') for n in g.nodes]; s.j = g.j['skins'][0]['joints']; s.ib = g.acc(g.j['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1); s.w = g.world; s.par = g.parent; s.lib = {nm.index(b): l for l, b in m.items() if b in nm}; s.ix = {l: i for i, l in s.lib.items()}; s.high = g.world[s.ix['body']][1, 3]; s.g = g
        p = g.prim(next(i for i, q in enumerate(g.j['meshes']) if len(q['primitives'][0]['attributes']) >= 5 and 'coat_fur' not in q.get('name', '') and g.j['accessors'][q['primitives'][0]['attributes']['POSITION']]['count'] > 20000), 0); s.v = p['POSITION'].astype(float); s.jw = p['JOINTS_0'].astype(int); w = p['WEIGHTS_0'].astype(float); s.ww = w / w.sum(1, keepdims=True); s.f = p['f']; s.nodes = []
        def walk(i): s.nodes.append(i); [walk(c) for c in g.nodes[i].get('children', [])]
        for i in g.j['scenes'][0]['nodes']: walk(i)
        M = np.einsum('vk,vkij->vij', s.ww, np.stack([g.world[i] for i in s.j])[s.jw] @ s.ib[s.jw]); s.v0 = mv(M[:, :3, :3], s.v) + M[:, :3, 3]; s.soles = {}; z = (s.v0[:, 2].max() + s.v0[:, 2].min()) / 2
        root = s.v0[:, 1] < .035 * s.high; fz, bz = g.world[s.ix['front_foot_l']][2, 3], g.world[s.ix['back_foot_l']][2, 3]
        for fb, c in (('front', fz), ('back', bz)):
            for sd, k in (('l', 1), ('r', -1)): q = np.where(root & (np.abs(s.v0[:, 2] - c) < .25 * s.high) & (s.v0[:, 0] * k > 0))[0]; s.soles[f'{fb}_{sd}'] = q[np.linspace(0, len(q) - 1, min(len(q), 260)).astype(int)]
        r = np.random.default_rng(0); e = np.unique(np.sort(np.vstack([s.f[:, :2], s.f[:, 1:]]), 1), axis=0); L = np.linalg.norm(s.v0[e[:, 0]] - s.v0[e[:, 1]], axis=1); e = e[L > .004 * s.high]; s.e = e[r.choice(len(e), min(5000, len(e)), False)]
    def pose(s, c, T):
        """world matrices of all nodes at times T"""
        n = len(T); at = lambda k: np.stack([np.interp(T, [q[0] for q in k], [q[i] for q in k]) for i in (1, 2, 3)], 1); G = {}
        for i in s.nodes:
            p = s.par[i]; W0 = s.w[i]; Wp = s.w[p] if p is not None else np.eye(4); l = s.lib.get(i); loc = np.linalg.inv(Wp) @ W0; M = np.tile(loc, (n, 1, 1)); pr = Wp[:3, :3] / np.linalg.norm(Wp[:3, :3], axis=0)
            if l and l in c['bones']: q = euler(at(c['bones'][l])); M[:, :3, :3] = pr.T @ q @ pr @ loc[:3, :3]
            sh = c.get('move') if l == 'body' else c.get('shift', {}).get(l) if l else None
            if sh: M[:, :3, 3] = loc[:3, 3] + at(sh) * s.high @ np.linalg.inv(Wp[:3, :3]).T
            G[i] = (G[p] if p is not None else np.eye(4)) @ M
        s.G = G; return G
    def skin(s, idx): A = np.stack([s.G[i] for i in s.j], 1) @ s.ib; J, w = s.jw[idx], s.ww[idx]; v = np.c_[s.v[idx], np.ones(len(idx))]; return np.einsum('vk,tvkij,vj->tvi', w, A[:, J], v)[..., :3]
def measure(b, c, fps=240):
    T = np.arange(0, c['seconds'], 1 / fps); H = b.high; b.pose(c, T); V = c.get('stride', 0) * H / c['seconds']; o = {}; sl, sk, fl = [], [], []; low = []
    for k, ix in b.soles.items():
        p = b.skin(ix); y = p[..., 1]; m = y.min(1); low.append(m); on = m < .010 * H; sk.append(-m.min()); p = p.copy(); p[..., 2] += V * T[:, None]
        if c.get('travel'):
            q = np.array(c['travel']); tx, tz, ty = (np.interp(T, q[:, 0], q[:, i])[:, None] for i in (1, 2, 3)); x, z = p[..., 0].copy(), p[..., 2].copy(); p[..., 0] = np.cos(ty) * x + np.sin(ty) * z + tx * H; p[..., 2] = -np.sin(ty) * x + np.cos(ty) * z + tz * H
        patch = y < (m[:, None] + .006 * H); d = np.diff(p, axis=0)[..., [0, 2]]; both = patch[1:] & patch[:-1]; u = (d * both[..., None]).sum(1) / np.maximum(both.sum(1), 1)[:, None]; g = on[1:] & on[:-1] & both.any(1); i = 0
        while i < len(g):
            if g[i]:
                j = i
                while j < len(g) and g[j]: j += 1
                if j - i > .05 * fps: a, z = i + int((j - i) * .06), j - int((j - i) * .06); q = np.cumsum(u[a:z], 0); sl.append(float(np.linalg.norm(q[:, None] - q[None, ::max(1, len(q) // 40)], axis=2).max())) if z > a else None
                i = j
            else: i += 1
    low = np.min(low, 0); o['slide'] = 100 * max(sl or [0]) / H; o['slide_mean'] = 100 * float(np.mean(sl or [0])) / H; o['sink'] = 100 * max(sk) / H; o['air'] = float((low > .02 * H).mean() * 100)
    T = np.arange(0, c['seconds'] + 1e-6, 1 / 60); w = []
    for l, k in c['bones'].items(): e = euler(np.stack([np.interp(T, [q[0] for q in k], [q[i] for q in k]) for i in (1, 2, 3)], 1)); w.append(vec(np.swapaxes(e[:-1], 1, 2) @ e[1:]) * 60)
    names = list(c['bones']); w = np.stack(w, 1); dj = np.linalg.norm(np.diff(w, axis=0), axis=2); o['jerk'] = float(dj.max()); o['_at'] = f'{names[dj.max(0).argmax()]}@{dj.max(1).argmax() / 60 / c["seconds"]:.2f}'; o['seam'] = float(np.linalg.norm(w[0] - w[-1], axis=1).max()) if c['loop'] else None
    b.pose(c, np.linspace(0, c['seconds'], 12, endpoint=False)); A, B = b.skin(b.e[:, 0]), b.skin(b.e[:, 1]); q = np.linalg.norm(A - B, axis=2) / np.linalg.norm(b.v0[b.e[:, 0]] - b.v0[b.e[:, 1]], axis=1); o['stretch'] = float(100 * ((q > 1.8) | (q < .4)).mean(1).max()); return {k: v if v is None or isinstance(v, str) else round(v, 3) for k, v in o.items()}
if __name__ == '__main__':
    out = {}; pick = [x for x in sys.argv[1:] if x in IDS] or IDS
    for a in pick:
        for ver in ('old', 'new') if '--new' not in sys.argv else ('new',):
            if ver == 'new' and not os.path.exists(f'{C}/models/{a}.glb'): continue
            b = Body(a, ver)
            for p in sorted(glob.glob(f'{R}/animals/{a}/*.json' if ver == 'old' else f'{C}/clips/{a}/*.json')): n = os.path.basename(p)[:-5]; m = measure(b, json.load(open(p))); out[f'{a}/{ver}/{n}'] = m; print(f'{a:9}{ver:4}{n:14}', ' '.join(f'{k} {v if v is not None else "-":>7}' for k, v in m.items()))
    if '--json' in sys.argv: json.dump(out, open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)
