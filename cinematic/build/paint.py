"""Pictures: for every pixel of the coat, where on the animal it lies; with that the coat is regraded and gets a shine map."""
import io
import numpy as np, numba as nb
from PIL import Image
from scipy.ndimage import gaussian_filter, distance_transform_edt, map_coordinates
from weights import solid, step
@nb.njit(cache=True)
def _raster(uv, v, f, n, out, hit):
    for k in range(len(f)):
        a, b, c = f[k]; x0, y0 = uv[a] * n - .5; x1, y1 = uv[b] * n - .5; x2, y2 = uv[c] * n - .5; d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(d) < 1e-12: continue
        for y in range(max(0, int(min(y0, y1, y2)) - 1), min(n - 1, int(max(y0, y1, y2)) + 2) + 1):
            for x in range(max(0, int(min(x0, x1, x2)) - 1), min(n - 1, int(max(x0, x1, x2)) + 2) + 1):
                p = ((y1 - y2) * (x - x2) + (x2 - x1) * (y - y2)) / d; q = ((y2 - y0) * (x - x2) + (x0 - x2) * (y - y2)) / d; r = 1 - p - q; e = .12
                if p >= -e and q >= -e and r >= -e:
                    if hit[y, x] == 1 and min(p, q, r) < 0: continue
                    hit[y, x] = 1
                    for i in range(v.shape[1]): out[y, x, i] = p * v[a, i] + q * v[b, i] + r * v[c, i]
def raster(uv, v, f, n, out, hit):
    """paints every triangle; triangles smaller than a pixel still get the pixels under their middle and their corners, else they would take the colour of whatever lies next to them"""
    _raster(uv, v, f, n, out, hit)
    if hit.any() and hit.max() > 0:
        for w in ((1 / 3, 1 / 3, 1 / 3), (.9, .05, .05), (.05, .9, .05), (.05, .05, .9)):
            c = sum(uv[f[:, k]] * w[k] for k in range(3)); X = np.clip((c[:, 0] * n).astype(int), 0, n - 1); Y = np.clip((c[:, 1] * n).astype(int), 0, n - 1); k = np.where((hit[Y, X] == 0) & (np.ptp(uv[f][..., 0], axis=1) < .5) & (np.ptp(uv[f][..., 1], axis=1) < .5))[0]
            out[Y[k], X[k]] = sum(v[f[k, q]] * w[q] for q in range(3)); hit[Y[k], X[k]] = 2
def where(uv, v, f, n=2048): o = np.zeros((n, n, v.shape[1]), np.float32); h = np.zeros((n, n), np.uint8); raster(uv % 1.0, v.astype(np.float64), f, n, o, h); return o, h > 0
def grow(im, h): i = distance_transform_edt(~h, return_distances=False, return_indices=True); return im[tuple(i)]
def load(b): return np.asarray(Image.open(io.BytesIO(b)).convert('RGB'), np.float32) / 255
def save(x, q=90, n=None): i = Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)); i = i.resize((n, n), Image.LANCZOS) if n else i; b = io.BytesIO(); i.save(b, 'JPEG', quality=q, subsampling=0 if q > 91 else 2); return b.getvalue()
def sample(im, uv): n = im.shape[0]; X = np.clip((uv[:, 0] % 1 * n).astype(int), 0, n - 1); Y = np.clip((uv[:, 1] % 1 * n).astype(int), 0, n - 1); return im[Y, X]
def hsv_shift(c, sat=1., val=1., hue=0.): g = (c * [.3, .59, .11]).sum(-1, keepdims=True); x = (g + (c - g) * sat) * val; return np.clip(x + np.array([-hue, hue * .5, hue * .2]) * (c.max(-1, keepdims=True) - c.min(-1, keepdims=True)), 0, 1)
def calm(v, f, mask, h, sigma, back=0.):
    """lays flakes and splinters of a sculpt flat on the body below them. -> points, soft normals"""
    G, lo = solid(v, f, h, pad=8); D = gaussian_filter(G.astype(np.float32), sigma / h); g = np.stack(np.gradient(D), -1); p = v.copy(); at = lambda A, p: map_coordinates(A, ((p - lo) / h - .5).T, order=1, mode='nearest')
    for _ in range(40):
        s = at(D, p) - .5; n = np.stack([at(g[..., i], p) for i in range(3)], 1); l = np.linalg.norm(n, axis=1, keepdims=True); m = np.clip(-s[:, None] * n / np.maximum(l * l, 1e-7), -1.5, 1.5) * (l > 1e-4) * h * .6; p += m
    n = np.stack([at(g[..., i], p) for i in range(3)], 1); n = -n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); return v + (p - v) * mask[:, None] - n * back * mask[:, None], n
