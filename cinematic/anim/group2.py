"""Everything group 2 does besides steady gaits: polar bear, zebra, sheep, cow, goat. Registered next to group 1; run through actions.py."""
import actions as A
from actions import *
G2 = ('bear', 'zebra', 'sheep', 'cow', 'goat'); RUM = ('sheep', 'cow', 'goat'); ORD = ('zebra',) + RUM
A.ALL = A.ALL + G2; A.CAT = A.CAT + ('bear',); HEEL.update(bear=.5, zebra=.65, sheep=.6, cow=.5, goat=.65)
A.LOOK.update(bear=[(0, 0), (1.6, .45), (3.1, .45), (4.4, -.35), (5.8, -.35), (7, 0)], zebra=[(0, 0), (.8, .5), (2.4, .5), (3.0, -.45), (4.8, -.45), (5.6, 0), (7, 0)], sheep=[(0, 0), (.9, .35), (2.6, .35), (3.4, -.30), (5.4, -.30), (6.4, 0), (7, 0)], cow=[(0, 0), (1.6, .30), (3.6, .30), (4.8, -.20), (6.2, -.20), (7, 0)], goat=[(0, 0), (.5, .55), (1.7, .55), (2.1, -.5), (3.9, -.5), (4.4, .2), (5.8, .2), (7, 0)])
def chew(t, rate, k=1., side=1): w = TAU * rate * t; return dict(jaw=k * (.045 + .055 * (.5 - .5 * math.cos(w))), jaw_y=side * k * .085 * math.sin(w), smile=.12 * k * (.5 - .5 * math.cos(w)))  # round and round, not up and down
CH = dict(cow=7 / 7., sheep=11 / 7., goat=12 / 7.)  # loops of 7 s: whole chews
def flick(t, *w): return sum(hop(t, a, a + .30, 1) - .5 * hop(t, a + .26, a + .52, 1) for a in w)
def swish(t, *w): return sum(s * (hop(t, a, a + .9, 1) - .8 * hop(t, a + .55, a + 1.5, 1)) for a, s in w)
def hang(sk, p, fwd, down, both_=(0., 0.)):
    """where free fore feet are when the trunk is raised: below the shoulder, fwd ahead and down, in leg lengths"""
    q = {k: v for k, v in p.items() if k not in ('front_l', 'front_r')}; m = still(sk, q); m.bones(); D, Q = sk.fk(m.R, m.v('move'), m.sh); o = {}
    for i, s in enumerate('lr'): k = f'front_{s}'; L = sk.leg[k]; h = Q[L['n'][0]][0]; f = h + np.array([0, -(down - both_[i] * .3) * L['full'], (fwd + both_[i]) * L['full']]); o[k] = (f - L['r'][-1]) / sk.high
    return o
def raised(sk, base, pitch, k, hipz=0., hipy=0., bend=0., neck=0., head=0., fwd=.15, down=.80, fold=.9, w=(0., 0.), heel=0.):
    """stands up on the hind legs; k 0..1"""
    S = pose(sk, 'stand'); p = plus(base, dict(move=[0, hipy * k, hipz * k], body=[-pitch * k, 0, 0], bend=[bend * k, 0, 0], neck=[neck * k, 0, 0], head=[head * k, 0, 0])); h = hang(sk, p, fwd, down, w); g = float(step(k, 0., .55)); free = float(step(k, .02, .25))
    for s in 'lr': f = f'front_{s}'; q = np.asarray(S.get(f, {}).get('pos', [0, 0, 0]), float); p[f] = {**S.get(f, {}), 'pos': q * (1 - g) + h[f] * g + np.array([0, .10 * math.sin(math.pi * min(1, k / .55)) if k < .55 else 0, 0]), 'fold': fold * g, 'pitch': .7 * g, 'past': (.7 * g if sk.leg[f]['toe'] else 0.) - .04 * (1 - g), 'air': free, 'plant': 1. - free, 'scap': .2 * g}
    for s in 'lr': p[f'back_{s}'] = plus(S[f'back_{s}'], dict(pos=[0, 0, -hipz * 0 + .0], roll=heel * k, ratio=0.))
    return p
# ---------------------------------------------------------------- standing, looking
@act(G2, 'idle', 7., True)
def _(sk, t, T):
    a = sk.id; L = float(curve(A.LOOK[a], T)(t)); s = curve([(0, 0), (1.8, 1), (4.1, 1), (5.6, 0), (7, 0)], T)(t); p = head(pose(sk, 'stand'), .03 * wave(t, T, 2), L, -.10 * L); p = plus(p, dict(move=[.016 * (s - .5), -.004 * s, 0], body=[0, 0, -.018 * (s - .5)], bend=[0, .03 * L, .01 * s])); p = plus(p, alive(t, T, n=2 if a != 'sheep' else 4, blinks=dict(bear=(1.2, 3.4, 5.9), zebra=(.9, 2.7, 5.2), sheep=(1.4, 3.1, 5.8), cow=(1.9, 5.0), goat=(.6, 2.0, 4.2, 6.1))[a]))
    if a == 'bear': return plus(p, dict(neck=[.02 * wave(t, T, 1), .05 * wave(t, T, 2), 0], head=[0, .06 * wave(t, T, 2, .05), .03 * wave(t, T, 2)], nose=.5 * max(0, wave(t, T, 12)) * (2.2 < t < 4.2), ear_ly=.25 * flick(t, 3.6), lid=.08))
    if a == 'zebra': sw = swish(t, (.5, 1), (3.4, -1), (5.2, 1)); return plus(p, dict(tail_base=[.04 * abs(sw), .42 * sw, 0], tail_curl=[0, .45 * sw, 0], ear_ly=.5 * flick(t, 1.6, 4.9), ear_ry=.45 * flick(t, 3.3), back_r=dict(roll=.34 * s, pos=[0, 0, .05 * s], bias=.1 * s), nose=.3 * s))
    if a == 'cow': sw = swish(t, (.7, 1), (4.3, -1)); return plus(plus(p, chew(t, CH[a], float(step(t, 1., 1.6)) * (1 - float(step(t, 5.2, 5.9))))), dict(tail_base=[.05 * abs(sw), .36 * sw, 0], tail_curl=[.02, .40 * sw, 0], ear_ly=.5 * flick(t, 1.2, 5.3), ear_ry=.5 * flick(t, 1.25, 3.7), ear_lu=.35 * flick(t, 1.2), ear_ru=.35 * flick(t, 3.7), lid=.14, back_l=dict(roll=.25 * s)))
    if a == 'sheep': return plus(plus(p, chew(t, CH[a], float(step(t, 3.4, 3.8)) * (1 - float(step(t, 5.8, 6.3))))), dict(ear_lu=.45 * flick(t, 1.1, 4.4), ear_ru=.45 * flick(t, 2.9, 4.45), tail_base=[0, .25 * math.sin(26 * t) * hop(t, 2.2, 3.1, 1), 0], lid=.08))
    return plus(p, dict(head=[0, 0, .10 * wave(t, T, 1)], ear_lu=.35 * flick(t, .8, 5.0), ear_ry=.5 * flick(t, 2.3), ear_ru=.3 * flick(t, 4.2), tail_base=[-.05, .5 * math.sin(30 * t) * (hop(t, 1.0, 1.7, 1) + hop(t, 4.6, 5.3, 1)), 0], back_l=dict(roll=.25 * s)))
