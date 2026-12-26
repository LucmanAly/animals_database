"""Gives a standing animal bones, a mouth that opens and eyelids that close, and writes it as test_models/<id>.glb.
python3 rigging/body.py lion|tiger|horse|fox          Needs numpy, scipy, trimesh, pillow.
Input: rigging/work/<id>.npz (v, f, uv, n) and rigging/work/<id>_{color,normal}.jpg: the still model, standing straight, x to its left, y up, z forward, feet at y = 0.
The input files are not in the repo: see BRIEF.md, "Models"."""
import json, os, struct, sys
import numpy as np, scipy.sparse as sp, trimesh
from PIL import Image
from scipy.ndimage import binary_closing, binary_fill_holes
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from pose import UP
PAR = dict(body=None, **{k: v for k, v in UP.items() if 'trunk' not in k})
step = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))

# joints as (y, z), legs with x. mouth: the line between the lips as (z, y) from the front to the corner, then the hinge. eye: middle, half width, half height
A = dict(
 lion=dict(J=dict(body=(1.08, -.62), chest=(1.02, -.05), neck=(1.10, .55), neck_2=(1.24, .78), head=(1.34, .98), tail=(1.15, -.84), tail_2=(.98, -1.05), tail_3=(.70, -1.18), tail_tip=(.48, -1.32)), end=(.40, -1.45),
  breast=((.80, .92), (.56, .80)), ear=((.17, 1.47, 1.11), (.215, 1.56, 1.12)), mouth=[(1.42, 1.137), (1.36, 1.137), (1.27, 1.150)], hinge=(1.13, 1.19), rise=.016, under=1.04, eye=(.089, 1.384, .025, .018), look=(.45, 0, 1), axis='x', lid=(.74, .57, .38), teeth=.034, tongue=.6),
 tiger=dict(J=dict(body=(.85, -.42), chest=(.78, 0), neck=(.85, .42), neck_2=(.95, .58), head=(1.02, .727), tail=(.88, -.62), tail_2=(.65, -.78), tail_3=(.35, -.85), tail_tip=(.13, -.98)), end=(.07, -1.15),
  breast=((.72, .62), (.50, .55)), ear=((.115, 1.15, .885), (.16, 1.23, .895)), mouth=[(1.15, .858), (1.05, .857), (.995, .868)], hinge=(.87, .915), rise=.004, under=.79, eye=(.0715, 1.040, .023, .016), look=(.5, 0, 1), axis='x', lid=(.84, .62, .42), teeth=.028, tongue=.6),
 horse=dict(J=dict(body=(1.28, -.42), chest=(1.25, .10), neck=(1.25, .45), neck_2=(1.58, .62), head=(1.84, .76), tail=(1.42, -.735), tail_2=(1.72, -.83), tail_3=(1.50, -1.0), tail_tip=(1.12, -1.0)), end=(.78, -1.0),
  legs=dict(front_leg=(.17, 1.06, .56), front_elbow=(.19, .86, .44), front_knee=(.205, .50, .50), front_foot=(.215, .15, .515), back_leg=(.17, 1.16, -.50), back_knee=(.21, .88, -.42), back_hock=(.275, .58, -.68), back_foot=(.30, .16, -.62)),
  ear=((.065, 1.95, .86), (.08, 2.10, .86)), mouth=[(1.20, 1.520), (1.165, 1.522), (1.085, 1.583)], hinge=(.90, 1.70), rise=0, under=1.40, eye=(.112, 1.822, .030, .022), look=(1, 0, .45), axis='y', lid=(.42, .40, .40), teeth=.016, tongue=.5),
 fox=dict(J=dict(body=(.57, -.27), chest=(.54, .05), neck=(.59, .32), neck_2=(.69, .44), head=(.78, .54), tail=(.64, -.48), tail_2=(.53, -.64), tail_3=(.40, -.80), tail_tip=(.28, -.95)), end=(.20, -1.05),
  legs=dict(front_leg=(.12, .43, .36), front_elbow=(.12, .31, .27), front_knee=(.12, .13, .345), front_foot=(.12, .04, .39), back_leg=(.11, .50, -.27), back_knee=(.13, .35, -.21), back_hock=(.13, .17, -.42), back_foot=(.13, .04, -.33)),
  breast=((.50, .46), (.36, .40)), ear=((.10, .90, .585), (.115, .98, .60)), mouth=[(.79, .657), (.745, .660), (.68, .688)], hinge=(.60, .735), rise=.006, under=.60, eye=(.066, .817, .022, .016), look=(.45, 0, 1), axis='x', teeth=.013, tongue=.6))

