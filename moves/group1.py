"""Group 1: the movements that are made by hand. python3 pose.py moves/group1.py [ANIMAL] [ACTION]
In the resting pose of lion, tiger, horse and fox the mouth is closed, the tail hangs and the head is held as in a calm stand: all turns here start from that."""
from math import sin, cos, pi
from pose import Rig, curve, gait, bake, turn, angles
W = lambda t, sec, n=1, off=0.: sin(2 * pi * (n * t / sec - off))   # a wave that fits n times in the movement
FEET = ('front_l', 'front_r', 'back_l', 'back_r')
MOVES = {}; SHUT = dict(elephant=-.14)
MAP = lambda rig: rig + '_rig' if rig == 'elephant' else rig
def lids(rig, k): return {'lid_l': [0, .55 * k, 0], 'lid_r': [0, -.55 * k, 0]} if rig == 'horse' else {'lid_l': [-.55 * k, 0, 0], 'lid_r': [-.55 * k, 0, 0]}
def full(rig, p):
    """'neck' is shared by the two parts of the neck, 'tail_tip' by the last three parts of the tail, 'lid' 1 = eyes closed"""
    p = dict(p); p['jaw'] = [p.get('jaw', [0])[0] + SHUT.get(rig, 0), 0, 0]
    if rig == 'elephant': return p
    if 'neck' in p and 'neck_2' not in p: p['neck'] = [x * .5 for x in p['neck']]; p['neck_2'] = p['neck']
    if 'tail_tip' in p and 'tail_2' not in p: q = p['tail_tip']; p['tail_2'], p['tail_3'], p['tail_tip'] = [x * .35 for x in q], [x * .35 for x in q], [x * .4 for x in q]
    p.update(lids(rig, p.pop('lid', 0))); return p
def make(animal, action, rig, seconds, loop=True, **extra):
    def deco(f): MOVES[animal, action] = lambda: bake(Rig(rig, MAP(rig)), lambda t: full(rig, f(t)), seconds, loop, animal, action, **extra); return f
    return deco
def blink(t, *when): return max(0., *(1 - abs(t - w) / .13 for w in when))
def reach(rig, p, height, parts, node='mouth_tip', bone='head', lo=-1.5, hi=2.2):
    """bends the parts of the neck (and chest) more or less until the mouth is at this height (1 = height of the body bone)"""
    r = SOLVE[rig]
    for _ in range(18):
        k = (lo + hi) / 2; q = dict(p, **{b: [p[b][0] + k * w, *p[b][1:]] for b, w in parts.items()}); r.solve(full(rig, q), legs=False)
        if r.point(node, bone)[1] / r.high > height: lo = k
        else: hi = k
    return q
def swing(p, up, side):
    """points the four parts of the tail: up and side are turns away from rest, seen from the body, so a tail can lie on the ground beside the animal"""
    last = turn([0, 0, 0])
    for b, u, y in zip(('tail', 'tail_2', 'tail_3', 'tail_tip'), up, side): d = turn([0, y, 0]) @ turn([u, 0, 0]); p[b] = angles(last.T @ d); last = d
    return p
mix = lambda a, b, u: [x * (1 - u) + y * u for x, y in zip(a, b)]

