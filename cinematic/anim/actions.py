"""python3 cinematic/anim/actions.py [ANIMAL] [ACTION]: everything that is not a steady gait. Writes cinematic/clips/<id>/<action>.json and the faces in cinematic/clips/<id>/face_*.json"""
import sys
from plan import *
import locomotion, runs, gaits2
from locomotion import CLIPS, LAT, W, PAR
MOVES = {}; HEEL = dict(lion=.8, tiger=.8, fox=.8, horse=.65, elephant=.5)
def act(a, name, sec, loop=False, **extra):
    def deco(f):
        for x in (a if isinstance(a, tuple) else (a,)): MOVES[x, name] = (sec[x] if isinstance(sec, dict) else sec, loop, f, extra)
        return f
    return deco
HOOF = ('horse', 'zebra', 'sheep', 'cow', 'goat'); CAT = ('lion', 'tiger', 'fox'); BIG = ('lion', 'tiger'); ALL = ('lion', 'tiger', 'elephant', 'horse', 'fox')
def flow(keys):
    """through poses in time; a foot that has to go to another place is lifted there, one foot after the other"""
    def f(t):
        T = [k for k, _ in keys]; i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 2)); A, B = keys[i][1], keys[i + 1][1]; u = float(np.clip((t - T[i]) / (T[i + 1] - T[i]), 0, 1)); e = lambda u: u ** 3 * (10 + u * (-15 + 6 * u)); o = mix(A, B, e(u))
        for j, k in enumerate(('back_l', 'front_r', 'back_r', 'front_l')):
            a, b = A.get(k, {}), B.get(k, {}); p, q = (np.asarray(x.get('pos', [0, 0, 0]), float) for x in (a, b)); d = np.linalg.norm((p - q)[[0, 2]])
            if d > .03: v = float(np.clip((u - .10 * j) / .62, 0, 1)); o[k] = mix(a, b, e(v)); h = math.sin(math.pi * v) ** .8 if 0 < v < 1 else 0.; o[k]['pos'] = p + (q - p) * e(v) + np.array([0, min(.09, .30 * d) * h, 0]); o[k]['plant'] = 1. - float(step(h, 0, .3))
        return o
    return f
def alive(t, sec, loop=True, n=2, k=1., blinks=()): return dict(breath=k * wave(t, sec, n), lid=pulse(t, *blinks), bend=[.006 * k * wave(t, sec, n), 0, 0])
def head(p, dp=0., dy=0., dr=0., share=.5): return plus(p, dict(neck=[dp * share, dy * share, 0], head=[dp * (1 - share), dy * (1 - share), dr], look_y=dy * .9))
PO = {}
def pose(sk, n): PO.setdefault(sk.id, None) or PO.__setitem__(sk.id, make(sk)); return PO[sk.id][n]
c01 = lambda t, *k: float(curve([(a, b) for a, b in k])(t))
# ---------------------------------------------------------------- standing, looking, resting
LOOK = dict(lion=[(0, 0), (1.3, .5), (2.9, .5), (4.0, -.35), (5.6, -.35), (7, 0)], tiger=[(0, 0), (1.5, -.55), (3, -.5), (4.2, .3), (5.9, .35), (7, 0)], fox=[(0, 0), (.6, .6), (1.9, .6), (2.3, -.45), (3.8, -.45), (4.2, .2), (5.6, .15), (7, 0)], horse=[(0, 0), (1.5, .28), (3.3, .28), (4.4, -.22), (5.9, -.22), (7, 0)], elephant=[(0, 0), (2, .16), (3.4, .16), (5, -.14), (6.2, -.14), (7, 0)])
@act(ALL, 'idle', 7., True)
def _(sk, t, T):
    a = sk.id; L = float(curve(LOOK[a], T)(t)); s = curve([(0, 0), (1.8, 1), (4.1, 1), (5.6, 0), (7, 0)], T)(t); p = head(pose(sk, 'stand'), .03 * wave(t, T, 2), L, -.10 * L); p = plus(p, dict(move=[.014 * (s - .5), -.004 * s, 0], body=[0, 0, -.018 * (s - .5)], bend=[0, .03 * L, .01 * s])); p = plus(p, alive(t, T, blinks=(1.1, 3.0, 5.3) if a != 'elephant' else (1.9, 5.1))); e = curve([(0, 0), (2.3, 0), (2.42, 1), (2.6, .1), (2.75, .9), (3.0, 0), (5.0, 0), (5.15, .8), (5.5, 0), (7, 0)], T)(t)
    p = plus(p, dict(ear_ly=.38 * e, ear_ry=.20 * e * (t > 4))) if a != 'elephant' else plus(p, dict(ear_y=-.30 * max(0, wave(t, T, 3, .1)) ** 1.5 + .06, trunk_y=[.05 * wave(t, T, 1, .04 * i) + .05 * wave(t, T, 2, .06 * i) for i in range(6)], trunk=[0, 0, .03 * wave(t, T, 1), .05 * wave(t, T, 1, .1), .12 * wave(t, T, 2, .2), .16 * wave(t, T, 2, .3)], finger=.3 * wave(t, T, 3)))
    if a in BIG: p = plus(p, dict(tail_base=[.03, .10 * wave(t, T, 2), 0], tail_curl=[.10 + .05 * wave(t, T, 2, .3), .34 * wave(t, T, 2, .22), 0], lid=.12))
    if a == 'fox': p = plus(p, dict(tail_base=[.04, .05 * wave(t, T, 2), 0], tail_curl=[0, .08 * wave(t, T, 2, .2), 0], nose=.5 * max(0, wave(t, T, 14)) * (t < 2)))
    if a == 'horse': sw = curve([(0, 0), (3.6, 0), (3.95, 1), (4.35, -.7), (4.8, .2), (5.2, 0), (7, 0)], T)(t); p = plus(p, dict(tail_base=[.03 * abs(sw), .35 * sw, 0], tail_curl=[0, .35 * sw, 0], back_r=dict(pos=[0, .0, .05 * s], roll=.38 * s, bias=.12 * s), body=[0, 0, .02 * s], nose=.3 * s))
    if a == 'elephant': p = plus(p, dict(tail_base=[0, .14 * wave(t, T, 2), 0], tail_curl=[0, .06 * wave(t, T, 2, .2), 0], front_l=dict(roll=.10 * s)))
    return p
@act(ALL, 'look', 5.)
def _(sk, t, T):
    """hears something, turns the head quickly, listens, looks back"""
    a = sk.id; k = .6 if a == 'elephant' else 1.; y = c01(t, (0, 0), (.45, .05), (.85, .85), (2.3, .85), (2.9, -.75), (4.1, -.7), (4.9, 0)) * k; up = c01(t, (0, 0), (.4, 1), (4.0, .9), (4.9, 0)); p = head(pose(sk, 'stand'), -.14 * up, y, -.14 * y); p = plus(p, dict(move=[0, .008 * up, 0], bend=[-.02 * up, .12 * y, 0], ear_p=.18 * up if a != 'elephant' else 0, ear_y=-.10 * up if a != 'elephant' else -.5 * up, brow=.7 * up, lid=pulse(t, .5, 2.55, 4.3) - .06 * up, tail_base=[.1 * up, -.1 * y, 0])); return plus(p, alive(t, T, n=2)) if a != 'elephant' else plus(plus(p, alive(t, T, n=1)), dict(trunk=[-.10 * up, -.05 * up, 0, 0, -.25 * up, -.35 * up], trunk_y=[.12 * y] * 6))
