"""The look of each animal: reshaping, colours, shine, whiskers and where which hair grows."""
import numpy as np
from mesh import unit, whiskers
from weights import step
import paint, fur as F
COPY = {a: 'CC0 1.0. Still model by Grab3D (AI-assisted), rig, eyes, mouth, fur and paint by animals_database' for a in ('lion', 'tiger', 'horse', 'fox', 'bear', 'zebra', 'sheep', 'cow', 'goat')}
MATERIAL = dict(horse=dict(extensions=dict(KHR_materials_sheen=dict(sheenColorFactor=[.10, .10, .11], sheenRoughnessFactor=.45))), zebra=dict(extensions=dict(KHR_materials_sheen=dict(sheenColorFactor=[.06, .06, .06], sheenRoughnessFactor=.5))), cow=dict(extensions=dict(KHR_materials_sheen=dict(sheenColorFactor=[.025, .025, .028], sheenRoughnessFactor=.5)))); FUR = dict(horse=.5, fox=.8, bear=.74, zebra=.7, sheep=.92, cow=.62, goat=.58, lion=.72, tiger=.78)
box = lambda p, lo, hi, s: np.prod([step(p[:, i], lo[i] - s, lo[i] + s) * step(-p[:, i], -hi[i] - s, -hi[i] + s) for i in range(3)], 0)
def reshape(a, v, n, uv, f, jaw, J, eyes, mo, c):
    if a == 'lion':  # broken whisker splinters beside the mouth
        q = np.c_[np.abs(v[:, 0]), v[:, 1:]]; m = box(q, (.090, 1.155, 1.15), (.3, 1.30, 1.39), .008); v2, n2 = paint.calm(v, f, m, .006, .013); v = v2; n = unit(n * (1 - m[:, None]) + n2 * m[:, None])
    if a == 'fox': return fox(v, n, uv, f, jaw, J, eyes, mo, c)
    if a == 'bear':
        q = np.abs(v[:, 0]); keep = lambda v: np.maximum.reduce([step(v[:, 2], 1.03, 1.12) * step(v[:, 1], .60, .66), step(v[:, 1], 1.05, 1.085) * step(np.abs(v[:, 0]), .135, .16) * step(v[:, 2], .70, .73) * step(-v[:, 2], -.88, -.85), step(-v[:, 1], -.115, -.075)]); return shag(v, n, uv, f, jaw, J, c, keep, .011, .030, .010)
    if a == 'goat': return shag(v, n, uv, f, jaw, J, c, lambda v: np.maximum.reduce([step(v[:, 1], 1.022, 1.038), step(-v[:, 1], -.085, -.06), step(np.abs(v[:, 0]), .085, .10) * step(v[:, 1], .945, .96) * step(v[:, 2], .36, .38), step(v[:, 2], .535, .56) * step(v[:, 1], .80, .82)]), .0058, .0150, .006, face=lambda v: step(v[:, 2], .50, .54) * step(v[:, 1], .80, .83) * step(-v[:, 1], -1.03, -1.01) * step(-v[:, 2], -.715, -.68) * step(-np.abs(v[:, 0]), -.10, -.085))
    if a == 'horse': return horse(v, n, uv, f, jaw, J, eyes, mo, c)
    return v, n, uv, f, jaw, J
