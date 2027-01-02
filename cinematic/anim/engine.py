"""Motion engine. You say what the animal wants (trunk, head, where each foot is, mood); this works out the joints, lets loose parts swing and writes a clip for play.js.
All turns are about the animal's own axes: x to its left, y up, z forward. +x pitch = nose down / a leg swinging back. Lengths: 1 = height of the body bone."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); C = os.path.dirname(HERE); sys.path.insert(0, C + '/build')
from glb import Glb
TAU = 2 * math.pi
def euler(e):
    a, b, c = np.moveaxis(np.asarray(e, float), -1, 0); A, B, G = np.cos(a), np.cos(b), np.cos(c); a, b, c = np.sin(a), np.sin(b), np.sin(c)
    return np.stack([np.stack([B * G, -B * c, b], -1), np.stack([A * c + a * b * G, A * G - a * b * c, -a * B], -1), np.stack([a * c - A * b * G, a * G + A * b * c, A * B], -1)], -2)
def angles(m): return np.stack([np.arctan2(-m[..., 1, 2], m[..., 2, 2]), np.arcsin(np.clip(m[..., 0, 2], -1, 1)), np.arctan2(-m[..., 0, 1], m[..., 0, 0])], -1)
def turnvec(r):
    """rotation vectors -> matrices"""
    r = np.asarray(r, float); t = np.linalg.norm(r, axis=-1)[..., None, None]; x, y, z = np.moveaxis(r, -1, 0); o = np.zeros_like(x); K = np.stack([np.stack([o, -z, y], -1), np.stack([z, o, -x], -1), np.stack([-y, x, o], -1)], -2); return np.eye(3) + np.sinc(t / np.pi) * K + .5 * np.sinc(t / TAU) ** 2 * K @ K
def vec(m): w = np.stack([m[..., 2, 1] - m[..., 1, 2], m[..., 0, 2] - m[..., 2, 0], m[..., 1, 0] - m[..., 0, 1]], -1) / 2; s = np.linalg.norm(w, axis=-1); c = (np.trace(m, axis1=-2, axis2=-1) - 1) / 2; a = np.arctan2(s, c); return w * (np.where(s > 1e-9, a / np.maximum(s, 1e-9), 1))[..., None]
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
mv = lambda m, v: np.einsum('...ij,...j->...i', m, v)
step = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
def frame(v, n): a = unit(v); b = unit(n - a * (a * n).sum(-1, keepdims=True)); return np.stack([a, b, np.cross(a, b)], -1)
LEG = dict(front=('leg', 'elbow', 'knee', 'foot', 'toe'), back=('leg', 'knee', 'hock', 'foot', 'toe')); FEET = ('front_l', 'front_r', 'back_l', 'back_r')
class Skel:
    def __init__(s, a):
        s.id = a; g = Glb(f'{C}/models/{a}.glb'); s.map = json.load(open(f'{C}/maps/{a}.json')); nm = [n.get('name') for n in g.nodes]; ix = {lib: nm.index(b) for lib, b in s.map.items() if b in nm}; back = {i: l for l, i in ix.items()}; s.rest = {l: g.world[i][:3, 3].copy() for l, i in ix.items()}; s.up = {}
        for l, i in ix.items():
            p = g.parent[i]
            while p is not None and p not in back: p = g.parent[p]
            s.up[l] = back.get(p)
        s.order = []; put = lambda b: b in s.order or ((s.up[b] and put(s.up[b])), s.order.append(b)); [put(b) for b in s.rest]; s.high = s.rest['body'][1]; s.lids = g.j['asset'].get('extras', {}).get('lids', {}); s.tip = g.world[nm.index('mouth_tip')][:3, 3] if 'mouth_tip' in nm else None
        m = max(range(len(g.j['meshes'])), key=lambda i: g.j['accessors'][g.j['meshes'][i]['primitives'][0]['attributes']['POSITION']]['count'] * (g.j['meshes'][i].get('name') not in ('coat_fur', 'face', 'eyes'))); q = g.prim(m, 0); jn = g.j['skins'][0]['joints']; ib = g.acc(g.j['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1); w = q['WEIGHTS_0'].astype(float); w /= w.sum(1, keepdims=True); M = np.einsum('vk,vkij->vij', w, np.stack([g.world[i] @ ib[k] for k, i in enumerate(jn)])[q['JOINTS_0'].astype(int)]); v = mv(M[:, :3, :3], q['POSITION'].astype(float)) + M[:, :3, 3]; lib = []
        for i in jn:
            while i is not None and i not in back: i = g.parent[i]
            lib.append(back.get(i, 'body'))
        s.skin = (v, q['JOINTS_0'].astype(int), w, lib); s.sole = {}
        for fb in LEG:
            for sd, k in (('l', 1), ('r', -1)): c = s.rest[f'{fb}_foot_{sd}'][2]; ix2 = np.where((v[:, 1] < .05 * s.high) & (np.abs(v[:, 2] - c) < .25 * s.high) & (v[:, 0] * k > 0))[0]; s.sole[f'{fb}_{sd}'] = ix2[np.linspace(0, len(ix2) - 1, min(len(ix2), 400)).astype(int)]
        s.tiplen = {fb: .92 * float(max(v[ix2, 2].max() for ix2 in [[i for i in s.sole[fb + '_l'] if v[i, 1] < .03 * s.high]]) - s.rest.get(f'{fb}_toe_l', s.rest[f'{fb}_foot_l'])[2]) for fb in LEG}
        s.leg = {}
        for fb in LEG:
            for sd in 'lr':
                n = [f'{fb}_{k}_{sd}' for k in LEG[fb]]; n = [b for b in n if b in s.rest]; r = [s.rest[b] for b in n]; ang = lambda v: math.atan2(v[2], -v[1]); L = [np.linalg.norm((r[i + 1] - r[i])[1:]) for i in range(3)]; s.leg[f'{fb}_{sd}'] = dict(n=n, r=r, L=L, th=[ang(r[i + 1] - r[i]) for i in range(3)], full=sum(L), toe=len(n) > 4, sign=1 if sd == 'l' else -1)
    def lowest(s, D, P, k):
        """lowest point of a sole, frame by frame, on the real skin"""
        v, J, w, lib = s.skin; ix = s.sole[k]; y = 0
        for q in range(4): bl = [lib[j] for j in J[ix, q]]; y = y + np.stack([P[b][:, 1] + D[b][:, 1] @ (v[i] - s.rest[b]) for b, i in zip(bl, ix)], 1) * w[ix, q]
        return y.min(1)
    def points(s, D, P, k):
        """the skin of a sole in space: frames x points x 3"""
        v, J, w, lib = s.skin; ix = s.sole[k]; o = 0
        for q in range(4): bl = [lib[j] for j in J[ix, q]]; o = o + np.stack([P[b] + np.einsum('nij,j->ni', D[b], v[i] - s.rest[b]) for b, i in zip(bl, ix)], 1) * w[ix, q][None, :, None]
        return o
    def fk(s, R, move, shift, upto=None):
        """R: bone -> turns (frames x 3 x 3). -> world turns D, places P"""
        n = len(move); D, P = {}, {}; I = np.tile(np.eye(3), (n, 1, 1))
        for b in s.order:
            u = s.up[b]; t = R.get(b, I); sh = shift.get(b); off = (s.rest[b] - s.rest[u] if u else s.rest[b]) + (sh * s.high if sh is not None else 0)
            if u: D[b] = D[u] @ t; P[b] = P[u] + mv(D[u], np.broadcast_to(off, (n, 3)))
            else: D[b] = t; P[b] = off + move * s.high
        return D, P
def smooth_loop(x, keep):
    """keeps only the first harmonics of a loop: no corner can be left"""
    F = np.fft.rfft(x, axis=0); F[keep + 1:] = 0; return np.fft.irfft(F, len(x), axis=0)
def spring(force, fps, f0, z, loop):
    """answer of a damped spring to a force (frames x k). In loops it is exact: the end meets the beginning"""
    n = len(force); pad = 0 if loop else int(fps * 3 / max(f0, .4)); x = np.concatenate([np.repeat(force[:1] * 0, pad, 0), force, np.repeat(force[:1] * 0, pad, 0)]) if pad else force; w = TAU * np.fft.rfftfreq(len(x), 1 / fps); w0 = TAU * f0; H = 1 / (w0 * w0 - w * w + 2j * z * w0 * w); H = H.reshape(-1, *[1] * (x.ndim - 1)); y = np.fft.irfft(np.fft.rfft(x, axis=0) * H, len(x), axis=0); return y[pad:pad + n]
def second(P, fps, loop):
    """acceleration"""
    if loop: F = np.fft.rfft(P, axis=0); w = TAU * np.fft.rfftfreq(len(P), 1 / fps); F *= (-(w * w) * np.exp(-(w / (TAU * 9)) ** 2)).reshape(-1, *[1] * (P.ndim - 1)); return np.fft.irfft(F, len(P), axis=0)
    from scipy.ndimage import gaussian_filter1d; q = gaussian_filter1d(P, fps * .02, axis=0, mode='nearest'); return np.gradient(np.gradient(q, axis=0), axis=0) * fps * fps
def solve_leg(s, k, hip, side, spec, loop):
    """hip: frames x 3; side: frames x 3, the axis the leg folds about. spec: pos (frames x 3, where the foot joint would be when flat), roll (over the toe tip), pitch (of the toes in the air), fold (wrist) or bias (hock), past (pastern). -> world turns per leg bone"""
    g = s.leg[k]; n, r, L, th = g['n'], g['r'], g['L'], g['th']; fore = k[:5] == 'front'; N = len(hip); H = s.high; yaw = spec['yaw']; Y = euler(np.stack([yaw * 0, yaw, spec['lean']], -1)); last = r[4] if g['toe'] else r[3]; tip = np.array([last[0], 0, last[2] + s.tiplen[k[:-2]]]); pos = last + spec['pos'] * H
    roll, pitch = spec['roll'], spec['pitch']; Rr = euler(np.stack([roll, roll * 0, roll * 0], -1)); piv = pos + mv(Y, np.broadcast_to(tip - last, (N, 3))); J = piv - mv(Y @ Rr, np.broadcast_to(tip - last, (N, 3))); toe = Y @ euler(np.stack([roll + pitch, roll * 0, roll * 0], -1)); D = {}
    if g['toe']: pas = Y @ euler(np.stack([spec['past'], roll * 0, roll * 0], -1)); F = J - mv(pas, np.broadcast_to(r[4] - r[3], (N, 3))); D[n[4]], D[n[3]] = toe, pas
    else: F = J; D[n[3]] = toe
    q = F - hip; l = np.linalg.norm(q, axis=1); top = (.985 if fore else .97) * g['full']; lo = .93 * top; e = np.maximum(l - lo, 0); l2 = np.where(l > lo, lo + (top - lo) * np.tanh(e / (top - lo)), l); J2 = (l2 / l - 1)[:, None] * q * spec['air'][:, None]; F = F + J2  # a swinging leg never snaps straight
    w = unit(F - hip); sd = unit(side - w * (side * w).sum(1, keepdims=True)); up = unit(np.array([0, 1., 0]) - sd * sd[:, 1:2]); fw = np.cross(sd, up); v = F - hip; f2 = np.stack([(v * fw).sum(1), -(v * up).sum(1)], 1)  # forward, down
    q = np.linspace(-1.5, 2.3, 153); bd = -1 if fore else 1; a, b = L[0], L[1]; rf1 = bd * (th[0] - th[1]); rf2 = (th[1] - th[2]) if fore else (th[2] - th[1]); tgt, ratio = spec['fold'], spec['ratio']; prev = None; out = np.zeros(N)
    def parts(q, f2):
        t3 = th[2] - q; A = np.stack([f2[..., 0:1] - L[2] * np.sin(t3), f2[..., 1:2] - L[2] * np.cos(t3)], -1); d = np.linalg.norm(A, axis=-1); lim = (a + b) * .998; over = np.maximum(0, d - lim * .985) + np.maximum(0, abs(a - b) * 1.05 + .03 * a - d); so = .012 * (a + b); dc = lim - so * np.logaddexp(0, (lim - d) / so); dc = np.clip(dc, abs(a - b) * 1.02 + 1e-5, lim); ph = np.arctan2(A[..., 0], A[..., 1]); c1 = np.arccos(np.clip((a * a + dc * dc - b * b) / (2 * a * dc), -1, 1)); c2 = np.arccos(np.clip((b * b + dc * dc - a * a) / (2 * b * dc), -1, 1)); t1 = ph + bd * c1; t2 = ph - bd * c2; return t1, t2, t3, over, bd * (t1 - t2) - rf1, ((t2 - t3) if fore else (t3 - t2)) - rf2, d
    Q = np.broadcast_to(q, (N, len(q))); t1, t2, t3, over, m, e, d = parts(Q, f2); want = tgt[:, None] + (ratio * m if not fore else 0); cost = (e - want) ** 2 + (over / H * 40) ** 2 + .0004 * Q ** 2
    for rnd in range(2 if loop else 1):
        for i in range(N):
            c = cost[i] + (0 if prev is None else .35 * (q - prev) ** 2); j = int(np.clip(c.argmin(), 1, len(q) - 2)); x, y, z = c[j - 1:j + 2]; den = x - 2 * y + z; prev = q[j] + (.5 * (x - z) / den if den > 1e-12 else 0) * (q[1] - q[0]); out[i] = prev
    if loop: out = smooth_loop(out, max(8, min(N // 4, 14)))
    t1, t2, t3, over, m, e, d = (x[:, 0] for x in parts(out[:, None], f2)); miss = np.maximum(0, d - (a + b) * .998) / H; dr = lambda t: fw * np.sin(t)[:, None] - up * np.cos(t)[:, None]; n0 = np.array([1., 0, 0])
    for i, t in enumerate((t1, t2, t3)): rr = r[i + 1] - r[i]; rr = np.array([0, rr[1], rr[2]]); D[n[i]] = frame(dr(t), sd) @ frame(rr, n0).T
    return D, miss, dict(mid=m, ank=e, meta=out)
def chain_turns(total, parts, order='xyz'): return None