# ---------------------------------------------------------------- walks, runs and standing
def cat_walk(sec, stride, lift, low, neck, head, sway, roll, tail, narrow=.035, nod=.035):
    def f(t):
        u = t / sec; p = {}
        for n, ph in dict(back_l=0, front_l=.25, back_r=.5, front_r=.75).items(): p[n] = gait(u - ph, .64, stride, lift * (1 if n[0] == 'f' else .8), toe=.55 if n[0] == 'b' else .35, fold=.75 if n[0] == 'b' else 1.1)
        for n in FEET: p[n]['at'][0] = -narrow if n[-1] == 'l' else narrow  # cats set their feet close to the middle line
        p['move'] = [sway * W(t, sec, 1, .08), low + .012 * W(t, sec, 2, .1), 0]
        p['body'] = [.015 * W(t, sec, 2, .3), .05 * W(t, sec, 1, .1), roll * W(t, sec, 1, .05)]
        p['chest'] = [.02 * W(t, sec, 2, .55), -.09 * W(t, sec, 1, .1), -roll * 1.7 * W(t, sec, 1, .05)]
        p['neck'] = [neck + nod * W(t, sec, 2, .2), .03 * W(t, sec, 1, .1), 0]; p['head'] = [head - nod * .9 * W(t, sec, 2, .25), .02 * W(t, sec, 1, .1), 0]
        p['tail'] = [tail[0], .12 * W(t, sec, 1, .2), 0]; p['tail_tip'] = [tail[1], .45 * W(t, sec, 1, .38), 0]
        return p
    return f
def cat_run(sec, stride, lift, low, flex, neck, head, tail, legs=dict(back_l=0, back_r=.09, front_r=.44, front_l=.56), bob=.045, fold=1.3, ears=-.25):
    def f(t):
        u = t / sec; p = {}
        for n, ph in legs.items(): p[n] = gait(u - ph, .27, stride * (1 if n[0] == 'f' else 1.05), lift * (1.15 if n[0] == 'f' else 1), toe=.7, fold=fold if n[0] == 'f' else fold * .77)
        for n in ('back_l', 'back_r'): p[n]['at'][2] += .10
        for n in ('front_l', 'front_r'): p[n]['at'][2] += .06
        g = cos(2 * pi * (u - .02))          # 1 = gathered, -1 = stretched
        p['move'] = [0, low + bob * cos(4 * pi * (u - .38)) , .03 * g]
        p['body'] = [-.10 * g * flex - .09 * W(t, sec, 1, .05), 0, .02 * W(t, sec)]; p['chest'] = [.34 * flex * g + .02, 0, 0]
        p['neck'] = [neck - .20 * flex * g + .08 * W(t, sec, 1, .05), 0, 0]; p['head'] = [head - .08 * g, 0, 0]
        p['tail'] = [tail[0] + .22 * W(t, sec, 1, .15), 0, 0]; p['tail_tip'] = [tail[1] + .35 * W(t, sec, 1, .35), 0, 0]; p['ear_l'] = p['ear_r'] = [ears, 0, 0]
        return p
    return f
def stand_idle(sec, low, neck, head, tail, look, swing=1., blinks=(1.0, 3.9)):
    def f(t):
        b = W(t, sec, 2); L = curve(look, sec)(t); p = {n: dict(at=[0, 0, 0]) for n in FEET}
        p['move'] = [.012 * W(t, sec), low + .006 * b, 0]; p['body'] = [0, 0, .012 * W(t, sec)]; p['chest'] = [-.012 * b, 0, -.012 * W(t, sec)]
        p['neck'] = [neck + .03 * b, L * .45, 0]; p['head'] = [head - .02 * b, L * .55, -.12 * L]; p['lid'] = blink(t, *blinks)
        p['tail'] = [tail[0], .14 * swing * W(t, sec, 2, .1), 0]; p['tail_tip'] = [tail[1] + .12 * W(t, sec, 2, .4), .7 * swing * W(t, sec, 2, .28), 0]
        k = curve([(0, 0), (sec * .55, 0), (sec * .57, 1), (sec * .6, 0), (sec * .63, 1), (sec * .66, 0)], sec)(t); p['ear_l'] = [0, .3 * k, 0]; p['ear_r'] = [0, 0, 0]
        return p
    return f