from group2 import A as group2
A.update(group2)
from group3 import A as group3
A.update(group3)
import face3
def pull(v, bone, seg, high):
    """1 on the leg itself, fading to 0 on belly, chest and mane: a leg moves only the skin near it. The rump goes along with the thigh"""
    d = np.full(len(v), 9.); size = high / 1.75
    for a, b in seg:
        q = np.subtract(b, a); u = np.clip((v - a) @ q / max(q @ q, 1e-9), 0, 1); e = v - a - u[:, None] * q; e[:, 2] *= np.where((e[:, 2] < 0) & (bone[:4] == 'back'), .5, 1); d = np.minimum(d, np.linalg.norm(e, axis=1))
    k = abs(seg[0][0][0]); return (1 - step(d, .07 * size, .34 * size)) * step(v[:, 0] * np.sign(seg[0][0][0]), (0 if bone[:4] == 'back' else .1) * k, (.35 if bone[:4] == 'back' else .75) * k)
def weights(v, f, segs, res=90, p=5):
    """how much each bone pulls each point: by the way through the inside of the body, so one leg never pulls the other"""
    lo = v.min(0); h = (v[:, 1].max() - v[:, 1].min()) / res; lo = lo - 4 * h; dim = np.ceil((v.max(0) - lo) / h).astype(int) + 5
    t = v[f]; ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1); rng = np.random.default_rng(0)
    k = np.maximum(1, (ar / h / h * 3).astype(int) + 1); idx = np.repeat(np.arange(len(f)), k); r = rng.random((len(idx), 2)); m = r.sum(1) > 1; r[m] = 1 - r[m]; P = t[idx, 0] + r[:, :1] * (t[idx, 1] - t[idx, 0]) + r[:, 1:] * (t[idx, 2] - t[idx, 0])
    G = np.zeros(dim, bool); G[tuple(((np.vstack([P, v]) - lo) / h).astype(int).T)] = 1; G = binary_fill_holes(binary_closing(G)) | G; G |= np.stack([binary_fill_holes(s) for s in np.moveaxis(G, 1, 0)], 1)
    ids = -np.ones(dim, int); c = np.argwhere(G); ids[tuple(c.T)] = np.arange(len(c)); R, C, D = [], [], []
    for o in [(a, b, e) for a in (-1, 0, 1) for b in (-1, 0, 1) for e in (-1, 0, 1) if (a, b, e) > (0, 0, 0)]:
        n = ids[tuple((c + o).T)]; g = n >= 0; R.append(np.where(g)[0]); C.append(n[g]); D.append(np.full(g.sum(), np.linalg.norm(o) * h))
    G = sp.csr_matrix((np.concatenate(D), (np.concatenate(R), np.concatenate(C))), shape=(len(c),) * 2); tree = cKDTree(c * h + lo + h / 2); vi = tree.query(v)[1]; W = []
    for b in segs:
        S = np.vstack([np.linspace(a, e, max(2, int(np.linalg.norm(np.subtract(e, a)) / h * 1.5))) for a, e in segs[b]]); W.append(dijkstra(G, directed=False, indices=np.unique(tree.query(S)[1]), min_only=True)[vi])
    d = np.maximum(np.array(W).T, h * .6); d[~np.isfinite(d)] = 1e6; w = (d.min(1, keepdims=True) / d) ** p
    n = list(segs); w /= w.sum(1, keepdims=True); high = v[:, 1].max(); G = [[n.index(b) for b in n if b.startswith(fb) and b[-1] == sd] for fb in ('front', 'back') for sd in 'lr']; near = np.stack([w[:, g].max(1) for g in G], 1); near /= near.sum(1, keepdims=True)
    tail = w[:, [i for i, b in enumerate(n) if 'tail' in b]].sum(1); body = [i for i in range(len(n)) if not any(i in g for g in G)]; low = [step(-v[:, 1], *q) * (1 - step(tail, .1, .5)) for q in ((-.27 * high, -.19 * high), (-.37 * high, -.24 * high))]; L = np.zeros((len(v), 4))
    for k, g in enumerate(G): L[:, k] = near[:, k] * np.maximum(low[k // 2], np.max([pull(v, n[i], segs[n[i]], high) for i in g], 0) * (1 - step(tail, .1, .5)))
    w[:, body] *= ((1 - L.sum(1)) / np.maximum(w[:, body].sum(1), 1e-9))[:, None]  # what a leg does not hold, the body holds
    for k, g in enumerate(G): w[:, g] *= (L[:, k] / np.maximum(w[:, g].sum(1), 1e-9))[:, None]
    i, j = n.index('body'), n.index('chest'); both = w[:, i] + w[:, j]; z = segs['chest'][0][0][2]; r = .3 * v[:, 1].max() / 1.75; k = step(v[:, 2], z - r, z + r); w[:, i], w[:, j] = both * (1 - k), both * k  # the back bends softly
    w = np.maximum(w, 1e-12); return spread(v, f, w / w.sum(1, keepdims=True), 30 if len(v) > 9e4 else 14)
def spread(v, f, w, n):
    """smooths over the skin; points in the same place count as one"""
    u, inv = np.unique(np.round(v / 1e-5).astype(np.int64), axis=0, return_inverse=True); inv = inv.ravel(); k = len(u); e = inv[np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])]
    M = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(k, k)).tocsr(); M.data[:] = 1; M = sp.diags(1 / np.maximum(np.asarray(M.sum(1)).ravel(), 1)) @ M; x = np.zeros((k, w.shape[1])); x[inv] = w
    for _ in range(n): x = .5 * x + .5 * (M @ x)
    return x[inv]