@act(CAT, 'sit_down', 1.7)
def _(sk, t, T): return plus(flow([(0, pose(sk, 'stand')), (1.45, pose(sk, 'sit')), (T, pose(sk, 'sit'))])(t), dict(lid=pulse(t, .5), head=[.12 * hop(t, .1, 1.2, 1), 0, 0]))
@act(CAT, 'sit', 6., True)
def _(sk, t, T): L = curve([(0, 0), (1.2, .45), (2.6, .45), (3.6, -.3), (4.9, -.3), (6, 0)], T)(t); p = head(pose(sk, 'sit'), .02 * wave(t, T, 2), L, -.10 * L); return plus(plus(p, alive(t, T, blinks=(1.0, 3.3, 5.0))), dict(tail_curl=[0, .16 * wave(t, T, 2), 0], lid=.10, ear_ly=.3 * max(0, wave(t, T, 5)) * (2 < t < 3.2)))
@act(CAT, 'stand_up', 1.5)
def _(sk, t, T): return plus(flow([(0, pose(sk, 'sit')), (1.3, pose(sk, 'stand')), (T, pose(sk, 'stand'))])(t), dict(head=[.15 * hop(t, .0, 1.0, 1), 0, 0], lid=pulse(t, .3)))
@act(('lion', 'tiger', 'fox', 'horse', 'elephant'), 'lie_down', dict(lion=2.4, tiger=2.3, fox=1.8, horse=3.4, elephant=4.4))
def _(sk, t, T):
    a = sk.id; S, L = pose(sk, 'stand'), pose(sk, 'lie')
    if a in CAT: m = plus(mix(S, L, .55), dict(body=[.10, 0, 0], neck=[.2, 0, 0], head=[-.1, 0, 0])); k = [(0, S), (T * .5, {**m, **{f: mix(S.get(f, {}), L[f], .6) for f in FEET if f[0] == 'f'}}), (T * .93, L), (T, L)]
    else: m = mix(S, L, .62); [m.__setitem__(f, mix(S.get(f, {}), L[f], .15)) for f in FEET if f[0] == 'b']; m = plus(m, dict(body=[.16, 0, 0], move=[0, .18 if a == 'horse' else .10, 0], neck=[.25, 0, 0])); k = [(0, S), (T * .22, plus(S, dict(move=[0, -.06, -.02], neck=[.5 if a == 'horse' else .1, 0, 0]))), (T * .55, m), (T * .93, L), (T, L)]
    return plus(flow(k)(t), dict(lid=.25 * hop(t, .2, T, 1)))
@act(ALL, 'rest', 7., True)
def _(sk, t, T):
    a = sk.id; L = curve(LOOK[a], T)(t) * .8; p = head(pose(sk, 'lie'), .025 * wave(t, T, 2), L, -.10 * L); p = plus(p, alive(t, T, k=1.2, blinks=(.9, 3.2, 5.5))); p = plus(p, dict(lid=.16, ear_ly=.3 * max(0, wave(t, T, 6)) * (3 < t < 4.2) if a != 'elephant' else 0)); 
    if a == 'elephant': p = plus(p, dict(ear_y=-.25 * max(0, wave(t, T, 2)), trunk_y=[.0, .03 * wave(t, T, 1), .06 * wave(t, T, 1), .08 * wave(t, T, 1, .1), .1 * wave(t, T, 1, .2), .1 * wave(t, T, 1, .3)]))
    return plus(p, dict(tail_curl=[0, .14 * wave(t, T, 1), 0]))
@act(ALL, 'get_up', dict(lion=2.1, tiger=2.0, fox=1.5, horse=3.0, elephant=4.2))
def _(sk, t, T):
    a = sk.id; S, L = pose(sk, 'stand'), pose(sk, 'lie'); m = mix(L, S, .55)
    if a in CAT: m = plus(m, dict(body=[-.10, 0, 0], neck=[-.1, 0, 0])); [m.__setitem__(f, mix(L[f], S[f], .75)) for f in FEET if f[0] == 'f']
    elif a == 'horse': m = plus(m, dict(body=[-.34, 0, 0], move=[0, .02, -.05], neck=[-.10, 0, 0])); [m.__setitem__(f, mix(L[f], dict(pos=[0, 0, .22], past=-.1), 1.)) for f in FEET if f[0] == 'f']
    else: m = plus(m, dict(body=[-.14, 0, 0]))
    return plus(flow([(0, L), (T * .48, m), (T * .9, S), (T, S)])(t), dict(head=[.10 * hop(t, 0, T * .5, 1), 0, 0]))
@act(ALL, 'sleep', 6., True)
def _(sk, t, T):
    a = sk.id; b = wave(t, T, 1)
    if a == 'fox': p = plus(pose(sk, 'lie'), dict(body=[0, -.20, .0], bend=[.10, .62, 0], tail_base=[.0, -.85, 0], tail_curl=[.0, -.80, 0])); p['neck'] = [.25, .50, 0]; p['head'] = [.10, .30, 0]; p = mouth(sk, p, .15, dict(neck=1., head=-.2)); [p.__setitem__(f, plus(p[f], dict(pos=[-.06 * g, 0, -.16]))) for f, g in (('front_l', 1), ('front_r', -1))]; p = plus(p, dict(ear_p=-.15))
    elif a in BIG: p = plus(pose(sk, 'lie'), dict(neck=[.3, .22 if a == 'lion' else -.2, 0], head=[-.05, .12 if a == 'lion' else -.1, .10])); p = mouth(sk, p, .115 if a == 'lion' else .12, dict(neck=1., head=-.25)); p = plus(p, dict(tail_base=[0, .3, 0], tail_curl=[0, .35, 0], ear_p=-.12))
    elif a == 'horse': p = plus(pose(sk, 'lie'), dict(neck=[.75, .18, 0], head=[-.55, .1, 0])); p = mouth(sk, p, .05, dict(neck=1.), lo=-.8, hi=.9); p = plus(p, dict(ear_y=.25, ear_p=-.15))
    else: p = plus(pose(sk, 'lie'), dict(neck=[.10, 0, 0], head=[.08, 0, 0], ear_y=.12 + .05 * b, trunk_y=[0, 0, .02 * b, .03 * b, .04 * b, .04 * b]))
    return plus(p, dict(lid=1., low=.5, breath=1.7 * b, belly=[.02 * b, 0, 0], move=[0, .003 * b, 0], neck=[-.012 * b, 0, 0], bend=[-.008 * b, 0, 0]))