LIE = dict(lion=dict(down=-.51, elbow=.10), tiger=dict(down=-.50, elbow=.09), fox=dict(down=-.42, elbow=.19))
REACH = [.9 - .02 * i for i in range(50)]; PAW = {}
def lying(rig, breath, lift=-.10, wide=.03):
    """cat or fox on its belly: elbows on the ground, lower front legs flat and forward, back legs folded beside the body"""
    r = SOLVE[rig]; c = LIE[rig]; p = {'move': [0, c['down'] + .004 * breath, 0], 'body': [.03, 0, 0], 'chest': [lift - .012 * breath, 0, 0]}
    for s, k in (('l', 1), ('r', -1)):
        p['back_' + s] = dict(at=[.10 * k, .05, .30], shank=-1.3, foot=-.05, yaw=.15 * k, splay=.35 * k); best = None
        for z in REACH if (rig, s) not in PAW else [PAW[rig, s]]:  # as far forward as the paw can lie with the elbow on the ground
            p['front_' + s] = dict(at=[wide * k, .07 if rig == 'fox' else .04, z], shank=-1.35, foot=-.05); r.solve(full(rig, p)); e = max(0, r.P['front_elbow_' + s][1] / r.high - c['elbow'])
            if best is None or e < best[0] - 1e-3: best = (e, z)
        PAW[rig, s] = best[1]; p['front_' + s]['at'][2] = best[1]
    return p

# ---------------------------------------------------------------- lion: heavy, slow, head level with the back
make('lion', 'walk', 'lion', 1.7, stride=1.0)(cat_walk(1.7, .64, .10, -.045, .30, -.22, .02, .05, (0, .1)))
make('lion', 'run', 'lion', .72, stride=2.59)(cat_run(.72, .70, .17, -.07, 1., .35, -.25, (.75, .1)))
make('lion', 'idle', 'lion', 6)(stand_idle(6, -.02, .05, -.03, (0, .05), [(0, 0), (1.2, .5), (2.4, .5), (3.4, -.35), (4.6, -.35), (5.5, 0)]))
@make('lion', 'eat', 'lion', 6)
def _(t):
    p = lying('lion', W(t, 6, 2)); up = curve([(0, 0), (2.9, 0), (3.6, 1), (5.2, 1), (5.9, 0)], 6)(t)
    tug = curve([(0, 0), (.5, 1), (.9, 0), (1.5, 1), (1.9, 0), (2.4, 1), (2.8, 0)], 6)(t); chew = max(0, W(t, 6, 14))
    p['neck'] = [.5, .10 * W(t, 6, 2) * (1 - up), .0]; p['head'] = [-.15, .10 * tug, .18 * tug * (1 if t < 1 or t > 2 else -1)]
    q = reach('lion', p, .08 + .05 * tug, {'neck': 1}); p['neck'] = mix(q['neck'], [.15, 0, 0], up); p['head'] = mix(q['head'], [.0, .10 * W(t, 6, 1), 0], up)
    p['jaw'] = [.03 + .22 * chew, 0, 0]; p['lid'] = blink(t, 3.9, 5.0); p['tail'] = [.45, .20 * W(t, 6, 1), 0]; p['tail_tip'] = [.45, .5 * W(t, 6, 1, .2), 0]; return p
@make('lion', 'sleep', 'lion', 5)
def _(t):
    b = W(t, 5, 1); p = lying('lion', b); p['neck'] = [.6, .14, 0]; p['head'] = [-.1, .08, .08]; p = reach('lion', p, .14 + .008 * b, {'neck': 1, 'head': -.25})
    p['lid'] = 1; p['ear_l'] = p['ear_r'] = [-.15, 0, 0]; p['tail'] = [.45, .4, 0]; p['tail_tip'] = [.45, .7 + .06 * W(t, 5, 1, .2), 0]; return p
