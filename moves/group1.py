"""Group 1: the movements that are made by hand. python3 pose.py moves/group1.py [ANIMAL] [ACTION]"""
from math import sin, cos, pi
from pose import Rig, curve, gait, bake
W = lambda t, sec, n=1, off=0.: sin(2 * pi * (n * t / sec - off))   # a wave that fits n times in the movement
FEET = ('front_l', 'front_r', 'back_l', 'back_r')
MOVES = {}; SHUT = dict(fox=-.56, horse=-.48, elephant=-.14)
def make(animal, action, rig, seconds, loop=True, **extra):
    def closed(f):  # the mouths of the models rest open: 0 in a pose here means closed
        def g(t): p = f(t); p['jaw'] = [p.get('jaw', [0])[0] + SHUT[rig], 0, 0]; return p
        return g
    def deco(f): MOVES[animal, action] = lambda: bake(Rig(rig, rig + '_rig'), closed(f), seconds, loop, animal, action, **extra); return f
    return deco
def reach(solver, p, node, bone, height, parts):
    """bends the parts of the neck (and chest) more or less until the mouth is at this height (1 = height of the body bone)"""
    lo, hi = -1.5, 1.2
    for _ in range(18):
        k = (lo + hi) / 2; q = dict(p, **{b: [p[b][0] + k * w, *p[b][1:]] for b, w in parts.items()}); solver.solve(q, legs=False)
        if solver.point(node, bone)[1] / solver.high > height: lo = k
        else: hi = k
    return q

# ---------------------------------------------------------------- lion: heavy, slow, head level with the back
def cat_walk(sec, stride, lift, low, neck, head, sway, roll, tail):
    def f(t):
        u = t / sec; p = {}
        for n, ph in dict(back_l=0, front_l=.25, back_r=.5, front_r=.75).items(): p[n] = gait(u - ph, .66, stride, lift * (1 if n[0] == 'f' else .8), toe=.55 if n[0] == 'b' else .35, fold=.75 if n[0] == 'b' else 1.1)
        for n in ('front_l', 'front_r', 'back_l', 'back_r'): p[n]['at'][0] = (-.035 if n[-1] == 'l' else .035)  # cats set their feet close to the middle line
        p['move'] = [sway * W(t, sec, 1, .08), low + .012 * W(t, sec, 2, .1), 0]
        p['body'] = [.015 * W(t, sec, 2, .3), .05 * W(t, sec, 1, .1), roll * W(t, sec, 1, .05)]
        p['chest'] = [.02 * W(t, sec, 2, .55), -.09 * W(t, sec, 1, .1), -roll * 1.7 * W(t, sec, 1, .05)]
        p['neck'] = [neck + .035 * W(t, sec, 2, .2), .03 * W(t, sec, 1, .1), 0]; p['head'] = [head - .03 * W(t, sec, 2, .25), .02 * W(t, sec, 1, .1), 0]
        p['tail'] = [tail[0], .16 * W(t, sec, 1, .2), 0]; p['tail_tip'] = [tail[1], .3 * W(t, sec, 1, .38), 0]
        return p
    return f
make('lion', 'walk', 'fox', 1.7, stride=.97)(cat_walk(1.7, .64, .10, -.055, .5, -.36, .02, .05, (-.75, .55)))

def cat_run(sec, stride, lift, low, flex, neck, head, tail):
    def f(t):
        u = t / sec; p = {}
        for n, ph in dict(back_l=0, back_r=.09, front_r=.44, front_l=.56).items(): p[n] = gait(u - ph, .27, stride * (1 if n[0] == 'f' else 1.05), lift * (1.15 if n[0] == 'f' else 1), toe=.7, fold=1.3 if n[0] == 'f' else 1.0)
        for n in ('back_l', 'back_r'): p[n]['at'][2] += .10
        for n in ('front_l', 'front_r'): p[n]['at'][2] += .06
        g = cos(2 * pi * (u - .02))          # 1 = gathered, -1 = stretched
        p['move'] = [0, low + .045 * cos(4 * pi * (u - .38)) , .03 * g]
        p['body'] = [-.10 * g * flex - .09 * W(t, sec, 1, .05), 0, .02 * W(t, sec)]; p['chest'] = [.34 * flex * g + .02, 0, 0]
        p['neck'] = [neck - .20 * flex * g + .08 * W(t, sec, 1, .05), 0, 0]; p['head'] = [head - .08 * g, 0, 0]
        p['tail'] = [tail[0] + .22 * W(t, sec, 1, .15), 0, 0]; p['tail_tip'] = [tail[1] + .35 * W(t, sec, 1, .35), 0, 0]; p['ear_l'] = p['ear_r'] = [-.25, 0, 0]
        return p
    return f
