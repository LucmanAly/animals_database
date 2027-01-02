"""The look of each animal: reshaping, colours, shine, whiskers and where which hair grows."""
import numpy as np
from mesh import unit, whiskers
from weights import step
import paint, fur as F
COPY = {a: 'CC0 1.0. Still model by Grab3D (AI-assisted), rig, eyes, mouth, fur and paint by animals_database' for a in ('lion', 'tiger', 'horse', 'fox')}
MATERIAL = dict(horse=dict(extensions=dict(KHR_materials_sheen=dict(sheenColorFactor=[.10, .10, .11], sheenRoughnessFactor=.45)))); FUR = dict(horse=.5, fox=.8, lion=.72, tiger=.78)
box = lambda p, lo, hi, s: np.prod([step(p[:, i], lo[i] - s, lo[i] + s) * step(-p[:, i], -hi[i] - s, -hi[i] + s) for i in range(3)], 0)
def reshape(a, v, n, uv, f, jaw, J, eyes, mo, c):
    if a == 'lion':  # broken whisker splinters beside the mouth
        q = np.c_[np.abs(v[:, 0]), v[:, 1:]]; m = box(q, (.090, 1.155, 1.15), (.3, 1.30, 1.39), .008); v2, n2 = paint.calm(v, f, m, .006, .013); v = v2; n = unit(n * (1 - m[:, None]) + n2 * m[:, None])
    if a == 'fox': return fox(v, n, uv, f, jaw, J, eyes, mo, c)
    if a == 'horse': return horse(v, n, uv, f, jaw, J, eyes, mo, c)
    return v, n, uv, f, jaw, J
def fox(v, n, uv, f, jaw, J, eyes, mo, c):
    """the sculpt is a wolf: shorter muzzle, small round ears, a straight tail, and the shingles of fur laid flat under real strands"""
    import rig
    def warp(p):
        p = np.array(p, float); q = np.atleast_2d(p).copy(); z = q[:, 2]; k = np.maximum(z - .700, 0); m = step(z, .700, .740); ny = .735 - .25 * k; q[:, 2] = z - .32 * k * m; q[:, 1] += (ny - q[:, 1]) * .07 * m; q[:, 0] *= 1 + .06 * m
        for s in (-1, 1):
            b = np.array([.095 * s, .885, .58]); d = q - b; e = step(d[:, 1], -.005, .035) * step(q[:, 0] * s, .035, .055) * step(-np.abs(q[:, 2] - .58), -.085, -.05); q[:, 1] -= d[:, 1] * .30 * e; q[:, 0] += s * .004 * e
        t = step(-z, .44, .62); q[:, 0] -= np.interp(-z, TZ, TX) * t; return q.reshape(p.shape)
    tl = v[:, 2] < -.45; TZ = np.linspace(.45, 1.12, 12); TX = np.array([v[tl & (np.abs(v[:, 2] + z) < .05), 0].mean() for z in TZ]); hi = v[:, 1].max(); face = step(v[:, 2], .60, .645) * step(v[:, 1], .55, .62) * step(-np.abs(v[:, 0]), -.115, -.085); ears = step(v[:, 1], .865, .89) * step(v[:, 2], .535, .56) * step(np.abs(v[:, 0]), .03, .05); paw = step(-v[:, 1], -.115, -.075)
    m = np.clip(1 - np.maximum.reduce([face, ears, paw]), 0, 1); v2, n2 = paint.calm(v, f, m, .0062, .021, .006); n = unit(n * (1 - m[:, None]) + n2 * m[:, None]); v = warp(v2); c['calm'] = np.r_[m]
    for k in ('nose', 'cheek', 'corner', 'brow'): c[k] = tuple(warp(c[k]))
    mo['pts'] = [(lambda q: (q[2], q[1]))(warp([0, y, z])) for z, y in mo['pts']]; J = {b: (p, warp(x) if b.startswith('tail') else x) for b, (p, x) in J.items()}; rig.EAR['fox'] = ((.10, .895, .585), (.117, .952, .595), .022); return v, n, uv, f, jaw, J
