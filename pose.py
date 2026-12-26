"""Makes movements by hand: you say where the body, the head and the four feet are at each moment, and this works out how every joint turns.
The feet you put on the ground stay on the ground. Used by the files in moves/. Needs numpy.

python3 pose.py moves/group1.py [ANIMAL] [ACTION]     writes animals/<id>/<action>.json

A pose is a dict. Turns are in radians [x, y, z] about the animal's own axes (x to its left, y up, z forward), each relative to the bone before it:
  +x  nose down, or a leg swinging back      +y  turn to its left      +z  roll, left side up
  'move': [x, y, z]    shift of the body bone, 1 = its height above the ground
  'body' 'chest' 'neck' 'head' 'jaw' 'tail' ...    turns
  'front_l' 'front_r' 'back_l' 'back_r':  dict(at=[x, y, z], shank=a, foot=b)
        at: shift of the foot from its resting place (same measure as move); shank, foot: turn of the last two leg parts away from rest"""
import importlib.util, json, math, os, struct, sys
import numpy as np
R = os.path.dirname(os.path.abspath(__file__))
UP = dict(chest='body', neck='chest', neck_2='neck', head='neck_2', jaw='head', ear_l='head', ear_r='head', lid_l='head', lid_r='head', tail='body', tail_2='tail', tail_3='tail_2', tail_tip='tail_3', trunk_1='head', **{f'trunk_{i}': f'trunk_{i - 1}' for i in range(2, 7)})
for s in 'lr': UP.update({f'front_leg_{s}': 'chest', f'front_elbow_{s}': f'front_leg_{s}', f'front_knee_{s}': f'front_elbow_{s}', f'front_foot_{s}': f'front_knee_{s}', f'back_leg_{s}': 'body', f'back_knee_{s}': f'back_leg_{s}', f'back_hock_{s}': f'back_knee_{s}', f'back_foot_{s}': f'back_hock_{s}'})
LEG = {'front': ('leg', 'elbow', 'knee', 'foot'), 'back': ('leg', 'knee', 'hock', 'foot')}
ORDER = ['body', 'chest', 'neck', 'neck_2', 'head', 'jaw', 'ear_l', 'ear_r', 'lid_l', 'lid_r', 'tail', 'tail_2', 'tail_3', 'tail_tip'] + [f'trunk_{i}' for i in range(1, 7)]

def turn(e):  # same order as Euler XYZ in Three.js
    (a, b, c), S, C = e, np.sin(e), np.cos(e)
    x = np.array([[1, 0, 0], [0, C[0], -S[0]], [0, S[0], C[0]]]); y = np.array([[C[1], 0, S[1]], [0, 1, 0], [-S[1], 0, C[1]]]); z = np.array([[C[2], -S[2], 0], [S[2], C[2], 0], [0, 0, 1]])
    return x @ y @ z
def angles(m): return [math.atan2(-m[1, 2], m[2, 2]), math.asin(max(-1, min(1, m[0, 2]))), math.atan2(-m[0, 1], m[0, 0])]
unit = lambda v: v / np.linalg.norm(v)