@make('lion', 'special', 'lion', 5, False, what='roar')
def _(t):
    a = curve([(0, 0), (.9, 1), (1.5, .6), (3.4, .75), (4.8, 0)])(t); r = curve([(0, 0), (1.1, 0), (1.5, 1), (3.1, .9), (3.7, 0), (5, 0)])(t); s = r * sin(t * 26)
    p = {n: dict(at=[0, 0, .03 if n[0] == 'f' else -.03]) for n in FEET}; p['move'] = [0, -.03 - .03 * r, .03 * r - .03 * a]; p['body'] = [-.03 * a, 0, 0]; p['chest'] = [-.05 * a + .06 * r + .004 * s, 0, 0]
    p['neck'] = [.05 - .30 * a + .15 * r + .008 * s, 0, 0]; p['head'] = [.05 * a - .28 * r, .006 * s, 0]; p['jaw'] = [.52 * r + .012 * s, 0, 0]; p['lid'] = .55 * r
    p['ear_l'] = p['ear_r'] = [-.3 * r, 0, 0]; p['tail'] = [.25 * r, .10 * sin(2 * t), 0]; p['tail_tip'] = [.1, .4 * sin(2 * t - 1), 0]; return p

# ---------------------------------------------------------------- tiger: longer, lower, prowling; more sway in the shoulders than the lion
make('tiger', 'walk', 'tiger', 1.45, stride=1.12)(cat_walk(1.45, .72, .085, -.085, .45, -.38, .03, .075, (.1, .25)))
make('tiger', 'run', 'tiger', .62, stride=2.96)(cat_run(.62, .72, .15, -.07, .95, .40, -.30, (.85, .0)))
make('tiger', 'idle', 'tiger', 7)(stand_idle(7, -.03, .12, -.10, (.05, .15), [(0, 0), (1.5, -.6), (2.6, -.6), (3.6, .1), (4.6, .55), (5.8, .55), (6.7, 0)], 1.2, (1.0, 4.1)))
@make('tiger', 'eat', 'tiger', 5)
def _(t):  # stands low over its food, pulls a little, then lifts the head and chews
    up = curve([(0, 0), (2.7, 0), (3.3, 1), (4.4, 1), (4.95, 0)], 5)(t); tug = curve([(0, 0), (.6, 1), (1.1, 0), (1.8, 1), (2.4, 0)], 5)(t); chew = max(0, W(t, 5, 12)); d = 1 - up
    p = {n: dict(at=[.04 if n[-1] == 'l' else -.04, 0, .10 if n[0] == 'f' else .04]) for n in FEET}; p['move'] = [0, -.15 - .02 * tug, -.05 * tug]; p['body'] = [.10, 0, 0]; p['chest'] = [.18 * d + .02, 0, 0]
    p['neck'] = [.9, .12 * W(t, 5, 1), 0]; p['head'] = [-.25, 0, .16 * tug]; q = reach('tiger', p, .06 + .05 * tug, {'neck': 1})
    p['neck'] = mix(q['neck'], [.35, 0, 0], up); p['head'] = mix(q['head'], [-.1, .12 * W(t, 5, 2), 0], up); p['lid'] = blink(t, 3.6)
    p['jaw'] = [.03 + .22 * chew, 0, 0]; p['tail'] = [.1, .15 * W(t, 5, 1), 0]; p['tail_tip'] = [.2, .5 * W(t, 5, 1, .2), 0]; return p
@make('tiger', 'sleep', 'tiger', 5)
def _(t):  # on its belly, chin on the front paws, tail around the body
    b = W(t, 5, 1); p = lying('tiger', b, wide=.0); p['neck'] = [.7, -.16, 0]; p['head'] = [-.1, -.10, -.10]; p = reach('tiger', p, .13 + .008 * b, {'neck': 1, 'head': -.25})
    p['lid'] = 1; p['ear_l'] = p['ear_r'] = [-.12, 0, 0]; return swing(p, (.1, .65, .95, .35), (-.3, -.7, -1.2, -1.7 + .08 * W(t, 5, 1, .2)))