@act(G2, 'look', dict(bear=5.4, zebra=4.6, sheep=4.6, cow=6., goat=4.4), what='hears something and looks')
def _(sk, t, T):
    a = sk.id; u = t / T * 5; k = dict(bear=.75, zebra=1., sheep=.85, cow=.7, goat=1.)[a]; y = c01(u, (0, 0), (.45, .05), (.85, .85), (2.3, .85), (2.9, -.75), (4.1, -.7), (4.9, 0)) * k; up = c01(u, (0, 0), (.4, 1), (4.0, .9), (4.9, 0)); p = head(pose(sk, 'stand'), dict(bear=-.30, zebra=-.16, sheep=-.20, cow=-.26, goat=-.14)[a] * up, y, -.12 * y); p = plus(p, dict(move=[0, .008 * up, 0], bend=[-.02 * up, .12 * y, 0], brow=.7 * up, lid=pulse(t, .5, T * .5, T * .86) - .06 * up, tail_base=[.05 * up, -.1 * y, 0], nose=.5 * up * max(0, math.sin(14 * t)))); p = plus(p, dict(ear_up=.28 * up, ear_y=-.22 * up) if a in RUM else dict(ear_p=.18 * up, ear_y=-.08 * up)); return plus(p, alive(t, T, n=2))
# ---------------------------------------------------------------- down and up
@act('bear', 'sit_down', 2.1)
def _(sk, t, T): return plus(flow([(0, pose(sk, 'stand')), (1.75, pose(sk, 'sit')), (T, pose(sk, 'sit'))])(t), dict(lid=pulse(t, .6), head=[.10 * hop(t, .1, 1.5, 1), 0, 0], breath=-hop(t, 1.3, 2.1, 1)))
@act('bear', 'sit', 6., True, what='sits like a big dog and looks around')
def _(sk, t, T): L = curve([(0, 0), (1.5, .4), (2.8, .4), (4.0, -.35), (5.2, -.35), (6, 0)], T)(t); p = head(pose(sk, 'sit'), .03 * wave(t, T, 2), L, -.10 * L); return plus(plus(p, alive(t, T, k=1.3, blinks=(1.1, 3.6))), dict(body=[0, 0, .015 * wave(t, T, 1)], lid=.12, nose=.4 * max(0, wave(t, T, 9)) * (1.4 < t < 3)))
@act('bear', 'stand_up', 1.9)
def _(sk, t, T): return plus(flow([(0, pose(sk, 'sit')), (1.6, pose(sk, 'stand')), (T, pose(sk, 'stand'))])(t), dict(head=[.14 * hop(t, .0, 1.3, 1), 0, 0], lid=pulse(t, .3)))
@act('bear', 'lie_down', 2.9, what='lets itself down, forequarters first, with a sigh')
def _(sk, t, T):
    S, L = pose(sk, 'stand'), pose(sk, 'lie'); m = plus(mix(S, L, .55), dict(body=[.14, 0, 0], neck=[.15, 0, 0])); m = {**m, **{f: mix(S.get(f, {}), L[f], .7) for f in ('front_l', 'front_r')}}; return plus(flow([(0, S), (T * .48, m), (T * .88, L), (T, L)])(t), dict(lid=.3 * hop(t, .2, T, 1), breath=-1.4 * hop(t, 2.0, 2.9, 1), head=[.06 * hop(t, 1.9, 2.8, 1), 0, 0]))
@act('bear', 'get_up', 2.5)
def _(sk, t, T):
    S, L = pose(sk, 'stand'), pose(sk, 'lie'); m = plus(mix(L, S, .5), dict(body=[-.16, 0, 0], neck=[-.1, 0, 0])); [m.__setitem__(f, mix(L[f], S[f], .8)) for f in FEET if f[0] == 'f']; return plus(flow([(0, L), (T * .46, m), (T * .9, S), (T, S)])(t), dict(head=[.10 * hop(t, 0, T * .5, 1), 0, 0]))
def one_knee(K, S, k, on, up):
    """half way between kneeling and standing: one fore foot already stands, the other leg still kneels"""
    p = mix(K, S, k); p[on] = dict(S[on]); p[up] = dict(K[up]); return p
DOWN = dict(cow=(4.8, 4.6), sheep=(3.1, 3.0), goat=(3.0, 2.8))
@act(RUM, 'lie_down', {a: x[0] for a, x in DOWN.items()}, what='fore knees first, then the hindquarters')
def _(sk, t, T):
    S, K, L = (pose(sk, n) for n in ('stand', 'kneel', 'lie')); sn = plus(S, dict(neck=[.42 if sk.id == 'cow' else .30, 0, 0], move=[0, -.02, -.01])); q = one_knee(K, sn, .5, 'front_r', 'front_l'); lift = {f: dict(pos=[0, (.07 if sk.id == 'cow' else .11) * hop(t, T * a, T * (a + .18), 1), 0]) for f, a in (('front_l', .15), ('front_r', .32))}; return plus(plus(flow([(0, S), (T * .17, sn), (T * .33, q), (T * .50, K), (T * .62, plus(K, dict(move=[.02, 0, 0]))), (T * .93, L), (T, L)])(t), lift), dict(lid=.25 * hop(t, .3, T, 1) + pulse(t, T * .4), breath=-1.2 * hop(t, T * .8, T, 1), nose=.4 * hop(t, T * .1, T * .3, 1), tail_base=[0, .2 * math.sin(3 * t) * hop(t, 0, T * .8, 1), 0]))
@act(RUM, 'get_up', {a: x[1] for a, x in DOWN.items()}, what='swings the head forward, hindquarters first, then off the knees')
def _(sk, t, T):
    S, K, L = (pose(sk, n) for n in ('stand', 'kneel', 'lie')); lunge = plus(L, dict(neck=[.16, 0, 0], head=[-.24, 0, 0], move=[0, .05, .05], body=[.05, 0, 0])); q = one_knee(K, S, .5, 'front_l', 'front_r'); lift = {f: dict(pos=[0, (.07 if sk.id == 'cow' else .11) * hop(t, T * a, T * (a + .19), 1), 0]) for f, a in (('front_l', .55), ('front_r', .73))}; return plus(plus(flow([(0, L), (T * .16, lunge), (T * .48, K), (T * .56, K), (T * .74, q), (T * .92, S), (T, S)])(t), lift), dict(head=[.10 * hop(t, T * .5, T * .85, 1), 0, 0], lid=pulse(t, .2, T * .7), ear_up=.12 * hop(t, T * .6, T, 1)))
@act('zebra', 'lie_down', 3.1)
def _(sk, t, T):
    S, L = pose(sk, 'stand'), pose(sk, 'lie'); m = mix(S, L, .62); [m.__setitem__(f, mix(S.get(f, {}), L[f], .15)) for f in FEET if f[0] == 'b']; m = plus(m, dict(body=[.18, 0, 0], move=[0, .18, 0], neck=[.25, 0, 0])); return plus(flow([(0, S), (T * .22, plus(S, dict(move=[0, -.06, -.02], neck=[.45, 0, 0]))), (T * .55, m), (T * .93, L), (T, L)])(t), dict(lid=.25 * hop(t, .2, T, 1), ear_y=.2 * hop(t, .5, T, 1)))
@act('zebra', 'get_up', 2.3, what='fore legs first, then a push from behind')
def _(sk, t, T):
    S, L = pose(sk, 'stand'), pose(sk, 'lie'); m = plus(mix(L, S, .52), dict(body=[-.34, 0, 0], move=[0, .03, -.05], neck=[-.10, 0, 0])); [m.__setitem__(f, dict(pos=[0, 0, .20], past=-.1)) for f in FEET if f[0] == 'f']; return plus(flow([(0, L), (T * .46, m), (T * .9, S), (T, S)])(t), dict(head=[.12 * hop(t, 0, T * .5, 1), 0, 0], ear_p=.1))