def joints(a, given):
    c = A[a]; J = {b: np.array([0., *q]) for b, q in c['J'].items()}
    for s, k in (('l', 1), ('r', -1)):
        for b, q in (c['legs'].items() if 'legs' in c else {b[:-2]: (abs(q[0]), q[1], q[2]) for b, q in given.items() if b.startswith(('front', 'back')) and b[-1] == 'l'}.items()): J[f'{b}_{s}'] = np.array([k * q[0], *q[1:]])
        J['ear_' + s] = np.array(c['ear'][0]) * [k, 1, 1]
    return J
def segments(J, c):
    S = {}; seg = lambda b, *k: [(J[b], J[x]) for x in k]
    for b in J:
        kids = [k for k in J if PAR[k] == b and k[:3] != 'ear']
        S[b] = seg('body', 'chest', 'tail') if b == 'body' else seg('chest', 'neck') + ([(np.array([0, *q]), np.array([0, *r])) for q, r in [c['breast']]] if 'breast' in c else []) if b == 'chest' else [(J[b], np.array(c['ear'][1]) * [1 if b[-1] == 'l' else -1, 1, 1])] if b[:3] == 'ear' else [(J[b], np.array([0, *c['end']]))] if b == 'tail_tip' else [(J[b], np.array([0, c['mouth'][1][1] + .06 * c['size'], c['mouth'][1][0]]))] if b == 'head' else [(J[b], J[b] + [0, -.02, .07 * c['size']])] if 'foot' in b else seg(b, *kids)
    return S

def cut(v, f, at, d, reach):
    """splits every triangle that the line d = 0 crosses inside reach. at: list of arrays that go with the points"""
    v = list(v); at = [list(x) for x in at]; d = list(d); mid = {}; out = []
    def m(i, j):
        k = (min(i, j), max(i, j))
        if k not in mid:
            u = d[i] / (d[i] - d[j]); mid[k] = len(v); v.append(v[i] + u * (v[j] - v[i])); d.append(0.); [x.append(x[i] + u * (x[j] - x[i])) for x in at]
        return mid[k]
    for t in f:
        s = [d[i] > 0 for i in t]
        if not reach[t].all() or len(set(s)) == 1: out.append(t); continue
        k = next(i for i in range(3) if s.count(s[i]) == 1); a, b, e = t[k], t[(k + 1) % 3], t[(k + 2) % 3]; p, q = m(a, b), m(a, e); out += [(a, p, q), (p, b, e), (p, e, q)]
    return np.array(v), np.array(out), [np.array(x) for x in at], np.array(d)