def shag(v, n, uv, f, jaw, J, c, keep, h, sigma, back, face=None):
    """the sculpts wear their fur as flat plates: these are laid down on the body, real strands grow there instead"""
    from mesh import refine
    sz = c['size']; v, f, (n, uv, jaw) = refine(v, f, [n, uv, jaw], lambda M: np.full(len(M), c.get('fine', .02) * sz)); k = keep(v); m = 1 - np.clip(k, 0, 1); v2, n2 = paint.calm(v, f, m, h, sigma, back)
    if face is not None: g = face(v); v3, n3 = paint.calm(v, f, g, h * .45, sigma * .36); v2 = v2 + (v3 - v) * g[:, None]; n2 = n2 * (1 - g[:, None]) + n3 * g[:, None]; m = np.maximum(m, g)
    return v2, unit(n * (1 - m[:, None]) + n2 * m[:, None]), uv, f, jaw, J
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
    w = lambda *k: W[:, [i for i, b in enumerate(names) if b.startswith(k)]].sum(1); head, leg, tail, ear = w('head', 'nose', 'brow', 'cheek', 'corner', 'jaw', 'beard', 'ear', 'forelock'), w('front', 'back', 'scapula'), w('tail'), w('ear'); nose = np.array(c['nose']); high = v[:, 1].max(); low = step(-v[:, 1], -.40 * high, -.26 * high)
    d = np.tile([0, -.35, -1.], (len(v), 1)); d[:, 1] -= .35 * np.abs(n[:, 0]); legd = np.tile([0, -1., -.25], (len(v), 1)); hd = unit(v - nose + [0, .02 * c['size'], .03 * c['size']]); tb = [b for b in J if b.startswith('tail')]; pts = np.array([J[b][1] for b in tb] + [c['end']]); k = np.argmin(np.linalg.norm(v[:, None] - (pts[:-1] + pts[1:])[None] / 2, axis=2), 1); T = unit(pts[1:] - pts[:-1])[k]
    fl = d * (1 - np.clip(head + leg * low + tail, 0, 1))[:, None] + legd * (leg * low)[:, None] + hd * np.maximum(head - ear * (ear > .5), 0)[:, None] * 1.2 + np.array([0, .8, -.3]) * (ear * (ear > .5))[:, None] + T * tail[:, None] * 1.3; mane = np.zeros(len(v)); grain = 1 - .6 * np.clip(head, 0, 1); q = np.abs(v[:, 0])
    if a == 'lion':
        mane = step(v[:, 2], .30, .42) * (1 - step(v[:, 2], 1.03, 1.14) * step(-q, -.20, -.15) * step(v[:, 1], 1.10, 1.2)) * (1 - leg * low) * step(v[:, 1], .48, .55) * (1 - ear); mane *= step(w('mane', 'neck', 'head', 'withers'), .15, .5) * (1 - box(np.c_[q, v[:, 1:]], (0, 1.02, 1.12), (.14, 1.24, 1.6), .02)); md = unit(v - [0, 1.32, 1.18]) * [1.1, .5, 1] + [0, -.55, 0]; fl = fl * (1 - mane)[:, None] + md * mane[:, None]
    if a == 'fox': back = np.clip(head, 0, 1) * step(-v[:, 2], -.62, -.56) * (1 - (ear > .5)); fl = fl * (1 - back)[:, None] + unit(np.c_[v[:, 0] * 2, np.full(len(v), -.5), np.full(len(v), -1.)]) * back[:, None]
    if a == 'horse':
        fk = w('forelock') * step(-q, -.060, -.045) * step(-v[:, 2], -1.0, -.97) * step(v[:, 1], 1.84, 1.88); mane = np.maximum(w('mane'), fk) * (1 - ear); fl = fl * (1 - mane)[:, None] + np.array([.05, -1, .15]) * mane[:, None]; b = c['tailline']; i = np.linalg.norm(v[:, None, 1:] - b[None, ::8], axis=2).argmin(1); tt = unit(np.gradient(b, axis=0))[::8][i]; fl = fl * (1 - tail)[:, None] + (np.c_[v[:, 0] * .8, tt * .35] + [0, -1., -.12]) * tail[:, None] 
        grain = .35 * (1 - .5 * head) * (1 - mane) * (1 - tail)
    if a == 'bear': fl = fl + np.array([0, -.45, 0]) * (1 - np.clip(head, 0, 1))[:, None]; grain = .8 - .5 * np.clip(head, 0, 1)
    if a in ('zebra', 'cow'): grain = .30 * (1 - .5 * np.clip(head, 0, 1)) * (1 - tail)
    if a == 'zebra': mane = np.clip(w('mane') * 1.6, 0, 1) * (1 - ear); fl = fl * (1 - mane)[:, None] + np.array([0, 1, -.30]) * mane[:, None]
    if a == 'sheep': lum = c['vcol'].mean(1); mane = step(lum, .30, .48) * step(v[:, 1], .15, .19) * (1 - ear); grain = .5 * (1 - mane); fl = np.where(mane[:, None] > .5, np.array([0, -1, -.4]), fl)
    if a == 'goat': hang = (1 - np.clip(head, 0, 1)) * step(v[:, 1], .16, .24) * (1 - tail); fl = fl * (1 - hang)[:, None] + unit(np.c_[v[:, 0] * 1.2, np.full(len(v), -1.), np.full(len(v), -.22)]) * hang[:, None]; grain = .9 - .5 * np.clip(head, 0, 1)
    return dict(flow=unit(fl), head=head, leg=leg, tail=tail, ear=ear, low=low, mane=mane, grain=grain, w=w)