@act(G2, 'rest', 7., True, what='lies awake; cow, sheep and goat chew the cud')
def _(sk, t, T):
    a = sk.id; L = curve(A.LOOK[a], T)(t) * .7; p = head(pose(sk, 'lie'), .025 * wave(t, T, 2), L, -.10 * L); p = plus(p, alive(t, T, k=1.3, blinks=(.9, 3.2, 5.5)))
    if a in RUM: p = plus(plus(p, chew(t, CH[a], .9)), dict(lid=.28, ear_lu=.30 * flick(t, 2.0), ear_ru=.30 * flick(t, 4.6), ear_up=-.06, tail_curl=[0, .12 * wave(t, T, 1), 0]))
    elif a == 'zebra': p = plus(p, dict(lid=.12, ear_ly=.4 * flick(t, 1.7, 5.1), tail_curl=[0, .2 * wave(t, T, 1), 0]))
    else: p = plus(p, dict(lid=.18, nose=.3 * max(0, wave(t, T, 7))))
    return p
@act(G2, 'sleep', 6., True)
def _(sk, t, T):
    a = sk.id; b = wave(t, T, 1)
    if a == 'bear': p = mouth(sk, plus(pose(sk, 'lie'), dict(neck=[.15, .18, 0], head=[.0, .10, .12])), .075, dict(neck=1., head=-.35)); p = plus(p, dict(ear_p=-.1))
    elif a == 'zebra': p = mouth(sk, plus(pose(sk, 'lie'), dict(neck=[.7, .20, 0], head=[-.5, .1, 0])), .06, dict(neck=1.), lo=-.8, hi=.9); p = plus(p, dict(ear_y=.25, ear_p=-.15))
    else: y = dict(cow=(.75, .55), sheep=(.25, .15), goat=(.85, .6))[a]; p = mouth(sk, plus(pose(sk, 'lie'), dict(neck=[.45, y[0], 0], head=[-.2, y[1], -.1], bend=[0, .10 * (y[0] > .5), 0])), dict(cow=.24, sheep=.10, goat=.26)[a], dict(neck=1.), lo=-.9, hi=1.1); p = plus(p, dict(ear_up=-.20, ear_y=.12))
    return plus(p, dict(lid=1., low=.5, breath=1.8 * b, belly=[.022 * b, 0, 0], move=[0, .003 * b, 0], neck=[-.010 * b, 0, 0], bend=[-.008 * b, 0, 0]))
# ---------------------------------------------------------------- food and water
@act('bear', 'eat', 6., True, what='holds the food down and tears pieces off')
def _(sk, t, T):
    E = pose(sk, 'eat'); up = curve([(0, 0), (3.4, 0), (4.1, 1), (5.2, 1), (5.9, 0), (6, 0)], T)(t); tug = curve([(0, 0), (.7, 1), (1.2, 0), (2.0, 1), (2.6, 0), (3.1, .7), (3.4, 0), (6, 0)], T)(t); ch = max(0, wave(t, T, 10)) ** .8; rise = plus(pose(sk, 'low'), dict(front_l=dict(pos=[.05, 0, .06]), front_r=dict(pos=[-.05, 0, .06]))); p = mix(E, rise, up); sd = 1 if t < 1.5 else -1; return plus(plus(p, alive(t, T, blinks=(1.5, 4.5))), dict(neck=[-.14 * tug * (1 - up), .08 * tug * sd, 0], head=[.08 * tug, 0, .18 * tug * sd * (1 - up)], move=[0, .015 * tug, -.04 * tug * (1 - up)], jaw=.05 + .22 * ch, snarl=.45 * tug * (1 - up), lid=.2 * (1 - up), tongue=.25 * up * max(0, wave(t, T, 4))))
@act('zebra', 'eat', 6., True, what='grazes, lifts the head to watch while chewing')
def _(sk, t, T):
    E = pose(sk, 'eat'); up = curve([(0, 0), (3.5, 0), (4.0, 1), (5.3, 1), (5.9, 0), (6, 0)], T)(t); tug = sum(hop(t, a, a + .45, 1) for a in (.4, 1.3, 2.1, 2.9)); ch = .5 + .5 * wave(t, T, 11); side = wave(t, T, 1); S = plus(pose(sk, 'stand'), dict(front_l=E['front_l'], front_r=E['front_r'])); p = mix(E, {**S, 'front_l': E['front_l'], 'front_r': E['front_r']}, up * .72); return plus(plus(p, alive(t, T, blinks=(1.8, 4.4))), dict(neck=[-.05 * tug, .07 * side * (1 - up), 0], head=[.10 * tug, .05 * side, .05 * tug], jaw=.03 + .10 * ch, jaw_y=.03 * wave(t, T, 11, .2), nose=.5 * ch, smile=.2 * ch, lid=.2 * (1 - up), ear_p=.15 * up, ear_ly=.4 * flick(t, 1.0), ear_ry=.4 * flick(t, 2.6), tail_base=[0, .35 * swish(t, (.6, 1), (3.0, -1)), 0], tail_curl=[0, .4 * swish(t, (.65, 1), (3.05, -1)), 0]))
@act(RUM, 'eat', 7., True, what='grazes: pulls, chews, moves the head to the next tuft')
def _(sk, t, T):
    a = sk.id; E = pose(sk, 'eat'); n = dict(cow=5, sheep=9, goat=8)[a]; u = (n * t / T) % 1; tug = math.sin(math.pi * u) ** 2 if u < 1 else 0; side = wave(t, T, 1); up = curve([(0, 0), (4.8, 0), (5.4, 1), (6.3, 1), (6.9, 0), (7, 0)], T)(t) * dict(cow=.0, sheep=.55, goat=.75)[a]; S = {**pose(sk, 'stand'), 'front_l': E['front_l'], 'front_r': E['front_r']}; p = mix(E, S, up); w = TAU * dict(cow=9, sheep=17, goat=16)[a] * t / T
    return plus(plus(p, alive(t, T, blinks=(1.5, 4.0))), dict(neck=[-.05 * tug, .12 * side * (1 - up), 0], head=[.10 * tug * (1 - up), .08 * side, .06 * wave(t, T, n)], jaw=.03 + .09 * (.5 - .5 * math.cos(w)), jaw_y=.06 * math.sin(w), tongue=(.55 * tug if a == 'cow' else .0), nose=.3 * tug, lid=.18, ear_lu=.35 * flick(t, 1.4, 4.1), ear_ru=.35 * flick(t, 2.7, 5.6), ear_y=.08, tail_base=[.0, (.35 if a == 'cow' else .15) * swish(t, (.8, 1), (3.9, -1)), 0], tail_curl=[0, .35 * swish(t, (.85, 1), (3.95, -1)), 0]))
@act(G2, 'drink', 6., True)
def _(sk, t, T):
    a = sk.id; s = .5 + .5 * wave(t, T, 14 if a == 'bear' else 7); p = plus(plus(pose(sk, 'eat'), alive(t, T, blinks=(2., 4.6))), dict(lid=.2, tail_base=[0, .15 * wave(t, T, 1), 0]))
    return plus(p, dict(jaw=.10 + .05 * s, tongue=.25 + .7 * s, tongue_up=-.5 + .7 * s, head=[.02 * s, 0, 0]) if a == 'bear' else dict(jaw=.03 + .03 * s, nose=.4 * s, neck=[-.01 * s, 0, 0], **(dict(ear_p=.15 * wave(t, T, 7)) if a == 'zebra' else dict(ear_y=.08 * wave(t, T, 7)))))
