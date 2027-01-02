"""Walks and runs. The step plan (who is on the ground when) is given; how the trunk rises, sways and turns follows from which legs carry it."""
from body import *
def sk_tip(sk, k): return sk.tiplen[k[:-2]]
quint = lambda u: .25 * u ** 3 * (10 + u * (-15 + 6 * u)) + .75 * u * u * (3 - 2 * u)  # the foot leaves and meets the ground at the speed of the ground
def bump(u, skew=1.): u = np.clip(u, 0, 1) ** skew; return np.sin(np.pi * u) ** 1.35
def load(u, soft=1.): return np.sin(np.pi * np.clip(u, 0, 1)) ** (.7 + .7 * soft)  # how much a leg carries during its stance. soft: it takes the weight gradually, not with a jolt
def fitted(sk, sec, stride, legs, duty, lift, centre, width, style, rounds=3):
    """A foot lands when the ground comes within reach of a slightly bent leg, not before. Planned touch-downs that lie farther ahead are put off: otherwise the leg hangs in the air, stretched, and snaps when the ground arrives."""
    from body import Move
    bent = style.get('bent', .965); legs, duty = dict(legs), {k: (duty[k[:-2]] if isinstance(duty, dict) and k not in duty else duty[k] if isinstance(duty, dict) else duty) for k in FEET}; centre = {k: centre[k[:-2]] if k[:-2] in centre else centre[k] for k in FEET}
    for _ in range(rounds):
        g = gait(sk, sec, stride, legs, duty, lift, centre, width, style); m = Move(sk, sec, True, g, 240 / sec); m.bones(); D, P = sk.fk(m.R, m.v('move'), m.sh); late = 0.
        for k in FEET:
            l = sk.leg[k]; hip = P[l['n'][0]]; pos = m.foot(k, 'pos', np.zeros(3)) * sk.high + l['r'][3]; d = np.linalg.norm((pos - hip)[:, 1:], axis=1); u = np.arange(m.N) / m.N; p = (u - legs[k]) % 1; on = p < duty[k] * .5; far = on & (d > bent * (l['full']))
            if far.any(): w = p[far].max() + .5 / m.N; z0 = centre[k] + stride * duty[k] / 2 - stride * w; legs[k] += w; duty[k] -= w; centre[k] = z0 - stride * duty[k] / 2; late = max(late, w)
        if late < .004: break
    return g