# ---------------------------------------------------------------- food and water
@act(CAT, 'eat', 6., True)
def _(sk, t, T):
    a = sk.id; E = pose(sk, 'eat'); up = curve([(0, 0), (3.2, 0), (3.9, 1), (5.2, 1), (5.9, 0), (6, 0)], T)(t); tug = curve([(0, 0), (.6, 1), (1.0, 0), (1.6, 1), (2.1, 0), (2.7, 1), (3.1, 0), (6, 0)], T)(t); n = 15 if a == 'fox' else 12; ch = max(0, wave(t, T, n)) ** .8; rise = plus(pose(sk, 'low'), dict(move=[0, .10, 0], neck=[-.25, 0, 0], head=[.15, 0, 0], front_l=dict(pos=[.05, 0, .07]), front_r=dict(pos=[-.05, 0, .07]))); p = mix(E, rise, up); sd = 1 if t < 1.3 or t > 2.3 else -1
    return plus(plus(p, alive(t, T, blinks=(1.2, 4.2))), dict(neck=[-.10 * tug * (1 - up), .05 * tug * sd, 0], head=[.05 * tug, 0, .22 * tug * sd * (1 - up)], move=[0, .01 * tug, -.03 * tug * (1 - up)], jaw=.05 + .26 * ch * (1 - .25 * up), snarl=.5 * tug * (1 - up), smile=.2 * ch, lid=.25 * (1 - up), tail_curl=[.1, .2 * wave(t, T, 2), 0], ear_p=-.1 * tug, tongue=.25 * up * max(0, wave(t, T, 3))))
@act('horse', 'eat', 7., True)
def _(sk, t, T):
    E = pose(sk, 'eat'); up = curve([(0, 0), (4.3, 0), (5.1, 1), (6.2, 1), (6.9, 0), (7, 0)], T)(t); tug = curve([(0, 0), (.7, 0), (.95, 1), (1.4, 0), (2.2, 0), (2.5, 1), (2.9, 0), (3.6, 0), (3.85, 1), (4.2, 0), (7, 0)], T)(t); ch = .5 + .5 * wave(t, T, 11); side = wave(t, T, 1)
    return plus(plus(E, alive(t, T, blinks=(1.8, 4.9))), dict(neck=[-.38 * up - .05 * tug, .07 * side, 0], head=[.16 * up + .12 * tug, .05 * side, .05 * tug], jaw=.03 + .11 * ch, nose=.5 * ch, smile=.2 * ch, lid=.22 * (1 - up), ear_ly=.4 * max(0, wave(t, T, 5)) * (t < 2.8), ear_ry=.4 * max(0, wave(t, T, 4)) * (t > 3.5), tail_base=[0, .22 * wave(t, T, 2), 0], tail_curl=[0, .25 * wave(t, T, 2, .15), 0]))
GRAB = (.52, .35, .30, .25, -.25, -.75); MOUTH_ = (.62, .55, .75, 1.00, 1.00, .70)
@act('elephant', 'eat', 8., True)
def _(sk, t, T):
    """feels for grass, curls the tip around it, carries it to the mouth, chews"""
    k = lambda *q: np.array(curve([(a, b) for a, b in q], T)(t)); tr = k((0, HANG), (1.3, GRAB), (1.9, GRAB), (2.5, (.50, .32, .35, .40, -.45, -1.0)), (3.4, (.55, .45, .65, .70, .40, .2)), (4.3, MOUTH_), (5.0, MOUTH_), (6.3, HANG), (8, HANG)); op = float(k((0, 0), (3.6, 0), (4.3, 1), (4.9, 1), (5.3, 0), (8, 0))[0] if np.ndim(k((0, 0), (8, 0))) else curve([(0, 0), (3.6, 0), (4.3, 1), (4.9, 1), (5.3, 0), (8, 0)], T)(t)); dn = curve([(0, 0), (1.3, 1), (2.5, 1), (3.6, 0), (8, 0)], T)(t); ch = (.5 + .5 * wave(t, T, 9)) * (t > 5.2 or t < .9); p = dict(pose(sk, 'stand')); p['trunk'] = tr
    return plus(plus(p, alive(t, T, blinks=(1.5, 5.6))), dict(jaw=.34 * op + .12 * ch, neck=[.05 * dn - .03 * op, 0, 0], head=[.05 * dn - .10 * op, .03 * wave(t, T, 1), 0], ear_y=-.25 * max(0, wave(t, T, 2, .1)), finger=-.5 * dn, trunk_y=[0, .02 * wave(t, T, 1), .03 * wave(t, T, 1), .05 * wave(t, T, 2) * (1 - op), .05 * wave(t, T, 2) * (1 - op), 0], tail_base=[0, .14 * wave(t, T, 2), 0], bend=[.02 * dn, 0, 0]))
@act(CAT, 'drink', 5., True)
def _(sk, t, T): l = .5 + .5 * wave(t, T, 16 if sk.id == 'fox' else 12); p = plus(pose(sk, 'eat'), dict(neck=[-.04, 0, 0])); return plus(plus(p, alive(t, T, blinks=(2.3,))), dict(jaw=.10 + .05 * l, tongue=.25 + .75 * l, tongue_up=-.5 + .7 * l, head=[.02 * l, 0, 0], lid=.25, ear_y=.1, tail_curl=[.05, .15 * wave(t, T, 1), 0]))
@act('horse', 'drink', 6., True)
def _(sk, t, T): s = .5 + .5 * wave(t, T, 6); return plus(plus(pose(sk, 'eat'), alive(t, T, blinks=(2.,))), dict(jaw=.03 + .03 * s, nose=.4 * s, neck=[-.01 * s, 0, 0], ear_p=.15 * wave(t, T, 6), lid=.2, tail_base=[0, .15 * wave(t, T, 1), 0]))
@act('elephant', 'drink', 8.)
def _(sk, t, T):
    f = curve([(0, HANG), (1.3, (.48, .25, .22, .18, .0, -.25)), (3.1, (.48, .25, .22, .18, .0, -.25)), (4.5, MOUTH_), (6.3, (.66, .6, .8, 1.0, .9, .6)), (7.8, HANG)])(t); o = c01(t, (0, 0), (3.7, 0), (4.5, 1), (6.2, 1), (6.8, 0)); h = c01(t, (0, 0), (3.9, 0), (4.8, 1), (6.0, 1), (7.4, 0)); p = dict(pose(sk, 'stand')); p['trunk'] = f; return plus(plus(p, alive(t, T, blinks=(1.1, 4.9))), dict(jaw=.36 * o, head=[-.26 * h, 0, 0], neck=[-.12 * h, 0, 0], breath=1.5 * hop(t, 1.4, 3.2, 1), ear_y=-.2 * hop(t, 4, 7, 1)))