class Parts:  # plain coloured pieces: mouth, teeth, tongue, eyelids
    def __init__(s): s.v, s.f, s.c, s.b, s.n = [], [], [], [], 0
    def grid(s, P, C, bone, flip=False):
        a, b = P.shape[:2]; i = np.arange(a * b).reshape(a, b); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); t = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); s.add(P.reshape(-1, 3), t[:, ::-1] if flip else t, np.broadcast_to(C, P.shape).reshape(-1, 3), bone)
    def add(s, v, f, c, bone): s.v.append(v); s.f.append(np.asarray(f) + s.n); s.c.append(np.broadcast_to(c, v.shape)); s.b += bone if isinstance(bone, list) else [bone] * len(v); s.n += len(v)
    def spike(s, p, d, r, L, c, bone, n=8, flat=1.):
        a = np.arange(n) * 2 * np.pi / n; ring = lambda k, h: p + np.c_[np.cos(a) * r * k, np.full(n, d * h), np.sin(a) * r * k * flat]; s.grid(np.stack([np.vstack([x, x[:1]]) for x in (ring(1, -.3 * L), ring(.95, .3 * L), ring(.6, .72 * L), ring(.05, L))]), c, bone, d < 0)

def build(a):
    c = A[a]; Z = np.load(f'{HERE}/work/{a}.npz'); v, f, uv, nn = (Z[k] for k in ('v', 'f', 'uv', 'n')); given = json.load(open(f'{HERE}/work/{a}.json')) if 'legs' not in c else {}
    if a == 'monkey':
        # One hand was curled under and the opposite hand floated above the floor.
        x,y,z = v.T
        hand = (z>.17) & (x<0) & (y<.50)
        y[hand] -= .0391 * step(-y[hand],-.37,-.08)
        z[hand] += .073 * step(-y[hand],-.46,-.11)
        straight = (x>0) & (z>.23) & (y<.4)
        z[straight] += (.117*step(-y[straight],-.12,0)-.070)*step(-y[straight],-.38,-.21)
        for side in [-1,1]:
            rear = (x*side>0) & (z<0) & (y<.26)
            y[rear] -= y[rear].min()*step(-y[rear],-.24,-.078)
    J = joints(a, given); c['size'] = v[:, 1].max() / 1.75; size = c['size']; S = segments(J, c); names = list(S); W = weights(v, f, S); print(a, len(v), 'points')
    if a in group3:
        center, rw, rh, direction = face3.eyes[a]
        c.update(eye=(*center[:2],rw,rh),eye_z=center[2],look=(1,0,direction))
        # Keep sockets attached to the head when it turns away from the neck.
        ex,ey,ez=center
        socket=step(np.linalg.norm((np.column_stack((np.abs(v[:,0]),v[:,1:]))-[ex,ey,ez])/[rw,rh,rw],axis=1),2.7,1.22)
        W*=1-socket[:,None]
        W[:,names.index('head')]+=socket
        if a in ('camel','giraffe'):
            # Limit tail pull to the rump and stop the folded feet from
            # tugging on the smooth breast below the shoulder joint.
            x,y,z=v.T
            rump=step(z,*((-1.29,-.96) if a=='camel' else (-1.52,-1.11)))
            for j,bone in enumerate(names):
                if bone.startswith('tail'):
                    part=W[:,j]*rump
                    W[:,j]-=part
                    W[:,names.index('body')]+=part
            breast=step(-abs(x),-.195,-.066)*step(z,.02,.32)*step(-y,-1.46,-1.13)
            if a=='camel':
                breast*=step(y,.92,1.076)
                for j,bone in enumerate(names):
                    if bone.startswith('front'):
                        part=W[:,j]*breast
                        W[:,j]-=part
                        W[:,names.index('chest')]+=part
                # Skinny lower forelegs are close to the centre line. Exclude
                # chest and neck weights below the elbows, even at the inner rim.
                for sign,side in ((1,'l'),(-1,'r')):
                    mix=step(-y,-1.12,-.81)*step(z,-.02,.065)*step(sign*x,.003,.054)
                    chain=[names.index('front_'+k+'_'+side) for k in ('leg','elbow','knee','foot')]
                    total=W[:,chain].sum(1)
                    mix*=step(total,.01,.17)
                    own=W[:,chain]/np.maximum(total[:,None],1e-9)
                    W*=1-mix[:,None]
                    W[:,chain]+=own*mix[:,None]
    # mouth
    pts = c['mouth']; hz, hy = c['hinge']; cz, cy = pts[-1]; zs = [hz, *[p[0] for p in pts[::-1]]]; ys = [hy, *[p[1] for p in pts[::-1]]]; wide = .06 * size
    line = lambda x, z: np.interp(z, zs, ys) + c['rise'] * step(-np.abs(x), -wide, 0) * step(z, cz, cz + .05 * size)
    near = (v[:, 2] > cz - .02 * size) & (np.abs(v[:, 0]) < .16 * size) & (np.abs(v[:, 1] - cy) < .12 * size)
    if a == 'hippo':
        # The open mouth already has textured teeth and lips.
        P = Parts()
        # The barrel-shaped belly reaches below the usual leg weighting threshold.
        x,y,z=v.T
        belly=step(z,-.58,-.42)*step(-z,.012,.14)*step(-y,-.61,-.39)
        belly=np.maximum(belly,step(-np.abs(x),-.145,-.085)*step(y,.14,.19)*step(-y,-.45,-.31))
        W*=1-belly[:,None]
        W[:,names.index('body')]+=belly
        # The still mesh joins the teeth across the mouth. Cut at the bite
        # plane and make two short tapered crowns instead of stretching them.
        teeth=(z>.693)&(abs(x)>.067)&(abs(x)<.215)&(z<.878)
        v,f,(uv,nn,W),gap=cut(v,f,[uv,nn,W],y-.614,teeth)
        x,y,z=v.T
        below=gap[f].mean(1)<0
        seam=np.flatnonzero((gap==0)&(z>.728))
        remap=np.arange(len(v))
        remap[seam]=len(v)+np.arange(len(seam))
        f[below]=remap[f[below]]
        v,uv,nn,W,gap=(np.concatenate([q,q[seam]]) for q in (v,uv,nn,W,gap))
        gap[remap[seam]]=-1e-6
        x,y,z=v.T
        crown=step(z,.72,.771)*step(-abs(gap),-.048,0)*step(abs(x),.065,.099)
        y+=np.where(gap<0,-.022,.022)*crown
        x+=(np.sign(x)*.142-x)*crown*.96
        z+=(.817-z)*crown*.96
        jaw=step(z,.51,.727)*step(-gap,-.022,.022)
        jaw[z>.728]=(gap[z>.728]<0)
        J['jaw'] = np.array([0,hy,hz])
        W = np.c_[W*(1-jaw[:,None]),jaw]; names.append('jaw')
    elif a in group3:
        v,f,uv,nn,W,P = face3.muzzle(a,v,f,uv,nn,W,names,J,c,line,cut,Parts)
    else:
        v, f, (uv, nn, W), d = cut(v, f, [uv, nn, W], v[:, 1] - line(v[:, 0], v[:, 2]), near)
        ctr = v[f].mean(1); low = (ctr[:, 1] < line(ctr[:, 0], ctr[:, 2])) & (v[f][:, :, 2].max(1) > cz + .004 * size) & (np.abs(ctr[:, 1] - cy) < .14 * size) & (np.abs(ctr[:, 0]) < .16 * size)
        lip = np.zeros(len(v), bool); lip[f[low]] = 1; other = np.zeros(len(v), bool); other[f[~low]] = 1; ahead = v[:, 2] > cz + .004 * size; twin = np.where(lip & other & ahead)[0]
        new = np.arange(len(v)); new[twin] = len(v) + np.arange(len(twin)); f[low] = new[f[low]]; side = np.r_[np.where(ahead, lip & ~other, .5), np.ones(len(twin))]
        rim = v[twin][np.abs(d[twin]) < 1e-9]; v, uv, nn, W, d = (np.concatenate([q, q[twin]]) for q in (v, uv, nn, W, d))
        front = v[:, 2] > cz + .004 * size; b = np.maximum(.3 * (cz - v[:, 2]), 0) + .004 * size; soft = step(-d, -b, b); jaw = np.where(front, side, soft * step(v[:, 2], hz, cz)) * step(v[:, 1], c['under'] - .04 * size, c['under']) * step(-np.abs(v[:, 0]), -.17 * size, -.13 * size); jaw *= v[:, 2] > hz
        jaw = np.clip(jaw, 0, 1) * step(W[:, names.index('head')], .0, .25); J['jaw'] = np.array([0, hy, hz]); W = np.c_[W * (1 - jaw[:, None]), jaw]; names.append('jaw')
        # inside of the mouth
        P = Parts(); ang = np.arctan2(rim[:, 0], rim[:, 2] - cz + .01 * size); o = np.argsort(ang); u = np.linspace(ang.min(), ang.max(), 41); E = np.stack([np.interp(u, ang[o], rim[o, k]) for k in range(3)], 1); half = min(-E[0, 0], E[-1, 0]); print(' lips', len(rim), 'half width', round(half, 3))
        s = np.linspace(0, 1, 9)[:, None]; dark, gum = np.array([.16, .035, .04]), np.array([.55, .17, .17]); tone = np.stack([(.18, .07, .07) if k == 0 else gum * (1 - x) + dark * x for k, x in enumerate(s[:, 0])])[:, None]
        for sg, bone, arch in ((1, 'head', .55 * half), (-1, 'jaw', .38 * half)):
            ez = cz - .002 * size; F = np.stack([E * (1 - k) + np.array([0, cy, ez]) * k + [0, sg * arch * np.sin(np.pi / 2 * k), 0] for k in s[:, 0]]); P.grid(F, tone, bone, sg > 0)
            x = np.linspace(-1, 1, 17)[:, None]; T = np.linspace(0, 1, 7); B = np.stack([np.c_[x * half * (1 - .35 * k), np.interp(ez + (hz - ez) * k, zs, ys) + sg * arch * np.sin(np.pi / 2 * (1 - abs(x))) * (1 - k ** 3), np.full_like(x, ez + (hz - ez) * k)] for k in T]); P.grid(B, np.stack([dark * (1 - .6 * k) for k in T])[:, None], bone, sg < 0)
        for q in (E, E[::-1]):  # skin in the corners of the mouth
            u = np.linspace(0, .24, 6) * (E[20, 2] - cz); o = np.argsort(q[:20, 2]); C = np.stack([np.interp(cz + u, q[:20, 2][o], q[:20, i][o]) for i in range(3)], 1) * [.96, 1, 1]; P.grid(np.stack([C, C]), gum * .55, ['head'] * 6 + ['jaw'] * 6)
        k = np.linspace(0, 1, 7); z = cz + .002 * size + (hz - cz) * k  # and further back, to the hinge
        for g in (-1, 1): q = np.stack([g * half * (.8 - .3 * k), np.interp(z, zs, ys), z], 1); P.grid(np.stack([q, q]), dark * 1.2, ['head'] * 7 + ['jaw'] * 7)
        ivory = np.array([.93, .89, .78]); L = c['teeth']; at = lambda k, inn: E[int(round(20 + 20 * k))] * [1 - inn, 1, 1] + [0, 0, -(E[int(round(20 + 20 * k)), 2] - cz) * inn]
        if a in ('horse','goat','sheep','cow','zebra','camel','giraffe'):
            for bone, sg in (('head', -1), ('jaw', 1)):
                for k in np.linspace(-.42, .42, 6): P.spike(at(k, .34 if sg < 0 else .55) + [0, -sg * L * (.8 if sg < 0 else -.1), 0], sg, .0095, L, ivory * .95, bone, 6)
        else:
            for bone, sg, k0 in (('head', -1, .36), ('jaw', 1, .27)):
                for k in (-k0, k0): P.spike(at(k, .24) + [0, -sg * L * .3, 0], sg, L * .22, L * (1 if sg < 0 else .8), ivory, bone, 10)
                for k in np.linspace(-.16, .16, 6): P.spike(at(k, .24) + [0, -sg * L * .12, 0], sg, L * .10, L * .26, ivory, bone, 6)
                for k in (.6, .72, .84): [P.spike(at(q, .24) + [0, -sg * L * .15, 0], sg, L * .16, L * .34, ivory, bone, 6) for q in (-k, k)]
        n1, n2 = np.meshgrid(np.linspace(0, np.pi, 11), np.linspace(0, 2 * np.pi, 17), indexing='ij'); zl = (pts[0][0] - cz) * .42; mz = cz + (E[20, 2] - cz) * .28
        zz = mz + np.cos(n1) * (E[20, 2] - cz) * .55; P.grid(np.stack([np.sin(n1) * np.cos(n2) * half * c['tongue'], np.interp(zz, zs, ys) - .16 * half + np.sin(n1) * np.sin(n2) * half * .13, zz], -1), np.array([.80, .36, .38]), 'jaw')
    # eyelids: a piece of skin that rests folded inward behind the eye and swings out over it
    ex, ey, rw, rh = c['eye']; mesh = trimesh.Trimesh(v, f, process=False); tex = Image.open(f'{HERE}/work/{a}_color.jpg').convert('RGB'); px = np.asarray(tex); tr = cKDTree(v); out = np.array(c['look'], float); out /= np.linalg.norm(out)
    for sd, k in (('l', 1), ('r', -1)):
        o = out * [k, 1, 1]; r = np.cross([0, 1, 0], o); r /= np.linalg.norm(r); up = np.cross(o, r); g = c.get('at', {}).get(sd, (0, 0))
        base = np.array([k * ex, ey, 0.]); base[2] = c.get('eye_z') or v[(np.abs(v[:, 0] - k * ex) < .02 * size) & (np.abs(v[:, 1] - ey) < .02 * size) & (v[:, 2] > J['head'][2])][:, 2].max(); R1, TH = np.linspace(0, 1, 13), np.linspace(0, 2 * np.pi, 33); X = lambda q, th, e=1: base + np.outer(np.cos(th) * rw * q * e, r) + np.outer(np.sin(th) * rh * q * e, up)
        def hit(q): loc, ray, tri = mesh.ray.intersects_location(q + o * .25 * size, np.tile(-o, (len(q), 1)), multiple_hits=False); y = np.full(q.shape, np.nan); y[ray] = loc; ti = np.full(len(q), -1); ti[ray] = tri; return y, ti
        G = np.stack([X(q, TH) for q in R1]).reshape(-1, 3); H, _ = hit(G); H = np.where(np.isnan(H), G, H).reshape(13, 33, 3)
        if a in group3:
            face3.eye_surface(P, H, o, rw, rh)
        y, ti = hit(G + up * rh * c.get('from', 2.1)); y = np.nan_to_num(y); w = trimesh.triangles.points_to_barycentric(v[f[ti]], y); t = (uv[f[ti]] * w[..., None]).sum(1); X0, Y0 = (t[:, 0] % 1 * px.shape[1]).astype(int), ((1 - t[:, 1] % 1) * px.shape[0]).astype(int)  # the lid gets the coat from beside the eye
        col = np.stack([px[max(0, j - 3):j + 4, max(0, i - 3):i + 4].reshape(-1, 3).mean(0) for i, j in zip(X0, Y0)]).reshape(13, 33, 3) / 255. * .9; col = np.tile(c['lid'], (13, 33, 1)) * 1. if 'lid' in c else col
        q, low = R1[:, None], np.maximum(0, -np.sin(TH))[None]; col = col * (1 - .85 * step(q, .64, .80) * step(low, .15, .6))[..., None]  # line of the lashes
        dep = (H - base) @ o; k = np.exp(-((R1[:, None] - R1) / .15) ** 2); dep = (k / k.sum(1, keepdims=True)) @ dep; H = H + o * (np.maximum(dep - (H - base) @ o, 0) + .004 * size * step(1 - q, -.3, .25) + .002 * size * (1 - q * q))[..., None]
        if a in group3:
            H += o * (rh*.34*(1-q*q))[...,None]
        ax = np.array([1., 0, 0]) if c['axis'] == 'x' else np.array([0, 1., 0]); piv = (H[12, 8] + up * rh * .9 if c['axis'] == 'x' else H[0, 0] - np.array([0, 0, rw * 1.7])) - o * .3 * rh; J['lid_' + sd] = piv; th = c.get('fold', .55); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); M = np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K
        if ((M @ (H[0, 0] - piv) - (H[0, 0] - piv)) @ o) > 0: M = M.T; print(' lid axis turned round')
        P.grid((H - piv) @ M.T + piv, col, 'lid_' + sd, True)
    J['mouth_tip'] = np.array([0, pts[1][1] - .02 * size, pts[1][0]])
    write(a, names, J, (v, nn, uv, f, W), P)

