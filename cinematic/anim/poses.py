"""Poses are plain sets of wishes. They can be mixed and added, so every action can flow into every other."""
import copy
from body import *
sys.path.insert(0, os.path.dirname(C)); from pose import curve
def mix(a, b, u):
    o = {}
    for k in {**a, **b}:
        x, y = a.get(k), b.get(k)
        if isinstance(x, dict) or isinstance(y, dict): o[k] = mix(x or {}, y or {}, u)
        elif k in ('ratio',): o[k] = x if x is not None else y
        else: d = HANG if k == 'trunk' else 0. * np.asarray(y if x is None else x, float); x = d if x is None else x; y = d if y is None else y; q = np.asarray(x, float) * (1 - u) + np.asarray(y, float) * u; o[k] = q if q.ndim else float(q)
    return o
def plus(a, b, k=1.):
    o = dict(a)
    for n, y in b.items():
        x = a.get(n)
        if isinstance(y, dict): o[n] = plus(x or {}, y, k)
        else: d = np.asarray(HANG) if n == 'trunk' and x is None else 0.; q = np.asarray(x if x is not None else d, float) + np.asarray(y, float) * k; o[n] = q if q.ndim else float(q)
    return o
def still(sk, p): return Move(sk, .2, False, lambda t: p, 60)
def mouth(sk, p, h, parts=dict(neck=1.), lo=-1.2, hi=2.4, ahead=None):
    """bends the neck until the mouth is at height h (1 = body bone)"""
    for _ in range(16):
        k = (lo + hi) / 2; q = dict(p); [q.__setitem__(b, list(np.asarray(p.get(b, [0, 0, 0]), float) + [k * w, 0, 0])) for b, w in parts.items()]; m = still(sk, q); m.bones(); D, P = sk.fk(m.R, m.v('move'), m.sh); y = (P['head'][0] + D['head'][0] @ (sk.tip - sk.rest['head']))[1] / sk.high
        if y > h: lo = k
        else: hi = k
    return q
def settle(sk, p, k, joint, height, zs, key=None, vals=(0.,)):
    """looks for the place of foot k where its elbow or hock lies at this height"""
    best = None
    for z in zs:
        for v in vals:
            q = copy.deepcopy(p); f = q.setdefault(k, {}); f['pos'] = [f.get('pos', [0, 0, 0])[0], f.get('pos', [0, 0, 0])[1], z]
            if key: f[key] = v
            m = still(sk, q); m.bones(); m.face(); m.legs(); D, P = sk.fk(m.R, m.v('move'), m.sh); e = abs(P[f'{k[:-2]}_{joint}_{k[-1]}'][0, 1] / sk.high - height) + 3 * m.miss[k][0] + .004 * abs(z - zs[0])
            if best is None or e < best[0]: best = (e, q)
    return best[1]
def both(fb, **k): return {f'{fb}_{s}': {a: ([g * v[0], v[1], v[2]] if a == 'pos' else g * v if a in ('yaw', 'splay', 'lean') else v) for a, v in k.items()} for s, g in (('l', 1), ('r', -1))}
def seq(keys, period=None):
    """keys: [(time, pose)] -> pose at any time; eases in and out of every pose"""
    T = [k for k, _ in keys]; w = curve(list(zip(T, range(len(T)))), None)
    def f(t): i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 2)); u = np.clip((t - T[i]) / (T[i + 1] - T[i]), 0, 1); return mix(keys[i][1], keys[i + 1][1], float(u ** 3 * (10 + u * (-15 + 6 * u))))
    return f
def hop(t, a, b, h): u = (t - a) / (b - a); return h * math.sin(math.pi * u) ** 1.4 if 0 < u < 1 else 0.
def wave(t, sec, n=1, off=0.): return math.sin(TAU * (n * t / sec - off))
def pulse(t, *when, w=.11):
    """eyelids: quick down, slower up"""
    r = 0.
    for c in when:
        d = t - c; r = max(r, (1 - step(-d, 0, .07)) if d < 0 else 1 - step(d, .03, w + .09)) if -.07 < d < w + .12 else r
    return float(r)