# ---------------------------------------------------------------- what each one is known for
@act('lion', 'special', 5.6, what='roar')
def _(sk, t, T):
    a = c01(t, (0, 0), (1.0, 1), (1.5, 1), (5.4, 0)); r = c01(t, (0, 0), (1.0, 0), (1.5, 1), (2.9, .9), (3.5, .25), (3.8, .7), (4.2, .15), (4.5, .5), (5.0, 0), (T, 0)); s = r * math.sin(t * 34); d = c01(t, (0, 0), (.8, 1), (1.3, .2), (T, 0)); p = plus(pose(sk, 'stand'), dict(front_l=dict(pos=[.02, 0, .05]), front_r=dict(pos=[-.02, 0, .02]))); f = flow([(0, pose(sk, 'stand')), (.9, p), (4.6, p), (T, pose(sk, 'stand'))])(t)
    return plus(f, dict(move=[0, -.03 * r, .02 * r - .03 * d], bend=[-.05 * d + .10 * r + .004 * s, 0, 0], neck=[-.18 * d + .22 * r + .007 * s, 0, 0], head=[-.12 * d - .42 * r, .008 * s, 0], jaw=.72 * r + .02 * s, snarl=.9 * r, smile=-.5 * r, nose=.9 * r, lid=.55 * r, low=.4 * r, frown=.6 * r, ear_p=-.45 * r, ear_y=.35 * r, tongue=.35 * r, tongue_up=.3 * r, breath=3 * d - 2.2 * r + .3 * s, belly=[.05 * r + .01 * s, 0, 0], tail_base=[.28 * r, 0, 0], tail_curl=[.1, .3 * math.sin(2.2 * t), 0]))
@act(('tiger', 'lion'), 'stretch', 6., what='long stretch and yawn')
def _(sk, t, T):
    S, B = pose(sk, 'stand'), pose(sk, 'bow'); y = c01(t, (0, 0), (1.5, 0), (2.3, 1), (3.0, 1), (3.6, 0)); q = math.sin(t * 22) * hop(t, 1.2, 3.2, 1); back = plus(S, dict(move=[0, -.02, .10], bend=[-.14, 0, 0], back_r=dict(pos=[0, 0, -.10], roll=.6), neck=[-.15, 0, 0])); f = flow([(0, S), (1.3, B), (3.3, B), (4.5, back), (5.1, back), (T, S)])(t); return plus(f, dict(bend=[.003 * q, 0, 0], neck=[-.16 * y, 0, 0], head=[-.30 * y, 0, 0], jaw=.78 * y, tongue=.9 * y, tongue_up=.8 * y, lid=.95 * min(1, 1.3 * y), low=.5 * y, snarl=.6 * y, smile=.5 * y, ear_p=-.45 * y, ear_y=.2 * y, tail_curl=[.1 * y, .2 * math.sin(2 * t), 0], breath=2 * y))
MOVES['tiger', 'special'] = MOVES['tiger', 'stretch']; del MOVES['tiger', 'stretch']
@act('tiger', 'chuff', 3.6, what='friendly chuffing and a head rub')
def _(sk, t, T): k = hop(t, .2, 3.4, 1); s = math.sin(t * 40) * hop(t, .8, 2.2, 1); return plus(head(pose(sk, 'stand'), -.05 * k, .25 * math.sin(1.9 * t) * k, .28 * math.sin(1.9 * t) * k), dict(jaw=.06 * k + .03 * s, smile=.8 * k, snarl=.25 * k + .1 * s, lid=.55 * k, low=.35 * k, nose=.3 * s, ear_y=.15 * k, tail_base=[.5 * k, 0, 0], tail_curl=[-.1 * k, .25 * math.sin(3 * t) * k, 0], move=[0, .01 * k, .03 * k], breath=.4 * s))
@act('fox', 'special', 4.2, what='play bow')
def _(sk, t, T):
    S, B = pose(sk, 'stand'), pose(sk, 'bow'); w = math.sin(t * 17) * c01(t, (0, 0), (.5, 1), (3.3, 1), (4.0, 0)); b = hop(t, 1.0, 1.35, 1) + hop(t, 1.9, 2.25, 1); return plus(flow([(0, S), (.45, B), (3.2, B), (4.0, S), (T, S)])(t), dict(move=[0, .05 * b, -.02 * b], body=[-.05 * b, .05 * w, .03 * w], tail_base=[-.1, .30 * w, 0], tail_curl=[0, .30 * math.sin(t * 17 - 1), 0], head=[0, .18 * math.sin(3 * t), .30 * math.sin(2.2 * t) * hop(t, .3, 3.8, 1)], jaw=.22 * hop(t, .3, 3.6, 1), tongue=.5 * hop(t, .5, 3.4, 1), smile=1. * hop(t, .2, 3.8, 1), low=.3, ear_p=.1, lid=pulse(t, .35, 2.7)))
@act('fox', 'pounce', 2.5, what='the high dive of a mousing fox')
def _(sk, t, T): return leap(sk, t, T, L=1.9, h=.95, crouch=.75, push=.97, land=1.62, hind=1.80, dive=.95)
def leap(sk, t, T, L, h, crouch, push, land, hind, dive=.35, up=.30):
    """feet stand in the world; between push and land the body flies a ballistic arc"""
    a = sk.id; S = pose(sk, 'stand'); C_ = pose(sk, 'low') if a not in HOOF else plus(S, dict(move=[0, -.10, -.05], body=[-.08, 0, 0], bend=[.06, 0, 0], neck=[-.05, 0, 0])); F = push - crouch; z = float(curve([(0, 0), (crouch, -.05), (push, .34 * min(1, L / 1.9) + .05), (land, L - .30), (hind, L - .05), (T - .15, L), (T, L)])(t)) if not push < t < land else None
    z1, z2 = .34 * min(1, L / 1.9) + .05, L - .30; fl = (t - push) / (land - push); z = z if z is not None else z1 + (z2 - z1) * fl; air = 4 * h * fl * (1 - fl) if 0 < fl < 1 else 0.; c = c01(t, (0, 0), (crouch - .12, 1), (crouch, 1), (push, 0), (T, 0)); p = mix(S, C_, c); pit = c01(t, (0, 0), (crouch, .02), (push, -up), (push + (land - push) * .45, -.05), (land, dive * .55), (hind, .12), (T - .2, 0), (T, 0)); flex = c01(t, (0, 0), (crouch, .10), (push, -.22), (push + (land - push) * .5, .10), (land, -.10), (hind + .03, .22), (T - .1, 0), (T, 0)); ab = c01(t, (0, 0), (land, 0), (hind, 1), (T - .15, 0), (T, 0)); p = plus(p, dict(move=[0, air + .10 * c01(t, (0, 0), (crouch, 0), (push, 1), (push + .001, 1), (land, .6), (hind, 0), (T, 0)) - .09 * ab, 0], body=[pit, 0, 0], bend=[flex, 0, 0], neck=[-pit * .2 + (dive > .6) * .5 * hop(t, push, hind, 1), 0, 0], tail_base=[.5 * hop(t, crouch, T, 1), 0, 0], ear_p=-.1 * hop(t, push, land, 1), lid=pulse(t, land)))
    tx = L
    for k in FEET:
        fore = k[0] == 'f'; lo, td = (push - (push - crouch) * .55, land) if fore else (push, hind); off = .05 * (k[-1] == 'l') * (1 if fore else -1); lo += .03 * (k[-1] == 'l'); td += .035 * (k[-1] == 'l'); d = dict(S.get(k, {})); q = np.asarray(d.get('pos', [0, 0, 0]), float); v = (t - lo) / (td - lo)
        if v <= 0: rl = float(np.clip((t - lo + .24) / .24, 0, 1)) ** 2; d.update(pos=[q[0], 0, q[2] - z], roll=.9 * rl * (not fore) + .5 * rl * fore, plant=1 - float(step(rl, 0, .15)), bias=-.45 * rl if not fore else 0.)
        elif v < 1: e = float(quint(v)); tuck = math.sin(math.pi * v) ** 1.1; hz = (0 * (1 - e) + tx * e) - z; yb = (air + .10 * float(step(v, 0, .3))) * (1 - float(step(v, .80, 1.)) * .0) - .10 * float(step(v, .55, 1.)); d.update(pos=[q[0], yb * .92 + (.30 if fore else .26) * tuck * (1 - .35 * (dive > .6)) * (1.0 if a not in HOOF else 1.15), q[2] + hz * (.75 if 0 < fl < 1 else 1) if False else q[2] + hz], air=1. - float(step(v, .85, 1)), plant=0., pitch=.9 * tuck * (1 - .6 * v), fold=(1.4 if fore else .5) * tuck, bias=.35 * tuck - (.45 * (1 - float(step(v, 0, .35))) if not fore else 0), past=1.1 * tuck, roll=(.9 if not fore else .5) * (1 - float(step(v, 0, .45))))
        else: d.update(pos=[q[0], 0, q[2] + tx - z], plant=1.)
        d['ratio'] = 1. if a in HOOF else .8; p[k] = d
    return p
