"""From wishes to a finished clip: trunk, neck, feet, face, loose parts, and the writing of the file."""
import json, math, os
import numpy as np
from engine import *
FPS = 60
# species: how it folds, how loose its parts hang, how big its face moves are. tip: from the last foot joint to the front edge of the sole
TRUNK = ('trunk_1', 'trunk_1b', 'trunk_1c', 'trunk_2', 'trunk_2b', 'trunk_2c', 'trunk_3', 'trunk_3b', 'trunk_3c', 'trunk_4', 'trunk_4b', 'trunk_4c', 'trunk_5', 'trunk_5b', 'trunk_6', 'trunk_6b'); PART = [(0, 1), (1, 4), (4, 7), (7, 10), (10, 13), (13, 16)]  # six wishes steer sixteen joints
HANG = (.44, .13, .155, .13, .05, 0.)
HELP = dict(wrist='front_knee', elbow='front_elbow', shoulder='front_leg', knee='back_knee', ankle='back_hock', hip='back_leg')  # bones that turn half as far as the joint and keep it full
SP = dict(
 bear=dict(springs=[(('tail', 'tail_2', 'tail_3', 'tail_tip'), 3.0, .3, .25), (('belly',), 1.8, .16, .75), (('ear_l', 'ear_r'), 7, .3, .2)], follow=(.40, .15, .0), tail_r=.05),
 zebra=dict(springs=[(('tail', 'tail_2', 'tail_3', 'tail_tip'), 1.25, .20, .55), (('mane_1', 'mane_2', 'mane_3'), 5.5, .22, .16), (('belly',), 3.2, .25, .20), (('ear_l', 'ear_r'), 7, .3, .2)], follow=(.5, .2, .0), tail_r=.06),
 sheep=dict(springs=[(('tail', 'tail_2', 'tail_3', 'tail_tip'), 2.6, .22, .45), (('belly',), 2.8, .20, .55), (('ear_l', 'ear_r'), 4.2, .24, .40)], follow=(.45, .18, .0), tail_r=.05),
 cow=dict(springs=[(('tail', 'tail_2', 'tail_3', 'tail_tip'), 1.0, .18, .55), (('udder',), 1.9, .18, .65), (('dewlap',), 2.2, .20, .9), (('belly',), 2.0, .20, .35), (('ear_l', 'ear_r'), 3.8, .24, .40)], follow=(.45, .18, .0), tail_r=.05),
 goat=dict(springs=[(('tail', 'tail_2', 'tail_3', 'tail_tip'), 4.5, .25, .25), (('beard',), 2.0, .16, 1.0), (('skirt_l', 'skirt_r'), 1.9, .18, .75), (('ruff',), 2.0, .18, .8), (('belly',), 2.4, .20, .45), (('ear_l', 'ear_r'), 5, .26, .30)], follow=(.45, .18, .0), tail_r=.05),
 lion=dict(tip=dict(front=.105, back=.085), springs=[(('tail', 'tail_2', 'tail_3', 'tail_tip'), 1.05, .16, .55), (('mane_top',), 2.6, .22, .30), (('mane_l', 'mane_r'), 2.1, .20, .55), (('mane_low',), 1.7, .20, .60), (('belly',), 2.6, .22, .35), (('ear_l', 'ear_r'), 6, .3, .25)], follow=(.35, .12, .0), tail_r=.05),
 tiger=dict(tip=dict(front=.10, back=.08), springs=[(('tail', 'tail_2', 'tail_3', 'tail_tip'), 1.05, .16, .50), (('belly',), 2.3, .20, .55), (('ear_l', 'ear_r'), 6, .3, .25)], follow=(.35, .12, .0), tail_r=.05),
 horse=dict(tip=dict(front=.065, back=.055), springs=[(('tail', 'tail_2', 'tail_3', 'tail_tip'), 1.15, .20, .55), (('mane_1', 'mane_2', 'mane_3'), 2.3, .18, .7), (('forelock',), 2.6, .2, .6), (('belly',), 3.0, .25, .22), (('ear_l', 'ear_r'), 7, .3, .2)], follow=(.5, .2, .0), tail_r=.06),
 fox=dict(tip=dict(front=.055, back=.065), springs=[(('tail', 'tail_2', 'tail_3', 'tail_tip'), 1.5, .22, .50), (('belly',), 3.2, .22, .40), (('ear_l', 'ear_r'), 7, .3, .2)], follow=(.35, .12, .0), tail_r=.09),
 elephant=dict(tip=dict(front=.17, back=.16), springs=[(('tail', 'tail_2', 'tail_3', 'tail_tip', 'tail_5', 'tail_6', 'tail_7', 'tail_8'), .80, .16, .30), (('belly',), 1.6, .20, .30), (('ear_l',), 1.3, .28, .25), (('ear_r',), 1.3, .28, .25), *[((f'ear_{p}{i}_{s}',), 1.9 - .25 * i, .22, .35) for s in 'lr' for p in ('top', 'mid', 'low') for i in (1, 2, 3)], (TRUNK, .75, .34, .16)], jaw0=-.14, follow=(.4, .15, .0), tail_r=.05))