make('lion', 'run', 'fox', .72, stride=2.59)(cat_run(.72, .70, .17, -.08, 1., .32, -.2, (-.3, .25)))

def stand_idle(sec, low, neck, head, tail, look):
    def f(t):
        b = W(t, sec, 2); L = curve(look, sec)(t); p = {n: dict(at=[(-.02 if n[-1] == 'l' else .02), 0, 0]) for n in FEET}
        p['move'] = [.012 * W(t, sec), low + .006 * b, 0]; p['body'] = [0, 0, .012 * W(t, sec)]; p['chest'] = [-.012 * b, 0, -.012 * W(t, sec)]
        p['neck'] = [neck + .03 * b, L * .45, 0]; p['head'] = [head - .02 * b, L * .55, -.12 * L]; p['jaw'] = [0, 0, 0]
        p['tail'] = [tail[0], .28 * W(t, sec, 2, .1), 0]; p['tail_tip'] = [tail[1] + .12 * W(t, sec, 2, .4), .55 * W(t, sec, 2, .28), 0]
        k = curve([(0, 0), (sec * .55, 0), (sec * .57, 1), (sec * .6, 0), (sec * .63, 1), (sec * .66, 0)], sec)(t); p['ear_l'] = [0, .35 * k, 0]; p['ear_r'] = [0, 0, 0]
        return p
    return f
make('lion', 'idle', 'fox', 6)(stand_idle(6, -.04, .22, -.12, (-1.0, .65), [(0, 0), (1.2, .5), (2.4, .5), (3.4, -.35), (4.6, -.35), (5.5, 0)]))

def lying(breath, down=-.62, lift=-.17, wide=.05):
    """cat or fox on its belly: elbows on the ground, lower front legs flat and forward, back legs folded beside the body"""
    r = SOLVE['fox']; p = {'move': [0, down + .004 * breath, 0], 'body': [.06, 0, 0], 'chest': [lift - .012 * breath, 0, 0]}
    for s, k in (('l', 1), ('r', -1)):
        p['back_' + s] = dict(at=[.10 * k, .01, .26], shank=-1.4, foot=-.1, yaw=.15 * k, splay=.35 * k)
        lo, hi = -.2, .9  # slide the paw forward until the elbow rests on the ground
        for _ in range(14):
            z = (lo + hi) / 2; p['front_' + s] = dict(at=[wide * k, .015, z], shank=-1.4, foot=-.1); r.solve(p)
            if r.P['front_elbow_' + s][1] / r.high < .075: lo = z
            else: hi = z
    return p
@make('lion', 'eat', 'fox', 6)
def _(t):
    p = lying(W(t, 6, 2)); up = curve([(0, 0), (2.9, 0), (3.6, 1), (5.2, 1), (5.9, 0)], 6)(t); r = SOLVE['fox']
    tug = curve([(0, 0), (.5, 1), (.9, 0), (1.5, 1), (1.9, 0), (2.4, 1), (2.8, 0)], 6)(t); chew = max(0, W(t, 6, 14)) 
    p['neck'] = [.35, .10 * W(t, 6, 2) * (1 - up), .0]; p['head'] = [.25, .12 * tug, .22 * tug * (1 if t < 1 or t > 2 else -1)]
    q = reach(r, p, 'mouth_tip', 'head', .06 + .05 * tug, {'neck': .7, 'head': .3}); h = [.12, 0, 0], [.0, .10 * W(t, 6, 1), 0]
    p['neck'] = [a * (1 - up) + b * up for a, b in zip(q['neck'], h[0])]; p['head'] = [a * (1 - up) + b * up for a, b in zip(q['head'], h[1])]
    p['jaw'] = [.05 + .35 * chew, 0, 0]; p['tail'] = [-.42, .25 * W(t, 6, 1), 0]; p['tail_tip'] = [.36, .5 * W(t, 6, 1, .2), 0]; return p