def leap_travel(L, crouch, push, land, hind, T):
    z1, z2 = .34 * min(1, L / 1.9) + .05, L - .30; f = curve([(0, 0), (crouch, -.05), (push, z1), (land, z2), (hind, L - .05), (T - .15, L), (T, L)]); g = lambda t: z1 + (z2 - z1) * (t - push) / (land - push) if push < t < land else float(f(t)); return [[round(float(t), 4), 0., round(g(t), 4), 0.] for t in np.linspace(0, T, int(T * 40) + 1)]
TRAVEL = {('fox', 'pounce'): (1.9, .75, .97, 1.62, 1.80, 2.5)}
for _a, q in dict(lion=(2.3, .34, .62, .86, 1.12, 1.27, 2.1, .30), tiger=(2.5, .38, .60, .83, 1.11, 1.26, 2.1, .30), fox=(2.2, .42, .42, .58, .84, .96, 1.6, .32), horse=(2.3, .40, .55, .80, 1.16, 1.32, 2.1, .34)).items():
    L, h, c_, pu, la, hi, T_, up = q; MOVES[_a, 'jump'] = (T_, False, (lambda L, h, c_, pu, la, hi, up: lambda sk, t, T: leap(sk, t, T, L, h, c_, pu, la, hi, .35, up))(L, h, c_, pu, la, hi, up), {}); TRAVEL[_a, 'jump'] = (L, c_, pu, la, hi, T_)
@act('horse', 'special', 4.4, what='rears up and calls')
def _(sk, t, T):
    k = c01(t, (0, 0), (.6, -.07), (1.35, 1), (2.5, .97), (3.3, 0), (T, 0)); c = hop(t, .1, .9, 1) + .7 * hop(t, 3.1, 3.9, 1); k0 = max(0, k); w = math.sin(8.5 * t) * k0; q = c01(t, (0, 0), (1.1, 0), (1.6, 1), (2.5, .9), (2.9, 0), (T, 0)); S = pose(sk, 'stand'); p = plus(S, dict(move=[0, -.07 * c - .09 * k0, -.13 * k0], body=[-.82 * k, 0, 0], bend=[-.10 * k0 + .05 * c, 0, 0], neck=[.25 * k0 + .05 * c, 0, 0], head=[.12 * k0 - .12 * q, 0, 0], jaw=.24 * q + .02 * q * math.sin(30 * t), nose=.9 * q, lid=-.1 * k0, brow=.5 * k0, ear_p=-.35 * k0, tail_base=[.35 * k0, .1 * math.sin(4 * t), 0], tail_curl=[.1 * k0, 0, 0]))
    for s_, g, ph in (('l', 1, 0), ('r', -1, 2.2)): w = math.sin(8.5 * t + ph) * k0; p['front_' + s_] = dict(pos=[0, (.84 + .07 * w) * k0, (-.10 + .10 * w) * k0], air=k0, plant=float(k0 < .02), fold=(1.5 + .35 * w) * k0, past=(1.2 + .3 * w) * k0 - .04, pitch=1.2 * k0, scap=.2 * k0); p['back_' + s_] = plus(S['back_' + s_], dict(pos=[0, 0, .10 * k0 - .02 * g * k0], ratio=0.))
    return p
@act('horse', 'paw', 3.6, what='paws the ground')
def _(sk, t, T):
    g = c01(t, (0, 0), (.4, 1), (3.0, 1), (3.5, 0), (T, 0)); u = ((t - .4) / .8) % 1 if .4 < t < 2.8 else 0.; l = math.sin(math.pi * u) ** 1.2 if u < .55 / .55 and .4 < t < 2.8 else 0.; z = (.30 * math.sin(TAU * (u - .22)) + .06) * g if .4 < t < 2.8 else .0; p = plus(pose(sk, 'stand'), dict(move=[-.02 * g, -.01 * g, -.03 * g], neck=[.35 * g + .05 * math.sin(7.8 * t) * g, 0, 0], head=[-.15 * g, 0, 0], ear_p=-.1 * g, nose=.4 * g, lid=pulse(t, .9, 2.3), tail_base=[.05, .2 * math.sin(4 * t) * g, 0])); up = max(0, math.sin(TAU * (u - .02))) * g if .4 < t < 2.8 else 0.; p['front_l'] = dict(pos=[0, .15 * up, z], fold=1.3 * up, past=.9 * up, pitch=.7 * up, air=up, plant=0.); return p