def gait(sk, sec, stride, legs, duty, lift, centre, width, style, loop_fps=None, start=None):
    """legs: touch-down times (share of the cycle). stride, lift, centre, width: in body heights. style: numbers for the character of the gait. -> f(t) for Move"""
    n = 240; U = np.arange(n) / n; H = sk.high; st = style; get = lambda d, k: (d[k] if k in d else d[k[:-2]]) if isinstance(d, dict) else d; soft = st.get('soft', 0.); tr = {}
    for k in FEET:
        fore = k[:5] == 'front'; du = get(duty, k); p = (U - legs[k]) % 1; on = p < du; us = np.clip(p / du, 0, 1); uw = np.clip((p - du) / (1 - du), 0, 1); S = stride * du; c = get(centre, k); z = np.where(on, c + S / 2 - stride * p, c - S / 2 + stride * (quint(uw) + get(st.get('late', 0.), k) * uw * uw * (uw - 1)) - stride * uw * (1 - du)); up = get(lift, k) * bump(uw, .80 if not fore else .92) * ~on
        heel = get(st['heel'], k); rl = heel * step(us, 1 - get(st['off'], k), 1.) ** 1.3 * on + heel * np.exp(-uw * st.get('unroll', 9)) * ~on * 1.0; rl = np.where(on, rl, heel * (1 - step(uw, 0, .30))); 
        if st.get('fit'):  # the heel comes up as one curve that runs on through the lift-off: it is still turning when the toe leaves the ground
            w1, w2 = get(st['off'], k) * du, st.get('down', .42) * (1 - du); q = np.where(on, (p - du) / w1, (p - du) / w2); a = np.clip(1 + q, 0, 1); b = np.clip(q, 0, 1); rl = smooth_loop(heel * np.where(on, a * a, (1 + 2 * b + min(1.5, 2 * w2 / w1) * b) * (1 - b) ** 2), 14)
        curl = get(st['curl'], k) * bump(uw, .8) * ~on; toe_up = -get(st.get('toe_up', .12), k) * step(uw, .62, .92) * (1 - step(uw, .95, 1.)) * ~on
        tl = sk_tip(sk, k) / H; up = up + tl * np.sin(np.maximum(curl + rl * ~on * 0, 0)) + .5 * tl * np.sin(np.maximum(-toe_up, 0)); plant = on * (1 - step(rl, .0, .12)) + 0.; fold = get(st['fold'], k) * bump(uw, .74 if fore else .7) * ~on; give = get(st['give'], k) * load(us, soft) * on + (get(st.get('hock', 0.), k) + get(st.get('push', 0.), k) * (step(us, .45, 1.) * on + (1 - step(uw, 0, .35)) * ~on)) * (1 if not fore else 1); w = -sk.leg[k]['sign'] * get(width, k); tr[k] = dict(fly=~on * 1., air=~on * (1 - step(uw, .78, 1.)), plant=plant, z=z, y=up, x=np.full(n, w) + sk.leg[k]['sign'] * st.get('swing_out', .01) * bump(uw) * ~on, roll=rl, pitch=curl + toe_up, fold=fold + give, load=load(us, soft) * on, on=on, rise=load(us, soft) * on, past=(get(st.get('past', 0.), k) * load(us, soft) * on + get(st.get('past_sw', 0.), k) * bump(uw, .8) * ~on))
    L = {k: sk.leg[k]['full'] / H for k in FEET}; sm = lambda x, h=4: smooth_loop(x, h)
    def girdle(a):
        l, r = tr[a + '_l'], tr[a + '_r']; w = l['load'] + r['load'] + .25; drop = -(l['load'] * (l['z'] - get(centre, a + '_l')) ** 2 + r['load'] * (r['z'] - get(centre, a + '_r')) ** 2) / w / (2 * L[a + '_l']); return dict(y=sm(drop - drop.mean()), x=sm((l['load'] - r['load']) / w), yaw=sm((l['z'] - r['z']) / 2, 3))
    F, B = girdle('front'), girdle('back'); base = np.linalg.norm(sk.rest['front_leg_l'][2] - sk.rest['back_leg_l'][2]) / H; yb, yf = B['y'] * st['bob'] , F['y'] * st['bob']; air = st.get('air', np.zeros(n)) if not callable(st.get('air')) else st['air'](U)
    pit = -(yf - yb) / base + (st['pitch'](U) if 'pitch' in st else 0); cols = {}
    bend_p = st['flex'](U) if 'flex' in st else np.zeros(n); yawb, yawf = -B['yaw'] * st['hip_yaw'], -F['yaw'] * st['sh_yaw']; rb, rf = B['x'] * st['hip_roll'], F['x'] * st['sh_roll']; swx = (B['x'] + F['x']) / 2 * st['sway']
    hp = st.get('hip', 0); neck, head = st['neck'], st['head']; nod = st.get('nod', 0) * sm(np.roll(yf, int(n * st.get('nod_lag', .03)))) / max(np.abs(yf).max(), 1e-6); arr = dict(mx=swx, my=st['low'] + yb + air, mz=(st['surge'](U) if 'surge' in st else 0 * U), pit=pit, yawb=yawb, rb=rb, bp=bend_p, byaw=yawf - yawb, broll=rf - rb, nod=nod)
    def at(x, u): i = (u % 1) * n; j = int(i) % n; q = i - int(i); return x[j] * (1 - q) + x[(j + 1) % n] * q
    def f(t):
        u = (t / sec) % 1; a = {k: at(x, u) for k, x in arr.items()}; o = dict(move=[a['mx'], a['my'], a['mz']], body=[a['pit'] - a['bp'] * st.get('pelvis', .45) + hp, a['yawb'], a['rb']], bend=[a['bp'], a['byaw'], a['broll']], neck=[neck + a['nod'], st.get('neck_sway', .0) * at(F['x'], u), 0], head=[head - a['nod'] * .8, 0, 0], breath=math.sin(TAU * u * st.get('breaths', 1)))
        for k in FEET: q = tr[k]; g = {x: at(q[x], u) for x in ('roll', 'pitch', 'past', 'plant', 'air', 'fly')}; fo = at(q['fold'], u); g.update(pos=[at(q['x'], u), at(q['y'], u), at(q['z'], u)], fold=fo, bias=fo, rise=st['rise'] * (at(q['rise'], u) - .45) if k[0] == 'f' else 0, ratio=st.get('ratio', .8), yaw=-sk.leg[k]['sign'] * get(st.get('toe_in', 0.), k), scap_k=st.get('scap', .38)); o[k] = g
        for k, v in st.get('extra', lambda u: {})(u).items(): o[k] = v
        return o
    f.tr, f.n = tr, n; return f