@make('lion', 'sleep', 'fox', 5)
def _(t):
    b = W(t, 5, 1); p = lying(b); p['neck'] = [.3, .12, 0]; p['head'] = [-.1, .10, .10]; p = reach(SOLVE['fox'], p, 'mouth_tip', 'head', .13 + .008 * b, {'neck': 1, 'head': -.25})
    p['ear_l'] = p['ear_r'] = [-.2, 0, 0]; p['tail'] = [-.42, .5, 0]; p['tail_tip'] = [.36, .7 + .06 * W(t, 5, 1, .2), 0]; return p
@make('lion', 'special', 'fox', 5, False, what='roar')
def _(t):
    a = curve([(0, 0), (.9, 1), (1.5, .6), (3.4, .75), (4.8, 0)])(t); r = curve([(0, 0), (1.1, 0), (1.5, 1), (3.1, .9), (3.7, 0), (5, 0)])(t); s = r * sin(t * 26)
    p = {n: dict(at=[0, 0, .03 if n[0] == 'f' else -.03]) for n in FEET}; p['move'] = [0, -.04 - .03 * r, .03 * r - .03 * a]; p['body'] = [-.03 * a, 0, 0]; p['chest'] = [-.05 * a + .06 * r + .004 * s, 0, 0]
    p['neck'] = [.18 - .4 * a + .1 * r + .008 * s, 0, 0]; p['head'] = [-.10 + .10 * a - .28 * r, .006 * s, 0]; p['jaw'] = [1.0 * r + .015 * s, 0, 0]
    p['ear_l'] = p['ear_r'] = [-.4 * r, 0, 0]; p['tail'] = [-1.0 + .3 * r, .15 * sin(2 * t), 0]; p['tail_tip'] = [.65, .35 * sin(2 * t - 1), 0]; return p

# ---------------------------------------------------------------- tiger: longer, lower, prowling; more sway in the shoulders than the lion
make('tiger', 'walk', 'fox', 1.45, stride=1.12)(cat_walk(1.45, .74, .085, -.10, .72, -.62, .03, .075, (-.45, .75)))
make('tiger', 'run', 'fox', .62, stride=2.96)(cat_run(.62, .80, .15, -.11, 1.25, .42, -.32, (-.05, .35)))
make('tiger', 'idle', 'fox', 7)(stand_idle(7, -.06, .45, -.38, (-.8, 1.0), [(0, 0), (1.5, -.6), (2.6, -.6), (3.6, .1), (4.6, .55), (5.8, .55), (6.7, 0)]))
@make('tiger', 'eat', 'fox', 5)
def _(t):  # stands low over its food, pulls a little, then lifts the head and chews
    up = curve([(0, 0), (2.7, 0), (3.3, 1), (4.4, 1), (4.95, 0)], 5)(t); tug = curve([(0, 0), (.6, 1), (1.1, 0), (1.8, 1), (2.4, 0)], 5)(t); chew = max(0, W(t, 5, 12)); d = 1 - up
    p = {n: dict(at=[.05 if n[-1] == 'l' else -.05, 0, .10 if n[0] == 'f' else .04]) for n in FEET}; p['move'] = [0, -.16 - .02 * tug, -.05 * tug]; p['body'] = [.10, 0, 0]; p['chest'] = [.20 * d + .02, 0, 0]
    p['neck'] = [.5, .12 * W(t, 5, 1), 0]; p['head'] = [.1, 0, .2 * tug]; q = reach(SOLVE['fox'], p, 'mouth_tip', 'head', .04 + .05 * tug, {'neck': .75, 'head': .25})
    p['neck'] = [a * d + b * up for a, b in zip(q['neck'], [.35, 0, 0])]; p['head'] = [a * d + b * up for a, b in zip(q['head'], [-.15, .12 * W(t, 5, 2), 0])]
    p['jaw'] = [.04 + .36 * chew, 0, 0]; p['tail'] = [-.7, .2 * W(t, 5, 1), 0]; p['tail_tip'] = [.8, .5 * W(t, 5, 1, .2), 0]; return p