@act('horse', 'toss', 3., what='tosses the head and mane')
def _(sk, t, T): k = hop(t, .15, 2.8, 1); w = math.sin(9.2 * t) * k; return plus(pose(sk, 'stand'), dict(neck=[-.10 * k + .16 * w, .10 * math.sin(4.6 * t) * k, 0], head=[.22 * math.sin(9.2 * t - .9) * k, 0, .10 * math.sin(4.6 * t) * k], jaw=.05 * k, nose=.6 * k, lid=.25 * k, ear_p=-.15 * k, front_r=dict(pos=[0, .0, .0]), move=[0, .008 * w, 0], tail_base=[.1 * k, .15 * math.sin(5 * t) * k, 0], loose=1.5))
@act('horse', 'doze', 7., True, what='sleeps on its feet, one hind leg resting')
def _(sk, t, T): b = wave(t, T, 1); return plus(pose(sk, 'stand'), dict(neck=[.52 + .01 * b, 0, 0], head=[-.10, 0, 0], lid=.88 + .1 * wave(t, T, 2), low=.3, ear_y=.35, ear_p=-.1, move=[.02, -.012, 0], body=[0, 0, -.045], back_r=dict(pos=[0, 0, .08], roll=.62, bias=.2), breath=1.4 * b, smile=-.3, jaw=.02, tail_base=[0, .1 * max(0, wave(t, T, 2)), 0]))
UPT = (-.62, -.42, -.38, -.34, -.05, .45)
@act('elephant', 'special', 6.5, what='trunk lift')
def _(sk, t, T):
    f = lambda d: c01(t, (0, 0), (.6 + d, -.10), (1.9 + d, 1), (4.0 + d, .96), (5.5 + d, 0), (T + 1, 0)); a = f(0); w = math.sin(3.6 * t); p = dict(pose(sk, 'stand')); p['trunk'] = [h * (1 - f(.09 * i)) + u * f(.09 * i) + .03 * w * a for i, (h, u) in enumerate(zip(HANG, UPT))]; k = max(0, a); return plus(plus(p, alive(t, T, blinks=(.6, 4.6))), dict(move=[0, -.006 * k, -.02 * k], body=[-.025 * k, 0, 0], bend=[-.04 * k, 0, 0], neck=[-.12 * k, 0, 0], head=[-.28 * k, .02 * w * k, 0], jaw=.34 * k, smile=.8 * k, ear_y=-.45 * k - .12 * math.sin(4 * t) * k, trunk_y=[.02 * w * k] * 6, front_l=dict(pos=[0, 0, .04 * k]), tail_base=[.2 * k, .15 * math.sin(3 * t), 0], brow=.5 * k))
@act('elephant', 'trumpet', 4.2, what='trumpets with spread ears')
def _(sk, t, T):
    a = c01(t, (0, 0), (.5, -.1), (1.1, 1), (2.9, .95), (3.9, 0), (T, 0)); k = max(0, a); s = math.sin(45 * t) * k; p = dict(pose(sk, 'stand')); p['trunk'] = [h * (1 - k) + u * k + .006 * s for h, u in zip(HANG, (-.25, -.15, -.10, -.25, -.35, -.30))]; return plus(p, dict(move=[0, -.015 * k, .02 * k], head=[-.24 * k + .004 * s, 0, 0], neck=[-.08 * k, 0, 0], jaw=.30 * k, ear_y=-.85 * k - .10 * math.sin(9 * t) * k, brow=.4 * k, frown=.5 * k, lid=-.1 * k, breath=2.5 * hop(t, 0, 1.1, 1) - 1.5 * k, tail_base=[.45 * k, 0, 0], belly=[.04 * k, 0, 0]))
@act('elephant', 'dust', 6., what='throws dust over its back')
def _(sk, t, T):
    f = curve([(0, HANG), (1.3, GRAB), (2.1, (.5, .32, .35, .4, -.4, -.8)), (2.9, (.10, -.1, .1, .3, .2, .1)), (3.45, (-.85, -.72, -.70, -.60, -.30, .1)), (3.9, (-.80, -.68, -.66, -.5, -.1, .5)), (5.5, HANG), (T, HANG)])(t); k = hop(t, 2.7, 4.6, 1); p = dict(pose(sk, 'stand')); p['trunk'] = f; return plus(plus(p, alive(t, T, blinks=(1., 3.5))), dict(head=[-.22 * k, .08 * k, 0], neck=[-.10 * k, 0, 0], lid=.8 * k, ear_y=-.3 * k, trunk_y=[.05 * k, .05 * k, .05 * k, 0, 0, 0], body=[0, 0, .015 * k], tail_base=[0, .15 * math.sin(3 * t), 0]))
@act('elephant', 'reach', 7., what='reaches high for leaves and eats them')
def _(sk, t, T):
    hi = (-.40, -.32, -.28, -.22, -.1, -.35); f = curve([(0, HANG), (1.6, hi), (2.5, hi), (3.0, (-.38, -.28, -.2, -.15, .1, .5)), (4.5, MOUTH_), (5.1, MOUTH_), (6.6, HANG), (T, HANG)])(t); k = c01(t, (0, 0), (1.5, 1), (3.0, 1), (4.3, .2), (6, 0), (T, 0)); o = c01(t, (0, 0), (3.8, 0), (4.5, 1), (5.0, 1), (5.4, 0), (T, 0)); p = dict(pose(sk, 'stand')); p['trunk'] = f; return plus(plus(p, alive(t, T, blinks=(1.2, 5.))), dict(head=[-.26 * k, 0, 0], neck=[-.12 * k, 0, 0], body=[-.03 * k, 0, 0], jaw=.34 * o + .12 * (t > 5.5) * (.5 + .5 * math.sin(9 * t)) * (T - t > .25), ear_y=-.3 * k, look_p=-.5 * k, finger=-.5 * hop(t, 2, 3.4, 1)))
@act('elephant', 'ears', 5., True, what='fans itself with the ears')
def _(sk, t, T): f = wave(t, T, 6); return plus(plus(pose(sk, 'stand'), alive(t, T, blinks=(1.7, 3.9))), dict(ear_y=-.42 - .42 * f, ear_z=.05 * f, head=[.015 * wave(t, T, 3), 0, .01 * f], trunk_y=[.04 * wave(t, T, 1, .05 * i) for i in range(6)], tail_base=[0, .2 * wave(t, T, 2), 0], lid=.15))
@act('elephant', 'sway', 6., True, what='rocks gently from foot to foot')
def _(sk, t, T): w = wave(t, T, 2); return plus(plus(pose(sk, 'stand'), alive(t, T, blinks=(2.,))), dict(move=[.045 * w, -.006 * abs(w), 0], body=[0, 0, .022 * w], bend=[0, .03 * w, .012 * w], neck=[0, .05 * w, 0], head=[0, .06 * w, .05 * w], trunk_y=[.10 * wave(t, T, 2, .05 + .05 * i) for i in range(6)], ear_y=-.15 * max(0, wave(t, T, 4)), lid=.3, smile=.5, front_r=dict(roll=.18 * max(0, w)), front_l=dict(roll=.18 * max(0, -w))))
@act('elephant', 'greet', 5., what='stretches the trunk out to greet')
def _(sk, t, T):
    k = c01(t, (0, 0), (1.2, 1), (3.8, 1), (4.8, 0), (T, 0)); p = dict(pose(sk, 'stand')); w = math.sin(3.5 * t) * k; p['trunk'] = [h * (1 - k) + u * k for h, u in zip(HANG, (-.02, .02, .0, -.15, -.35, -.35))]; return plus(plus(p, alive(t, T, blinks=(.9, 3.))), dict(trunk=[0, .02 * w, .03 * w, .06 * w, .1 * w, .15 * w], trunk_y=[.0, .02, .03 * w, .05 * w, .08 * w, .1 * w], finger=.5 * w, ear_y=-.35 * k, smile=1. * k, brow=.6 * k, head=[-.06 * k, 0, .05 * w], jaw=.1 * k, tail_base=[.1 * k, .25 * math.sin(4 * t) * k, 0]))
