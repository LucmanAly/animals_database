"""Basic poses of group 2. Hoofed animals lie on the breastbone with the fore feet folded under and both hind feet to one side; the bear sits and lies like a big dog."""
from poses import *
def belly(sk, p, want=-.012):
    """lowers a lying animal until the skin of its trunk rests on the ground"""
    v, J, w, lib = sk.skin; tr = ('body', 'loin', 'chest', 'withers', 'belly', 'rib_l', 'rib_r', 'dewlap', 'neck', 'scapula_l', 'scapula_r', 'skirt_l', 'skirt_r', 'ruff'); m0 = np.zeros(len(v)); [np.add(m0, np.where(np.isin(J[:, q], [i for i, b in enumerate(lib) if b in tr]), w[:, q], 0), out=m0) for q in range(4)]; ix = np.where(m0 > .6)[0]; ix = ix[::max(1, len(ix) // 4000)]; sk.sole['_trunk'] = ix
    for _ in range(3): m = still(sk, p); m.bones(); D, Q = sk.fk(m.R, m.v('move'), m.sh); y = sk.lowest(D, Q, '_trunk')[0] / sk.high; p['move'] = [p['move'][0], p['move'][1] - y + want, p['move'][2]]
    del sk.sole['_trunk']; return p
def make2(sk, P):
    a = sk.id
    if a == 'bear':
        P['stand'] = dict(move=[0, -.004, 0], neck=[.05, 0, 0], head=[-.02, 0, 0], **both('front', pos=[-.005, 0, .0], yaw=-.10), **both('back', pos=[-.01, 0, 0], bias=-.03))
        L = dict(move=[0, -.47, 0], body=[.0, 0, 0], bend=[-.05, 0, 0], neck=[-.10, 0, 0], head=[.05, 0, 0], **both('front', pos=[.03, .0, .42], fold=.30, yaw=-.10), **both('back', pos=[.10, .0, .30], bias=.25, splay=.30, yaw=.22))
        L = belly(sk, L, -.045)
        for s in 'lr': L = settle(sk, L, f'front_{s}', 'elbow', .16, np.arange(.60, .25, -.02)); L = settle(sk, L, f'back_{s}', 'hock', .15, np.arange(.14, .46, .02), 'bias', np.arange(-.3, .9, .1))
        P['lie'] = L
        S = dict(move=[0, -.44, -.02], body=[-.72, 0, 0], bend=[.20, 0, 0], neck=[-.22, 0, 0], head=[.16, 0, 0], **both('front', pos=[-.02, 0, -.28], scap=0., yaw=-.1), **both('back', pos=[.08, .0, .30], bias=.2, splay=.28, yaw=.30)); lo, hi = -1.1, 0.
        for _ in range(14):
            k = (lo + hi) / 2; S['body'] = [k, 0, 0]; m = still(sk, S); m.bones(); D, Q = sk.fk(m.R, m.v('move'), m.sh); q = Q['front_leg_l'][0] - sk.rest['front_leg_l']
            if q[1] > .02 * sk.high: lo = k
            else: hi = k
        for f in ('front_l', 'front_r'): S[f]['pos'] = [S[f]['pos'][0], 0, q[2] / sk.high + .03]
        for s in 'lr': S = settle(sk, S, f'back_{s}', 'hock', .15, np.arange(.14, .50, .02), 'bias', np.arange(-.3, .9, .1))
        P['sit'] = S; P['low'] = plus(P['stand'], dict(move=[0, -.14, 0], neck=[.25, 0, 0], head=[-.2, 0, 0], bend=[.05, 0, 0])); P['eat'] = mouth(sk, plus(P['stand'], dict(move=[0, -.08, -.02], body=[.10, 0, 0], bend=[.16, 0, 0], head=[-.45, 0, 0], neck=[.5, 0, 0], **both('front', pos=[.05, 0, .06]))), .05)
        P['bow'] = mix(P['stand'], dict(move=[0, -.04, -.14], body=[.34, 0, 0], bend=[-.10, 0, 0], neck=[-.24, 0, 0], head=[.05, 0, 0], **both('front', pos=[.03, .0, .30], fold=.28, yaw=-.1), **both('back', pos=[.02, 0, -.02], bias=-.1)), 1)
        for s in 'lr': P['bow'] = settle(sk, P['bow'], f'front_{s}', 'elbow', .20, np.arange(.52, .20, -.02))
        return P
    g = dict(zebra=dict(neck=.0, drop=-.600, graze=(1.35, -.95), step=(.20, -.12)), cow=dict(neck=.06, drop=-.500, graze=(1.1, -.55), step=(.20, -.14)), sheep=dict(neck=.0, drop=-.440, graze=(1.3, -.75), step=(.13, -.08)), goat=dict(neck=-.02, drop=-.415, graze=(.95, -.30), step=(.15, -.09)))[a]
    P['stand'] = dict(neck=[g['neck'], 0, 0], head=[-g['neck'] * .6, 0, 0], **both('front', pos=[-.01, 0, 0], past=-.04), **both('back', pos=[-.02, 0, 0], ratio=1.), tail_base=[.0, 0, 0])
    P['eat'] = mouth(sk, plus(P['stand'], dict(move=[0, -.03, .01], body=[.07, 0, 0], bend=[.12, 0, 0], neck=[g['graze'][0], 0, 0], head=[g['graze'][1], 0, 0], front_l=dict(pos=[.01, 0, g['step'][0]]), front_r=dict(pos=[-.01, 0, g['step'][1]]))), .03, lo=-1.0, hi=1.2 if a != 'goat' else .75)
    k = dict(zebra=1., cow=.92, sheep=.72, goat=.74)[a]
    L = dict(move=[0, g['drop'], 0], body=[-.045, 0, .08], bend=[.02, 0, -.03], neck=[.10 if a != 'zebra' else .16, 0, 0], head=[-.06, 0, 0], front_l=dict(pos=[.02, .035, -.06 * k], pitch=2.2, past=1.7, fold=2.2), front_r=dict(pos=[.02, .035, .02 * k], pitch=2.2, past=1.7, fold=2.2), back_l=dict(pos=[.15 * k, .04, .40 * k], pitch=.3, past=-.2, bias=.2, splay=.35, ratio=1.), back_r=dict(pos=[-.10 * k, .04, .34 * k], pitch=.3, past=-.2, bias=.2, splay=-.25, ratio=1.), tail_base=[-.05, .2, 0], tail_curl=[.25, .2, 0])
    L = belly(sk, L, dict(zebra=-.012, cow=-.060, sheep=-.095, goat=-.050)[a])
    for s, sg in (('l', 1), ('r', -1)): L = settle(sk, L, f'back_{s}', 'hock', .075 if a != 'zebra' else .07, np.arange(.30 * k, .62 * k, .02), 'bias', np.arange(-.5, .9, .1)); L = settle(sk, L, f'front_{s}', 'knee', .075, np.arange(-.02 * k, -.30 * k, -.02))
    P['lie'] = L
    # kneeling: on both wrists, hindquarters still up. Cows, sheep and goats go down and get up through it
    P['kneel'] = dict(move=[0, -.12, .02], body=[.32 if a == 'cow' else .36, 0, 0], bend=[.06, 0, 0], neck=[.10, 0, 0], head=[-.22, 0, 0], front_l=dict(pos=[.01, .035, -.20 * k], pitch=1.6, past=.9, fold=1.9), front_r=dict(pos=[-.01, .035, -.14 * k], pitch=1.6, past=.9, fold=1.9), **both('back', pos=[.01, 0, .06], ratio=1.))
    P['low'] = plus(P['stand'], dict(move=[0, -.08, -.02], neck=[.2, 0, 0], head=[-.1, 0, 0]))
    return P