class Rig:
    def __init__(s, model, rig):
        f = open(f'{R}/test_models/{model}.glb', 'rb').read(); J = json.loads(f[20:20 + struct.unpack('<I', f[12:16])[0]]); N = J['nodes']; at = {}
        def walk(i, m):
            n = N[i]; q = n.get('rotation', [0, 0, 0, 1]); x, y, z, w = q; l = np.eye(4)
            if 'matrix' in n: l = np.array(n['matrix']).reshape(4, 4).T
            else:
                l[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(n.get('scale', [1, 1, 1])); l[:3, 3] = n.get('translation', [0, 0, 0])
            m = m @ l; at[n.get('name')] = m[:3, 3]; [walk(c, m) for c in n.get('children', [])]
        for i in J['scenes'][J.get('scene', 0)]['nodes']: walk(i, np.eye(4))
        s.map = json.load(open(f'{R}/maps/{rig}.json')); s.rest = {k: at[v] for k, v in s.map.items() if v in at}; s.high = s.rest['body'][1]; s.nodes = at
    def solve(s, p, legs=True):
        """pose -> turns of every bone, body shift, and how far each foot missed its place"""
        D, P, out, miss = {}, {}, {}, {}
        for n in ORDER:
            if n not in s.rest: continue
            u = UP.get(n)
            while u and u not in s.rest: u = UP.get(u)
            d = turn(np.array(p.get(n, [0, 0, 0]), float)); D[n] = D[u] @ d if u else d
            P[n] = P[u] + D[u] @ (s.rest[n] - s.rest[u]) if u else s.rest[n] + np.array(p.get('move', [0, 0, 0]), float) * s.high
            if n in p: out[n] = list(map(float, p[n]))
        for fb in ("front", "back") if legs else ():
            for side in 'lr':
                U, M, A, F = (f'{fb}_{k}_{side}' for k in LEG[fb]); u = 'chest' if fb == 'front' else 'body'; g = p.get(f'{fb}_{side}', {}); r = s.rest
                hip = P[u] + D[u] @ (r[U] - r[u]); goal = r[F] + np.array(g.get('at', [0, 0, 0]), float) * s.high; yaw = turn(np.array([0, g.get('yaw', 0), g.get('roll', 0)], float)); side_axis = D[u] @ turn(np.array([0, 0, g.get('splay', 0)], float)) @ np.array([1., 0, 0])
                a, b = np.linalg.norm(r[M] - r[U]), np.linalg.norm(r[A] - r[M]); best = None
                for k in range(-60, 61):  # let the heel rise or sink only when the leg is too short or too folded
                    q = g.get('shank', 0) + k * .015; S = yaw @ turn(np.array([q, 0, 0])); ank = goal - S @ (r[F] - r[A]); d = np.linalg.norm(ank - hip); over = max(0, d - (a + b) * .995, abs(a - b) * 1.03 + .02 * a - d); cost = (over / s.high * 60) ** 2 + (k * .015) ** 2
                    if best is None or cost < best[0]: best = (cost, S, ank)
                _, S, ank = best; d = np.linalg.norm(ank - hip); dc = min(max(d, abs(a - b) * 1.001 + 1e-5), (a + b) * .9999); w = unit(ank - hip); ank = hip + w * dc
                n = unit(side_axis - w * (side_axis @ w)); w0 = unit(r[A] - r[U]); n0 = unit(np.array([1., 0, 0]) - w0 * w0[0]); bend = np.sign((r[M] - r[U]) @ np.cross(n0, w0)) or 1
                c = (a * a + dc * dc - b * b) / (2 * a * dc); mid = hip + w * a * c + np.cross(n, w) * bend * a * math.sqrt(max(0, 1 - c * c))
                frame = lambda v, m: np.stack([unit(v), unit(m - unit(v) * (m @ unit(v))), np.cross(unit(v), unit(m - unit(v) * (m @ unit(v))))], 1)
                D[U] = frame(mid - hip, n) @ frame(r[M] - r[U], n0).T; D[M] = frame(ank - mid, n) @ frame(r[A] - r[M], n0).T; D[A] = S; D[F] = yaw @ turn(np.array([g.get('foot', 0), 0, 0], float))
                P[U], P[M], P[A], P[F] = hip, mid, ank, ank + S @ (r[F] - r[A]); miss[F] = float(np.linalg.norm(P[F] - goal) / s.high)
                for n1, u1 in ((U, u), (M, U), (A, M), (F, A)): out[n1] = angles(D[u1].T @ D[n1])
        s.D, s.P = D, P; return out, list(map(float, p.get('move', [0, 0, 0]))), miss
    def point(s, node, bone):  # where a point of the model is in the pose solved last
        return s.P[bone] + s.D[bone] @ (s.nodes[node] - s.rest[bone])

def curve(keys, period=None):
    """smooth line through [(time, value or list), ...]; with a period it closes into a loop"""
    T = [k[0] for k in keys]; V = np.array([np.atleast_1d(np.array(k[1], float)) for k in keys]); one = np.ndim(keys[0][1]) == 0
    if period: T = [t - period for t in T] + T + [t + period for t in T]; V = np.concatenate([V] * 3)
    T = np.array(T, float); h = np.diff(T)[:, None]; d = np.diff(V, axis=0) / h; m = np.zeros_like(V)  # no overshoot: flat at the tops
    for i in range(1, len(T) - 1):
        ok = d[i - 1] * d[i] > 0; w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = np.where(ok, (w1 + w2) / np.where(ok, w1 / np.where(d[i - 1] == 0, 1, d[i - 1]) + w2 / np.where(d[i] == 0, 1, d[i]), 1), 0)
    def f(t):
        if period: t = t % period
        t = min(max(t, T[0]), T[-1]); i = min(max(int(np.searchsorted(T, t, 'right')) - 1, 0), len(T) - 2); H = T[i + 1] - T[i]; u = (t - T[i]) / H
        v = V[i] * (1 + 2 * u) * (1 - u) ** 2 + m[i] * H * u * (1 - u) ** 2 + V[i + 1] * u * u * (3 - 2 * u) + m[i + 1] * H * u * u * (u - 1); return float(v[0]) if one else v
    return f

def gait(phase, duty, stride, lift, toe=.5, fold=.9, flat=0.):
    """one foot of a walk or run in place. phase 0 = the foot touches the ground. Returns at, shank, foot"""
    p = phase % 1; z0 = stride / 2
    if p < duty:
        u = p / duty; k = max(0, (u - .7) / .3); return dict(at=[0, .0 + .03 * lift * k * k, z0 - stride * u], shank=toe * k * k, foot=toe * .9 * k * k + flat)
    u = (p - duty) / (1 - duty); e = u * u * (3 - 2 * u); y = math.sin(math.pi * min(1, u ** .85)) ; back = toe * (1 - u) ** 2 + fold * math.sin(math.pi * u ** .75) * (1 - .25 * u)
    return dict(at=[0, .03 * lift * (1 - u) + lift * y, -z0 + stride * e], shank=back, foot=back * 1.15 * (1 - u) + flat)

def bake(rig, pose, seconds, loop, animal, action, fps=24, **extra):
    n = max(8, round(seconds * fps)); tr, mv, worst = {}, [], (0, '')
    for k in range(n + 1):
        t = seconds * k / n; o, m, miss = rig.solve(pose(0 if loop and k == n else t)); mv.append([t] + m)
        for b, e in o.items(): tr.setdefault(b, []).append([t] + e)
        worst = max([worst] + [(v, f'{b} at {t:.2f}s') for b, v in miss.items()])
    def thin(k, tol):  # leave out keys that lie on the line between their neighbours
        k = np.array(k); keep = {0, len(k) - 1}; st = [(0, len(k) - 1)]
        for i in range(1, len(k)):
            for j in (1, 2, 3): k[i, j] -= 2 * math.pi * round((k[i, j] - k[i - 1, j]) / (2 * math.pi))
        while st:
            i, j = st.pop()
            if j - i < 2: continue
            u = ((k[i + 1:j, 0] - k[i, 0]) / (k[j, 0] - k[i, 0]))[:, None]; e = np.abs(k[i + 1:j, 1:] - k[i, 1:] - u * (k[j, 1:] - k[i, 1:])).max(1); w = int(e.argmax())
            if e[w] > tol: keep.add(i + 1 + w); st += [(i, i + 1 + w), (i + 1 + w, j)]
        return [[round(float(v), 4) + 0. for v in k[i]] for i in sorted(keep)]
    bones = {b: thin(k, .004) for b, k in tr.items() if max(abs(v) for q in k for v in q[1:]) > .004}; c = dict(animal=animal, action=action, seconds=round(seconds, 4), loop=loop, **extra)
    if max(abs(v) for q in mv for v in q[1:]) > .002: c['move'] = thin(mv, .0012)
    c['bones'] = bones; os.makedirs(f'{R}/animals/{animal}', exist_ok=True); json.dump(c, open(f'{R}/animals/{animal}/{action}.json', 'w'), separators=(',', ':'))
    print(f'{animal}/{action}: {seconds} s, {len(bones)} bones, {sum(map(len, bones.values()))} keys, foot furthest from its place {worst[0]:.3f} ({worst[1]})')

if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    sys.path.insert(0, R); sp = importlib.util.spec_from_file_location('moves', sys.argv[1]); mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod)
    for (animal, action), f in mod.MOVES.items():
        if animal in (sys.argv[2:3] or [animal]) and action in (sys.argv[3:4] or [action]): f()