@act(RUM, 'chew', 7., True, what='chews the cud standing, eyes half shut')
def _(sk, t, T): a = sk.id; sw = hop(t, 6.0, 6.8, 1); return plus(plus(plus(pose(sk, 'stand'), alive(t, T, blinks=(1.2, 3.8))), chew(t, CH[a], 1.15 * (1 - .9 * sw))), dict(neck=[.06 - .06 * sw, .05 * wave(t, T, 1), 0], head=[-.02 - .04 * sw, .04 * wave(t, T, 1), .03 * wave(t, T, 2)], lid=.34, low=.15, ear_up=-.10, ear_lu=.35 * flick(t, 2.3), ear_ru=.35 * flick(t, 4.9), move=[.012 * wave(t, T, 1), 0, 0], tail_base=[0, .25 * swish(t, (1.1, 1)), 0], tail_curl=[0, .3 * swish(t, (1.15, 1)), 0]))
# ---------------------------------------------------------------- shared small things, each in its own rhythm
SH = dict(bear=(3.0, 3.4, 1.15), zebra=(2.4, 5.0, .95), sheep=(1.9, 6.5, .9), cow=(2.8, 3.9, .85), goat=(1.9, 7.0, 1.))
@act(G2, 'shake', {a: x[0] for a, x in SH.items()}, what='shakes its coat from nose to tail')
def _(sk, t, T):
    a = sk.id; f, k = SH[a][1:]; e = lambda d: hop(t, .12 + d, T * .74 + d, 1); w = lambda d: k * math.sin(TAU * f * (t - d)) * e(d); return plus(pose(sk, 'stand'), dict(move=[.006 * w(.1), -.03 * e(0), 0], head=[.12 * e(0), .05 * w(0), .42 * w(0)], neck=[.10 * e(0), .05 * w(.02), 0], neck_2=[0, 0, .18 * w(.04)], withers=[0, 0, .10 * w(.10)], chest=[0, 0, .09 * w(.15)], loin=[0, 0, .08 * w(.20)], body=[0, 0, .07 * w(.27)], tail_base=[.1 * e(.3), .35 * w(.33), 0], tail_curl=[0, .25 * w(.38), 0], lid=.95 * e(0) ** .4, **(dict(ear_up=.55 * w(.04), ear_y=.25 * w(.06)) if a in RUM else dict(ear_y=.3 * w(.03), ear_p=-.2 * e(0))), smile=.2 * w(.05), jaw=.03, loose=1.6, **both('front', pos=[.045, 0, .02]), **both('back', pos=[.035, 0, -.02])))
@act(RUM, 'head_shake', dict(sheep=1.7, cow=2.2, goat=1.6), what='shakes off a fly')
def _(sk, t, T): f = dict(sheep=6., cow=3.8, goat=6.5)[sk.id]; e = hop(t, .1, T * .85, 1); w = math.sin(TAU * f * t) * e; v = math.sin(TAU * f * t - .9) * e; return plus(pose(sk, 'stand'), dict(neck=[.10 * e, .04 * w, 0], head=[.10 * e, .06 * w, .40 * w], ear_up=.60 * v, ear_y=.2 * e, lid=.9 * e ** .5, jaw=.03 * e, loose=1.6))
@act(G2, 'startle', dict(bear=2.8, zebra=2.1, sheep=1.9, cow=2.6, goat=1.9), what='startles, then relaxes')
def _(sk, t, T):
    a = sk.id; j = hop(t, .14, .50, 1); m = dict(bear=.5, zebra=1.1, sheep=1.1, cow=.7, goat=1.2)[a]; k = c01(t, (0, 0), (.12, 0), (.40, 1), (T * .55, .85), (T - .15, 0), (T, 0)); p = plus(pose(sk, 'stand'), dict(move=[0, (-.06 * k + .05 * j) * m, -.05 * k * m], body=[-.05 * k * m, 0, 0], bend=[.05 * k, 0, 0], neck=[-.20 * k, 0, 0], head=[.14 * k, 0, 0], brow=1. * k, lid=-.15 * k + pulse(t, T * .62), jaw=.05 * k, nose=.6 * k, tail_base=[.25 * k if a != 'bear' else 0, 0, 0], **(dict(ear_up=.3 * k, ear_y=.15 * k) if a in RUM else dict(ear_p=.15 * k))))
    for f in FEET: p[f] = plus(p.get(f, {}), dict(pos=[(.035 if f[-1] == 'l' else -.035) * k, .05 * m * j * (f[0] == 'f'), (.03 if f[0] == 'f' else -.03) * k], plant=-float(step(j, 0, .3)) * (f[0] == 'f')))
    return p
# ---------------------------------------------------------------- polar bear
@act('bear', 'special', 7.4, what='rises on its hind legs and looks over the ice')
def _(sk, t, T):
    k = c01(t, (0, 0), (.5, 0), (2.0, 1), (5.2, 1), (6.7, 0), (T, 0)); cr = hop(t, .05, 1.0, 1) + .6 * hop(t, 6.2, 7.2, 1); s = math.sin(2.1 * t) * k; L = c01(t, (0, 0), (2.4, 0), (3.1, .5), (3.9, .5), (4.5, -.45), (5.1, -.2), (6.0, 0), (T, 0)); p = raised(sk, plus(pose(sk, 'stand'), dict(move=[0, -.05 * cr, -.04 * cr], bend=[.05 * cr, 0, 0])), 1.22, k, hipz=-.02, hipy=-.05, bend=-.10, neck=.34, head=-.22, fwd=.22, down=.84, fold=.55, w=(.03 * s, -.03 * s)); return plus(p, dict(body=[.02 * s, 0, .02 * s], neck=[0, .5 * L, 0], head=[-.05 * k, .5 * L, 0], look_y=.5 * L, nose=.7 * k * max(0, math.sin(15 * t)), breath=math.sin(3 * t) * k, brow=.4 * k, lid=pulse(t, 1.2, 3.5, 6.0), ear_p=.12 * k))
@act('bear', 'swim', 1.5, True, stride=.95, water=.70, what='paddles with the fore paws, hind legs trail as a rudder. water: height of the surface')
def _(sk, t, T):
    u = t / T; p = dict(move=[.012 * W(u, 1), -.28 + .012 * W(u, 2, .1), 0], body=[.02 + .015 * W(u, 2), .03 * W(u, 1), .06 * W(u, 1, .05)], bend=[-.04, .04 * W(u, 1, .1), -.03 * W(u, 1)], neck=[-.20 + .02 * W(u, 2), -.05 * W(u, 1), 0], head=[.14, -.05 * W(u, 1), -.05 * W(u, 1)], breath=W(u, 1), lid=.10 + pulse(t, .7), nose=.5, ear_p=-.15, smile=.1)
    for s, g, o in (('l', 1, 0.), ('r', -1, .5)):
        v = (u + o) % 1; c, d = math.cos(TAU * v), math.sin(TAU * v); p['front_' + s] = dict(pos=[.02 * g, .33 + .16 * d, .16 + .38 * c], fold=.55 + .75 * (.5 + .5 * d) ** 2, pitch=.45 + .55 * d, roll=0., air=1., plant=0., yaw=-.2 * g, rise=.03 * d); e, h = math.cos(TAU * v + .6), math.sin(TAU * v + .6); p['back_' + s] = dict(pos=[.06 * g, .33 + .05 * h, -.34 + .10 * e], bias=.25, pitch=1.1 + .2 * h, air=1., plant=0., yaw=.15 * g)
    return p
