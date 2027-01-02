"""python3 cinematic/compare.py ANIMAL FILE_A FILE_B [OUT.png]      the same pictures of two model files: how much do they differ? Paths from the repo's top folder. Writes the worst pair side by side with the difference x8."""
import io, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from shoot import Studio
from scipy.ndimage import uniform_filter as uf
CLOSE = dict(lion=(.5, [0, -.04, .2], .52), tiger=(.5, [0, -.04, .2], .5), elephant=(1.0, [0, -.08, .15], .85), horse=(.75, [0, -.08, .18], .56), fox=(.5, [0, -.01, .12], .6), bear=(.55, [0, -.06, .25], .55), zebra=(.85, [0, -.14, .16], .5), sheep=(.7, [0, -.02, .12], .48), cow=(.75, [0, -.08, .2], .52), goat=(.75, [0, .0, .10], .52))
def ssim(a, b):
    a, b = [x.astype(float).mean(2) for x in (a, b)]; m, n = uf(a, 7), uf(b, 7); va, vb, c = uf(a * a, 7) - m * m, uf(b * b, 7) - n * n, uf(a * b, 7) - m * n; return ((2 * m * n + 6.5) * (2 * c + 58.5) / ((m * m + n * n + 6.5) * (va + vb + 58.5))).mean()
def compare(s, a, A, B, out=None, W=1280, H=720):
    az, off, z = CLOSE[a]; res = []; E = lambda c: s.clip(a, c, 'new')
    shots = [('whole, walk', dict(clip=E('walk'), t=.4, view='side', zoom=.8)), ('whole, run', dict(clip=E('run'), t=.2, view='tq', zoom=.8)), ('whole, special', dict(clip=E('special'), t=1.5, view='tq', zoom=.9)), ('face', dict(clip=E('idle'), t=.3, view='face', az=az, off=off, zoom=z)), ('face, angry', dict(clip=E('face_angry'), t=1, view='face', az=az, off=off, zoom=z)), ('close: eye', dict(clip=E('idle'), t=.3, view='face', on='eye_l', az=az + .1, off=[0, 0, 0], zoom=.2)), ('close: flank', dict(clip=E('idle'), t=.3, view='side', zoom=.22, cy=.62))]
    for k, f in (('A', A), ('B', B)): s.g.evaluate('k=>{const m=M[k]; if(m){m.m.removeFromParent(); m.m.traverse(o=>{o.geometry?.dispose(); o.material?.map?.dispose(); o.material?.normalMap?.dispose()}); delete M[k]}}', k); s.g.evaluate('a=>load(...a)', [k, f, f'cinematic/maps/{a}.json'])
    for name, c in shots:
        x, y = [np.array(Image.open(io.BytesIO(s.draw([dict(model=k, **c)], None, W, H, 1, 1.))).convert('RGB')) for k in 'AB']; d = np.abs(x.astype(int) - y); res.append((ssim(x, y), 10 * np.log10(65025 / max(1e-6, (d ** 2.).mean())), name, x, y, d)); print(f'  {name:16s} ssim {res[-1][0]:.4f}  psnr {res[-1][1]:.1f} dB')
    if out: w = min(res[:]); i = [Image.fromarray(q.astype(np.uint8)) for q in (w[3], w[4], np.clip(w[5] * 8, 0, 255))]; o = Image.new('RGB', (W * 3, H)); [o.paste(q, (j * W, 0)) for j, q in enumerate(i)]; o.save(out)
    return res
if __name__ == '__main__':
    with Studio() as s: compare(s, *sys.argv[1:5])