@make('tiger', 'special', 'tiger', 6, False, what='long stretch and yawn')
def _(t):  # front legs far forward, chest down, hips high; then up again
    a = curve([(0, 0), (1.3, 1), (3.3, 1), (4.6, 0), (6, 0)])(t); y = curve([(0, 0), (1.5, 0), (2.2, 1), (2.9, 1), (3.5, 0), (6, 0)])(t); b = curve([(0, 0), (4.2, 0), (4.8, 1), (5.9, 0)])(t); s = W(t, 1, 3) * a
    p = {n: dict(at=[0, 0, (.46 * a if n[0] == 'f' else -.06 * a - .10 * b)], shank=-.75 * a if n[0] == 'f' else 0) for n in FEET}
    p['move'] = [0, -.03 - .05 * a - .02 * b, -.13 * a + .08 * b]; p['body'] = [.33 * a - .03 * b, 0, 0]; p['chest'] = [.10 * a - .08 * b, 0, .004 * s]
    p['neck'] = [.1 - .45 * a - .2 * y, 0, 0]; p['head'] = [-.08 + .15 * a - .20 * y, 0, 0]; p['jaw'] = [.60 * y, 0, 0]; p['lid'] = min(1, y * 1.3); p['ear_l'] = p['ear_r'] = [-.35 * y, 0, 0]
    p['tail'] = [.95 * a, .1 * sin(2 * t), 0]; p['tail_tip'] = [.2 + .5 * a, .35 * sin(2 * t - 1), 0]; return p

# ---------------------------------------------------------------- horse. The model carries its tail high like an Arabian: HANG lets it down
def hang(p, k=1., x=0., y=0.): p['tail'] = [-1.25 * k + x, .5 * y, 0]; p['tail_2'] = [.75 * k, y, 0]; p['tail_3'] = [.35 * k, y, 0]; p['tail_tip'] = [.1 * k, y, 0]; return p
@make('horse', 'walk', 'horse', 1.25, stride=1.05)
def _(t):
    p = cat_walk(1.25, .62, .085, -.025, .22, -.10, .008, .02, (0, 0), narrow=.02, nod=.06)(t)
    for n in ('front_l', 'front_r'): p[n]['shank'] *= 1.1
    return hang(p, 1, .04 * W(t, 1.25, 2), .10 * W(t, 1.25))
@make('horse', 'run', 'horse', .60, stride=3.0)
def _(t):
    p = cat_run(.60, .86, .20, -.05, .22, .50, -.42, (0, 0), dict(back_r=0, back_l=.12, front_r=.24, front_l=.38), .04, 1.5, -.2)(t); w = W(t, .60, 1, .2); p['body'][0] *= 1.2
    return hang(p, .45, .12 * w, .04 * W(t, .6))
@make('horse', 'idle', 'horse', 7)
def _(t):
    p = stand_idle(7, -.01, .12, -.05, (0, 0), [(0, 0), (1.4, .35), (2.8, .35), (4.0, -.3), (5.4, -.3), (6.5, 0)], blinks=(1.2, 3.4, 5.9))(t); f = curve([(0, 0), (4.4, 0), (4.7, 1), (5.1, -.6), (5.5, 0)], 7)(t)
    p['back_r'] = dict(at=[0, .02, .10], shank=.30, foot=.55); return hang(p, 1, 0, .10 * W(t, 7, 2) + .35 * f)
@make('horse', 'eat', 'horse', 6)
def _(t):  # grazes: lips at the ground, small pulls, then lifts the head a little and chews
    up = curve([(0, 0), (4.0, 0), (4.6, 1), (5.4, 1), (5.95, 0)], 6)(t); tug = curve([(0, 0), (.7, 0), (.95, 1), (1.3, 0), (2.2, 0), (2.45, 1), (2.8, 0), (3.6, 0)], 6)(t); chew = max(0, W(t, 6, 9))
    p = dict(front_l=dict(at=[.03, 0, .26], shank=-.2), front_r=dict(at=[-.03, 0, -.14], shank=.25, foot=.2), back_l=dict(at=[0, 0, -.04]), back_r=dict(at=[0, 0, .08])); p['move'] = [0, -.05, .02]; p['body'] = [.09 - .03 * up, 0, .01 * W(t, 6)]; p['chest'] = [.10, 0, 0]
    p['neck'] = [1.55, .05 * W(t, 6), 0]; p['neck_2'] = [.25, .04 * W(t, 6), 0]; p['head'] = [-1.10 + .06 * tug, 0, .05 * tug]; p = reach('horse', p, .03 + .03 * tug + .30 * up, {'neck': .75, 'chest': .25}, lo=-1, hi=.6)
    p['jaw'] = [.02 + .10 * chew, 0, 0]; p['lid'] = max(.25, blink(t, 1.7, 4.9)); f = max(0, W(t, 6, 5)) * (t % 3 < 1.2); p['ear_l'] = [0, .4 * f, 0]; p['ear_r'] = [0, -.3 * max(0, W(t, 6, 3)), 0]
    return hang(p, 1, 0, .22 * W(t, 6, 2))