def write(a, names, J, body, P):
    allb = ['body']; [allb.append(b) for b in PAR if b in J and b != 'body']; idx = {b: i for i, b in enumerate(allb)}; blob = bytearray(); views, acc = [], []
    def add(x, typ, ct, target=None, mm=False):
        while len(blob) % 4: blob.append(0)
        x = np.ascontiguousarray(x); views.append(dict(buffer=0, byteOffset=len(blob), byteLength=x.nbytes, **({'target': target} if target else {}))); blob.extend(x.tobytes()); acc.append(dict(bufferView=len(views) - 1, componentType=ct, count=len(x), type=typ, **({'normalized': True} if ct == 5123 and typ == 'VEC4' and mm is None else {}), **(dict(min=x.min(0).tolist(), max=x.max(0).tolist()) if mm else {}))); return len(acc) - 1
    fl = lambda x: np.asarray(x, np.float32); v, n, uv, f, W = body; o = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, o, 1); w /= w.sum(1, keepdims=True); jn = np.array([idx[b] for b in names])[o].astype(np.uint8); jn[w == 0] = 0; n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    pr = [dict(attributes=dict(POSITION=add(fl(v), 'VEC3', 5126, 34962, True), NORMAL=add(fl(n), 'VEC3', 5126, 34962), TEXCOORD_0=add(fl(np.c_[uv[:, 0], 1 - uv[:, 1]]), 'VEC2', 5126, 34962), JOINTS_0=add(jn, 'VEC4', 5121, 34962), WEIGHTS_0=add(fl(w), 'VEC4', 5126, 34962)), indices=add(f.astype(np.uint32).ravel(), 'SCALAR', 5125, 34963), material=0)]
    pv, pf, pc = np.vstack(P.v), np.vstack(P.f), np.vstack(P.c); pn = np.array(trimesh.Trimesh(pv, pf, process=False).vertex_normals); flat = np.linalg.norm(pn, axis=1) < .5; pn[flat] = np.c_[np.sign(pv[flat, 0]), 0 * pv[flat, 1], 0 * pv[flat, 0] + .3]; jo = np.zeros((len(pv), 4), np.uint8); joint_weights = np.tile([1., 0., 0., 0.], (len(pv),1))
    for i,b in enumerate(P.b):
        if isinstance(b, float):
            jo[i,:2] = idx['head'], idx['jaw']
            joint_weights[i,:2] = 1-b, b
        else:
            jo[i,0] = idx[b]
    lin = np.where(pc <= .04045, pc / 12.92, ((pc + .055) / 1.055) ** 2.4)
    pr.append(dict(attributes=dict(POSITION=add(fl(pv), 'VEC3', 5126, 34962, True), NORMAL=add(fl(pn), 'VEC3', 5126, 34962), COLOR_0=add(fl(lin), 'VEC3', 5126, 34962), JOINTS_0=add(jo, 'VEC4', 5121, 34962), WEIGHTS_0=add(fl(joint_weights), 'VEC4', 5126, 34962)), indices=add(pf.astype(np.uint32).ravel(), 'SCALAR', 5125, 34963), material=1))
    ib = np.tile(np.eye(4), (len(allb), 1, 1)); ib[:, 3, :3] = [-J[b] for b in allb]; ibm = add(fl(ib).reshape(-1, 16), 'MAT4', 5126); im = []
    for k in ('color', 'normal'):
        while len(blob) % 4: blob.append(0)
        q = open(f'{HERE}/work/{a}_{k}.jpg', 'rb').read(); views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(q))); blob.extend(q); im.append(dict(bufferView=len(views) - 1, mimeType='image/jpeg'))
    while len(blob) % 4: blob.append(0)
    nodes = [dict(name=b, translation=(J[b] - (J[PAR[b]] if PAR[b] else 0)).tolist(), **({'children': k} if (k := [idx[x] for x in allb if PAR[x] == b]) else {})) for b in allb] + [dict(name=a, mesh=0, skin=0), dict(name='mouth_tip', translation=(J['mouth_tip'] - J['head']).tolist())]; nodes[idx['head']]['children'].append(len(allb) + 1)
    G = dict(asset=dict(version='2.0', generator='animals_database/rigging/body.py', copyright='CC0 1.0'), scene=0, scenes=[dict(nodes=[0, len(allb)])], nodes=nodes, meshes=[dict(name=a, primitives=pr)], skins=[dict(joints=list(range(len(allb))), inverseBindMatrices=ibm, skeleton=0)],
        materials=[dict(name='coat', pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=.9), normalTexture=dict(index=1)), dict(name='mouth_and_lids', pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.75), doubleSided=True)],
        textures=[dict(source=0), dict(source=1)], images=im, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))]); j = json.dumps(G, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); out = f'{HERE}/../test_models/{a}.glb'
    open(out, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(blob)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(blob), 0x004E4942) + bytes(blob)); json.dump({b: b for b in allb}, open(f'{HERE}/../maps/{a}.json', 'w'), indent=1); print(' written', round(os.path.getsize(out) / 1e6, 1), 'MB')

if __name__ == '__main__':
    for x in sys.argv[1:]: build(x)
