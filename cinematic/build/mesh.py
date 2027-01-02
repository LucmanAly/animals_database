"""Mesh work: finer triangles where skin has to bend, holes for real eyes, and the parts that go into the head."""
import numpy as np, scipy.sparse as sp, trimesh
from scipy.spatial import cKDTree
from weights import weld, step
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def smooth_normals(v, f):
    """one normal per place, seams included"""
    k, inv = weld(v); t = v[f]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); N = np.zeros((k, 3)); [np.add.at(N, inv[f[:, i]], n) for i in range(3)]; return unit(N)[inv]
def refine(v, f, at, longest, rounds=8, round_=.55):
    """splits every edge longer than longest(midpoint), and lifts the new points onto the curved surface. Seams stay closed: both sides follow the same rule"""
    for _ in range(rounds):
        N = smooth_normals(v, f); e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.sort(e, 1); u, inv = np.unique(e, axis=0, return_inverse=True); inv = inv.ravel(); A, B = v[u[:, 0]], v[u[:, 1]]; M = (A + B) / 2; L = np.linalg.norm(A - B, axis=1); s = L > longest(M)
        if not s.any(): break
        na, nb = N[u[:, 0]], N[u[:, 1]]; pa = M - ((M - A) * na).sum(1)[:, None] * na; pb = M - ((M - B) * nb).sum(1)[:, None] * nb; flat = step((na * nb).sum(1), .55, .9)[:, None]; P = M + ((pa + pb) / 2 - M) * round_ * flat
        idx = np.full(len(u), -1); idx[s] = len(v) + np.arange(s.sum()); v = np.vstack([v, P[s]]); at = [np.concatenate([x, (x[u[s, 0]] + x[u[s, 1]]) / 2]) for x in at]; m = idx[inv].reshape(3, -1).T; c = (m >= 0).sum(1); out = [f[c == 0]]
        q = c == 3; a, b, d = f[q].T; x, y, z = m[q].T; out += [np.c_[a, x, z], np.c_[x, b, y], np.c_[z, y, d], np.c_[x, y, z]]
        for r in range(3):
            i, j, k = r, (r + 1) % 3, (r + 2) % 3; q = (c == 1) & (m[:, i] >= 0); a, b, d, x = f[q, i], f[q, j], f[q, k], m[q, i]; out += [np.c_[a, x, d], np.c_[x, b, d]]
            q = (c == 2) & (m[:, i] < 0); a, b, d, y, z = f[q, i], f[q, j], f[q, k], m[q, j], m[q, k]; out += [np.c_[z, y, d], np.c_[a, b, y], np.c_[a, y, z]]
        f = np.vstack(out)
    return v, f, at
def cut(v, f, at, d, reach):
    """cuts along d = 0 inside reach and drops what lies at d > 0"""
    k = reach[f].all(1); F = f[k]; keep = [f[~k]]; D = d[F]; c = (D > 0).sum(1); keep.append(F[c == 0]); nv, na, mid = [], [[] for _ in at], {}
    def m(i, j):
        q = (min(i, j), max(i, j))
        if q not in mid: i, j = q; u = d[i] / (d[i] - d[j]); mid[q] = len(v) + len(nv); nv.append(v[i] + u * (v[j] - v[i])); [x.append(y[i] + u * (y[j] - y[i])) for x, y in zip(na, at)]
        return mid[q]
    add = []
    for t in F[(c == 1) | (c == 2)]:
        s = [d[i] > 0 for i in t]; r = next(i for i in range(3) if s.count(s[i]) == 1); a, b, e = t[r], t[(r + 1) % 3], t[(r + 2) % 3]; p, q = m(a, b), m(a, e)
        if s[r]: add += [(p, b, e), (p, e, q)]
        else: add.append((a, p, q))
    if add: keep.append(np.array(add))
    return (np.vstack([v, nv]) if nv else v), np.vstack(keep), [np.concatenate([y, np.array(x)]) if x else y for x, y in zip(na, at)]