@make('tiger', 'sleep', 'fox', 5)
def _(t):  # flat on its side, legs loose
    b = W(t, 5); p = {'move': [0, -.755 + .003 * b, 0], 'body': [0, 0, 1.45], 'chest': [0, .03, .02 + .012 * b], 'neck': [.25, .10, .03], 'head': [.15, .02, .02], 'ear_l': [-.1, 0, 0]}
    side = dict(roll=1.45); up = p['move'][1]
    for n, x, y, z, sh in (('front_l', 0, .20, .22, -.35), ('front_r', 0, .08, .34, -.5), ('back_l', 0, .22, .36, -.5), ('back_r', 0, .10, .22, -.3)):
        p[n] = dict(at=[.60 + x + (.15 if n[-1] == 'l' else -.05) * 0, y - .10, z], shank=sh, foot=sh + .2, **side)
    p['tail'] = [.0, .16, 0]; p['tail_tip'] = [.0, -.12 + .06 * W(t, 5, 1, .2), 0]; return p
@make('tiger', 'special', 'fox', 6, False, what='long stretch and yawn')
def _(t):  # front legs far forward, chest down, hips high; then up again
    a = curve([(0, 0), (1.3, 1), (3.3, 1), (4.6, 0), (6, 0)])(t); y = curve([(0, 0), (1.5, 0), (2.2, 1), (2.9, 1), (3.5, 0), (6, 0)])(t); b = curve([(0, 0), (4.2, 0), (4.8, 1), (5.9, 0)])(t); s = W(t, 1, 3) * a
    p = {n: dict(at=[0, 0, (.46 * a if n[0] == 'f' else -.06 * a - .10 * b)], shank=-.75 * a if n[0] == 'f' else 0) for n in FEET}
    p['move'] = [0, -.05 - .03 * a - .02 * b, -.13 * a + .08 * b]; p['body'] = [.33 * a - .03 * b, 0, 0]; p['chest'] = [.10 * a - .08 * b, 0, .004 * s]
    p['neck'] = [.42 - .75 * a - .2 * y, 0, 0]; p['head'] = [-.35 + .15 * a - .25 * y, 0, 0]; p['jaw'] = [1.05 * y, 0, 0]; p['ear_l'] = p['ear_r'] = [-.45 * y, 0, 0]
    p['tail'] = [-.75 + .95 * a, .1 * sin(2 * t), 0]; p['tail_tip'] = [.8 + .1 * a, .35 * sin(2 * t - 1), 0]; return p

# ---------------------------------------------------------------- horse
@make('horse', 'eat', 'horse', 6)
def _(t):  # grazes on long grass, front feet apart. The neck of the model is too short to touch the soil: the lips stop at the height of the grass
    up = curve([(0, 0), (4.0, 0), (4.6, 1), (5.4, 1), (5.95, 0)], 6)(t) * .22; tug = curve([(0, 0), (.7, 0), (.95, 1), (1.3, 0), (2.2, 0), (2.45, 1), (2.8, 0), (3.6, 0)], 6)(t); chew = max(0, W(t, 6, 9))
    p = dict(front_l=dict(at=[.05, 0, .40], shank=-.45), front_r=dict(at=[-.05, 0, -.16], shank=.35, foot=.35), back_l=dict(at=[0, 0, -.04]), back_r=dict(at=[0, 0, .08])); p['move'] = [0, -.07, .02]; p['body'] = [.115 - .15 * up, 0, .01 * W(t, 6)]; p['chest'] = [.35 - .5 * up, 0, 0]
    p['neck'] = [1.28 - 2.2 * up - .10 * tug, .05 * W(t, 6), 0]; p['head'] = [-.80 + 1.2 * up, 0, .05 * tug]
    p['jaw'] = [.03 + .20 * chew, 0, 0]; f = max(0, W(t, 6, 5)) * (t % 3 < 1.2); p['ear_l'] = [0, .4 * f, 0]; p['ear_r'] = [0, -.3 * max(0, W(t, 6, 3)), 0]
    p['tail'] = [-.15, .30 * W(t, 6, 2), 0]; p['tail_tip'] = [-.75, .45 * W(t, 6, 2, .15), 0]; return p