@act('bear', 'sniff', 4.6, True, what='lifts the nose and tests the wind')
def _(sk, t, T): n = max(0, wave(t, T, 18)) ** 1.5; w = wave(t, T, 1); return plus(plus(pose(sk, 'stand'), alive(t, T, blinks=(2.3,))), dict(neck=[-.34 + .05 * wave(t, T, 2), .22 * w, 0], head=[-.16 + .02 * n, .16 * w, .06 * w], nose=1.1 * n, jaw=.03 + .02 * n, breath=.8 * wave(t, T, 18), lid=.25, ear_p=.08, move=[.01 * w, .006, .01]))
@act('bear', 'track', 4., True, what='follows a scent on the ground')
def _(sk, t, T): p = mouth(sk, plus(pose(sk, 'eat'), dict(move=[0, .03, 0])), .08); n = max(0, wave(t, T, 15)); return plus(plus(p, alive(t, T, blinks=(1.5,))), dict(neck=[0, .28 * wave(t, T, 1), 0], head=[.02 * n, .18 * wave(t, T, 1, .05), .05 * wave(t, T, 2)], nose=.9 * n, breath=.7 * wave(t, T, 15), look_y=.3 * wave(t, T, 1, -.05)))
@act('bear', 'smash', 3.4, what='rears and breaks the ice with both fore paws')
def _(sk, t, T):
    k = c01(t, (0, 0), (.45, -.0), (1.05, 1), (1.18, 1), (1.42, 0), (T, 0)); hit = c01(t, (0, 0), (1.38, 0), (1.46, 1), (2.4, .7), (T - .2, 0), (T, 0)); cr = hop(t, .05, .9, 1); p = raised(sk, plus(pose(sk, 'stand'), dict(move=[0, -.06 * cr - .10 * hit, -.05 * cr + .03 * hit], body=[.12 * hit, 0, 0], bend=[.08 * hit, 0, 0], neck=[.30 * hit, 0, 0], head=[-.12 * hit, 0, 0])), .62, k, hipy=-.06, neck=.30, fwd=.42, down=.66, fold=.5); return plus(p, dict(jaw=.10 * k + .12 * hit, snarl=.4 * hit, nose=.5 * hit * max(0, math.sin(16 * t)), brow=.4 * k, lid=pulse(t, 1.42), ear_p=-.15 * k + .1 * hit, breath=-1.5 * hop(t, 1.3, 1.9, 1)))
@act('bear', 'play', 4.4, what='bows, bounces and bats with a paw')
def _(sk, t, T):
    S, B = pose(sk, 'stand'), pose(sk, 'bow'); b = hop(t, .8, 1.2, 1); q = hop(t, 1.9, 2.5, 1) + hop(t, 2.5, 3.1, 1); p = flow([(0, S), (.6, B), (1.5, B), (1.85, plus(S, dict(move=[0, -.05, -.05]))), (3.2, plus(S, dict(move=[0, -.05, -.05]))), (4.1, S), (T, S)])(t)
    if 1.85 < t < 3.2: f = np.asarray(p['front_l'].get('pos', [0, 0, 0]), float); p['front_l'] = {**p['front_l'], 'pos': f + [.02 * q - .06 * math.sin(10 * t) * q, .42 * q, .22 * q], 'fold': 1.0 * q, 'pitch': .5 * q, 'air': min(1., q * 2), 'plant': float(q < .02)}
    return plus(p, dict(move=[-.03 * float(step(t, 1.6, 1.9)) * (1 - float(step(t, 3.1, 3.5))), .05 * b, 0], body=[-.05 * b - .05 * q, 0, -.03 * q], head=[0, .20 * math.sin(2.8 * t), .28 * math.sin(2.2 * t) * hop(t, .2, 4, 1)], jaw=.22 * hop(t, .3, 3.8, 1), tongue=.3 * hop(t, .5, 3.4, 1), smile=1. * hop(t, .2, 4., 1), ear_p=.1, lid=pulse(t, .5, 3.1)))
@act('bear', 'roar', 3.8, what='huffs and roars')
def _(sk, t, T): r = c01(t, (0, 0), (.7, 0), (1.15, 1), (2.3, .9), (3.0, 0), (T, 0)); d = hop(t, 0, 1.1, 1); s = math.sin(33 * t) * r; return plus(pose(sk, 'stand'), dict(move=[0, -.03 * r, .03 * r - .03 * d], bend=[.06 * r - .04 * d, 0, 0], neck=[-.12 * d - .05 * r + .006 * s, 0, 0], head=[.05 * d - .28 * r, .04 * s, 0], jaw=.62 * r + .02 * s, snarl=.8 * r, smile=-.4 * r, nose=.8 * r, frown=.6 * r, lid=.35 * r, low=.3 * r, ear_p=-.35 * r, tongue=.3 * r, breath=2.5 * d - 2 * r + .3 * s, front_l=dict(pos=[.02, 0, .0])))
@act('bear', 'stretch', 5.4, what='long stretch and yawn')
def _(sk, t, T):
    S, B = pose(sk, 'stand'), pose(sk, 'bow'); y = c01(t, (0, 0), (1.5, 0), (2.3, 1), (3.0, 1), (3.7, 0), (T, 0)); return plus(flow([(0, S), (1.4, B), (3.4, B), (4.9, S), (T, S)])(t), dict(neck=[-.10 * y, 0, 0], head=[-.20 * y, 0, 0], jaw=.66 * y, tongue=.6 * y, tongue_up=.5 * y, lid=.95 * min(1, 1.3 * y), low=.5 * y, snarl=.4 * y, ear_p=-.3 * y, breath=2 * y))
# ---------------------------------------------------------------- zebra
def heels(sk, t, T, h, z, t0, ta, t1, pitch, tail=.8):
    """kicks out behind with both hind legs: weight forward, rump up, legs fold, shoot out, fold, land"""
    k = c01(t, (0, 0), (t0, 0), (ta, 1), (t1, 0), (T, 0)); out = c01(t, (0, 0), (ta - .13, 0), (ta, 1), (ta + .10, .85), (t1 - .05, 0), (T, 0)); cr = hop(t, .05, t0 + .12, 1) + .5 * hop(t, t1 - .1, t1 + .45, 1); S = pose(sk, 'stand'); p = plus(S, dict(move=[0, -.06 * cr + .05 * k, .05 * k - .02 * cr], body=[pitch * k - .03 * cr, 0, 0], bend=[-.10 * k + .05 * cr, 0, 0], neck=[.32 * k + .10 * cr, 0, 0], head=[-.05 * k, 0, 0], tail_base=[tail * k, .1 * math.sin(9 * t) * k, 0], tail_curl=[.2 * k, 0, 0]))
    for s, g in (('l', 1), ('r', -1)): f = min(1, k * 1.25); p['back_' + s] = dict(pos=[.02 * g * k, h * f * (.72 + .28 * out), -.02 + z * out - .06 * (f - out)], air=min(1., k * 3), plant=float(k < .01), pitch=.9 * f - .3 * out, past=.9 * (f - .7 * out), roll=0., ratio=1. - out, bias=.35 * (f - out))
    return p, k, out, cr
@act('zebra', 'special', 2.6, what='kicks out with both hind legs')
def _(sk, t, T): p, k, out, cr = heels(sk, t, T, .92, -.86, .42, .86, 1.36, .50); return plus(p, dict(ear_p=-.5 * max(k, cr * .7), ear_y=.25 * k, snarl=.5 * k, nose=.6 * k, frown=.6 * k, lid=.1 * k, jaw=.05 * k))
@act('zebra', 'rear', 4., what='rears and strikes')
def _(sk, t, T):
    k = c01(t, (0, 0), (.45, 0), (1.25, 1), (2.3, .97), (3.1, 0), (T, 0)); cr = hop(t, .1, .9, 1) + .7 * hop(t, 2.9, 3.6, 1); w = math.sin(9 * t) * k; p = raised(sk, plus(pose(sk, 'stand'), dict(move=[0, -.07 * cr, -.03 * cr], bend=[.05 * cr, 0, 0])), .92, k, hipz=-.10, hipy=-.07, bend=-.08, neck=.42, head=-.12, fwd=.32, down=.60, fold=1.4, w=(.14 * w, -.14 * w)); return plus(p, dict(jaw=.16 * k, nose=.8 * k, brow=.4 * k, ear_p=-.45 * k, tail_base=[.35 * k, .1 * math.sin(4 * t), 0]))
