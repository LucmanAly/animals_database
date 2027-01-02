"""Strands: tens of thousands of small tapering blades that grow out of the coat, take its colour and lie along the growth of the hair.
Plain triangles, so they work in every program that reads glTF. They are a mesh of their own (coat_fur) and can be switched off."""
import numpy as np
from mesh import unit
from weights import step
def scatter(v, f, dens, n, seed=5):
    """n places on the skin, more where dens is high"""
    rng = np.random.default_rng(seed); t = v[f]; ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) * dens[f].mean(1); k = rng.choice(len(f), n, p=ar / ar.sum()); r = rng.random((n, 2)); m = r.sum(1) > 1; r[m] = 1 - r[m]; return k, np.c_[1 - r.sum(1), r]
def curls(k, w, v, N, f, size, width, col, W, turns=1.25, lift=.5, seed=6, seg=6, dark=.70, light=1.06):
    """wool: little ribbons that roll up in a spiral on top of the fleece. size: radius of the curl"""
    from scipy.spatial import cKDTree
    P = (v[f[k]] * w[..., None]).sum(1); near = cKDTree(P).query(P, 7)[0][:, -1]; keep = near < 2.2 * np.quantile(near, .9); k, w = k[keep], w[keep]; size, width, col = [x[keep] if np.ndim(x) and len(x) == len(keep) else x for x in (size, width, col)]  # no curl stands alone
    rng = np.random.default_rng(seed); n = len(k); F = f[k]; P = (v[F] * w[..., None]).sum(1); M = unit((N[F] * w[..., None]).sum(1)); D = unit(np.cross(M, rng.normal(size=(n, 3)))); S = np.cross(M, D); R = (size * rng.uniform(.6, 1.25, n))[:, None]; B = (width * rng.uniform(.8, 1.2, n))[:, None]; tr = (turns * rng.uniform(.7, 1.2, n) * rng.choice([-1, 1], n))[:, None]; tone = rng.normal(1, .05, n)[:, None]; li = (lift * rng.uniform(.6, 1.4, n))[:, None]; V, C, Q = [], [], []
    at = lambda u: P + (D * np.cos(2 * np.pi * tr * u) + S * np.sin(2 * np.pi * tr * u)) * R * (1 - .72 * u) + M * R * (li * np.sin(np.pi * min(1, u * .62 + .05)) - .10 * (u < .01))
    for i in range(seg + 1):
        u = i / seg; h = at(u); t = unit(at(min(1, u + .04)) - at(max(0, u - .04))); side = unit(np.cross(M, t)); s = B * (.45 + .55 * np.sin(np.pi * min(1, u * .8 + .2))) * (1 if i < seg else 0); out = unit(h - P + 1e-9); nn = unit(M + .35 * out); shade = dark + (light - dark) * min(1, .25 + u)
        for g in ((1, -1) if i < seg else (0,)): V.append(h + side * s * g); C.append(np.clip(col * shade * tone, 0, 1)); Q.append(nn + side * .3 * g)
    m = 2 * seg + 1; V = np.stack(V, 1).reshape(-1, 3); C = np.stack(C, 1).reshape(-1, 3); Q = np.stack(Q, 1).reshape(-1, 3); T = []
    for i in range(seg - 1): T += [(2 * i, 2 * i + 1, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 2)]
    T.append((2 * seg - 2, 2 * seg - 1, 2 * seg)); T = (np.array(T)[None] + np.arange(n)[:, None, None] * m).reshape(-1, 3); a, b, e = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; flip = (np.cross(b - a, e - a) * Q[T[:, 0]]).sum(1) < 0; T[flip] = T[flip][:, ::-1]; c = F[np.arange(n), w.argmax(1)]; J, X = W[0][c], W[1][c]; return V, Q, T, C, (np.repeat(J, m, 0), np.repeat(X, m, 0))
def strands(k, w, v, N, f, flow, length, width, col, W, lift=.35, curl=.12, seed=6, seg=3, dark=.62, light=1.10, clump=.0):
    """flow: way the hair lies at each point; length, width per strand; col per strand; W (joints, weights) per corner point of the skin"""
    rng = np.random.default_rng(seed); n = len(k); F = f[k]; P = (v[F] * w[..., None]).sum(1); M = unit((N[F] * w[..., None]).sum(1)); D = (flow[F] * w[..., None]).sum(1); D = unit(D - (D * M).sum(1, keepdims=True) * M + 1e-9); S = np.cross(M, D); a = rng.normal(0, .16 + clump, n)[:, None]; D = unit(D * np.cos(a) + S * np.sin(a)); S = np.cross(M, D)
    L = (length * rng.uniform(.65, 1.15, n))[:, None]; B = (width * rng.uniform(.7, 1.2, n))[:, None]; li = (lift * rng.uniform(.6, 1.4, n))[:, None]; cu = (curl * rng.normal(0, 1, n))[:, None]; tone = rng.normal(1, .07, n)[:, None]; V, C, Q, I = [], [], [], []
    for i in range(seg + 1):
        u = i / seg; h = P - M * .06 * L + L * (D * u + M * li * (u - .55 * u * u * 1.15)) + S * cu * L * u * u; shade = dark + (light - dark) * u ** .8; s = B * (1 - u) ** .7 * (1 if i else .9); nn = unit(M * (1 - .25 * u) + D * .12 * u)
        for g in ((-1, 1) if i < seg else (0,)): V.append(h + S * s * g); C.append(np.clip(col * shade * tone, 0, 1)); Q.append(nn + S * .22 * g); I.append(0)
    m = 2 * seg + 1; V = np.stack(V, 1).reshape(-1, 3); C = np.stack(C, 1).reshape(-1, 3); Q = np.stack(Q, 1).reshape(-1, 3); T = []
    for i in range(seg - 1): T += [(2 * i, 2 * i + 3, 2 * i + 1), (2 * i, 2 * i + 2, 2 * i + 3)]
    T.append((2 * seg - 2, 2 * seg, 2 * seg - 1)); T = (np.array(T)[None] + np.arange(n)[:, None, None] * m).reshape(-1, 3); c = F[np.arange(n), w.argmax(1)]; J, X = W[0][c], W[1][c]; return V, Q, T, C, (np.repeat(J, m, 0), np.repeat(X, m, 0))