class Parts:
    """coloured pieces without a picture. Every point hangs on one bone or between two"""
    def __init__(s): s.v, s.f, s.c, s.b, s.n = [], [], [], [], 0
    def add(s, v, f, c, bone): v = np.asarray(v, float); s.v.append(v); s.f.append(np.asarray(f) + s.n); s.c.append(np.broadcast_to(c, v.shape).astype(float)); s.b += bone if isinstance(bone, list) else [bone] * len(v); s.n += len(v)
    def grid(s, P, C, bone, flip=False, closed=False):
        a, b = P.shape[:2]; i = np.arange(a * b).reshape(a, b)
        if closed: i = np.c_[i, i[:, :1]]
        q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); t = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); s.add(P.reshape(-1, 3), t[:, ::-1] if flip else t, np.broadcast_to(C, P.shape).reshape(-1, 3), bone)
    def tube(s, path, rad, c, bone, n=8, flat=1., side=None):
        """a tapering tube along a path; flat < 1 makes it a blade across side"""
        path = np.asarray(path, float); T = unit(np.gradient(path, axis=0)); a = np.arange(n) * 2 * np.pi / n; R = []
        for p, t, r in zip(path, T, np.broadcast_to(rad, len(path))): u = unit(np.cross(t, side if side is not None else [0, 0, 1. if abs(t[2]) < .9 else 0] if abs(t[2]) < .9 else [1., 0, 0])); w = np.cross(u, t); R.append(p + r * (np.cos(a)[:, None] * u * flat + np.sin(a)[:, None] * w))
        s.grid(np.stack(R), np.asarray(c)[:, None] if np.ndim(c) == 2 else c, bone, closed=True)
def almond(e, t):
    """outline of the opening in millimetres for t 0..1: along the top from the nose corner to the outer corner, and back below"""
    a, b = np.array(e['a'], float), np.array(e['b'], float); u = np.where(t < .5, t * 2, 2 - t * 2); q = np.sin(np.pi * u) ** .82; base = a + (b - a) * u[:, None]; mid = (a + b)[1] / 2; h = np.where(t < .5, e['top'] - mid, e['bot'] - mid); base[:, 1] += h * q; return base