CHANNEL = ('jaw', 'lid_l', 'lid_r', 'low', 'look_y', 'look_p', 'brow', 'frown', 'smile', 'snarl', 'nose', 'ear_p', 'ear_y', 'ear_ly', 'ear_ry', 'ear_lp', 'ear_rp', 'tongue', 'tongue_up', 'breath', 'ear_up', 'ear_lu', 'ear_ru')
class Move:
    """one clip. f(t) -> dict of wishes; everything left out rests"""
    def __init__(s, sk, seconds, loop, f, fps=FPS):
        s.sk, s.loop, s.sec, s.fps = sk, loop, seconds, fps; s.n = n = max(12, round(seconds * fps)); s.fps = n / seconds; s.t = np.arange(n if loop else n + 1) * seconds / n; s.N = len(s.t); K = [f(t) for t in s.t]; s.K = K; z3 = np.zeros(3)
        s.g = lambda k, d=0.: np.array([q.get(k, d) for q in K], float); s.v = lambda k: np.array([np.asarray(q.get(k, z3), float) for q in K]); s.foot = lambda k, a, d=0.: np.array([np.asarray(q.get(k, {}).get(a, d), float) for q in K])
    def bones(s):
        sk, v, g = s.sk, s.v, s.g; R = {}; sh = {}; has = lambda b: b in sk.rest; E = euler; p = SP[sk.id]
        R['body'] = E(v('body')); bend = v('bend'); tr = [b for b in ('loin', 'chest', 'withers') if has(b)]; part = dict(loin=.36, chest=.36, withers=.28) if len(tr) == 3 else {b: 1 / len(tr) for b in tr}
        for b in tr: R[b] = E(bend * part[b] + v(b))
        D, P = sk.fk({k: R[k] for k in R}, v('move'), {}); W = D['withers' if has('withers') else 'chest']
        # the head keeps its aim in space, the neck carries it there: neck and head are wanted as turns in space, and follow the trunk only a little
        fo = [x if q is None else q for x, q in zip(p['follow'], s.K[0].get('follow', (None,) * 3))]; rv = vec(W); prev = W; nb = [b for b in ('neck', 'neck_2') if has(b)]; prev = D['nape'] if 'nape' in D else prev; nk, hd = v('neck'), v('head')
        for i, b in enumerate(nb): a = nk * ((i + 1) / len(nb)) + v(b) ; world = turnvec(rv * (fo[0] if len(nb) > 1 and i == 0 else fo[1])) @ E(a); R[b] = np.swapaxes(prev, -1, -2) @ world; prev = world
        R['head'] = np.swapaxes(prev, -1, -2) @ turnvec(rv * fo[2]) @ E(nk + hd); tail = [b for b in p['springs'][0][0] if has(b)]; cur = v('tail_curl')
        for i, b in enumerate(tail): R[b] = E(v(b) + (v('tail_base') if i == 0 else cur * (.5 + .5 * i / len(tail))))
        if 'trunk_1b' in sk.rest:
            hang = np.array([q.get('trunk', HANG) for q in s.K], float); side = np.array([q.get('trunk_y', (0,) * 6) for q in s.K], float)
            for i, (a, b) in enumerate(PART):
                for j in range(a, b):
                    u = (j - a + .5) / (b - a) - .5; w = lambda x: (x[:, i] * (1 - abs(u)) + x[:, max(0, i - 1) if u < 0 and i > 1 else min(5, i + 1) if u > 0 and i else i] * abs(u)) / (b - a) if i else x[:, 0]; R[TRUNK[j]] = E(np.stack([w(hang), w(side), 0 * s.t], -1))
            curl = g('finger'); R['finger_up'] = E(np.stack([curl, 0 * curl, 0 * curl], -1)); R['finger_down'] = E(np.stack([-curl, 0 * curl, 0 * curl], -1))
        for b in sk.rest:
            if b.startswith(('trunk_', 'mane', 'rib', 'belly')) and b not in R: R[b] = E(v(b))
        for i, b in enumerate(('ear_l', 'ear_r')):
            if has(b): k = 1 - 2 * i; x = 'lr'[i]; R[b] = E(np.stack([g('ear_p') + g(f'ear_{x}p'), k * (g('ear_y') + g(f'ear_{x}y')), k * (g('ear_z') + g('ear_up') + g(f'ear_{x}u'))], -1))
        for side in 'lr':
            q = f'front_{side}'; leg = sk.leg[q]; pos = s.foot(q, 'pos', np.zeros(3)); f0 = s.foot(q, 'scap', None) if s.K[0].get(q, {}).get('scap') is not None else None; L = leg['full'] / sk.high; reach = np.arctan2(pos[:, 2], L); reach = reach if f0 is None else np.where(np.isnan(f0), reach, f0)
            if has(f'scapula_{side}'): R[f'scapula_{side}'] = E(np.stack([-reach * s.foot(q, 'scap_k', .38), 0 * reach, 0 * reach], -1)); sh[f'scapula_{side}'] = np.stack([0 * reach, s.foot(q, 'rise', 0.), 0 * reach], -1)
        s.R, s.sh = R, sh; return R, sh
    def legs(s):
        sk = s.sk; D, P = sk.fk(s.R, s.v('move'), s.sh); s.miss = {}; s.info = {}
        for k in FEET:
            l = sk.leg[k]; fore = k[:5] == 'front'; hip = P[l['n'][0]]; u = sk.up[l['n'][0]]; fo = lambda a, d=0.: s.foot(k, a, d); girdle = D['withers' if fore and 'withers' in D else 'chest' if fore else 'body']; side = mv(girdle @ euler(np.stack([0 * fo('splay'), 0 * fo('splay'), fo('splay')], -1)), np.array([1., 0, 0]))
            spec = dict(pos=fo('pos', np.zeros(3)) + (s.pin[k] if getattr(s, 'pin', None) else 0.) + np.outer(s.fix[k] if hasattr(s, 'fix') else 0 * s.t, [0, 1, 0]), roll=fo('roll'), pitch=fo('pitch'), yaw=fo('yaw'), lean=fo('lean'), fold=fo('fold') if fore else fo('bias'), past=fo('past'), air=fo('air', 0.), ratio=s.K[0].get(k, {}).get('ratio', .8)); 
            if getattr(s, 'soften', 0):  # a foot that would have to reach farther than its leg is long comes down a little later, in one smooth curve, instead of hanging on a stretched leg
                from scipy.ndimage import gaussian_filter1d as gf, maximum_filter1d as mf
                j = (spec['pos'] * sk.high + l['r'][3]) - hip; d = np.linalg.norm(j, axis=1); ex = np.maximum(d - s.soften * l['full'], 0); ex = gf(mf(ex, 2 * int(s.fps * .035) + 1, mode='nearest'), s.fps * .022, mode='nearest'); spec['pos'] = spec['pos'] - (ex / d)[:, None] * j / sk.high
            W, m, inf = solve_leg(sk, k, hip, side, spec, s.loop); s.miss[k] = m; s.info[k] = inf; prev = D[u]
            for b in l['n']: s.R[b] = np.swapaxes(prev, -1, -2) @ W[b]; prev = W[b]
            if not s.loop:  # single actions: no joint may snap while its foot is free
                from scipy.ndimage import gaussian_filter1d as gf
                free = gf((s.foot(k, 'plant', 1.) < .5).astype(float), s.fps * .03, mode='nearest')[:, None]
                if free.max() > .01:
                    for b in l['n'][:3]: r = np.unwrap(vec(s.R[b]), axis=0); s.R[b] = turnvec(r + (gf(r, s.fps * .045, axis=0, mode='nearest') - r) * np.clip(free * 1.5, 0, 1))
            if getattr(s, 'glide', 0):  # folding under a body that is going down: the joints turn gently, the exact spot of the hoof does not matter there
                from scipy.ndimage import gaussian_filter1d as gf
                w = gf(step(-s.v('move')[:, 1], *getattr(s, 'glide_at', (.16, .34))) * (1 - step(s.t / s.t[-1], *getattr(s, 'glide_end', (2, 3)))), s.fps * .05, mode='nearest')[:, None]
                for b in l['n']: r = np.unwrap(vec(s.R[b]), axis=0); q = gf(r, s.fps * .055, axis=0, mode='nearest') if getattr(s, 'glide_end', (2, 3))[0] < 1 and k[0] == 'f' else r; s.R[b] = turnvec(q + (gf(r, s.fps * s.glide, axis=0, mode='nearest') - q) * w)
            if s.loop and fo('air').any():  # in the air the joints glide: only slow harmonics are kept
                a = np.array([float(q.get(k, {}).get('fly', q.get(k, {}).get('air', 0)) > .5) for q in s.K]); a = np.clip(smooth_loop(a, 10) * 1.3 - .10, 0, 1)[:, None]
                for b in l['n'][:3 if a.min() < .5 else None]: r = vec(s.R[b]); s.R[b] = turnvec(r + (smooth_loop(r, 7 if a.min() < .5 else 4) - r) * a * .9)
        for h, b in HELP.items():
            for x in 'lr':
                if f'help_{h}_{x}' in sk.rest: s.R[f'help_{h}_{x}'] = turnvec(vec(s.R[f'{b}_{x}']) * .5)
    def face(s):
        sk, g, R, sh = s.sk, s.g, s.R, s.sh; has = lambda b: b in sk.rest; z = 0 * s.t; E = lambda *a: euler(np.stack([z + x for x in a], -1)); size = (sk.rest['head'][1] - 0) / sk.high * .0 + .028 * {'lion': 1.45, 'tiger': 1.35, 'horse': 1.3, 'fox': 1.55, 'elephant': 1.0, 'bear': 1.3, 'zebra': 1.25, 'sheep': 1.15, 'cow': 1.25, 'goat': 1.1}[sk.id]; R['jaw'] = E(np.maximum(g('jaw'), -.2) + SP[sk.id].get('jaw0', 0), g('jaw_y'), 0)
        for i, x in enumerate('lr'):
            k = 1 - 2 * i; eye = euler(np.stack([z + g('look_p') * .45, z + g('look_y') * .5, z], -1))
            if has('eye_' + x): R['eye_' + x] = eye
            for b, a in (('lid_' + x, np.clip(g('lid_' + x) + g('lid') + .25 * g('look_p'), -.16, 1.02)), ('lidlow_' + x, np.clip(g('low'), 0, 1))):
                if b in sk.lids: R[b] = turnvec(np.outer(a * sk.lids[b]['close'], sk.lids[b]['axis']))
            if has('brow_' + x): sh['brow_' + x] = np.stack([-k * .5 * size * g('frown'), size * (.75 * g('brow') - .7 * g('frown') + k * .6 * g('tilt')), z], -1)
            if has('corner_' + x): sh['corner_' + x] = np.stack([k * .25 * size * g('smile'), size * (.75 * g('smile')), -size * .55 * np.maximum(g('smile'), 0)], -1)
            if has('cheek_' + x): sh['cheek_' + x] = np.stack([k * .1 * size * g('snarl'), size * (.75 * g('snarl') + .25 * g('smile')), -.2 * size * g('snarl')], -1)
            if has('rib_' + x): R['rib_' + x] = E(0, 0, k * .030 * g('breath'))
        if has('nose'): sh['nose'] = np.stack([z, size * .35 * (g('nose') + .5 * g('snarl')), z], -1)
        if has('tongue'): R['tongue'] = E(-.25 * g('tongue_up'), 0, 0); R['tongue_2'] = E(.55 * g('tongue_up') * -1 + .5 * g('tongue'), 0, 0); sh['tongue'] = np.stack([z, .006 * g('tongue'), .062 * size / .04 * g('tongue')], -1)
    def loose(s):
        """tail, ears, mane, belly and trunk answer to how their root is thrown about"""
        sk = s.sk; gain = s.g('loose', 1.); mv_ = s.v('move')
        for names, f0, z, k in SP[sk.id]['springs']:
            ch = [b for b in names if b in sk.rest]
            for i, b in enumerate(ch):
                D, P = sk.fk(s.R, mv_, s.sh); kid = ch[i + 1] if len(ch) > 1 and i + 1 < len(ch) and sk.up[ch[i + 1]] == b else None; d = sk.rest[kid] - sk.rest[b] if kid else (sk.rest[b] - sk.rest[ch[i - 1]] if i and sk.up[b] == ch[i - 1] else np.array([0, .6 if b.startswith('ear') else -1., 0]) * .12 * sk.high); l = max(np.linalg.norm(d), .05 * sk.high); u = sk.up[b]; w = mv(D[b], unit(d)); a = second(P[b], s.fps, s.loop); tq = np.cross(w, -a) / l; rv = vec(D[u]); rv = np.unwrap(rv, axis=0) if not s.loop else rv; al = -second(rv, s.fps, s.loop); force = (1 if len(ch) < 6 else .45) * np.einsum('nji,nj->ni', D[u], tq) * .16 * (1 + .25 * i) + np.einsum('nji,nj->ni', D[u], al) * .55
                y = spring(force, s.fps, f0 * (1 + .12 * i), z, s.loop) * k * gain[:, None]; lim = .42 if 'tail' in b or 'trunk' in b else .22; m = np.linalg.norm(y, axis=1, keepdims=True); y = y * np.tanh(m / lim) * lim / np.maximum(m, 1e-9); s.R[b] = turnvec(y) @ s.R.get(b, np.tile(np.eye(3), (s.N, 1, 1)))
    def floor(s, names=None, r=None):
        """a tail lies on the ground, it does not sink in"""
        sk = s.sk; ch = [b for b in SP[sk.id]['springs'][0][0] if b in sk.rest]; r = (r or SP[sk.id]['tail_r']) * (1 if sk.id != 'elephant' else 2); mv_ = s.v('move'); ends = ch[1:] + [None]
        for b, kid in zip(ch, ends):
            D, P = sk.fk(s.R, mv_, s.sh); d = (sk.rest[kid] if kid else sk.rest[b] + (sk.rest[b] - sk.rest[ch[-2]]) * .9) - sk.rest[b]; L = np.linalg.norm(d); w = mv(D[b], unit(d)); y = P[b][:, 1] + L * w[:, 1]; need = np.clip((r - y) / L, 0, 1.6); need = np.where(need > 0, np.arcsin(np.clip(w[:, 1] + need, -1, .98)) - np.arcsin(np.clip(w[:, 1], -1, 1)), 0)
            if s.loop: need = np.maximum(smooth_loop(need, 8), 0)
            ax = np.cross(w, np.array([0, 1., 0])); ax = unit(ax); q = turnvec(ax * need[:, None]); u = D[sk.up[b]]; s.R[b] = np.swapaxes(u, -1, -2) @ q @ D[b]
    def steps(s):
        """lying down and getting up: between two poses a foot must not glide over the ground. Its path becomes places where it stands still and lifted steps from one to the next"""
        from scipy.ndimage import gaussian_filter1d as gf
        s.pin, s.held, s.up, s.clear, f = {}, {}, {}, {k: np.zeros(s.N) for k in FEET}, s.fps
        for k in FEET:
            P = np.array(s.foot(k, 'pos', np.zeros(3)), float); q = P[:, [0, 2]]; v = gf(np.linalg.norm(np.gradient(q, axis=0), axis=1) * f, f * .04, mode='nearest'); mv_ = v > .22
            def runs(m): e = np.flatnonzero(np.diff(np.r_[0, m.astype(int), 0])); return list(zip(e[::2], e[1::2]))
            for a, b in runs(mv_):
                if b - a < .07 * f: mv_[a:b] = False
            for a, b in runs(~mv_):
                if b - a < .07 * f and a > 0 and b < s.N: mv_[a:b] = True
            for a, b in runs(~mv_):  # a slow drift becomes one small step in its middle
                w = q[a:b]; d = np.linalg.norm(w[-1] - w[0])
                if d > .022 and b - a > .34 * f: m = a + int(np.argmin(np.abs(np.linalg.norm(w - w[0], axis=1) - d / 2))); h = int(.13 * f); m = min(max(m, a + h + 2), b - h - 2); mv_[m - h:m + h] = True
            H = runs(~mv_); val = [np.median(q[a:b], axis=0) for a, b in H]
            if not H: s.pin[k] = np.zeros((s.N, 3)); s.held[k] = []; s.up[k] = np.zeros(s.N); continue
            if H[0][0] == 0: val[0] = q[0]
            if H[-1][1] == s.N: val[-1] = q[-1]
            new, y = q.copy(), P[:, 1].copy()
            for (a, b), w in zip(H, val): new[a:b] = w
            for i in range(len(H) - 1):
                a, b = H[i][1], H[i + 1][0]; u = (np.arange(a, b) - a + .5) / (b - a); e = u * u * u * (10 + u * (-15 + 6 * u)); new[a:b] = val[i] + (val[i + 1] - val[i]) * e[:, None]; d = np.linalg.norm(val[i + 1] - val[i]); y[a:b] = np.maximum(y[a:b], np.clip(.35 * d, .018, .085) * np.sin(np.pi * u) ** 1.2 + P[a, 1] * (1 - e) + P[min(b, s.N - 1), 1] * e); s.clear[k][a:b] = np.clip(.35 * d, .018, .085) * np.sin(np.pi * u) ** .8
            s.pin[k] = np.stack([new[:, 0] - q[:, 0], y - P[:, 1], new[:, 1] - q[:, 1]], 1); s.held[k] = H; s.up[k] = np.zeros(s.N)
            for (_, a), (b, _) in zip(H[:-1], H[1:]): s.up[k][a:b] = 1
    def hold(s, D, P, w=.85, last=False):
        """what the gliding joints did to a standing foot is taken back, so it stays on its spot"""
        from scipy.ndimage import gaussian_filter1d as gf
        for k, H in s.held.items():
            A = s.sk.points(D, P, k) / s.sk.high; y = A[..., 1]; c = np.exp(-(y - y.min(1, keepdims=True)) / .004); c = (c[1:] * c[:-1]) ** .5; u = ((A[1:] - A[:-1]) * c[..., None]).sum(1) / c.sum(1)[:, None]; z = np.r_[np.zeros((1, 3)), np.cumsum(u, 0)]; d = np.zeros((s.N, 3))  # how far the touching skin has crept
            for a, b in H: d[a:b] = (z[a] if a == 0 else z[b - 1] if b == s.N else np.median(z[a:b], axis=0)) - z[a:b]
            if last and k[0] == 'f':  # a folded fore leg rests on its knee. Where the hoof cannot stay on its spot it hangs just off the ground
                folded = s.foot(k, 'pitch') > .5; off = gf(((np.linalg.norm(d, axis=1) > .012) & folded).astype(float), s.fps * .05, mode='nearest'); off = np.clip(off * 2, 0, 1); s.clear[k] = np.maximum(s.clear[k], .016 * off); s.up[k] = np.maximum(s.up[k], off)
            d[:, 1] = 0; s.pin[k] += w * np.clip(gf(d, s.fps * .012, axis=0, mode='nearest'), -.06, .06)
    def ground(s):
        """lifts or lowers each foot until its skin just touches the floor when it stands, and never goes below"""
        from scipy.ndimage import gaussian_filter1d
        s.fix = {k: np.zeros(s.N) for k in FEET}
        if getattr(s, 'plants', False): s.steps()
        for rnd in range(5 if not getattr(s, 'plants', False) else 12):
            s.legs(); D, P = s.sk.fk(s.R, s.v('move'), s.sh)
            if getattr(s, 'plants', False) and rnd > 1: s.hold(D, P, last=rnd == 7)
            for k in FEET: y = s.sk.lowest(D, P, k) / s.sk.high; pl = s.foot(k, 'plant', 1.) * (1 - s.up[k] if getattr(s, 'plants', False) else 1); lo = .0005 + (s.clear[k] if getattr(s, 'plants', False) else 0.); c = np.where(y < lo, lo - y, -(y - lo) * pl); c = np.clip(c, -.05, .12); s.fix[k] += gaussian_filter1d(c, s.fps * .006, mode='wrap' if s.loop else 'nearest')
        s.legs()
    def solve(s): s.bones(); s.face(); s.ground(); s.loose(); s.floor(); s.D, s.P = s.sk.fk(s.R, s.v('move'), s.sh); return s
    def write(s, action, tol=.0022, folder=None, **extra):
        n = s.N; T = np.r_[s.t, s.sec] if s.loop else s.t; close = lambda x: np.concatenate([x, x[:1]]) if s.loop else x
        def thin(x, tol):
            k = np.c_[T, x]; keep = {0, len(k) - 1}; st = [(0, len(k) - 1)]
            while st:
                i, j = st.pop()
                if j - i < 2: continue
                u = ((k[i + 1:j, 0] - k[i, 0]) / (k[j, 0] - k[i, 0]))[:, None]; e = np.abs(k[i + 1:j, 1:] - k[i, 1:] - u * (k[j, 1:] - k[i, 1:])).max(1); w = int(e.argmax())
                if e[w] > tol: keep.add(i + 1 + w); st += [(i, i + 1 + w), (i + 1 + w, j)]
            return [[round(float(v), 4) + 0. for v in k[i]] for i in sorted(keep)]
        bones, shift = {}, {}
        for b, m in s.R.items():
            if b not in s.sk.rest: continue
            e = np.unwrap(close(angles(m)), axis=0)
            if np.abs(e).max() > .0015: bones[b] = thin(e, tol if 'foot' not in b and 'leg' not in b else tol * .6)
        for b, m in s.sh.items():
            if b in s.sk.rest and np.abs(m).max() > .0004: shift[b] = thin(close(m), .0004)
        c = dict(animal=s.sk.id, action=action, seconds=round(s.sec, 4), loop=s.loop, **extra); c['move'] = thin(close(s.v('move')), .0005); c['bones'] = bones
        if shift: c['shift'] = shift
        folder = folder or f'{C}/clips/{s.sk.id}'; os.makedirs(folder, exist_ok=True); json.dump(c, open(f'{folder}/{action}.json', 'w'), separators=(',', ':')); bad = max((float(m.max()), k) for k, m in s.miss.items()); print(f'{s.sk.id}/{action}: {s.sec:.2f} s, {os.path.getsize(f"{folder}/{action}.json") / 1e3:.0f} kB, foot misses by {bad[0]:.3f} ({bad[1]})'); return c