def spline(P, n=400):
    from scipy.interpolate import CubicSpline
    P = np.array(P, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; q = CubicSpline(t, P)(np.linspace(0, t[-1], n)); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; return q, s
def horse(v, n, uv, f, jaw, J, eyes, mo, c):
    """lets the tail, sculpted high over the back, hang down along a new line. Every slice of it keeps its shape"""
    A, sa = spline([(1.40, -.69), (1.55, -.755), (1.68, -.83), (1.70, -.93), (1.56, -1.01), (1.35, -1.035), (1.1, -1.03), (.74, -1.01)]); B, sb = spline([(1.40, -.69), (1.445, -.775), (1.40, -.86), (1.26, -.915), (1.08, -.935), (.88, -.94), (.68, -.935), (.50, -.92)]); nb = np.stack([np.interp(sa / sa[-1] * sb[-1], sb, B[:, i]) for i in (0, 1)], 1)
    y, z = v[:, 1], v[:, 2]; m = np.maximum(step(-z, .70, .76) * step(y, 1.36, 1.43), step(-z, .815, .835)); i = np.linalg.norm(v[:, None, 1:] - A[None], axis=2).argmin(1) if len(v) < 6e4 else None; ta, tb = (unit(np.gradient(q, axis=0)) for q in (A, nb)); d = v[:, 1:] - A[i]; al, ac = (d * ta[i]).sum(1), d[:, 0] * -ta[i][:, 1] + d[:, 1] * ta[i][:, 0]; ac = np.clip(ac, -.15, .15) * .85; ac = np.where(ac > 0, ac * (.30 + .70 * step(sa[i], .22, .75)), ac)
    p = nb[i] + al[:, None] * tb[i] + ac[:, None] * np.c_[-tb[i][:, 1], tb[i][:, 0]]; r = np.arctan2(tb[i][:, 1], tb[i][:, 0]) - np.arctan2(ta[i][:, 1], ta[i][:, 0]); w = m * step(sa[i], .0, .10); v = v.copy(); v[:, 1:] += (p - v[:, 1:]) * w[:, None]; cx, sx = np.cos(r * w), np.sin(r * w); ny, nz = n[:, 1].copy(), n[:, 2].copy(); n = n.copy(); n[:, 1] = ny * cx - nz * sx; n[:, 2] = ny * sx + nz * cx
    for b, q in zip(('tail', 'tail_2', 'tail_3', 'tail_tip'), (.03, .22, .44, .68)): J[b] = (J[b][0], np.array([0, *[np.interp(q, sb, B[:, e]) for e in (0, 1)]]))
    c['end'] = (0, .62, -.93); c['tailline'] = B; return v, n, uv, f, jaw, J
def fields(a, v, n, W, names, J, c):
    """growth of the hair and how clearly it is drawn, for every point of the skin"""
    w = lambda *k: W[:, [i for i, b in enumerate(names) if b.startswith(k)]].sum(1); head, leg, tail, ear = w('head', 'nose', 'brow', 'cheek', 'corner', 'jaw', 'ear', 'forelock'), w('front', 'back', 'scapula'), w('tail'), w('ear'); nose = np.array(c['nose']); high = v[:, 1].max(); low = step(-v[:, 1], -.40 * high, -.26 * high)
    d = np.tile([0, -.35, -1.], (len(v), 1)); d[:, 1] -= .35 * np.abs(n[:, 0]); legd = np.tile([0, -1., -.25], (len(v), 1)); hd = unit(v - nose + [0, .02 * c['size'], .03 * c['size']]); tb = [b for b in J if b.startswith('tail')]; pts = np.array([J[b][1] for b in tb] + [c['end']]); k = np.argmin(np.linalg.norm(v[:, None] - (pts[:-1] + pts[1:])[None] / 2, axis=2), 1); T = unit(pts[1:] - pts[:-1])[k]
    fl = d * (1 - np.clip(head + leg * low + tail, 0, 1))[:, None] + legd * (leg * low)[:, None] + hd * np.maximum(head - ear * (ear > .5), 0)[:, None] * 1.2 + np.array([0, .8, -.3]) * (ear * (ear > .5))[:, None] + T * tail[:, None] * 1.3; mane = np.zeros(len(v)); grain = 1 - .6 * np.clip(head, 0, 1); q = np.abs(v[:, 0])
    if a == 'lion':
        mane = step(v[:, 2], .30, .42) * (1 - step(v[:, 2], 1.03, 1.14) * step(-q, -.20, -.15) * step(v[:, 1], 1.10, 1.2)) * (1 - leg * low) * step(v[:, 1], .48, .55) * (1 - ear); mane *= step(w('mane', 'neck', 'head', 'withers'), .15, .5) * (1 - box(np.c_[q, v[:, 1:]], (0, 1.02, 1.12), (.14, 1.24, 1.6), .02)); md = unit(v - [0, 1.32, 1.18]) * [1.1, .5, 1] + [0, -.55, 0]; fl = fl * (1 - mane)[:, None] + md * mane[:, None]
    if a == 'fox': back = np.clip(head, 0, 1) * step(-v[:, 2], -.62, -.56) * (1 - (ear > .5)); fl = fl * (1 - back)[:, None] + unit(np.c_[v[:, 0] * 2, np.full(len(v), -.5), np.full(len(v), -1.)]) * back[:, None]
    if a == 'horse':
        fk = w('forelock') * step(-q, -.060, -.045) * step(-v[:, 2], -1.0, -.97) * step(v[:, 1], 1.84, 1.88); mane = np.maximum(w('mane'), fk) * (1 - ear); fl = fl * (1 - mane)[:, None] + np.array([.05, -1, .15]) * mane[:, None]; b = c['tailline']; i = np.linalg.norm(v[:, None, 1:] - b[None, ::8], axis=2).argmin(1); tt = unit(np.gradient(b, axis=0))[::8][i]; fl = fl * (1 - tail)[:, None] + (np.c_[v[:, 0] * .8, tt * .35] + [0, -1., -.12]) * tail[:, None] 
        grain = .35 * (1 - .5 * head) * (1 - mane) * (1 - tail)
    return dict(flow=unit(fl), head=head, leg=leg, tail=tail, ear=ear, low=low, mane=mane, grain=grain, w=w)
def grade(a, col, pos, c):
    if a == 'tiger':  # the sculpt came in traffic orange: back to ochre, cream and brown-black
        o = np.clip((col[..., 0] - col[..., 2]) * 1.5, 0, 1)[..., None]; g = (col * [.35, .55, .10]).sum(-1, keepdims=True); t = g * np.array([1.50, .92, .46]) + [.06, .03, .01]; col = col * (1 - .72 * o) + t * .72 * o; w = np.clip(1 - (col.max(-1) - col.min(-1)) * 4, 0, 1)[..., None] * step(g[..., 0], .5, .8)[..., None]; col = col * (1 - w * [.02, .05, .11])
    if a == 'fox':
        g = col.mean(-1, keepdims=True); d = np.linalg.norm((pos - np.array(c['nose']) - [0, .004, 0]) / [.027, .024, .030], axis=-1)[..., None]; face = step(pos[..., 2], .60, .645)[..., None]; col = col * face + (1 - face) * np.array([.90, .905, .925]); col = np.where(step(d, .8, 1.) < 1, col * step(d, .82, 1.0) + np.array([.035, .033, .036]) * (1 - step(d, .82, 1.0)), col); dirty = step(-pos[..., 1], -.05, -.01)[..., None]; col = col * (1 - .10 * dirty * [.4, .7, 1.])
    return col
def shine(a, pos, col, h, c):
    r = np.clip(.82 + .10 * h, 0, 1); d = np.linalg.norm((pos - np.array(c['nose'])) / (np.array([.042, .030, .045]) * c['size']), axis=-1); dark = step(-col.mean(-1), -.34, -.16); wet = step(-d, -1.5, -.9) * dark
    if a == 'horse': r = np.clip(.58 + .12 * h, 0, 1)
    return r * (1 - wet) + .30 * wet
WHITE = np.array([.86, .865, .88])
WH = dict(lion=dict(spots=[(.085, y, z) for y, zs in ((1.235, (1.36, 1.33, 1.30)), (1.215, (1.37, 1.34, 1.31, 1.28)), (1.195, (1.37, 1.34, 1.31, 1.28)), (1.178, (1.35, 1.32))) for z in zs], L=.30, r=.0014, col=(.96, .94, .90), bone='cheek_'),
          tiger=dict(spots=[(.07, y, z) for y, zs in ((.935, (1.10, 1.075, 1.05)), (.918, (1.11, 1.085, 1.06, 1.035)), (.90, (1.11, 1.085, 1.06, 1.035)), (.885, (1.09, 1.065))) for z in zs], L=.24, r=.0011, col=(.97, .96, .94), bone='cheek_'),
          fox=dict(spots=[(.03, y, z) for y, zs in ((.722, (.715, .70, .685)), (.708, (.72, .705, .69, .675)), (.695, (.715, .70, .685))) for z in zs], L=.11, r=.0006, col=(.62, .60, .58), bone='cheek_'))
def extras(a, P, B, skin, c):
    if a in WH: whiskers(B, skin, **WH[a])
def fur(a, v, n, f, uv, W, pic, field, c, k):
    """patches of strands: where they grow, how many, how long and wide"""
    w = field['w']; out = []; size = c['size']; z, y = v[:, 2], v[:, 1]
    def patch(dens, num, L, B, lift=.3, curl=.1, seg=2, flow=None, seed=1, least=None, **q):
        num = int(num * k); t, b = F.scatter(v, f, np.maximum(dens, 0), num, seed); g = f[t]; col = paint.sample(pic, (uv[g] * b[..., None]).sum(1)); col = col if least is None else np.maximum(col, least); at = lambda x: (np.broadcast_to(x, len(v))[g] * b).sum(1); out.append(F.strands(t, b, v, n, f, field['flow'] if flow is None else flow, at(L), at(B), col, W, lift, curl, seed + 9, seg, **q))
    mane, tail, head, leg, ear = (field[x] for x in ('mane', 'tail', 'head', 'leg', 'ear')); face = np.maximum(head - ear, 0) * (1 - mane); near = np.minimum.reduce([np.linalg.norm(v - J, axis=1) for J in c['_eyes']]); free = step(near, 1.25 * c['eye']['R'], 2.2 * c['eye']['R'])
    nose = np.linalg.norm((v - np.array(c['nose'])) / (np.array([.06, .04, .05]) * size), axis=1); free = free * step(nose, 1., 1.5)
    if a == 'lion':
        tuft = step(-z, 1.38, 1.44); patch(mane * (mane > .2), 21000, .075 + .065 * mane * step(-np.abs(z - .8), -.5, -.1), .0052, .26, .16, 3, seed=2); patch((1 - mane) * (1 - np.clip(head, 0, 1)) * (1 - tuft), 15000, .020, .0021, .16, .08, seed=3); patch(face * free, 6000, .013, .0013, .14, .08, seed=4); patch(tuft, 1800, .085, .004, .25, .2, 3, seed=5); chin = step(-np.linalg.norm((v - [0, 1.09, 1.36]) / [.07, .05, .07], axis=1), -1.1, -.7); patch(chin * step(w('jaw'), .7, .95) * (n[:, 1] < .5), 900, .045, .0024, .2, .15, 3, np.tile([0, -1., -.35], (len(v), 1)), 6)
    if a == 'tiger':
        q = np.c_[np.abs(v[:, 0]), v[:, 1:]]; ruff = box(q, (.085, .80, .70), (.3, 1.04, .90), .02) * (1 - ear); rf = unit(np.c_[np.sign(v[:, 0]) * .5, np.full(len(v), -.55), np.full(len(v), -.8)]); belly = step(-n[:, 1], .35, .8) * (1 - head) * (1 - leg) * step(-y, -.6, -.5)
        patch((1 - np.clip(head, 0, 1)) * (1 - ruff), 21000, .019 + .014 * belly, .0019, .15, .08, seed=3); patch(face * free, 8000, .0105, .0011, .13, .08, seed=4); patch(ruff, 3800, .048, .0024, .24, .14, 3, rf, 5); chin = box(q, (0, .78, .96), (.06, .85, 1.16), .01) * step(w('jaw'), .7, .95) * (n[:, 1] < .4); patch(chin, 900, .026, .0016, .2, .15, 2, np.tile([0, -1., -.5], (len(v), 1)), 6)
    if a == 'horse':
        tl = step(tail, .55, .9); ml = step(mane, .25, .6); patch(tl * (1 + 1.5 * step(y, 1.1, 1.3)), 8500, .20 + .06 * step(-y, -1.1, -.7), .0040, .045, .05, 3, seed=2, dark=.84, light=1.04); patch(ml * step(y, 1.1, 1.3) * free, 6000, .085, .0030, .05, .07, 3, seed=3, dark=.84, light=1.04); fet = box(np.c_[np.abs(v[:, 0]), v[:, 1:]], (.1, .10, -1), (.4, .17, 1), .01) * step(-n[:, 2], .2, .7); patch(fet, 700, .035, .0022, .2, .1, 2, np.tile([0, -1., -.3], (len(v), 1)), 4)
    if a == 'fox':
        bod = (1 - np.clip(head, 0, 1)) * (1 - step(tail, .2, .6)); low = step(-y, -.17, -.10); belly = step(-n[:, 1], .2, .8) * step(y, .22, .30); legs = np.clip(leg, 0, 1) * step(-y, -.34, -.22); hind = 1 - step(z, .56, .64); ruff = np.clip(head + w('neck'), 0, 1) * hind * (1 - ear); L = .050 * (1 - .62 * legs) * (1 - .55 * low) + .020 * belly + .012 * ruff; fl = field['flow']
        patch(bod * (1 - face) * (1 - .0 * low) * (1 + .6 * ruff) * step(y, .035, .06), 34000, L, .0024 * (1 - .35 * legs), .30, .14, seed=2, dark=.80, light=1.06, least=WHITE); patch(step(tail, .25, .6), 13000, .072, .0026, .34, .14, seed=3, dark=.80, light=1.06); cheek = face * step(-z, -.66, -.60); patch(face * free * (1 - cheek), 9000, .0085 + .010 * step(-z, -.70, -.66), .0011, .15, .08, seed=4, dark=.88, light=1.04, least=WHITE); patch((cheek + head * hind) * (1 - ear) * free, 8000, .034, .0019, .28, .12, seed=5, dark=.84, light=1.06, least=WHITE); patch(ear * (ear > .55), 2600, .013, .0012, .25, .1, seed=6, dark=.86, light=1.04, least=WHITE * .9)
    if not out: return None
    nv = np.cumsum([0] + [len(o[0]) for o in out]); return [np.vstack([o[0] for o in out]), np.vstack([o[1] for o in out]), np.vstack([o[2] + i for o, i in zip(out, nv)]), np.vstack([o[3] for o in out]), (np.vstack([o[4][0] for o in out]), np.vstack([o[4][1] for o in out]))]
