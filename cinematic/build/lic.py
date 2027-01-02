"""Draws hair into the coat picture. A noise picture is smeared along the growth of the hair, measured on the animal itself, so the grain follows neck, flank and leg."""
import numpy as np, numba as nb
@nb.njit(parallel=True, cache=True)
def smear(noise, fu, fv, ok, L):
    n = noise.shape[0]; out = np.zeros((n, n), np.float32)
    for y in nb.prange(n):
        for x in range(n):
            if not ok[y, x]: continue
            s, w = noise[y, x], 1.
            for g in (-1, 1):
                px, py = x + .5, y + .5; dx0, dy0 = fu[y, x] * g, fv[y, x] * g
                for k in range(L):
                    i, j = int(py), int(px)
                    if i < 0 or j < 0 or i >= n or j >= n or not ok[i, j]: break
                    dx, dy = fu[i, j], fv[i, j]
                    if dx * dx0 + dy * dy0 < 0: dx, dy = -dx, -dy
                    px += dx; py += dy; dx0, dy0 = dx, dy; i, j = int(py), int(px)
                    if i < 0 or j < 0 or i >= n or j >= n or not ok[i, j]: break
                    q = 1 - k / L; s += noise[i, j] * q; w += q
            out[y, x] = s / w
    return out
def direction(pos, ok, flow):
    """3D growth -> growth in the picture (unit steps of a pixel)"""
    a = np.zeros_like(pos); b = np.zeros_like(pos); a[:, 1:-1] = pos[:, 2:] - pos[:, :-2]; b[1:-1] = pos[2:] - pos[:-2]; big = np.percentile(np.linalg.norm(a[ok], axis=1), 90) * 4
    a[(np.linalg.norm(a, axis=2) > big)] = 0; b[(np.linalg.norm(b, axis=2) > big)] = 0; aa, bb, ab = (a * a).sum(2), (b * b).sum(2), (a * b).sum(2); fa, fb = (a * flow).sum(2), (b * flow).sum(2); d = aa * bb - ab * ab; d[d == 0] = 1e-20; u = (fa * bb - fb * ab) / d; v = (fb * aa - fa * ab) / d; l = np.hypot(u, v); l[l == 0] = 1; return (u / l).astype(np.float32), (v / l).astype(np.float32), np.sqrt(np.maximum(aa, 1e-12)) / 2
def hair(pos, ok, flow, L=14, seed=4):
    """grain -1..1 and its slope across the hair"""
    rng = np.random.default_rng(seed); n = pos.shape[0]; fu, fv, _ = direction(pos, ok, flow); g = smear(rng.random((n, n)).astype(np.float32), fu, fv, ok, L); c = smear(np.repeat(np.repeat(rng.random((n // 2, n // 2)), 2, 0), 2, 1).astype(np.float32), fu, fv, ok, L * 2)
    z = lambda x: np.clip((x - x[ok].mean()) / (x[ok].std() * 2.2), -1, 1) * ok; h = z(g) * .7 + z(c) * .5; gx, gy = np.zeros_like(h), np.zeros_like(h); gx[:, 1:-1] = h[:, 2:] - h[:, :-2]; gy[1:-1] = h[2:] - h[:-2]; return h, gx, gy