@act('zebra', 'bark', 3., what='calls: a barking bray')
def _(sk, t, T): k = hop(t, .1, 2.8, 1) ** .6; b = max(0, math.sin(TAU * 2.1 * (t - .35))) ** .7 * (.4 < t < 2.5); return plus(pose(sk, 'stand'), dict(neck=[-.06 * k + .05 * b, 0, 0], head=[-.20 * k - .06 * b, 0, 0], jaw=.05 * k + .22 * b, nose=.8 * b, smile=-.3 * b, ear_p=.12 * k - .1 * b, lid=.2 * b, breath=1.5 * hop(t, 0, .5, 1) - 1.4 * b, move=[0, 0, .01 * b]))
@act('zebra', 'swish', 5., True, what='drives off flies: tail, ears, a stamp')
def _(sk, t, T):
    s = wave(t, T, 5); f = hop(t, 2.5, 3.05, 1); p = plus(plus(pose(sk, 'stand'), alive(t, T, blinks=(1.1, 3.4))), dict(tail_base=[.10 + .06 * abs(s), .55 * s, 0], tail_curl=[.05, .60 * wave(t, T, 5, .12), 0], ear_ly=.5 * flick(t, .6, 2.0, 3.9), ear_ry=.5 * flick(t, 1.3, 3.1), head=[.03 * f, .10 * wave(t, T, 1), .06 * wave(t, T, 2)], neck=[.03, .06 * wave(t, T, 1), 0])); q = np.asarray(p['front_r'].get('pos', [0, 0, 0]), float); p['front_r'] = {**p['front_r'], 'pos': q + [0, .16 * f, .03 * f], 'fold': 1.2 * f, 'past': .8 * f - .04, 'pitch': .6 * f, 'air': min(1., 3 * f), 'plant': float(f < .01)}; return p
@act('zebra', 'nibble', 6., True, what='grooms a friend: nibbles along mane and withers')
def _(sk, t, T): y = .42 + .16 * wave(t, T, 1); n = .5 + .5 * wave(t, T, 26); return plus(plus(pose(sk, 'stand'), alive(t, T, blinks=(2.2,))), dict(neck=[.14, y, 0], head=[.10 + .02 * n, .5 * y, -.16], bend=[0, .10, 0], jaw=.03 + .05 * n, snarl=.35 * n, nose=.5 * n, lid=.45, low=.2, ear_y=.3, tail_base=[0, .3 * swish(t, (1., 1), (4., -1)), 0]))
MOVES['zebra', 'doze'] = (7., True, MOVES['horse', 'doze'][2], dict(what='sleeps on its feet, one hind leg resting'))
# ---------------------------------------------------------------- sheep
def voice(sk, t, T, a0, a1, f, op, lift): k = c01(t, (0, 0), (a0, .1), (a0 + .2, 1), (a1, .85), (a1 + .3, 0), (T, 0)); s = math.sin(TAU * f * t) * k; return k, s, plus(pose(sk, 'stand'), dict(neck=[-.35 * lift * k, 0, 0], head=[-.65 * lift * k + .006 * s, 0, 0], jaw=op * k + .025 * s, breath=1.6 * hop(t, 0, a0 + .25, 1) - 1.6 * k + .2 * s, belly=[-.03 * k, 0, 0], tongue=.12 * k, tongue_up=.2 * k))
@act('sheep', 'special', 2.6, what='bleats')
def _(sk, t, T): k, s, p = voice(sk, t, T, .5, 1.6, 9, .24, .30); return plus(p, dict(ear_up=.10 * k, ear_y=.18 * k, lid=.15 * k, nose=.4 * k))
def bounce(sk, t, T, times, h, stiff=1., twist=0.):
    """all four feet leave the ground together, legs hanging straight"""
    p = pose(sk, 'stand'); up = cr = tw = 0.
    for i, (a, b) in enumerate(times): up += hop(t, a, b, 1) ** (1 / 1.4 * 1.9); cr += hop(t, a - .16, a + .05, 1) + .9 * hop(t, b - .04, b + .18, 1); tw += (1 if i % 2 else -1) * hop(t, a, b, 1)
    air = float(step(up, .01, .12)); q = plus(p, dict(move=[0, h * up - .09 * cr, 0], body=[-.06 * up + .02 * cr, .0, twist * .3 * tw], bend=[-.10 * up + .06 * cr, twist * tw, 0], neck=[-.16 * up + .08 * cr, twist * .5 * tw, 0], head=[.10 * up, 0, twist * .6 * tw], tail_base=[.25 * up, .2 * math.sin(20 * t) * up, 0]))
    for f in FEET: fr = f[0] == 'f'; e = np.asarray(p.get(f, {}).get('pos', [0, 0, 0]), float); q[f] = {**p.get(f, {}), 'pos': e + [0, h * up * (.90 if fr else .96), (.03 if fr else -.05) * up], 'past': .55 * air * stiff - .04, 'pitch': .5 * air, 'fold': .25 * up if fr else 0., 'air': air, 'plant': 1. - air, 'ratio': 1.}
    return q, up, cr, tw
@act('sheep', 'hop', 2.5, what='playful leaps on stiff legs')
def _(sk, t, T): p, up, cr, tw = bounce(sk, t, T, ((.30, .66), (.88, 1.28), (1.50, 1.86)), .30, twist=.10); return plus(p, dict(ear_up=-.25 * up + .25 * cr, ear_y=.1, brow=.5, smile=.5 * hop(t, 0, T, 1), lid=pulse(t, .78, 1.95)))
@act('sheep', 'stamp', 2.6, what='stamps a fore foot as a warning')
def _(sk, t, T):
    k = hop(t, .1, 2.5, 1) ** .5; f = hop(t, .45, .90, 1) + hop(t, 1.15, 1.60, 1); p = plus(pose(sk, 'stand'), dict(neck=[-.14 * k, 0, 0], head=[.10 * k, 0, 0], move=[-.012 * k, .004 * k, 0], ear_up=.30 * k, ear_y=-.15 * k, brow=.2 * k, frown=.5 * k, nose=.5 * k, lid=-.05 * k + pulse(t, 1.9))); q = np.asarray(p['front_l'].get('pos', [0, 0, 0]), float); p['front_l'] = {**p['front_l'], 'pos': q + [0, .17 * f, .03 * f], 'fold': 1.2 * f, 'past': .8 * f - .04, 'pitch': .6 * f, 'air': min(1., 3 * f), 'plant': float(f < .01)}; return p