class Eye:
    def __init__(s, c, side, place=lambda p: p):
        k = 1 if side == 'l' else -1; s.k, s.c, e = k, c, c['eye'][side]; s.e = e; o = unit(np.array(c['eye']['o'], float) * [k, 1, 1]); r = unit(np.cross([0, 1, 0], o)); s.o, s.r, s.up = o, r * k, np.cross(o, r); s.base = np.array([k * c['at'][0], c['at'][1], e['z']]); s.R = c['eye']['R']
        m = np.array(e['c'], float) * .001; s.pole = s.base + s.r * m[0] + s.up * m[1] + o * e['pole']; s.mid = s.pole - o * s.R
    def sy(s, p): d = p - s.base; return d @ s.r * 1000, d @ s.up * 1000
    def inside(s, p):
        """> 0 in the opening, about in millimetres"""
        x, y = s.sy(p); a, b = s.e['a'], s.e['b']; u = np.clip((x - a[0]) / (b[0] - a[0]), 0, 1); q = np.sin(np.pi * u) ** .82; l = a[1] + (b[1] - a[1]) * u; m = (a[1] + b[1]) / 2; return np.minimum(np.minimum(l + (s.e['top'] - m) * q - y, y - l - (s.e['bot'] - m) * q), np.minimum(x - a[0], b[0] - x))
    def plane(s, q): return s.base + np.outer(q[:, 0] * .001, s.r) + np.outer(q[:, 1] * .001, s.up)
    def ball(s, q, k=1.):
        """point (mm) of the face plane -> the eyeball, seen straight from the front"""
        p = s.plane(q) - s.mid; p -= np.outer(p @ s.o, s.o); d = np.linalg.norm(p, axis=1); lim = .97 * s.R * k; p *= np.minimum(1, lim / np.maximum(d, 1e-9))[:, None]; return s.mid + p + np.outer(np.sqrt((s.R * k) ** 2 - (p ** 2).sum(1)), s.o)
    def build(s, skin, P, side):
        """lids and the wet rim between skin and ball. Returns the turn that opens the upper lid"""
        c = s.c; N = 64; t = np.arange(N) / N; q = almond(s.e, t); mid = q.mean(0); rim = np.array(c['rim']); hit = lambda q: skin(s.plane(q) + s.o * .06, -s.o)
        a = hit(mid + (q - mid) * 1.10); b = hit(mid + (q - mid) * 1.01); a = np.where(np.isnan(a), b, a); flat = s.ball(mid + (q - mid) * .965, 1.085); dep = lambda p: (p - s.base) @ s.o
        b = np.where(np.isnan(b), flat, b); edge = b + s.o * .0006; inn = flat.copy(); low = dep(inn) > dep(edge) - .0004; inn[low] -= np.outer((dep(inn) - dep(edge) + .0004)[low], s.o); half = (edge + inn) / 2 + s.o * .0008; tuck = s.ball(mid + (q - mid) * .80, .985)
        col = np.stack([np.tile(x, (N, 1)) for x in (rim * 1.6, rim, rim * 1.1, rim + [.05, .02, .02], rim + [.10, .05, .05])]); P.grid(np.stack([a - s.o * .0008, edge, half, inn, tuck]), col, 'head', flip=s.k < 0, closed=True)
        # lids: pieces of a ball just outside the eye. Built closed, then turned open
        w = np.array([s.e['b'][0] - s.e['a'][0], s.e['top'] - s.e['bot']], float); th = {}
        U = np.linspace(0, 1, 17); V = np.linspace(0, 1, 11); up = almond(s.e, U * .5); lo = almond(s.e, 1 - U * .5); low = lo.copy(); low[:, 1] += .16 * w[1] * np.sin(np.pi * U)
        for nm, A, B, color in (('lid_', up + [0, .55 * w[1]], low - [0, .05 * w[1]], c['lid'][0]), ('lidlow_', lo - [0, .55 * w[1]], low, c['lid'][1])):
            A = A.copy(); A[:, 0] = mid[0] + (A[:, 0] - mid[0]) * 1.12; B = B.copy(); B[:, 0] = mid[0] + (B[:, 0] - mid[0]) * 1.10; G = np.stack([s.ball(A + (B - A) * k, 1.06 if nm == 'lid_' else 1.045) for k in V]); G[-1] += s.o * .0012; C = np.tile(np.array(color), (11, 17, 1)); d0, d1 = c['eye'].get('dark', (.80, .93)); C *= (1 - .88 * step(V, d0, d1))[:, None, None]
            ang = lambda y: np.arcsin(np.clip((y * .001 - (s.mid - s.base) @ s.up) / (s.R * 1.055), -1, 1)); m = 8; th[nm] = (ang(up[m, 1] - c['eye'].get('droop', .14) * w[1]) - ang(B[m, 1])) if nm == 'lid_' else -(ang(B[m, 1]) - ang(lo[m, 1]) + .12)
            T = rot(s.r * s.k, -th[nm]); P.grid((G - s.mid) @ T.T + s.mid, C, nm + side, flip=(s.k > 0) == (nm == 'lid_'))
        return {nm + side: (s.r * s.k, th[nm]) for nm in th}
    def sphere(s, n=36, bulge=.035):
        """ball with the cornea a little raised; the picture lies around the pole"""
        a = np.linspace(0, np.pi * .62, n // 2); b = np.arange(n) * 2 * np.pi / n; A, B = np.meshgrid(a, b, indexing='ij'); ia = np.arcsin(s.c['eye']['iris']) * 1.05; r = s.R * (1 + bulge * (1 - step(A, ia * .35, ia * 1.15))); d = np.cos(A)[..., None] * s.o + np.sin(A)[..., None] * (np.cos(B)[..., None] * s.r + np.sin(B)[..., None] * s.up); V = s.mid + r[..., None] * d
        rr = .5 * A / (np.pi * .62); uv = np.stack([.5 + rr * np.cos(B), .5 + rr * np.sin(B)], -1); i = np.arange(len(a) * n).reshape(len(a), n); i = np.c_[i, i[:, :1]]; q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); f = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); v = V.reshape(-1, 3); t = v[f]
        if (np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) * (t.mean(1) - s.mid)).sum() < 0: f = f[:, ::-1]
        return v, smooth_normals(v, f), uv.reshape(-1, 2), f