def breath(t, sec, n, k=1.): return dict(breath=k * wave(t, sec, n), belly=[.012 * k * wave(t, sec, n), 0, 0])
def make(sk):
    """the basic poses of an animal: stand, low, sit, lie, curl, graze, bow"""
    a = sk.id; P = {}; cat = a in ('lion', 'tiger', 'fox')
    if cat:
        neck0 = dict(lion=.06, tiger=.12, fox=.02)[a]; P['stand'] = dict(move=[0, dict(lion=-.004, tiger=-.012, fox=.0)[a], 0], neck=[neck0, 0, 0], head=[-neck0 * .7, 0, 0], tail_base=[.04, 0, 0], **both('front', pos=[-.015, 0, 0]), **both('back', pos=[-.015, 0, 0], bias=-.05))
        d = dict(lion=(-.515, .115), tiger=(-.50, .115), fox=(-.40, .20))[a]; L = dict(move=[0, d[0], 0], body=[.02, 0, 0], bend=[-.07, 0, 0], neck=[-.02, 0, 0], head=[0, 0, 0], **both('front', pos=[.0, .012, .5], fold=.30), **both('back', pos=[.10 if a != 'fox' else .03, .012, .30], bias=.3, splay=.28, yaw=.18), tail_base=[.30, .25, 0], tail_curl=[.25, .45, 0])
        for s in 'lr': L = settle(sk, L, f'front_{s}', 'elbow', d[1], np.arange(.75, .35, -.02)); L = settle(sk, L, f'back_{s}', 'hock', .085 if a != 'fox' else .12, np.arange(.20, .50, .02), 'bias', np.arange(-.3, 1.0, .1))
        P['lie'] = L; h = dict(lion=(-.47, -.62), tiger=(-.46, -.62), fox=(-.36, -.55))[a]; fz = dict(lion=-.40, tiger=-.40, fox=-.34)[a]
        S = dict(move=[0, h[0], 0], body=[h[1], 0, 0], bend=[.16, 0, 0], neck=[.0, 0, 0], head=[.02, 0, 0], tail_base=[.95, .25, 0], tail_curl=[-.28, .5, 0], **both('front', pos=[-.03, 0, fz], scap=0.), **both('back', pos=[.05, .0, .22], bias=.3, splay=.16, yaw=.12))
        lo, hi = -1.0, 0.  # as upright as straight forelegs allow, paws under the shoulders
        for _ in range(14):
            k = (lo + hi) / 2; S['body'] = [k, 0, 0]; m = still(sk, S); m.bones(); D, Q = sk.fk(m.R, m.v('move'), m.sh); q = Q['front_leg_l'][0] - sk.rest['front_leg_l']
            if q[1] > dict(lion=.03, tiger=.03, fox=.02)[a] * sk.high: lo = k
            else: hi = k
        for f in ('front_l', 'front_r'): S[f]['pos'] = [S[f]['pos'][0], 0, q[2] / sk.high + .02]
        for s in 'lr': S = settle(sk, S, f'back_{s}', 'hock', .085 if a != 'fox' else .12, np.arange(.12, .44, .02), 'bias', np.arange(-.3, 1.1, .1))
        P['sit'] = S; P['low'] = plus(P['stand'], dict(move=[0, -.20, 0], neck=[.35, 0, 0], head=[-.35, 0, 0], bend=[.05, 0, 0])); P['eat'] = mouth(sk, plus(P['stand'], dict(move=[0, -.13, -.03], body=[.10, 0, 0], bend=[.22, 0, 0], head=[-.35, 0, 0], neck=[.5, 0, 0], **both('front', pos=[.05, 0, .07]))), .055)
        P['bow'] = mix(P['stand'], dict(move=[0, .00, -.16], body=[.42, 0, 0], bend=[-.12, 0, 0], neck=[-.34, 0, 0], head=[.10, 0, 0], tail_base=[1.0, 0, 0], tail_curl=[.15, 0, 0], **both('front', pos=[.02, .01, .36], fold=.28), **both('back', pos=[0, 0, -.04], bias=-.2)), 1)
        for s in 'lr': P['bow'] = settle(sk, P['bow'], f'front_{s}', 'elbow', d[1] + .03, np.arange(.60, .25, -.02))
    if a in ('bear', 'zebra', 'sheep', 'cow', 'goat'): from poses2 import make2; return make2(sk, P)
    if a == 'horse':
        P['stand'] = dict(neck=[.06, 0, 0], head=[-.04, 0, 0], **both('front', pos=[-.01, 0, 0], past=-.04), **both('back', pos=[-.03, 0, 0], ratio=1.), tail_base=[.0, 0, 0]); P['eat'] = mouth(sk, plus(P['stand'], dict(move=[0, -.03, .01], body=[.07, 0, 0], bend=[.10, 0, 0], neck=[1.5, 0, 0], head=[-1.15, 0, 0], front_l=dict(pos=[.01, 0, .22]), front_r=dict(pos=[-.01, 0, -.12]))), .03, lo=-.8, hi=.9)
        P['lie'] = dict(move=[0, -.60, 0], body=[0, 0, .10], bend=[.02, 0, -.04], neck=[.22, .0, 0], head=[-.10, 0, 0], front_l=dict(pos=[.02, .04, -.12], roll=0, pitch=2.3, past=1.9, fold=2.2, air=0), front_r=dict(pos=[.02, .04, -.02], pitch=2.3, past=1.9, fold=2.2), back_l=dict(pos=[.16, .05, .42], pitch=.3, past=-.2, bias=.2, splay=.35, ratio=1.), back_r=dict(pos=[-.10, .05, .36], pitch=.3, past=-.2, bias=.2, splay=-.25, ratio=1.), tail_base=[-.05, .2, 0], tail_curl=[.35, .2, 0])
    if a == 'elephant':
        P['stand'] = dict(neck=[.02, 0, 0], head=[.04, 0, 0], trunk=HANG, trunk_y=(0,) * 6, ear_y=.05, **both('back', ratio=.6)); P['lie'] = dict(move=[0, -.43, 0], body=[.02, 0, 0], bend=[-.04, 0, 0], neck=[.12, 0, 0], head=[.06, 0, 0], **both('front', pos=[.05, .03, .36], fold=.1, pitch=.1), **both('back', pos=[.06, .05, -.34], bias=-.2, pitch=1.1, splay=.06, ratio=.6), trunk=(.10, -.10, -.25, -.20, -.1, -.1), trunk_y=(0, .1, .5, .7, .7, .5), tail_base=[-.1, .15, 0], ear_y=.25)
    return P