@make('horse', 'sleep', 'horse', 6)
def _(t):  # lies on its belly with folded legs, the nose resting on the ground
    b = W(t, 6); p = {'move': [0, -.62 + .004 * b, 0], 'body': [.0, 0, .10], 'chest': [-.015 * b, 0, .02]}
    p['front_l'] = dict(at=[.02, .03, -.10], shank=1.75, foot=2.6); p['front_r'] = dict(at=[-.06, .03, -.02], shank=1.75, foot=2.6)
    p['back_l'] = dict(at=[.16, .05, .42], shank=-1.45, foot=-.9, splay=.3); p['back_r'] = dict(at=[-.12, .05, .36], shank=-1.45, foot=-.9, splay=-.3)
    p['neck'] = [.75, .12, 0]; p['neck_2'] = [.1, .1, 0]; p['head'] = [-.35, .05, 0]; p = reach('horse', p, .04 + .004 * b, {'neck': 1}, lo=-.8, hi=.6); p['lid'] = 1; p['ear_l'] = [.15, .2, 0]; p['ear_r'] = [.15, -.2, 0]
    return swing(p, (-1.2, -.1, .85, 1.45), (-.1, -.25, -.4, -.55 + .02 * b))
@make('horse', 'special', 'horse', 4, False, what='rears up and calls')
def _(t):
    c = curve([(0, 0), (.45, 1), (.8, 0), (4, 0)])(t); a = curve([(0, 0), (.45, -.06), (1.3, 1), (2.3, 1), (3.1, 0), (4, 0)])(t); k = max(0, a); w = sin(9 * t) * k; q = curve([(0, 0), (1.1, 0), (1.5, 1), (2.3, .9), (2.7, 0), (4, 0)])(t)
    p = {n: dict(at=[0, 0, .10 * k], shank=0) for n in ('back_l', 'back_r')}; p['move'] = [0, -.05 * c - .10 * k, -.10 * k]; p['body'] = [-.78 * a, 0, 0]; p['chest'] = [-.08 * a, 0, 0]
    for n, h, s in (('front_l', 0, 1), ('front_r', .10, -1)): p[n] = dict(at=[0, (.86 - h + .07 * w * s) * k, (-.12 + .10 * w * s) * k], shank=(1.0 + .35 * w * s) * k, foot=(1.5 + .3 * w * s) * k)
    p['neck'] = [.10 + .45 * k + .1 * c, 0, 0]; p['head'] = [-.05 + .10 * k, 0, 0]; p['jaw'] = [.24 * q + .02 * q * sin(30 * t), 0, 0]; p['ear_l'] = p['ear_r'] = [-.3 * k, 0, 0]
    return hang(p, 1 - .6 * k, 0, .08 * sin(4 * t))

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