def rot(ax, th): x, y, z = unit(np.asarray(ax, float)); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K
def eye_picture(c, n=512, seed=1):
    """iris with fibres, pupil in the shape of the species, dark ring, dull white behind it"""
    rng = np.random.default_rng(seed); y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; y = -y; r = np.hypot(x, y); th = np.arctan2(y, x); ang = r * np.pi * .62; ir = np.arcsin(c['eye']['iris']); q = ang / ir; fib = sum(np.sin(th * k + rng.uniform(0, 6.3) + 1.5 * np.sin(q * rng.uniform(2, 5) + rng.uniform(0, 6))) * rng.uniform(.3, 1) for k in rng.integers(18, 140, 26)) / 9
    o, i = (np.array(z) for z in c['iris_col']); kind = c['kind']; k = {'cat': np.hypot(x, y) / .999, 'horse': np.hypot(x * .62, y * 1.35), 'fox': np.hypot(x * 1.5, y * .8), 'bear': np.hypot(x, y), 'goat': (np.abs(x * .62) ** 4 + np.abs(y * 1.75) ** 4) ** .25}[kind] * np.pi * .62 / ir; size = {'cat': .36, 'horse': .42, 'fox': .44, 'bear': .40, 'goat': .40}[kind]
    col = o * (1 - step(q, .30, .62))[..., None] * 1.0 + i * step(q, .30, .62)[..., None] if kind != 'cat' else i * (1 - step(q, .36, .55))[..., None] + o * step(q, .36, .55)[..., None]
    col = col * (1 + .28 * fib * step(q, .3, .5))[..., None]; col *= (.62 + .5 * step(-y, -.5, .35))[..., None]  # light falls into the iris from above and glows below
    col *= (1 - .85 * step(q, .84, 1.0))[..., None]; white = np.array([.30, .22, .17]) * (1 - .6 * step(q, 1.2, 2.1))[..., None]; col = np.where((q > 1)[..., None], white * step(q, 1.0, 1.12)[..., None] + .02, col); col *= step(k, size * .88, size * 1.06)[..., None]; col += .008; return (np.clip(col, 0, 1) * 255).astype(np.uint8)
