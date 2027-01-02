"""Skin weights that cannot tear. The inside of the body is filled with small cubes and every bone is a heat source in it:
the weight of a bone is the temperature it causes. Neighbouring points always get nearly the same weights, so skin stretches instead of ripping."""
import numpy as np, scipy.sparse as sp
from scipy.ndimage import binary_closing, binary_fill_holes, map_coordinates, gaussian_filter, distance_transform_edt
from scipy.sparse.linalg import cg, LinearOperator
step = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
def solid(v, f, h, pad=4, close=1):
    """voxels inside the skin -> grid, origin"""
    lo = v.min(0) - pad * h; dim = np.ceil((v.max(0) - lo) / h).astype(int) + pad; t = v[f]; ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1); rng = np.random.default_rng(0)
    k = np.maximum(1, (ar / h / h * 3).astype(int) + 1); i = np.repeat(np.arange(len(f)), k); r = rng.random((len(i), 2)); m = r.sum(1) > 1; r[m] = 1 - r[m]; P = t[i, 0] + r[:, :1] * (t[i, 1] - t[i, 0]) + r[:, 1:] * (t[i, 2] - t[i, 0])
    G = np.zeros(dim, bool); G[tuple(((np.vstack([P, v]) - lo) / h).astype(int).T)] = 1; G = binary_closing(G, iterations=close) | G; G = binary_fill_holes(G)
    for ax in range(3): G |= np.moveaxis(np.stack([binary_fill_holes(s) for s in np.moveaxis(G, ax, 0)]), 0, ax) if ax != 1 else False
    return G, lo
def dist(P, a, b): q = b - a; u = np.clip((P - a) @ q / max(q @ q, 1e-12), 0, 1); return np.linalg.norm(P - a - u[:, None] * q, axis=1)
def heat(v, f, segs, high, res=120, soft=1., only={}):
    """segs: bone -> [(start, end, radius), ...]: radius is how thick the body part is there. only: bone -> function(points) 0..1 where it may pull. -> weights (points x bones)"""
    h = high / res; G, lo = solid(v, f, h); ids = -np.ones(G.shape, int); c = np.argwhere(G); ids[tuple(c.T)] = np.arange(len(c)); P = (c + .5) * h + lo; n = len(c); names = list(segs)
    D = np.stack([np.min([dist(P, np.asarray(a, float), np.asarray(b, float)) / r for a, b, r in segs[k]], 0) for k in names], 1)
    for k, g in only.items(): D[:, names.index(k)] += 50 * (1 - g(P))
    near = D.argmin(1); d = np.maximum(D.min(1), .15); R, C = [], []
    for o in ((1, 0, 0), (0, 1, 0), (0, 0, 1)): m = ids[tuple((c + o).T)]; g = m >= 0; R.append(np.where(g)[0]); C.append(m[g])
    R, C = np.concatenate(R), np.concatenate(C); A = sp.coo_matrix((np.ones(len(R)), (R, C)), shape=(n, n)).tocsr(); A = A + A.T; size = np.array([min(r for _, _, r in segs[k]) for k in names])[near]
    sink = (h / size) ** 2 / (soft * d * d); K = (sp.diags(np.asarray(A.sum(1)).ravel() + sink) - A).tocsr(); inv = 1 / K.diagonal(); M = LinearOperator((n, n), lambda x: inv * x.ravel()); W = np.zeros((n, len(names)), np.float32)
    for j in range(len(names)):
        b = sink * (near == j); W[:, j] = cg(K, b, x0=(near == j).astype(float), rtol=1e-4, maxiter=300, M=M)[0]
    W = np.maximum(W, 0); V = np.zeros(G.shape, np.float32); S = gaussian_filter(G.astype(np.float32), .8); q = ((v - lo) / h - .5).T; out = np.zeros((len(v), len(names)))
    for j in range(len(names)): V[:] = 0; V[tuple(c.T)] = W[:, j]; out[:, j] = map_coordinates(gaussian_filter(V, .8) / np.maximum(S, 1e-4) * (S > 1e-3), q, order=1)
    print(f'  heat: {n} cubes, {len(names)} bones'); return out / np.maximum(out.sum(1, keepdims=True), 1e-9)
def weld(v, tol=1e-5): u, inv = np.unique(np.round(v / tol).astype(np.int64), axis=0, return_inverse=True); return len(u), inv.ravel()
def spread(v, f, w, n, mask=None):
    k, inv = weld(v); e = inv[np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])]; M = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(k, k)).tocsr(); M.data[:] = 1; M = sp.diags(1 / np.maximum(np.asarray(M.sum(1)).ravel(), 1)) @ M; x = np.zeros((k, w.shape[1])); x[inv] = w
    for _ in range(n): x = .5 * x + .5 * (M @ x)
    r = x[inv]; return r if mask is None else w + (r - w) * mask[:, None]
def top4(W): o = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, o, 1); return o, w / w.sum(1, keepdims=True)
