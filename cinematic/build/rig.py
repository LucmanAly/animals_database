"""Takes a shipped model, adds the joints it was missing and gives it new skin weights."""
import io, json, os
import numpy as np
from glb import Glb
from species import S, MOUTH
from weights import heat, spread, weld, step, dist
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LEGS = {'front': ('leg', 'elbow', 'knee', 'foot'), 'back': ('leg', 'knee', 'hock', 'foot')}
def both(d):
    o = {}
    for k, v in d.items():
        if k.endswith('_'):
            for s, g in (('l', 1), ('r', -1)): o[k + s] = (v[0] + s if v[0].endswith('_') else v[0], np.array(v[1], float) * [g, 1, 1])
        else: o[k] = (v[0], np.array(v[1], float))
    return o
def skeleton(a):
    """name -> (parent, place), parents first; also the old weights and mesh"""
    g = Glb(f'{R}/test_models/{a}.glb'); J = {}; jn = [g.nodes[i]['name'] for i in g.j['skins'][0]['joints']]
    for i in g.j['skins'][0]['joints']: p = g.parent[i]; J[g.nodes[i]['name']] = (g.nodes[p]['name'] if p is not None and p in g.j['skins'][0]['joints'] else None, g.world[i][:3, 3].copy())
    J.pop('lid_l'), J.pop('lid_r'); add = both(S[a]['add']); J.update(add); re = lambda b, p: J.__setitem__(b, (p, J[b][1]))
    re('chest', 'loin'); re('neck', 'withers'); [re('front_leg_' + s, 'scapula_' + s) for s in 'lr']
    o = {}
    def put(b):
        if b in o: return
        if J[b][0]: put(J[b][0])
        o[b] = J[b]
    for b in J: put(b)
    return g, o, jn
def segments(a, J):
    c = S[a]; P = {k: v[1] for k, v in J.items()}; kids = lambda b: [k for k in J if J[k][0] == b]; G = {}; t, n, hd, tl = c['trunk'], c['neck'], c['head'], c['tail']
    G['body'] = [(P['body'] + [0, .03 * c['size'], -.12 * c['size']], (P['body'] + P['loin']) / 2, t)]; G['loin'] = [((P['body'] + P['loin']) / 2, (P['loin'] + P['chest']) / 2, t)]; G['chest'] = [((P['loin'] + P['chest']) / 2, (P['chest'] + P['withers']) / 2, t)]
    G['withers'] = [((P['chest'] + P['withers']) / 2, P['neck'], t), (P['withers'] - [0, .25 * c['size'], -.1 * c['size']], P['neck'] - [0, .25 * c['size'], -.12 * c['size']], t * .8)]
    G['neck'] = [(P['neck'], P['neck_2'], n)]; G['neck_2'] = [(P['neck_2'], P['head'], n)]; m = MOUTH[a]['pts'][1]; G['head'] = [(P['head'], np.array([0, m[1] + .06 * c['size'], m[0]]), hd)]
    for s, k in (('l', 1), ('r', -1)):
        e = g2 = None; G['ear_' + s] = None; G['scapula_' + s] = [(P['scapula_' + s], P['front_leg_' + s], c['limb'][0])]
        for fb, q in LEGS.items():
            for i, x in enumerate(q):
                b = f'{fb}_{x}_{s}'; d = f'{fb}_{q[i + 1]}_{s}' if i < 3 else f'{fb}_toe_{s}'; G[b] = [(P[b], P[d] if d in P else P[b] + [0, -.02 * c['size'], .07 * c['size']], c['limb'][i])]
            if f'{fb}_toe_{s}' in P: b = f'{fb}_toe_{s}'; G[b] = [(P[b], P[b] + [0, -.05, .04], c['limb'][3])]
    tb = [b for b in J if b.startswith('tail')]
    for i, b in enumerate(tb): G[b] = [(P[b], P[tb[i + 1]] if i + 1 < len(tb) else np.array(c['end'], float), tl)]
    for b, q in c['seg'].items():
        for s, k in ((('l', 1), ('r', -1)) if b.endswith('_') else (('', 1),)): G[b + s] = [(np.array(x) * [k, 1, 1], np.array(y) * [k, 1, 1], r) for x, y, r in q]
    return G
EAR = dict(lion=((.17, 1.47, 1.11), (.215, 1.56, 1.12), .035), tiger=((.115, 1.15, .885), (.16, 1.23, .895), .03), horse=((.065, 1.95, .86), (.08, 2.10, .86), .03), fox=((.10, .90, .585), (.115, .98, .60), .022),
  bear=((.175, 1.045, .78), (.235, 1.10, .79), .05), zebra=((.085, 1.52, .86), (.145, 1.69, .94), .03), sheep=((.085, .865, .445), (.205, .866, .40), .024), cow=((.135, 1.29, .93), (.33, 1.30, .93), .05), goat=((.088, .985, .45), (.215, 1.0, .435), .022))
def rigged(a, v, f, J, res=120):
    c = S[a]; G = segments(a, J); only = {}
    for s, k in (('l', 1), ('r', -1)):
        p, q, r = EAR[a]; p, q = np.array(p) * [k, 1, 1], np.array(q) * [k, 1, 1]; G['ear_' + s] = [(p + (q - p) * .25, q, r)]; only['ear_' + s] = (lambda p, q, r: lambda P: step((P - p) @ (q - p) / ((q - p) @ (q - p)), -.15, .15) * step(-dist(P, p, q + (q - p)), -2.6 * r, -1.9 * r))(p, q, r)
    if a in ('bear', 'zebra', 'sheep', 'cow', 'goat'):  # the tail is only what lies close to its own line
        tb = [b for b in G if b.startswith('tail')]; near = lambda P: np.min([dist(P, np.array(p, float), np.array(q, float)) / r for b in tb for p, q, r in G[b]], 0)
        for b in tb: only[b] = lambda P: step(-near(P), -2.6, -1.5)
        if 'rigid' in c:  # horns: hard, part of the skull
            for b in G:
                if b != 'head' and G[b]: f0 = only.get(b); only[b] = lambda P, f0=f0: (f0(P) if f0 else 1.) * step(-P[:, 1], -c['rigid'] - .01, -c['rigid'] + .01)
    if a == 'horse':  # the tail hangs close to the rump, and the mane on the neck
        for b in G:
            if b.startswith('tail'): only[b] = lambda P: np.maximum(step(-P[:, 2], .68, .76), step(P[:, 1], 1.36, 1.44) * step(-P[:, 2], .60, .70))
            elif b.startswith(('back', 'body')): only[b] = lambda P: 1 - step(-P[:, 2], .80, .86)
    names = [b for b in J if G.get(b)]; W = heat(v, f, {b: G[b] for b in names}, v[:, 1].max(), res, 1.0, only)
    if a in ('bear', 'zebra', 'sheep', 'cow', 'goat'):  # warmth of the tail that crept into the thighs goes back to them
        t = [i for i, b in enumerate(names) if b.startswith('tail')]; W[:, t] *= step(-near(v), -3.0, -1.9)[:, None]; W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    return W, names