# ---------------------------------------------------------------- shared small things
@act(('lion', 'tiger', 'fox', 'horse'), 'shake', dict(lion=2.3, tiger=2.2, fox=1.8, horse=2.6), what='shakes its coat')
def _(sk, t, T): f = dict(lion=5.2, tiger=5.4, fox=8., horse=4.6)[sk.id]; e = lambda d: hop(t, .12 + d, T * .74 + d, 1); w = lambda d: math.sin(TAU * f * (t - d)) * e(d); return plus(pose(sk, 'stand'), dict(move=[.006 * w(.1), -.03 * e(0), 0], head=[.12 * e(0), .05 * w(0), .42 * w(0)], neck=[.10 * e(0), .05 * w(.02), 0], neck_2=[0, 0, .18 * w(.04)], withers=[0, 0, .10 * w(.10)], chest=[0, 0, .09 * w(.15)], loin=[0, 0, .08 * w(.20)], body=[0, 0, .07 * w(.27)], tail_base=[.1 * e(.3), .45 * w(.33), 0], tail_curl=[0, .35 * w(.38), 0], lid=.95 * e(0) ** .4, ear_y=.3 * w(.03), ear_p=-.2 * e(0), smile=.2 * w(.05), jaw=.03, loose=1.6, **both('front', pos=[.05, 0, .02]), **both('back', pos=[.04, 0, -.02], bias=-.05)))
@act(CAT, 'groom', 5.4, True, what='licks a paw, sitting')
def _(sk, t, T):
    l = .5 + .5 * wave(t, T, 9); S = pose(sk, 'sit'); p = plus(S, dict(move=[-.03, 0, 0], neck=[.42, .30, 0], head=[.20, .12, -.10], jaw=.16 + .05 * l, tongue=.35 + .65 * l, tongue_up=.25 * l, lid=.62 + .1 * l, low=.3, smile=.2, tail_curl=[0, .12 * wave(t, T, 1), 0])); z = S['front_l']['pos'][2]; p['front_l'] = dict(pos=[-.04, .46 + .035 * l if sk.id != 'fox' else .36 + .03 * l, z + .16], fold=1.35, pitch=.35, air=1., plant=0., scap=.15); return plus(p, dict(head=[-.08 * l, 0, 0], breath=.8 * wave(t, T, 2)))
@act(('lion', 'tiger', 'fox', 'horse'), 'startle', dict(lion=2.4, tiger=2.4, fox=1.9, horse=2.4), what='startles, then relaxes')
def _(sk, t, T): a = sk.id; j = hop(t, .14, .54, 1); k = c01(t, (0, 0), (.12, 0), (.42, 1), (1.3, .85), (T - .15, 0), (T, 0)); q = dict(move=[0, -.07 * k + .05 * j, -.05 * k], body=[-.05 * k, 0, 0], bend=[.06 * k, 0, 0], neck=[-.22 * k, 0, 0], head=[.16 * k, .0, 0], ear_p=-.35 * k if a != 'horse' else .15 * k, ear_y=.3 * k if a != 'horse' else 0, brow=1. * k, lid=-.15 * k + pulse(t, 1.5), jaw=.06 * k, tail_base=[-.25 * k if a != 'horse' else .4 * k, 0, 0]); p = plus(pose(sk, 'stand'), q); [p.__setitem__(f, plus(p.get(f, {}), dict(pos=[(.04 if f[-1] == 'l' else -.04) * k, .05 * j * (f[0] == 'f'), (.03 if f[0] == 'f' else -.03) * k], plant=-float(step(j, 0, .3))))) for f in FEET]; return p
# ---------------------------------------------------------------- fox only
@act('fox', 'dig', 3.2, True, what='digs with quick paws')
def _(sk, t, T):
    p = mouth(sk, plus(pose(sk, 'eat'), dict(body=[.06, 0, 0], head=[-.25, 0, 0])), .15); w = wave(t, T, 12)
    for s_, g in (('l', 1), ('r', -1)): u = (12 * t / T + (0 if g == 1 else .5)) % 1; up = max(0, math.sin(TAU * u)); p['front_' + s_] = dict(pos=[-.03 * g, .10 * up + .005, .16 + .12 * math.cos(TAU * u)], fold=.9 * up, pitch=.6 * up + .1, air=up, plant=0.)
    return plus(p, dict(move=[.006 * w, .004 * wave(t, T, 24), 0], bend=[0, .02 * w, 0], head=[.02 * wave(t, T, 24), 0, .04 * w], nose=.5, ear_p=.1, tail_base=[.35, .10 * wave(t, T, 4), 0], tail_curl=[0, .1 * wave(t, T, 4, .2), 0]))
@act('fox', 'sniff', 4., True, what='sniffs along the ground')
def _(sk, t, T): p = mouth(sk, plus(pose(sk, 'eat'), dict(move=[0, .05, 0])), .09); return plus(plus(p, alive(t, T, blinks=(1.5,))), dict(neck=[0, .28 * wave(t, T, 1), 0], head=[.02 * wave(t, T, 16), .20 * wave(t, T, 1, .05), .05 * wave(t, T, 2)], nose=.8 * max(0, wave(t, T, 16)), breath=.7 * wave(t, T, 16), ear_p=.12, tail_base=[.15, .06 * wave(t, T, 2), 0], look_y=.4 * wave(t, T, 1, -.05)))
@act('fox', 'howl', 4.6, what='sits and calls')
def _(sk, t, T): k = c01(t, (0, 0), (1.0, 1), (3.6, 1), (4.4, 0), (T, 0)); v = k * (.75 + .25 * math.sin(2.6 * t)); s = math.sin(36 * t) * k; return plus(pose(sk, 'sit'), dict(neck=[-.42 * k, 0, 0], head=[-.55 * k + .004 * s, 0, 0], jaw=.34 * v, smile=-.7 * k, lid=.7 * k, ear_p=-.35 * k, breath=2 * hop(t, 0, 1.1, 1) - 1.5 * k, tongue_up=.3 * k))
# ---------------------------------------------------------------- faces: only the face moves, so they can lie over any movement
FACES = dict(blink=lambda t, T: dict(lid=pulse(t, .5)), curious=lambda t, T: dict(brow=1., tilt=.3, lid=-.08 + pulse(t, 2.1), ear_p=.22, ear_y=-.12, ear_ly=.25 * max(0, wave(t, T, 2)), nose=.6 * max(0, wave(t, T, 9)), look_y=.3 * wave(t, T, 1), smile=.15),
 happy=lambda t, T: dict(smile=1.2, low=.45, lid=.28 + pulse(t, 1.4, 3.2), brow=.45, jaw=.13 + .03 * wave(t, T, 5), tongue=.30, ear_y=.10, ear_p=.05 * wave(t, T, 2), snarl=.15), afraid=lambda t, T: dict(lid=-.16 + pulse(t, 2.6), brow=1.1, tilt=-.7, smile=-.7, jaw=.05 + .012 * wave(t, T, 26), ear_p=-.50, ear_y=.45, look_y=.35 * wave(t, T, 2), nose=.2, breath=.5 * wave(t, T, 7)),
 sad=lambda t, T: dict(lid=.40 + pulse(t, 2.4) * .6, brow=.45, tilt=-1.1, smile=-1.1, look_p=.45, ear_p=-.18, ear_y=.40, breath=1.2 * wave(t, T, 1)), surprised=lambda t, T: dict(lid=-.16 + pulse(t, 2.9), brow=1.5, jaw=.26, smile=-.25, ear_p=.28, ear_y=-.20, nose=.4),
 angry=lambda t, T: dict(frown=1.2, lid=.26, low=.25, snarl=1.3 + .1 * wave(t, T, 9), nose=1., jaw=.17 + .015 * wave(t, T, 20), smile=-.35, ear_p=-.50, ear_y=.35), sleepy=lambda t, T: dict(lid=.58 + .36 * max(0, wave(t, T, 1)) ** 2, low=.15, brow=-.35, jaw=.03, smile=.1, ear_y=.30, ear_p=-.14, breath=1.2 * wave(t, T, 1)))