# ---------------------------------------------------------------- arctic fox: light and quick, the tail carried low
make('fox', 'walk', 'fox', .95, stride=1.2)(cat_walk(.95, .62, .10, -.03, .25, -.18, .015, .04, (.10, .15), narrow=.05))
make('fox', 'run', 'fox', .48, stride=3.0)(cat_run(.48, .82, .18, -.05, 1., .30, -.22, (.38, .10)))
make('fox', 'idle', 'fox', 6)(stand_idle(6, -.02, .0, .0, (.05, .1), [(0, 0), (.8, .7), (2.0, .7), (2.5, -.4), (4.0, -.4), (4.6, .2), (5.6, 0)], .8, (.7, 2.3, 4.7)))
@make('fox', 'eat', 'fox', 5)
def _(t):  # nibbles berries: quick small bites at the ground, then looks up and chews
    up = curve([(0, 0), (2.7, 0), (3.1, 1), (4.5, 1), (4.95, 0)], 5)(t); d = 1 - up; nib = max(0, W(t, 5, 15)); p = {n: dict(at=[0, 0, .12 if n == 'front_l' else (-.02 if n[0] == 'f' else .0)]) for n in FEET}
    p['move'] = [0, -.05 - .03 * d, -.02 - .06 * d]; p['body'] = [.03 + .17 * d, 0, 0]; p['chest'] = [.02 + .26 * d, 0, 0]; p['neck'] = [.8, .10 * W(t, 5, 2), 0]; p['head'] = [-.55, 0, 0]
    q = reach('fox', p, .05 + .025 * nib, {'neck': 1}); p['neck'] = mix(q['neck'], [0, 0, 0], up); p['head'] = mix(q['head'], [-.05, .3 * W(t, 5, 1, .5), .1 * W(t, 5, 1)], up)
    p['jaw'] = [.02 + .20 * nib, 0, 0]; p['lid'] = blink(t, 3.5); p['ear_l'] = [0, .25 * max(0, W(t, 5, 4)), 0]; p['tail'] = [.05, .12 * W(t, 5, 2), 0]; p['tail_tip'] = [.2, .3 * W(t, 5, 2, .2), 0]; return p
@make('fox', 'sleep', 'fox', 5)
def _(t):  # down on its belly, nose low, the thick tail drawn around towards the face
    b = W(t, 5, 1); p = lying('fox', 1.5 * b, wide=-.03); p['body'][1] = .0; p['chest'][1] = .30; p['neck'] = [.8, .55, 0]; p['head'] = [-.1, .25, .12]; p = reach('fox', p, .14 + .01 * b, {'neck': 1, 'head': -.25})
    p['lid'] = 1; p['ear_l'] = p['ear_r'] = [-.15, 0, 0]; return swing(p, (.38, .45, .6, .7), (-.6, -1.2, -1.8, -2.2 - .03 * b))
@make('fox', 'special', 'fox', 4, False, what='play bow')
def _(t):  # elbows down, hips up, tail wagging, two small bounces, then up again
    a = curve([(0, 0), (.45, 1), (3.1, 1), (3.7, 0), (4, 0)])(t); b = curve([(0, 0), (1.1, 0), (1.3, 1), (1.5, 0), (1.9, 0), (2.1, 1), (2.3, 0), (4, 0)])(t); w = sin(t * 15) * a
    p = {n: dict(at=[(.03 if n[-1] == 'l' else -.03) * a, 0, .30 * a if n[0] == 'f' else -.03 * a], shank=-.95 * a if n[0] == 'f' else 0) for n in FEET}
    p['move'] = [0, -.03 + .04 * a + .04 * b, -.08 * a]; p['body'] = [.36 * a - .05 * b, .05 * w, .04 * w]; p['chest'] = [.08 * a - .05 * b, -.04 * w, -.04 * w]
    p['neck'] = [-.45 * a - .10 * b, 0, 0]; p['head'] = [.05 * a, .15 * sin(3 * t) * a, .22 * sin(2.2 * t) * a]; p['jaw'] = [.18 * a, 0, 0]; p['lid'] = blink(t, .3, 2.7)
    p['tail'] = [.40 * a, .30 * w, 0]; p['tail_tip'] = [.25 * a, .7 * sin(t * 15 - 1) * a, 0]; return p

SOLVE = {m: Rig(m, MAP(m)) for m in ('lion', 'tiger', 'fox', 'horse', 'elephant')}
