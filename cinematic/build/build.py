"""python3 cinematic/build/build.py lion tiger horse fox       writes cinematic/models/<id>.glb and cinematic/maps/<id>.json
Starts from the models in test_models/, which stay as they are. Needs numpy, scipy, numba, pillow, trimesh, embreex."""
import io, json, os, pickle, sys, time
import numpy as np, trimesh
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb import Out; from species import S, MOUTH; import rig, mesh, paint, fur, lic
from mesh import unit, Parts, Eye, rot; from weights import step, top4, spread, weld
import coats
R = rig.R; C = R + '/cinematic'
def blob(v, p, r): return np.exp(-(np.linalg.norm((v - p) / r, axis=1)) ** 2)
def build(a, tex=4096, hairs=1., out=None):
    t0 = time.time(); print(a); c = S[a]; mo = {k: v for k, v in MOUTH[a].items()}; g, J, jn = rig.skeleton(a); p = g.prim(0, 0); v, n, uv, f = p['POSITION'].astype(float), p['NORMAL'].astype(float), p['TEXCOORD_0'].astype(float), p['f']; old = np.zeros((len(v), len(jn))); [np.add.at(old, (np.arange(len(v)), p['JOINTS_0'][:, i]), p['WEIGHTS_0'][:, i]) for i in range(4)]; jaw = old[:, jn.index('jaw')]
    color = paint.load(g.image(0)); normal = paint.load(g.image(1)); sz = c['size']
    eyes = {s: Eye(c, s) for s in 'lr'}
    fine = lambda M: np.minimum.reduce([np.full(len(M), c.get('fine', .034) * sz)] + [.0032 * sz + .22 * np.maximum(np.linalg.norm(M - e.pole, axis=1) - 1.5 * e.R, 0) for e in eyes.values()] + [.010 * sz + .25 * np.maximum(np.linalg.norm((M - [0, mo['pts'][1][1], mo['pts'][1][0]]) * [1, 1.2, .8], axis=1) - .12 * sz, 0)] + [np.where(M[:, 1] < .62 * v[:, 1].max() * .6, .022 * sz, 1)])
    v, n, uv, f, jaw, J = coats.reshape(a, v, n, uv, f, jaw, J, eyes, mo, c)
    v, f, (n, uv, jaw) = mesh.refine(v, f, [n, uv, jaw], fine); n = unit(n); print('  refined', len(v), 'points', len(f), 'triangles')
    key = f'/tmp/heat_{a}.pkl'; sig = ('v5', len(v), float(v.sum()), json.dumps({k: list(map(float, q[1])) for k, q in J.items()}), json.dumps(c['seg'], default=str), c['limb'], c['trunk'])
    if os.path.exists(key) and (q := pickle.load(open(key, 'rb')))[0] == sig: W, names = q[1], q[2]
    else: W, names = rig.rigged(a, v, f, J); W = spread(v, f, W, 3); pickle.dump((sig, W, names), open(key, 'wb'))
    for e in eyes.values():  # skin lies over the ball, never inside it
        q = v - e.mid; r = np.linalg.norm(q, axis=1); m = (r < 1.13 * e.R) & (q @ e.o > -.2 * e.R); v[m] = e.mid + q[m] / r[m, None] * 1.13 * e.R
    solid = trimesh.Trimesh(v, f, process=False)
    def skin(o, d): d = np.broadcast_to(d, o.shape); loc, ray, _ = solid.ray.intersects_location(o, d, multiple_hits=False); r = np.full(o.shape, np.nan); r[ray] = loc; return r
    for e in eyes.values():  # the painted eyes go, real ones come
        x, y = e.sy(v); dep = (v - e.base) @ e.o; near = (np.abs(x - 10) < 60) & (np.abs(y) < 40) & (dep > -.045) & (dep < .03) & ((n @ e.o) > -.3); v, f, (n, uv, jaw, W) = mesh.cut(v, f, [n, uv, jaw, W], np.where(near, e.inside(v), -1.), np.ones(len(v), bool) if 0 else near)
    if a in ('bear', 'zebra', 'sheep', 'cow', 'goat'):  # behind the corner of the mouth the cheek is one piece: what the jaw holds fades out smoothly there
        q = spread(v, f, jaw[:, None], 10)[:, 0]; u = step(min(x[0] for x in mo['pts']) + (.030 * sz if a == 'bear' else 0) - v[:, 2], .0, .03 * sz); ln = np.array(sorted(mo['pts'])); u = np.maximum(u, step(v[:, 1] - np.interp(v[:, 2], ln[:, 0], ln[:, 1]), .004 * sz, .014 * sz) * (v[:, 2] < ln[0, 0] + .05 * sz)) if a in ('zebra', 'bear') else u; jaw = jaw * (1 - u) + q * u
    if a in ('bear', 'zebra', 'sheep', 'cow', 'goat'):  # skin folded away inside the closed mouth of the sculpt: unseen from outside, but it would hang in the open jaws
        ln = np.array(sorted(mo['pts'])); chin = step(np.interp(v[:, 2], ln[:, 0], ln[:, 1]) - v[:, 1], .012 * sz, .045 * sz) * step(v[:, 2], ln[0, 0] - .03 * sz, ln[0, 0] + .03 * sz) * (v[:, 1] > ln[:, 1].min() - .22 * sz); chin = np.maximum(chin, step(ln[0, 1] - v[:, 1], .05 * sz, .085 * sz) * step(v[:, 2], ln[0, 0] - .11 * sz, ln[0, 0] - .05 * sz) * (v[:, 1] > ln[:, 1].min() - .22 * sz)); print('  chin given to the jaw', int((chin > jaw + .3).sum())); jaw = np.maximum(jaw, chin)
        ce = v[f].mean(1); lz = [q[0] for q in mo['pts']]; fn = unit(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])); k = np.where((ce[:, 2] > min(lz) - .12 * sz) & (ce[:, 2] < max(lz) + .05 * sz) & (ce[:, 1] > min(q[1] for q in mo['pts']) - .10 * sz) & (ce[:, 1] < max(q[1] for q in mo['pts']) + .10 * sz))[0]
        i = np.arange(64) + .5; ph = np.arccos(1 - 2 * i / 64); th = np.pi * (1 + 5 ** .5) * i; D = np.c_[np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)]; now = trimesh.Trimesh(v, f, process=False); seen = np.zeros(len(k))
        for d in D: q = ce[k] + fn[k] * np.sign(fn[k] @ d)[:, None] * .0006 * sz; seen += ~now.ray.intersects_any(q, np.broadcast_to(d, q.shape))
        inner = np.zeros(len(f), bool); inner[k[seen <= 1]] = 1; torn = (jaw[f].max(1) - jaw[f].min(1)) > .6; print('  hidden inside the mouth', int(inner.sum()), 'torn', int(torn.sum())); f = f[~(inner | torn)]
    n = unit(n); names = list(names); hd = names.index('head'); c['vcol'] = spread(v, f, paint.sample(color, uv), 2); c['vlow'] = spread(v, f, c['vcol'], 45)
    # skin around the eyes and lips belongs to the skull alone: otherwise it drifts off the eyeballs and the mouth when the head turns
    lip = np.array([0, mo['pts'][1][1], (mo['pts'][0][0] + mo['pts'][-1][0]) / 2]); hold = np.maximum.reduce([1 - step(np.linalg.norm(v - e.mid, axis=1), 1.9 * e.R, 3.8 * e.R) for e in eyes.values()] + [1 - step(np.linalg.norm((v - lip) * [1, 1.1, .8], axis=1), .105 * sz, .19 * sz)])[:, None]; W = W * (1 - hold); W[:, hd] += hold[:, 0]
    # face and breath: bones that slide
    def soft(b, parent, at, w, take=None):
        J[b] = (parent, np.array(at, float)); i = [names.index(x) for x in (take or names)]; m = np.clip(w, 0, 1)[:, None] * W[:, i].sum(1, keepdims=True); return b, m, i
    def give(b, m, i): nonlocal W; s = np.maximum(W[:, i].sum(1, keepdims=True), 1e-9); W[:, i] *= 1 - m / s * (s > 1e-6); W = np.c_[W, m]; names.append(b)
    for s, k in (('l', 1), ('r', -1)):
        m3 = lambda q: np.array(q, float) * [k, 1, 1]; side = step(v[:, 0] * k, -.01 * sz, .02 * sz); rim = step(np.linalg.norm(v - eyes[s].mid, axis=1), 1.45 * eyes[s].R, 2.3 * eyes[s].R); side = side * rim  # the rim of the eye stays with the eye
        give(*soft('brow_' + s, 'head', m3(c['brow']), .85 * blob(v, m3(c['brow']), np.array([.055, .032, .06]) * sz) * side, ['head'])); give(*soft('cheek_' + s, 'head', m3(c['cheek']), .8 * blob(v, m3(c['cheek']), np.array([.05, .042, .07]) * sz) * side, ['head'])); give(*soft('corner_' + s, 'head', m3(c['corner']), .8 * blob(v, m3(c['corner']), np.array([.05, .035, .05]) * sz) * side, ['head']))
    give(*soft('nose', 'head', c['nose'], .8 * blob(v, np.array(c['nose']), np.array([.05, .035, .045]) * sz), ['head']))
    tr = [b for b in ('body', 'loin', 'chest', 'withers') if b in names]; L, Ch, Wi = (J[b][1] for b in ('loin', 'chest', 'withers')); top, zc = v[:, 1].max(), Ch[2] + .1 * sz
    for s, k in (('l', 1), ('r', -1)): give(*soft('rib_' + s, 'chest', [.02 * k, Ch[1] + .06 * sz, zc], .75 * np.exp(-((v[:, 2] - zc) / (.30 * sz)) ** 2) * step(v[:, 0] * k, .02 * sz, .12 * sz) * step(-v[:, 1], -Ch[1] - .12 * sz, -Ch[1] + .02 * sz), tr))
    give(*soft('belly', 'loin', [0, L[1] - .02, (L[2] + Ch[2]) / 2], .75 * np.exp(-((v[:, 2] - (L[2] + Ch[2]) / 2 - .02) / (.30 * sz)) ** 2) * step(-v[:, 1], -Ch[1] + .08 * sz, -Ch[1] + .30 * sz), tr))
    # jaw last: it takes its share of everything in the head
    j = jaw[:, None] * np.minimum(1, W[:, [names.index(b) for b in names if b in ('head', 'nose') or b.startswith(('brow', 'cheek', 'corner'))]].sum(1, keepdims=True) * 4); W = np.c_[W * (1 - j), j]; names.append('jaw')
    if a == 'goat':  # the beard swings by itself
        bd = blob(v, np.array([0, .80, .625]), np.array([.05, .09, .06])) * step(-v[:, 1], -.855, -.835) * j[:, 0]; J['beard'] = ('jaw', np.array([0, .845, .635])); W[:, -1] -= bd * W[:, -1]; W = np.c_[W, bd * 1.]; W /= W.sum(1, keepdims=True); names.append('beard')
    P, B = Parts(), Parts(); tg, E = mesh.mouth(P, v, jaw, c, mo, c['kind']); J.update(tg); turn = {}
    if a == 'zebra':  # its cheeks are narrower than its lips: the bag is pressed in until it lies behind them
        for i, q in enumerate(P.v):
            q = np.array(q, float); k = np.where(q[:, 0] < 0, -1., 1.); h = skin(q * [0, 1, 1] + np.c_[k * .4, 0 * k, 0 * k], np.c_[-k, 0 * k, 0 * k])[:, 0]; lim = np.where(np.isnan(h), 9, np.abs(h)) - .009 * sz; m = np.abs(q[:, 0]) > lim; q[m, 0] = k[m] * np.maximum(lim[m], 0); P.v[i] = q
    if a in ('bear', 'zebra', 'sheep', 'cow', 'goat'):  # the inside of the cheek, from the corner of the mouth back behind the skin, so that no daylight shows there
        for k, e0 in ((-1, E[0]), (1, E[-1])):
            U, Z = np.linspace(0, 1, 9), np.linspace(0, 1, 6); row = np.stack([[e0[0] * (1 + .35 * q), e0[1] + (mo['hinge'][1] - e0[1]) * .30 * q, e0[2] - .060 * sz * q] for q in Z]); h = skin(row + [k * .4, 0, 0], np.array([-k, 0, 0.])); row[1:, 0] = k * np.fmin(np.abs(row[1:, 0]), np.abs(h[1:, 0]) - (.014 - .008 * Z[1:]) * sz)
            P.grid(np.repeat(row[:, None], 9, 1), np.array([.07, .03, .03]), [('head', 'jaw', float(u * (1 - q) + .5 * q)) for q in Z for u in U]); P.grid(np.repeat(row[:, None], 9, 1), np.array([.07, .03, .03]), [('head', 'jaw', float(u * (1 - q) + .5 * q)) for q in Z for u in U], flip=True)
    for s, e in eyes.items():
        turn.update(e.build(skin, B, s)); [J.__setitem__(b + s, ('head', e.mid.copy())) for b in ('eye_', 'lid_', 'lidlow_')]
    coats.extras(a, P, B, skin, c)
    order = []
    def put(b):
        if b not in order:
            if J[b][0]: put(J[b][0])
            order.append(b)
    for b in J: put(b)
    # pictures
    pos, hit = paint.where(uv, v, f, tex); ok = hit; up = lambda im: np.stack([zoom(im[..., i], tex / im.shape[0], order=1) for i in range(3)], -1) if im.shape[0] != tex else im
    def ras(x): r = np.zeros((tex, tex, x.shape[1]), np.float32); paint.raster(uv % 1., x.astype(float), f, tex, r, np.zeros((tex, tex), np.uint8)); return r
    c['ras'] = ras; c['_eyes'] = [e.pole for e in eyes.values()]; field = coats.fields(a, v, n, W, names, J, c); c['wool'] = field['mane']; flow = np.zeros_like(pos); paint.raster(uv % 1., field['flow'].astype(float), f, tex, flow, np.zeros((tex, tex), np.uint8)); grain = np.zeros((tex, tex, 1), np.float32); paint.raster(uv % 1., field['grain'][:, None].astype(float), f, tex, grain, np.zeros((tex, tex), np.uint8)); grain = grain[..., 0]
    h, gx, gy = lic.hair(pos, ok, flow, L=int(14 * tex / 4096) + 3); col = coats.grade(a, up(color), pos, c)
    for e in eyes.values():  # what is left of the painted eye becomes the dark rim
        x, y = e.sy(pos.reshape(-1, 3).astype(float)); q = (np.linalg.norm(pos.reshape(-1, 3) - e.pole, axis=1) < 2.2 * e.R) & ok.ravel(); k = np.zeros(len(x)); k[q] = step(e.inside(pos.reshape(-1, 3)[q].astype(float)), -4.2 if a != 'horse' else -3, -1.8); k = k.reshape(tex, tex, 1); col = col * (1 - k) + np.array(c['rim']) * 1.3 * k
    col = np.clip(col * (1 + h[..., None] * .20 * grain[..., None]), 0, 1); col = paint.grow(col, ok); nm = up(normal) * 2 - 1; nm[..., 0] -= gx * .22 * grain; nm[..., 1] += gy * .22 * grain; nm = unit(nm)
    if a == 'fox': k = np.stack([step(pos[..., 2], .60, .645)] * 2, -1); nm[..., :2] *= .12 + .88 * k; nm = unit(nm)
    nm = paint.grow(nm, ok); rough = paint.grow(coats.shine(a, pos, col, h, c)[..., None], ok)[..., 0]
    o = Out(coats.COPY[a]); ci, ni = o.texture(paint.save(col, 86), name='coat'), o.texture(paint.save(nm * .5 + .5, 84), name='coat_normal'); ri = o.texture(paint.save(np.stack([np.ones_like(rough), rough, np.zeros_like(rough)], -1), 84, 1024), name='coat_shine')
    b = io.BytesIO(); Image.fromarray(mesh.eye_picture(c)).save(b, 'PNG'); ei = o.texture(b.getvalue(), 'image/png', 'eye')
    coat = o.material(name='coat', pbrMetallicRoughness=dict(baseColorTexture=dict(index=ci), metallicRoughnessTexture=dict(index=ri), metallicFactor=0, roughnessFactor=1), normalTexture=dict(index=ni, scale=1), **coats.MATERIAL.get(a, {}))
    wet = o.material(name='mouth', pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.34), doubleSided=True); lid = o.material(name='lids', pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.7), doubleSided=True); eye = o.material(name='eye', pbrMetallicRoughness=dict(baseColorTexture=dict(index=ei), metallicFactor=0, roughnessFactor=.12), extensions=dict(KHR_materials_clearcoat=dict(clearcoatFactor=1, clearcoatRoughnessFactor=.03))); fu = o.material(name='fur', pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=coats.FUR.get(a, .85)))
    ix = {b: i for i, b in enumerate(order)}; jt = np.array([ix[b] for b in names]); nodes = o.J['nodes']
    for b in order: q = J[b]; nodes.append(dict(name=b, translation=(q[1] - (J[q[0]][1] if q[0] else 0)).tolist()))
    for b in order:
        if J[b][0]: nodes[ix[J[b][0]]].setdefault('children', []).append(ix[b])
    ib = np.tile(np.eye(4), (len(order), 1, 1)); ib[:, 3, :3] = [-J[b][1] for b in order]; o.J['skins'].append(dict(joints=list(range(len(order))), skeleton=0, inverseBindMatrices=o.acc(ib.reshape(-1, 16).astype(np.float32), 'MAT4', target=None)))
    def node(name, prims): o.J['meshes'].append(dict(name=name, primitives=prims)); nodes.append(dict(name=name, mesh=len(o.J['meshes']) - 1, skin=0)); return len(nodes) - 1
    jw, ww = top4(W); roots = [0, node(a, [o.prim(v, n, f, (jt[jw], ww), coat, uv=uv)])]
    def part(P, mat):
        pv, pf = np.vstack(P.v), np.vstack(P.f); pn = np.array(trimesh.Trimesh(pv, pf, process=False).vertex_normals); pn[~np.isfinite(pn).all(1)] = [0, 1, 0]; jj, w = np.zeros((len(pv), 4), int), np.zeros((len(pv), 4))
        for i, b in enumerate(P.b):
            if isinstance(b, tuple): jj[i, :2] = ix[b[0]], ix[b[1]]; w[i, :2] = 1 - b[2], b[2]
            else: jj[i, 0] = ix[b]; w[i, 0] = 1
        return o.prim(pv, pn, pf, (jj, w), mat, col=np.vstack(P.c) ** 2.2)
    ep = [o.prim(*(lambda q: (q[0], q[1], q[3]))(e.sphere()), ix['eye_' + s], eye, uv=e.sphere()[2]) for s, e in eyes.items()]; roots += [node('face', [part(P, wet), part(B, lid)]), node('eyes', ep)]
    fv = coats.fur(a, v, n, f, uv, (jt[jw], ww), col, field, c, hairs)
    if fv: roots.append(node('coat_fur', [o.prim(fv[0], fv[1], fv[2], fv[4], fu, col=fv[3] ** 2.2)])); print('  fur', len(fv[0]), 'points', len(fv[2]), 'triangles')
    tip = np.array([0, mo['pts'][1][1] - .02 * sz, mo['pts'][1][0]]); nodes.append(dict(name='mouth_tip', translation=(tip - J['head'][1]).tolist())); nodes[ix['head']]['children'].append(len(nodes) - 1)
    o.J['scenes'][0]['nodes'] = roots; o.J['asset']['extras'] = dict(lids={k: dict(axis=x.tolist(), close=float(th)) for k, (x, th) in turn.items()})
    os.makedirs(C + '/_tmp/lite', exist_ok=True); dst = out or f'{C}/models/{a}.glb'; o.write(dst); json.dump({b: b for b in order}, open(f'{C}/maps/{a}.json', 'w'), indent=1); print(f'  written {os.path.getsize(dst) / 1e6:.1f} MB, {len(order)} bones, {time.time() - t0:.0f} s')
if __name__ == '__main__':
    lite = '--lite' in sys.argv
    for x in [q for q in sys.argv[1:] if q[:2] != '--']: build(x, **(dict(tex=2048 if x == 'goat' else 1024, hairs=.35, out=f'{C}/_tmp/lite/{x}.glb') if lite else {}))