def mouth(P, v, jaw, c, mo, kind):
    """a closed bag from lip to throat, gums, rooted teeth and a tongue. v, jaw: skin and how much the jaw holds it"""
    k, inv = weld(v); lo, hi = np.full(k, 9.), np.full(k, -9.); np.minimum.at(lo, inv, jaw); np.maximum.at(hi, inv, jaw); pos = np.zeros((k, 3)); pos[inv] = v; lip = pos[(lo < .05) & (hi > .9)]; cz, cy = mo['pts'][-1]; hz, hy = mo['hinge']; lip = lip[lip[:, 2] > cz]; size = c['size']; zy = np.array(sorted(mo['pts'])); lip = lip[np.abs(lip[:, 1] - np.interp(lip[:, 2], zy[:, 0], zy[:, 1])) < .045 * size]; teeth = c.get('teeth', 'horse' if kind == 'horse' else 'meat')
    an = np.arctan2(lip[:, 0], lip[:, 2] - cz + .012 * size); o = np.argsort(an); bins = np.linspace(an.min(), an.max(), 41); w = .055; E = np.stack([(lip * (g := np.exp(-((an - b) / w) ** 2))[:, None]).sum(0) / g.sum() for b in bins]); half = (E[-1, 0] - E[0, 0]) / 2; front = E[20, 2]; print('  lips', len(lip), 'half width', round(half, 3), 'length', round(front - cz, 3))
    back = np.array([0, cy + (hy - cy) * .55, cz + (hz - cz) * .55]); K = np.linspace(0, 1, 12); gum, dark, pal = np.array([.50, .20, .19]), np.array([.10, .03, .03]), np.array([.62, .32, .30]); lipc = np.array(c.get('lips', (.06, .04, .04)))
    if teeth != 'meat': gum, pal = np.array([.42, .24, .23]), np.array([.50, .28, .27])
    mid = np.linspace(-1, 1, 41); edge = {}; lips = E; E = E * [c.get('inset', .955), 1, 1] - [0, 0, .005 * size]
    for sg, bone, arch in ((1, 'head', .62 * half), (-1, 'jaw', .50 * half)):
        Q = np.c_[mid * half * .62, np.full(41, back[1]), back[2] + .0 * mid]; F = np.stack([E * (1 - x) + Q * x + [0, sg * arch * np.sin(np.pi * np.clip(x, 0, 1)) ** .7 * .9 + sg * .004 * size * step(x, 0, .1), 0] for x in K ** 1.15]); F[1] = E * [.94, 1, 1] + [0, sg * .012 * size, -.007 * size]
        ridge = 1 + .10 * np.sin(K * 60) * (sg > 0); C = np.stack([lipc if i < 2 else (gum if x < .25 else pal) * (1 - step(x, .50, 1.05)) * ridge[i] + dark * step(x, .50, 1.05) for i, x in enumerate(K)])[:, None]; far = (step(np.abs(mid), .60, .86)[None, :] * (1 - step(K, .35, .9))[:, None])[..., None]; C = C * (1 - far) + lipc * far; P.grid(F, C, bone, flip=sg > 0); edge[sg] = np.vstack([F[:, 0], F[-1], F[::-1, -1]])
    U = np.linspace(0, 1, 7); G = np.stack([edge[1] * (1 - u) + edge[-1] * u for u in U]); P.grid(G, dark * .9 + .25 * gum * .5, [('head', 'jaw', u) for u in U for _ in range(G.shape[1])])
    at = lambda q, inn: (lambda p: np.array([p[0] * (1 - inn), p[1], p[2] - (front - cz) * inn * .55]))(np.array([np.interp(20 + 20 * q, np.arange(41), E[:, i]) for i in range(3)])); ivory, root = np.array([.95, .91, .80]), np.array([.80, .68, .50])
    def tooth(p, sg, L, r, bone, curve=0., flat=1., side=None, tip=.06):
        h = np.linspace(-.35, 1, 8); path = np.stack([p + [0, -sg * L * x, -curve * L * max(x, 0) ** 2] for x in h]); rad = r * np.array([.95, 1.05, 1.08, 1.0, .85, .62, .36, tip]); P.tube(path, rad, np.stack([root + (ivory - root) * min(1, max(0, x * 2.5 + .3)) for x in h]), bone, 10, flat, side)
    L = mo['canine']
    if teeth == 'ruminant':  # no front teeth above: a hard pad. Eight small ones below
        p = np.stack([at(q, .26) + [0, .006 * size, 0] for q in np.linspace(-.42, .42, 15)]); P.tube(p, .011 * size * np.sin(np.linspace(.35, np.pi - .35, 15)) ** .5, np.array([.62, .42, .40]), 'head', 8, .8)
        for q in np.linspace(-.36, .36, 8): p = at(q, .30); h = np.linspace(-.3, 1, 6); P.tube(np.stack([p + [0, -.016 * size + .020 * size * x, -.008 * size * (1 - x)] for x in h]), .0062 * size * np.array([.7, .8, .95, 1.1, 1.15, .8]), ivory * .90, 'jaw', 8, .5, np.array([1., 0, 0]))
    elif teeth == 'horse':
        for bone, sg, inn in (('head', 1, .30), ('jaw', -1, .44)):
            for q in np.linspace(-.40, .40, 6):
                p = at(q, inn); h = np.linspace(-.3, 1, 6); path = np.stack([p + [0, (.038 if sg > 0 else -.018) * size - sg * (.024 if sg > 0 else .015) * size * x, -.012 + .004 * (1 - x)] for x in h]); P.tube(path, .0098 * size * np.array([.9, 1, 1.03, 1.03, 1.0, .86]), ivory * .93, bone, 10, .62, np.array([1., 0, 0]))
    else:
        for bone, sg, q0, s in (('head', 1, .40, 1.), ('jaw', -1, .30, .82)):
            for g in (-1, 1):
                tooth(at(g * q0, .22) + [0, sg * L * .18, 0], sg, L * s, L * .155, bone, curve=.28)
                for i, q in enumerate((.60, .71, .83)): tooth(at(g * q, .22) + [0, sg * L * .12, 0], sg, L * (.34 + .08 * i), L * (.13 + .02 * i), bone, flat=.5, side=np.array([1., 0, 0]))
            for q in np.linspace(-.185, .185, 6): tooth(at(q, .24) + [0, sg * L * .06, 0], sg, L * .24, L * .060, bone, tip=.35)
    n = 15; z = np.linspace(0, 1, n); tz = back[2] + (front - (front - cz) * .30 - back[2]) * z; wd = half * .52 * np.array([np.sin(np.pi * min(1, .25 + .55 * x)) if x < .8 else np.sin(np.pi * .69) * np.sqrt(max(0, 1 - ((x - .8) / .2) ** 2)) for x in z]); fl = np.interp(tz, [back[2], cz, front], [back[1], cy, lips[20, 1]]); a = np.linspace(0, 2 * np.pi, 21)[:-1]
    X = np.cos(a) * wd[:, None]; top = np.maximum(np.sin(a), 0); Y = fl[:, None] - half * .30 + np.sin(a) * half * .13 * (wd / wd.max())[:, None] ** .5 - .05 * half * top * np.exp(-(np.cos(a) / .22) ** 2); col = np.array([.78, .36, .37]) * (.45 + .55 * step(z, .0, .45))[:, None, None] * (1 - .18 * np.exp(-(np.cos(a) / .18) ** 2) * top)[None, :, None]
    bn = [('jaw', 'tongue', float(step(x, .05, .45))) if x < .45 else ('tongue', 'tongue_2', float(step(x, .55, .85))) for x in z for _ in a]; P.grid(np.stack([X, Y, np.repeat(tz[:, None], 20, 1)], -1), np.broadcast_to(col, X.shape + (3,)), bn, closed=True)
    return dict(tongue=('jaw', np.array([0, fl[3] - .30 * half, tz[3]])), tongue_2=('tongue', np.array([0, fl[9] - .30 * half, tz[9]]))), E
def whiskers(P, skin, spots, L, r, col, bone, seed=2, droop=.35):
    """spots: (x, y, z) roots on one side; makes both sides"""
    rng = np.random.default_rng(seed)
    for k, s in ((1, 'l'), (-1, 'r')):
        for p in spots:
            q = np.array(p, float) * [k, 1, 1]; h = skin(q[None] + [k * .12, 0, .03], unit(np.array([-k, 0, -.25])))[0]
            if np.isnan(h[0]): continue
            d = unit(np.array([k * (1 + rng.normal(0, .08)), rng.normal(.05, .10), rng.normal(-.35, .12)])); l = L * rng.uniform(.65, 1.1); t = np.linspace(0, 1, 9)[:, None]; path = h - d * .004 + d * l * t + np.array([0, -1., -.5]) * l * droop * t ** 2.2 + np.array([0, .10, 0]) * l * np.sin(np.pi * t); P.tube(path, r * (1 - .88 * t[:, 0]), np.tile(col, (9, 1)), bone + s, 5)