@act('sheep', 'huddle', 6., True, what='stands pressed against the flock and shuffles')
def _(sk, t, T): w = wave(t, T, 2); return plus(plus(plus(pose(sk, 'stand'), alive(t, T, n=4, blinks=(1.4, 3.9))), chew(t, 8 / 6., .5)), dict(move=[.05 * w, -.008 * abs(w), .012 * wave(t, T, 1)], body=[0, .03 * wave(t, T, 1), .035 * w], bend=[0, .05 * w, 0], neck=[.26 + .05 * wave(t, T, 1), .20 * wave(t, T, 1, .1), 0], head=[-.16, .15 * wave(t, T, 1, .15), .10 * w], ear_up=-.08 + .05 * w, ear_lu=.3 * flick(t, 1.9), ear_ru=.3 * flick(t, 4.3), lid=.22, front_r=dict(roll=.16 * max(0, w)), front_l=dict(roll=.16 * max(0, -w))))
# ---------------------------------------------------------------- cow
@act('cow', 'special', 3.8, what='moos')
def _(sk, t, T): k, s, p = voice(sk, t, T, .7, 2.6, 5, .26, .55); return plus(p, dict(move=[0, 0, .015 * k], neck=[.10 * k, 0, 0], ear_up=-.10 * k, ear_y=.20 * k, lid=.25 * k, nose=.4 * k, smile=-.3 * k, tail_base=[.05 * k, .1 * math.sin(3 * t), 0]))
@act('cow', 'lick', 6.4, what='turns and licks its flank')
def _(sk, t, T):
    k = c01(t, (0, 0), (.3, 0), (1.5, 1), (4.8, 1), (6.0, 0), (T, 0)); l = max(0, math.sin(TAU * 1.15 * (t - 1.4))) * float(1.5 < t < 4.8); return plus(plus(pose(sk, 'stand'), alive(t, T, loop=False, blinks=(.5, 5.6))), dict(bend=[.02 * k, .34 * k, 0], neck=[.10 * k - .06 * l, 1.25 * k, 0], head=[-.04 * k - .10 * l, .55 * k, .20 * k], jaw=.10 * k + .05 * l, tongue=1.1 * k * (.35 + .65 * l), tongue_up=.5 * l, lid=.55 * k, ear_y=.25 * k, ear_up=-.05 * k, move=[-.03 * k, 0, 0], tail_base=[0, .3 * swish(t, (1.6, 1), (3.6, 1)), 0]))
@act('cow', 'nose_lick', 2.4, what='licks its own nose')
def _(sk, t, T): a, b = hop(t, .3, 1.15, 1), hop(t, 1.15, 2.0, 1); k = a + b; return plus(pose(sk, 'stand'), dict(jaw=.13 * k, tongue=1.15 * k, tongue_up=1.5 * k, head=[-.06 * k, .05 * (a - b), .07 * (a - b)], lid=.35 * k, nose=.5 * k, ear_up=-.08 * k, breath=.4 * math.sin(2.6 * t)))
@act('cow', 'swish', 6., True, what='drives off flies with tail and ears')
def _(sk, t, T): s = wave(t, T, 4); return plus(plus(plus(pose(sk, 'stand'), alive(t, T, blinks=(1.3, 3.6))), chew(t, 6 / 6., .7)), dict(tail_base=[.16 + .10 * abs(s), .62 * s, 0], tail_curl=[.06, .55 * wave(t, T, 4, .12), 0], ear_lu=.55 * flick(t, .5, 1.8, 4.1), ear_ru=.55 * flick(t, .55, 2.9, 4.7), ear_ly=.4 * flick(t, 1.8), ear_ry=.4 * flick(t, 2.9), head=[.02, .08 * wave(t, T, 1), .05 * wave(t, T, 2)], lid=.15))
@act('cow', 'nuzzle', 5., what='stretches out and sniffs with a soft nose')
def _(sk, t, T): k = c01(t, (0, 0), (1.3, 1), (3.7, 1), (4.7, 0), (T, 0)); n = max(0, math.sin(13 * t)) * k; return plus(plus(pose(sk, 'stand'), alive(t, T, loop=False, blinks=(.6, 4.))), dict(move=[0, -.015 * k, .05 * k], neck=[.24 * k + .03 * math.sin(2.4 * t) * k, .10 * math.sin(1.7 * t) * k, 0], head=[-.34 * k, .08 * math.sin(1.7 * t) * k, .05 * math.sin(1.3 * t) * k], nose=1. * n, jaw=.03 * k, ear_up=.12 * k, ear_y=-.25 * k, lid=.25 * k, smile=.4 * k, breath=.8 * math.sin(13 * t) * k))
@act('cow', 'buck', 2.8, what='kicks up its heels for joy')
def _(sk, t, T): p, k, out, cr = heels(sk, t, T, .64, -.60, .5, .98, 1.50, .36, 1.1); return plus(p, dict(body=[0, 0, .10 * k], head=[0, .12 * k, .16 * k], ear_up=.3 * k, ear_y=.1, smile=.5, jaw=.05 * k, loose=1.5))
# ---------------------------------------------------------------- goat
@act('goat', 'special', 3.2, what='holds its head on one side, then on the other')
def _(sk, t, T): a = c01(t, (0, 0), (.45, 1), (1.25, 1), (1.6, -1), (2.5, -.95), (2.95, 0), (T, 0)); k = abs(a); return plus(pose(sk, 'stand'), dict(neck=[-.06 * k, .10 * a, 0], head=[.05 * k, .12 * a, .50 * a], ear_lu=.35 * max(0, a) - .15 * max(0, -a), ear_ru=.35 * max(0, -a) - .15 * max(0, a), ear_y=-.15 * k, brow=.7 * k, tilt=.4 * a, lid=pulse(t, 1.42, 2.7), nose=.4 * max(0, math.sin(12 * t)) * k, move=[.012 * a, 0, 0]))
@act('goat', 'bleat', 2.3, what='bleats, tongue showing')
def _(sk, t, T): k, s, p = voice(sk, t, T, .4, 1.4, 11, .27, .35); return plus(p, dict(ear_up=.05 * k, ear_y=.15 * k, lid=.2 * k, tongue=.3 * k, nose=.4 * k))
@act('goat', 'hop', 2.3, what='bounces sideways on springy legs')
def _(sk, t, T): p, up, cr, tw = bounce(sk, t, T, ((.26, .64), (.84, 1.28), (1.46, 1.80)), .44, twist=.24); return plus(p, dict(ear_up=.25 * up - .15 * cr, smile=.6, brow=.5, jaw=.05 * up, lid=pulse(t, .74, 1.9)))
@act('goat', 'browse', 7., what='stands on its hind legs and picks leaves')
def _(sk, t, T):
    k = c01(t, (0, 0), (.4, 0), (1.3, 1), (5.4, 1), (6.3, 0), (T, 0)); cr = hop(t, .05, .9, 1) + .6 * hop(t, 6.0, 6.8, 1); n = .5 + .5 * math.sin(TAU * 2.3 * t); tug = (hop(t, 2.2, 2.7, 1) + hop(t, 3.4, 3.9, 1) + hop(t, 4.5, 5.0, 1)) * k; p = raised(sk, plus(pose(sk, 'stand'), dict(move=[0, -.06 * cr, -.03 * cr], bend=[.05 * cr, 0, 0])), 1.02, k, hipz=-.03, hipy=-.02, bend=-.10, neck=.22, head=-.10, fwd=.46, down=.62, fold=.9); return plus(p, dict(neck=[.06 * tug, .12 * math.sin(1.3 * t) * k, 0], head=[.14 * tug - .05 * n * k, .10 * math.sin(1.3 * t + .4) * k, .06 * tug], jaw=.05 * k + .09 * n * k, jaw_y=.05 * math.cos(TAU * 2.3 * t) * k, smile=.5 * tug, look_p=-.4 * k, ear_y=.12 * k, ear_up=.1 * tug, tail_base=[-.05, .4 * math.sin(28 * t) * hop(t, 2.9, 3.6, 1), 0], lid=pulse(t, 1.9, 4.2)))