@make('horse', 'sleep', 'horse', 6)
def _(t):  # lies on its belly with folded legs, the nose resting on the ground
    b = W(t, 6); p = {'move': [0, -.66 + .004 * b, 0], 'body': [.0, 0, .10], 'chest': [-.015 * b, 0, .02]}
    p['front_l'] = dict(at=[.02, .03, -.10], shank=1.75, foot=2.6); p['front_r'] = dict(at=[-.06, .03, -.02], shank=1.75, foot=2.6)
    p['back_l'] = dict(at=[.16, .05, .42], shank=-1.45, foot=-.9, splay=.3); p['back_r'] = dict(at=[-.12, .05, .36], shank=-1.45, foot=-.9, splay=-.3)
    p['neck'] = [.8, .12, 0]; p['head'] = [-.1, .05, 0]; p = reach(SOLVE['horse'], p, 'mouth_tip', 'head', .03 + .004 * b, {'neck': .7, 'head': .1}); p['ear_l'] = [.25, .2, 0]; p['ear_r'] = [.25, -.2, 0]
    p['tail'] = [-.55, .25, 0]; p['tail_tip'] = [.2, .3 + .04 * b, 0]; return p

# ---------------------------------------------------------------- elephant
HANG = (.44, .13, .155, .13, .05, 0.)   # the trunk of the model rests straight ahead: these turns let it hang down
@make('elephant', 'sleep', 'elephant', 8)
def _(t):  # down on its belly, front legs folded forward under the chin, trunk curled on the ground
    b = W(t, 8); p = {'move': [0, -.415 + .004 * b, 0], 'body': [0, 0, 0], 'chest': [-.01 * b, 0, 0]}
    for s, k in (('l', 1), ('r', -1)):
        p['front_' + s] = dict(at=[.05 * k, .03, .34], shank=-1.35, foot=-.6); p['back_' + s] = dict(at=[.10 * k, .06, -.36], shank=1.3, foot=1.5, splay=.1 * k)
    p['neck'] = [.18 + .008 * b, 0, 0]; p['head'] = [.12, 0, 0]; p['ear_l'] = [0, .10 * max(0, W(t, 8, 2)), 0]; p['ear_r'] = [0, -.10 * max(0, W(t, 8, 2)), 0]
    for i, a in enumerate((.10, -.08, -.18, -.12, -.03, -.02), 1): p[f'trunk_{i}'] = [a, (.0, .1, .45, .6, .65, .6)[i - 1], 0]
    p['tail'] = [-.25, .1, 0]; p['tail_tip'] = [.75, 0, 0]; return p