def crisp(col, lo, hi, dark, light, w):
    """the source pictures are small: edges between black and white are drawn sharp again"""
    L = col.mean(-1, keepdims=True); s = step(L, lo, hi); t = np.array(dark) * (1 - s) + np.array(light) * s; t = t * (1 - .30 * s + .30 * s * np.clip(L / .8, 0, 1.15)); sat = np.clip((col.max(-1, keepdims=True) - col.min(-1, keepdims=True)) * 5 - .5, 0, 1); w = w * (1 - sat); return col * (1 - w) + t * w
def grade(a, col, pos, c):
    y, z = pos[..., 1:2], pos[..., 2:3]; near = lambda p, r: np.linalg.norm(pos - np.array(p), axis=-1, keepdims=True) / r
    if a == 'zebra': col = crisp(col, .26, .60, (.055, .043, .038), (.90, .875, .83), .75 * step(near(c['nose'], 1.), .10, .18) * step(y, .07, .12))
    if a == 'cow': col = crisp(col, .24, .58, (.045, .040, .040), (.90, .875, .84), .7 * step(near(c['nose'], 1.), .07, .13) * step(y, .08, .13))
    if a == 'bear':
        low = c['ras'](c['vlow']); L = low.mean(-1, keepdims=True); body = np.array([.945, .895, .765]) * (1 + .30 * (L - .72)) * [1, 1 - .05 * 1, 1]; body = body * (1 - .10 * step(-y, -.45, -.12) * [.3, .6, 1.]); k = np.maximum(step(z, 1.0, 1.10) * step(y, .60, .66), step(-y, -.115, -.075)); tint = np.array([1.0, .995, 1.02]); face = col * tint * 1.02; dk = 1 - step(col.mean(-1, keepdims=True), .22, .42); col = np.where(k > 0, body * (1 - k) + face * k, body); snout = near(c['nose'], 1.); col = col * (1 - .0 * dk)
    if a == 'sheep': low = c['ras'](c['vlow']); L = col.mean(-1, keepdims=True); wool = c['ras'](c['wool'][:, None]); t = np.array([.90, .865, .79]) * (.52 + .58 * np.clip(L / .85, 0, 1.1)); col = col * (1 - .8 * wool) + t * .8 * wool
    if a == 'goat':
        low = c['ras'](c['vlow']); L = low.mean(-1, keepdims=True); s = step(L, .30, .46); coat = np.array([.060, .043, .036]) * (1 - s) + np.array([.90, .88, .845]) * s; keep = np.maximum(step(y, 1.022, 1.036), step(-y, -.085, -.06)); face = step(z, .50, .56) * step(y, .80, .83) * (1 - keep); fc = np.minimum(low * 1.15, np.array([.20, .145, .115])) * (1 + .5 * np.clip((col - low).mean(-1, keepdims=True), -.3, .15) / .3); col = coat * (1 - keep) * (1 - face) + np.clip(fc, .03, 1) * face + col * keep
    if a == 'tiger':  # the sculpt came in traffic orange: back to ochre, cream and brown-black
        o = np.clip((col[..., 0] - col[..., 2]) * 1.5, 0, 1)[..., None]; g = (col * [.35, .55, .10]).sum(-1, keepdims=True); t = g * np.array([1.50, .92, .46]) + [.06, .03, .01]; col = col * (1 - .72 * o) + t * .72 * o; w = np.clip(1 - (col.max(-1) - col.min(-1)) * 4, 0, 1)[..., None] * step(g[..., 0], .5, .8)[..., None]; col = col * (1 - w * [.02, .05, .11])
    if a == 'fox':
        g = col.mean(-1, keepdims=True); d = np.linalg.norm((pos - np.array(c['nose']) - [0, .004, 0]) / [.027, .024, .030], axis=-1)[..., None]; face = step(pos[..., 2], .60, .645)[..., None]; col = col * face + (1 - face) * np.array([.90, .905, .925]); col = np.where(step(d, .8, 1.) < 1, col * step(d, .82, 1.0) + np.array([.035, .033, .036]) * (1 - step(d, .82, 1.0)), col); dirty = step(-pos[..., 1], -.05, -.01)[..., None]; col = col * (1 - .10 * dirty * [.4, .7, 1.])
    return col