@act('goat', 'perch', 5.2, ledge=.44, ledge_at=.53, what='puts its fore feet on a rock and looks out. ledge: height of the rock')
def _(sk, t, T):
    k = lambda d: c01(t, (0, 0), (.30 + d, 0), (.85 + d, 1), (4.2 + d, 1), (4.75 + d, 0), (T + 1, 0)); m = (k(0) + k(.14)) / 2; L = c01(t, (0, 0), (1.5, 0), (2.0, .5), (2.9, .5), (3.3, -.4), (4.1, -.4), (4.6, 0), (T, 0)); p = plus(plus(pose(sk, 'stand'), alive(t, T, loop=False, blinks=(1.3, 3.1))), dict(move=[0, -.03 * m - .04 * hop(t, .1, .8, 1), .05 * m], body=[-.34 * m, 0, 0], bend=[-.04 * m, 0, 0], neck=[.02 * m, .5 * L, 0], head=[-.02 * m, .5 * L, -.1 * L], look_y=.5 * L, ear_up=.18 * m, ear_y=-.1 * m))
    for s, d in (('l', 0.), ('r', .14)): u = k(d); f = 'front_' + s; q = np.asarray(p[f].get('pos', [0, 0, 0]), float); mv = 4 * u * (1 - u); p[f] = {**p[f], 'pos': q + [0, .44 * u + .14 * mv, .20 * u - .04 * mv], 'fold': 1.1 * mv, 'past': .7 * mv - .04, 'pitch': .6 * mv, 'air': min(1., 4 * mv), 'plant': float(u < .001)}
    return p
@act('goat', 'balance', 5., True, what='stands with all four feet on one small spot')
def _(sk, t, T):
    w, v = wave(t, T, 3), wave(t, T, 2, .1); p = plus(plus(pose(sk, 'stand'), alive(t, T, blinks=(1.5, 3.7))), dict(move=[.022 * w, -.045 + .004 * v, .012 * v], body=[.02 * v, .03 * wave(t, T, 1), .05 * w], bend=[.20 + .01 * v, .04 * w, -.03 * w], neck=[-.02, -.06 * w, 0], head=[.02, -.05 * w, -.08 * w], ear_up=.12 * w, ear_y=.12, tail_base=[-.08, .12 * w, 0])); [p.__setitem__(f, {**p[f], 'pos': np.array([(-.085 if f[-1] == 'l' else .085), 0, -.30 if f[0] == 'f' else .32])}) for f in FEET]; return p
@act('goat', 'butt', 2.9, what='rises and drops into a head butt')
def _(sk, t, T):
    k = c01(t, (0, 0), (.35, 0), (.90, 1), (1.06, 1), (1.34, 0), (T, 0)); h = c01(t, (0, 0), (1.22, 0), (1.36, 1), (1.55, .75), (2.5, 0), (T, 0)); cr = hop(t, .05, .75, 1); p = raised(sk, plus(pose(sk, 'stand'), dict(move=[0, -.07 * cr - .05 * h, -.03 * cr + .07 * h], body=[.05 * h, 0, 0], bend=[.05 * cr + .08 * h, 0, 0], neck=[.42 * h, 0, 0], head=[.42 * h, 0, 0])), .66, k, hipy=-.03, neck=.12, head=.42, fwd=.22, down=.58, fold=1.3); return plus(p, dict(frown=.8 * max(k, h), ear_y=.5 * max(k, h), lid=.3 * h + pulse(t, 1.34), nose=.5 * k, snarl=.3 * h, tail_base=[-.15 * k, 0, 0]))
@act('goat', 'beard_shake', 2.2, what='wags beard and chin')
def _(sk, t, T): e = hop(t, .1, 1.9, 1); w = math.sin(TAU * 3.2 * t) * e; return plus(plus(pose(sk, 'stand'), chew(t, 2.7, e)), dict(neck=[-.05 * e, .05 * w, 0], head=[.08 * e, .12 * w, .22 * w], ear_up=.3 * math.sin(TAU * 3.2 * t - .8) * e, lid=.3 * e, smile=.4 * e, loose=1.8))
# ---------------------------------------------------------------- leaps
for _a, q in dict(zebra=(2.4, .42, .52, .76, 1.12, 1.27, 2.0, .34), sheep=(1.75, .36, .40, .58, .86, .99, 1.6, .34), goat=(2.2, .62, .42, .62, .99, 1.13, 1.7, .42), cow=(1.55, .22, .56, .82, 1.10, 1.28, 2.2, .24)).items():
    L, h, c_, pu, la, hi, T_, up = q; MOVES[_a, 'jump'] = (T_, False, (lambda L, h, c_, pu, la, hi, up: lambda sk, t, T: leap(sk, t, T, L, h, c_, pu, la, hi, .35, up))(L, h, c_, pu, la, hi, up), {}); TRAVEL[_a, 'jump'] = (L, c_, pu, la, hi, T_)
MOVES['bear', 'pounce'] = (2.3, False, lambda sk, t, T: leap(sk, t, T, 1.45, .28, .62, .88, 1.15, 1.34, .45, .30), dict(what='jumps on something with both fore paws')); TRAVEL['bear', 'pounce'] = (1.45, .62, .88, 1.15, 1.34, 2.3)
# ---------------------------------------------------------------- faces. Ears after Boissy 2011: sheep hold them level when calm, back in fear, up when annoyed, uneven when surprised
def over(a, n, **k): f = FACES[n]; FACE_OF[a, n] = lambda t, T: {**f(t, T), **{x: (v(t, T) if callable(v) else v) for x, v in k.items()}}
for a in RUM:
    over(a, 'happy', tongue=0., jaw=lambda t, T: .018 + .018 * wave(t, T, 5), jaw_y=lambda t, T: .05 * wave(t, T, 5, .25), smile=1.1, low=.5, lid=lambda t, T: .38 + pulse(t, 1.4, 3.2) * .6, ear_p=0., ear_y=.06, ear_up=lambda t, T: -.10 + .05 * wave(t, T, 2), snarl=.1); over(a, 'afraid', ear_p=0., ear_y=.75, ear_up=-.12, nose=lambda t, T: .5 * max(0, wave(t, T, 12)), jaw=.03)
    over(a, 'sad', ear_p=0., ear_y=.25, ear_up=-.42, lid=lambda t, T: .42 + .5 * pulse(t, 2.4)); over(a, 'angry', ear_p=0., ear_y=-.10 if a == 'sheep' else .55, ear_up=.38 if a == 'sheep' else .10, jaw=.05, snarl=.8, nose=lambda t, T: .8 + .2 * wave(t, T, 8)); over(a, 'surprised', ear_p=0., ear_y=0., ear_lu=.45, ear_ru=.05, ear_ry=.45, jaw=.12); over(a, 'curious', ear_p=0., ear_y=-.35, ear_up=.20, ear_ly=lambda t, T: .2 * max(0, wave(t, T, 2))); over(a, 'sleepy', ear_p=0., ear_y=.15, ear_up=-.28)
over('zebra', 'happy', tongue=0., jaw=.03, snarl=lambda t, T: .25 + .15 * wave(t, T, 6), ear_p=.10, ear_y=.05); over('zebra', 'angry', ear_p=-.75, ear_y=.35, snarl=1.1, jaw=.10); over('zebra', 'afraid', jaw=.03, ear_p=-.2, ear_y=.35, nose=lambda t, T: .7 + .2 * wave(t, T, 9)); over('zebra', 'surprised', jaw=.08, nose=.8)
over('bear', 'angry', jaw=lambda t, T: .30 + .02 * wave(t, T, 20), snarl=1.4, smile=-.5); over('bear', 'happy', jaw=lambda t, T: .20 + .03 * wave(t, T, 5), tongue=.35); over('bear', 'sad', smile=-.45); over('bear', 'curious', smile=-.2, jaw=.03, nose=lambda t, T: 1. * max(0, wave(t, T, 11)))