FACE_OF = {}
def soft(m, k=.955): m.soften = k; return m
FACE_BONES = ('jaw', 'lid', 'lidlow', 'eye', 'brow', 'cheek', 'corner', 'nose', 'ear', 'tongue', 'rib', 'lip')
def main():
    sk = {}; pick = sys.argv[1:]; get = lambda a: sk.get(a) or sk.setdefault(a, Skel(a)); want = lambda a, n: a in (pick[:1] or [a]) and n in (pick[1:] or [n])
    for (a, n), (T, loop, f, ex) in MOVES.items():
        if not want(a, n): continue
        s = get(a); ex = dict(ex)
        if (a, n) in TRAVEL: q = TRAVEL[a, n]; ex['travel'] = leap_travel(q[0], *q[1:5], q[5])
        m = Move(s, T, loop, lambda t: f(s, t, T), 60); m.soften = ex.pop('soften', .955 if n in ('jump', 'pounce') or (a, n) in (('goat', 'hop'), ('goat', 'butt'), ('sheep', 'hop')) else 0); m.glide = ex.pop('glide', dict(cow=.17, sheep=.17, goat=.17).get(a, .07) if n in ('lie_down', 'get_up') and a not in CAT else 0); m.glide_at = (.05, .11) if a in ('sheep', 'cow', 'goat') else (.16, .34); m.glide_end = (.50, .58) if n == 'get_up' and a in ('sheep', 'cow', 'goat') else (2, 3); m.plants = n in ('lie_down', 'get_up', 'sit_down', 'stand_up'); m.solve().write(n, tol=.0016 if m.plants else .003, **ex)
    for a in ALL:
        if any(want(a, n) for n in ('walk_start', 'walk_stop', 'turn_l', 'turn_r', 'trot_stop')):
            s = get(a); sec, g = CLIPS[a, 'walk'][0](s); q = PAR[a, 'walk']; st, lg, du = q['stride'], q['legs'], q['duty']; ce = dict(front=q['centre']['front'], back=q['centre']['back'], w=q['width']['front']); li = dict(front=q['lift']['front'] * 1.2, back=q['lift']['back']); li = {k: v * (1.9 if a == 'cow' else 1.) for k, v in li.items()}; hl = HEEL.get(a, .65)
            if want(a, 'walk_start'): T, f, tr = planned(s, g, lg, du, li, sec, 2., lambda p: st * float(step(p, 0., 1.0)), lead=.25, centre=ce, heel=hl, w_in=lambda p: float(step(p, 0, 1.))); Move(s, T, False, f, 60).solve().write('walk_start', tol=.003, travel=tr, next='walk')
            if want(a, 'walk_stop'): T, f, tr = planned(s, g, lg, du, li, sec, 1.78, lambda p: st * (1 - float(step(p, .25, 1.6))), last=.85, hold=.45, begin='walk', centre=ce, heel=hl, w_in=lambda p: 1 - float(step(p, .5, 1.75))); Move(s, T, False, f, 60).solve().write('walk_stop', tol=.003, travel=tr, before='walk')
            for n, sg in (('turn_l', 1), ('turn_r', -1)):
                if want(a, n):
                    k = math.pi / 2 if a not in ('elephant', 'cow') else math.pi / 4; N = 2.78; T, f, tr = planned(s, g, lg if sg == 1 else {q: (lg[q[:-1] + ('r' if q[-1] == 'l' else 'l')]) for q in lg}, du, li, sec * .72, N, lambda p: .0, turn=lambda p: sg * k / 2.0 * float(step(p, 0, .5)) * (1 - float(step(p, 2.0, 2.5))), last=1.85, lead=.15, hold=.3, heel=.35, w_in=lambda p: .0, extra=lambda p: dict(bend=[0, sg * .22 * hop(p, -.1, 2.4, 1), 0], neck=[0, sg * .35 * hop(p, -.1, 2.3, 1), 0], head=[0, sg * .2 * hop(p, -.1, 2.2, 1), 0], look_y=sg * .4 * hop(p, -.1, 2.2, 1), tail_base=[0, -sg * .25 * hop(p, 0, 2.6, 1), 0], lid=pulse(p, .2))); Move(s, T, False, f, 60).solve().write(n, tol=.003, travel=tr)
            if (a, 'trot') in PAR and want(a, 'trot_stop'):  # slows from a trot: the weight runs forward onto the braced forelegs, the hindquarters sink, then it settles back
                sec, g = CLIPS[a, 'trot'][0](s); q = PAR[a, 'trot']; ce = dict(front=q['centre']['front'] - .04, back=q['centre']['back'] + .02, w=(q['width']['front'] + PAR[a, 'walk']['width']['front']) / 2); br = lambda p: hop(p, .35, 2.5, 1)
                T, f, tr = planned(s, g, q['legs'], q['duty'], dict(front=q['lift']['front'] * 1.5, back=q['lift']['back'] * 1.7), sec, 2.55, lambda p: q['stride'] * (1 - float(step(p, .0, 2.35))), last=1.55, hold=.55, begin='walk', centre=ce, heel=hl * .8, curl=.5, w_in=lambda p: 1 - float(step(p, .2, 2.0)), extra=lambda p: dict(move=[0, -.035 * br(p), -.035 * br(p) + .012 * hop(p, 2.0, 2.55, 1)], body=[-.035 * br(p), 0, 0], bend=[.05 * br(p), 0, 0], neck=[-.16 * br(p), 0, 0], head=[.13 * br(p), 0, 0], ear_p=-.1 * br(p))); soft(Move(s, T, False, f, 60), .955 if a not in ('lion', 'tiger') else 0).solve().write('trot_stop', tol=.003, travel=tr, before='trot', what='slows from a trot and stands')
        for n, f0 in FACES.items():
            if want(a, 'face_' + n):
                f = FACE_OF.get((a, n), f0); s = get(a); T = 1. if n == 'blink' else 4.; m = Move(s, T, True, lambda t: f(t, T), 60); m.bones(); m.face(); m.miss = {'-': np.zeros(1)}; m.R = {b: r for b, r in m.R.items() if b.startswith(FACE_BONES) and (n != 'blink' or b.startswith('lid'))}; m.sh = {b: r for b, r in m.sh.items() if b.startswith(FACE_BONES) and n != 'blink'}; m.write('face_' + n, tol=.003, face=True)
if __name__ == '__main__': import actions, group2; actions.main()