def shine(a, pos, col, h, c):
    r = np.clip(.82 + .10 * h, 0, 1); d = np.linalg.norm((pos - np.array(c['nose'])) / (np.array([.042, .030, .045]) * c['size']), axis=-1); dark = step(-col.mean(-1), -.34, -.16); wet = step(-d, -1.5, -.9) * dark
    if a == 'horse': r = np.clip(.58 + .12 * h, 0, 1)
    if a in ('zebra', 'cow'): r = np.clip((.62 if a == 'zebra' else .70) + .12 * h, 0, 1)
    if a == 'sheep': r = np.where(pos[..., 2] > .5, .66, .95)
    if a == 'goat': r = np.where(pos[..., 1] > 1.03, .5, np.where(pos[..., 2] > .5, .80, np.clip(.66 + .12 * h, 0, 1)))
    return r * (1 - wet) + .30 * wet
def tufts(v, f):
    """smooth noise 0..1: where hair stands together in tufts"""
    rng = np.random.default_rng(3); r = 0
    for s, k in ((1., 1.), (2.1, .6), (4.3, .35)): r = r + k * sum(np.sin(v @ (unit(rng.normal(size=3)) * f * s * rng.uniform(.8, 1.3)) + rng.uniform(0, 6.3)) for _ in range(5)) / 5 ** .5
    return step(r, -1.3, 1.3)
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
        tuft = step(-z, 1.38, 1.44); patch(mane * (mane > .2), 21000, .075 + .065 * mane * step(-np.abs(z - .8), -.5, -.1), .0052, .26, .16, 3, seed=2); patch((1 - mane) * (1 - np.clip(head, 0, 1)) * (1 - tuft), 12000, .015, .0017, .11, .06, seed=3, dark=.92, light=1.03); patch(tuft, 1800, .085, .004, .25, .2, 3, seed=5); chin = step(-np.linalg.norm((v - [0, 1.09, 1.36]) / [.07, .05, .07], axis=1), -1.1, -.7); patch(chin * step(w('jaw'), .7, .95) * (n[:, 1] < .5), 900, .045, .0024, .2, .15, 3, np.tile([0, -1., -.35], (len(v), 1)), 6)
    if a == 'tiger':
        q = np.c_[np.abs(v[:, 0]), v[:, 1:]]; ruff = box(q, (.085, .80, .70), (.3, 1.04, .90), .02) * (1 - ear); rf = unit(np.c_[np.sign(v[:, 0]) * .5, np.full(len(v), -.55), np.full(len(v), -.8)]); belly = step(-n[:, 1], .35, .8) * (1 - head) * (1 - leg) * step(-y, -.6, -.5)
        patch((1 - np.clip(head, 0, 1)) * (1 - ruff), 15000, .013 + .020 * belly, .0016, .10, .06, seed=3, dark=.92, light=1.03); patch(ruff, 5200, .046, .0019, .20, .12, 3, rf, 5, dark=.85, light=1.05); chin = box(q, (0, .78, .96), (.06, .85, 1.16), .01) * step(w('jaw'), .7, .95) * (n[:, 1] < .4); patch(chin, 900, .026, .0016, .2, .15, 2, np.tile([0, -1., -.5], (len(v), 1)), 6)
    if a == 'horse':
        tl = step(tail, .55, .9); ml = step(mane, .25, .6); patch(tl * (1 + 1.5 * step(y, 1.1, 1.3)), 8500, .20 + .06 * step(-y, -1.1, -.7), .0040, .045, .05, 3, seed=2, dark=.84, light=1.04); patch(ml * step(y, 1.1, 1.3) * free, 6000, .085, .0030, .05, .07, 3, seed=3, dark=.84, light=1.04); fet = box(np.c_[np.abs(v[:, 0]), v[:, 1:]], (.1, .10, -1), (.4, .17, 1), .01) * step(-n[:, 2], .2, .7); patch(fet, 700, .035, .0022, .2, .1, 2, np.tile([0, -1., -.3], (len(v), 1)), 4)
    if a == 'fox':
        bod = (1 - np.clip(head, 0, 1)) * (1 - step(tail, .2, .6)); low = step(-y, -.17, -.10); belly = step(-n[:, 1], .2, .8) * step(y, .22, .30); legs = np.clip(leg, 0, 1) * step(-y, -.34, -.22); hind = 1 - step(z, .56, .64); ruff = np.clip(head + w('neck'), 0, 1) * hind * (1 - ear); L = .050 * (1 - .62 * legs) * (1 - .55 * low) + .020 * belly + .012 * ruff; fl = field['flow']
        patch(bod * (1 - face) * (1 - .0 * low) * (1 + .6 * ruff) * step(y, .035, .06), 34000, L, .0024 * (1 - .35 * legs), .30, .14, seed=2, dark=.80, light=1.06, least=WHITE); patch(step(tail, .25, .6), 13000, .072, .0026, .34, .14, seed=3, dark=.80, light=1.06); cheek = face * step(-z, -.66, -.60); patch(face * free * (1 - cheek), 9000, .0085 + .010 * step(-z, -.70, -.66), .0011, .15, .08, seed=4, dark=.88, light=1.04, least=WHITE); patch((cheek + head * hind) * (1 - ear) * free, 8000, .034, .0019, .28, .12, seed=5, dark=.84, light=1.06, least=WHITE); patch(ear * (ear > .55), 2600, .013, .0012, .25, .1, seed=6, dark=.86, light=1.04, least=WHITE * .9)
    hide = (1 - np.clip(head, 0, 1)); yb = lambda lo, hi: step(y, lo, hi); dn = lambda x, zz=-.3: np.tile([0, -1., zz], (len(v), 1)); under = step(-n[:, 1], .2, .8)
    if a == 'bear':
        legs = np.clip(leg, 0, 1) * step(-y, -.75, -.50); low = step(-y, -.30, -.16); hind = 1 - step(z, 1.0, 1.10); ruff = np.clip(head + w('neck'), 0, 1) * hind; warm = np.array([.905, .858, .735]); cl, sw = tufts(v, 15.), tufts(v + 7.7, 10.); L = .105 * (1 - .30 * legs) * (1 - .55 * low) * (1 - .30 * ruff) * (1 - .25 * face) * (.70 + .55 * cl) + .035 * under * yb(.35, .5); fl = unit(field['flow'] + .75 * (sw - .5)[:, None] * np.cross(n, field['flow']) + .25 * np.cross(n, field['flow']) * np.sin(23 * v[:, 1:2] + 9 * v[:, 2:3])); field['flow'] = fl; clump = .45 + cl
        patch(hide * yb(.07, .12) * clump, 34000, L, .0036, .24, .12, 3, seed=2, dark=.84, light=1.05, least=warm); patch(hide * yb(.07, .12), 24000, L * .55, .0028, .36, .18, 2, seed=3, dark=.78, light=1.0, least=warm * .97); patch(hide * yb(.3, .5) * step(cl, .45, .7), 9000, L * 1.25, .0032, .34, .16, 3, seed=8, dark=.80, light=1.08, least=warm); patch(head * hind * (1 - ear) * step(near, 3 * c['eye']['R'], 6 * c['eye']['R']), 12000, .030, .0020, .17, .10, 2, seed=4, dark=.82, light=1.05, least=warm); patch(face * free * (1 - hind), 9000, .010 + .010 * step(-z, -1.10, -1.0), .0014, .13, .07, 2, seed=5, dark=.90, light=1.04); patch(ear * (ear > .5), 3000, .015, .0013, .18, .1, 2, seed=6, dark=.86, light=1.05, least=warm); patch(hide * (1 - yb(.07, .12)) * yb(.03, .05), 2500, .022, .0022, .2, .1, 2, seed=7, dark=.85, light=1.04)
    if a == 'zebra':
        top = mane * step(n[:, 1], -.1, .5); patch(top, 6500, .040, .0026, .05, .05, 2, np.tile([0, 1., -.25], (len(v), 1)), 2, dark=.86, light=1.05); tuft = tail * step(-y, -.86, -.74); patch(tuft, 4200, .17, .0036, .07, .07, 3, field['flow'], 3, dark=.72, light=1.25); patch(hide * (1 - mane) * (1 - tail), 15000, .010, .0013, .08, .05, seed=4, dark=.94, light=1.03); patch(ear * (ear > .5), 900, .020, .0012, .3, .15, seed=5, dark=.9, light=1.05)
    if a == 'cow':
        tuft = tail * step(-y, -.62, -.50); patch(tuft, 3200, .13, .0032, .08, .08, 3, seed=2, dark=.82, light=1.05); q = np.c_[np.abs(v[:, 0]), v[:, 1:]]; poll = box(q, (0, 1.36, .86), (.07, 1.5, 1.06), .012); patch(poll, 1500, .046, .0022, .30, .30, 3, np.tile([0, -.5, 1.], (len(v), 1)), 3, dark=.80, light=1.04); patch(hide * (1 - tail) * step(np.linalg.norm(v - [0, .54, -.48], axis=1), .13, .20), 15000, .012, .0014, .08, .05, seed=4, dark=.94, light=1.04); patch(ear * (ear > .5), 1800, .030, .0014, .25, .2, seed=5, dark=.9, light=1.25)
    if a == 'sheep':
        wool = mane * (1 - step(z, .47, .52) * step(-y, -.885, -.865)) * step(y, .19, .225); u = F.scatter(v, f, wool * (1 + 1.6 * np.clip(head, 0, 1)), int(19000 * k), 2); g = f[u[0]]; col = np.maximum(paint.sample(pic, (uv[g] * u[1][..., None]).sum(1)), .74 * np.array([.92, .88, .80])); sc = (np.broadcast_to(1 - .58 * np.clip(head * 1.5, 0, 1) - .15 * step(-y, -.32, -.22), len(v))[g] * u[1]).sum(1); wd = 1 / max(.5, k) ** .5; out.append(F.curls(u[0], u[1], v, n, f, .0115 * sc * wd, .0034 * sc * wd, col, W, seed=3)); patch(wool, 9000, .016, .0016, .7, .5, 2, seed=5, dark=.80, light=1.05, least=.72 * np.array([.92, .88, .80])); patch((1 - wool) * free * (1 - ear) * yb(.05, .07), 6000, .0060, .0008, .05, .05, seed=6, dark=.95, light=1.15); patch(ear * (ear > .5), 700, .010, .0010, .2, .1, seed=7, dark=.9, light=1.5)
    if a == 'goat':
        hide = hide * (1 - step(z, .42, .47) * step(y, .80, .84)) * (1 - step(np.abs(v[:, 0]), .070, .085) * step(y, .93, .95)); knee = step(y, .17, .25); short = (1 - knee) * yb(.07, .09); hind = 1 - step(z, .49, .55); body = hide * knee * (1 - tail); spine = step(n[:, 1], .55, .95); L = (.125 + .025 * under) * (1 - .30 * spine) * (.45 + .55 * step(y, .22, .38)); L = np.minimum(L, np.maximum(y - .10, .03)); patch(body, 26000, L, .0021, .075, .05, 3, seed=2, dark=.70, light=1.12); patch(body, 9000, L * .6, .0019, .16, .09, 3, seed=3, dark=.70, light=1.05); away = step(near, 2.6 * c['eye']['R'], 5 * c['eye']['R']) * (1 - step(np.abs(v[:, 0]), .070, .085) * step(y, .93, .95)) * (1 - step(z, .46, .52)); neckh = head * hind * (1 - ear) * (1 - step(y, 1.01, 1.025)) * away; patch(neckh, 7500, .060, .0014, .10, .07, 3, dn(0, -.45), 4, dark=.72, light=1.2); patch(face * (1 - hind) * free * (1 - step(y, 1.02, 1.035)), 6500, .0085, .0010, .12, .06, seed=5, dark=.85, light=1.35); patch(hide * short, 4500, .016, .0013, .10, .06, seed=6, dark=.85, light=1.15); patch(step(tail, .3, .7), 1800, .075, .0018, .20, .12, 3, seed=7, dark=.82, light=1.05)
        chin = w('jaw', 'beard') * step(-n[:, 1], -.1, .5) * box(np.c_[np.abs(v[:, 0]), v[:, 1:]], (0, .70, .590), (.022, .86, .670), .008); c['beard_at'] = chin; patch(chin, 1100, .125, .0019, .07, .07, 4, dn(0, -.12), 8, dark=.60, light=1.30); tuft = box(np.c_[np.abs(v[:, 0]), v[:, 1:]], (0, 1.0, .46), (.034, 1.05, .55), .008) * (1 - step(y, 1.03, 1.045)); patch(tuft, 900, .034, .0011, .22, .12, 3, np.tile([0, -.45, 1.], (len(v), 1)), 9, dark=.75, light=1.25); patch(ear * (ear > .5), 900, .013, .0010, .15, .1, seed=10, dark=.85, light=1.3)
    if not out: return None
    nv = np.cumsum([0] + [len(o[0]) for o in out]); return [np.vstack([o[0] for o in out]), np.vstack([o[1] for o in out]), np.vstack([o[2] + i for o, i in zip(out, nv)]), np.vstack([o[3] for o in out]), (np.vstack([o[4][0] for o in out]), np.vstack([o[4][1] for o in out]))]