@make('elephant', 'special', 'elephant', 6, False, what='trunk lift')
def _(t):  # lifts the trunk high over the head, holds it, lets it down in a wave
    f = lambda d: curve([(0, 0), (.5 + d, -.12), (1.7 + d, 1), (3.7 + d, .95), (5.1 + d, 0), (6, 0)])(t); a = f(0); w = sin(4.5 * t)
    p = dict(front_l=dict(at=[0, 0, .05]), front_r=dict(at=[0, 0, -.03]), back_l=dict(at=[0, 0, -.03]), back_r=dict(at=[0, 0, .05])); p['move'] = [0, -.012, -.02 * a]; p['body'] = [-.03 * a, 0, 0]; p['neck'] = [.03 - .16 * a, 0, 0]; p['head'] = [.06 - .31 * a, .02 * w * a, 0]; p['jaw'] = [.32 * max(0, a), 0, 0]
    for i, k in enumerate((-.50, -.42, -.40, -.34, -.10, .30), 1): p[f'trunk_{i}'] = [HANG[i - 1] * (1 - f(.05 * i)) + k * f(.05 * i) + .025 * w * a, .03 * sin(4.5 * t - i * .5) * a, 0]
    e = max(0, a) * (.45 + .12 * sin(6 * t)); p['ear_l'] = [0, e, 0]; p['ear_r'] = [0, -e, 0]; p['tail'] = [.0 - .25 * max(0, a), .15 * sin(3 * t), 0]; p['tail_tip'] = [0, .2 * sin(3 * t - 1), 0]; return p

# ---------------------------------------------------------------- fox
@make('fox', 'eat', 'fox', 5)
def _(t):  # nibbles berries: quick small bites at the ground, then looks up and chews
    up = curve([(0, 0), (2.7, 0), (3.1, 1), (4.5, 1), (4.95, 0)], 5)(t); d = 1 - up; nib = max(0, W(t, 5, 15)); p = {n: dict(at=[0, 0, .12 if n == 'front_l' else (-.02 if n[0] == 'f' else .0)]) for n in FEET}
    p['move'] = [0, -.10 - .08 * d, -.02]; p['body'] = [.03 + .11 * d, 0, 0]; p['chest'] = [.05 + .20 * d, 0, 0]; p['neck'] = [.5, .10 * W(t, 5, 2), 0]; p['head'] = [.1, 0, 0]
    q = reach(SOLVE['fox'], p, 'mouth_tip', 'head', .03 + .025 * nib, {'neck': .8, 'head': .2}); p['neck'] = [a * d + b * up for a, b in zip(q['neck'], [0, 0, 0])]; p['head'] = [a * d + b * up for a, b in zip(q['head'], [-.05, .3 * W(t, 5, 1, .5), .1 * W(t, 5, 1)])]
    p['jaw'] = [.02 + .30 * nib, 0, 0]; p['ear_l'] = [0, .25 * max(0, W(t, 5, 4)), 0]; p['tail'] = [-.35, .15 * W(t, 5, 2), 0]; p['tail_tip'] = [.2, .3 * W(t, 5, 2, .2), 0]; return p

@make('fox', 'special', 'fox', 4, False, what='play bow')
def _(t):  # elbows down, hips up, tail wagging, two small bounces, then up again
    a = curve([(0, 0), (.45, 1), (3.1, 1), (3.7, 0), (4, 0)])(t); b = curve([(0, 0), (1.1, 0), (1.3, 1), (1.5, 0), (1.9, 0), (2.1, 1), (2.3, 0), (4, 0)])(t); w = sin(t * 15) * a
    p = {n: dict(at=[(.03 if n[-1] == 'l' else -.03) * a, 0, .36 * a if n[0] == 'f' else -.03 * a], shank=-.95 * a if n[0] == 'f' else 0) for n in FEET}
    p['move'] = [0, -.05 - .04 * a + .04 * b, -.08 * a]; p['body'] = [.36 * a - .05 * b, .05 * w, .04 * w]; p['chest'] = [.08 * a - .05 * b, -.04 * w, -.04 * w]
    p['neck'] = [-.50 * a - .10 * b, 0, 0]; p['head'] = [.05 * a, .15 * sin(3 * t) * a, .22 * sin(2.2 * t) * a]; p['jaw'] = [.22 * a, 0, 0]
    p['tail'] = [-.25 + .55 * a, .45 * w, 0]; p['tail_tip'] = [.15, .5 * sin(t * 15 - 1) * a, 0]; return p

SOLVE = {m: Rig(m, m + '_rig') for m in ('fox', 'horse', 'elephant')}
