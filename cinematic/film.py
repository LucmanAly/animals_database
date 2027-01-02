"""python3 cinematic/film.py OUT.mp4 [ANIMAL ...]      the before-and-after film: same light, lens, scale and playback speed on both sides. Needs playwright and ffmpeg."""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageFont
import io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from shoot import Studio, R
FPS = 24; W, H = 1280, 720; NAME = dict(lion='Lion', tiger='Tiger', elephant='Elephant', horse='Horse', fox='Arctic fox', bear='Polar bear', zebra='Zebra', sheep='Sheep', cow='Cow', goat='Goat'); SPECIAL = dict(lion='roar', tiger='stretch and yawn', elephant='trunk lift', horse='rears up and calls', fox='play bow', bear='rises on its hind legs', zebra='kicks out', sheep='bleats', cow='moos', goat='tilts its head')
NEW = dict(lion=[('jump', 2.1, 'Leap'), ('groom', 2.2, 'Licks a paw'), ('sit_down', 1.7, 'Sits down')], tiger=[('stalk', 2.6, 'Stalks'), ('jump', 2.1, 'Leap'), ('chuff', 2.6, 'Friendly chuff')], elephant=[('trumpet', 3., 'Trumpets'), ('dust', 4., 'Dust bath'), ('greet', 2.8, 'Greets')], horse=[('trot', 2., 'Trot'), ('canter', 2., 'Canter'), ('jump', 2.1, 'Jump'), ('toss', 2., 'Tosses its mane')], fox=[('pounce', 2.5, 'Mousing dive'), ('dig', 1.8, 'Digs'), ('howl', 3., 'Calls')], bear=[('swim', 3., 'Swims'), ('smash', 3.2, 'Breaks the ice'), ('play', 4., 'Plays'), ('roar', 3., 'Roars')], zebra=[('trot', 1.8, 'Trot'), ('rear', 3.6, 'Rears'), ('swish', 2.5, 'Drives off flies'), ('bark', 2.5, 'Calls')], sheep=[('follow', 2.6, 'Walks with the flock'), ('hop', 2.4, 'Playful leaps'), ('head_shake', 1.7, 'Shakes its head'), ('lie_down', 3.1, 'Lies down')], cow=[('chew', 3., 'Chews the cud'), ('nose_lick', 2.3, 'Licks its nose'), ('lick', 3.6, 'Licks its flank'), ('lie_down', 4.8, 'Lies down'), ('get_up', 4.6, 'Gets up')], goat=[('climb', 2.9, 'Climbs a steep slope'), ('perch', 5., 'Steps onto a rock'), ('jump', 2., 'Jump'), ('balance', 2.6, 'Balances'), ('browse', 2.6, 'Browses leaves')])
HI = ('jump', 'pounce', 'dust', 'trumpet', 'rear', 'smash', 'browse', 'perch', 'hop', 'climb'); FACES = ('happy', 'surprised', 'sad', 'angry', 'sleepy'); CLOSE = dict(lion=(.5, [0, -.04, .2], .52), tiger=(.5, [0, -.04, .2], .5), elephant=(1.0, [0, -.08, .15], .85), horse=(.75, [0, -.08, .18], .56), fox=(.5, [0, -.01, .12], .6), bear=(.55, [0, -.06, .25], .55), zebra=(.85, [0, -.14, .16], .5), sheep=(.7, [0, -.02, .12], .48), cow=(.75, [0, -.08, .2], .52), goat=(.75, [0, .0, .10], .52))
def font(n, b=False):
    for p in (('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if b else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'), '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'):
        if os.path.exists(p): return ImageFont.truetype(p, n)
    return ImageFont.load_default(n)
def one(q):
    a, folder = q; F1, F2, F3 = font(34, True), font(24), font(19, True); k = 0; cues = []
    with Studio() as s:
        o, n = s.load(a, 'old'), s.load(a, 'new'); az, off, z = CLOSE[a]; zz = dict(horse=.95, zebra=.95, goat=1.).get(a, .80); tall = ('horse', 'elephant', 'bear', 'zebra')
        def put(cells, w, h, text, split):
            nonlocal k
            im = Image.open(io.BytesIO(s.draw(cells, None, w, h, len(cells), .93))); f = Image.new('RGB', (W, H), '#17302b'); f.paste(im, (0, H - h)); d = ImageDraw.Draw(f); d.text((24, 16), NAME[a], font=F1, fill='#fff'); d.text((24 + d.textlength(NAME[a], font=F1) + 22, 25), text, font=F2, fill='#b9d8cd')
            if split: d.rectangle((W // 2 - 1, H - h, W // 2 + 1, H), fill='#17302b'); [(d.rounded_rectangle((x, H - h + 12, x + 18 + d.textlength(t, font=F3), H - h + 44), 7, fill='#ffffff'), d.text((x + 9, H - h + 17), t, font=F3, fill='#17302b')) for x, t in ((12, 'Before'), (W // 2 + 12, 'After'))]
            f.save(f'{folder}/{a}_{k:05d}.jpg', quality=92); k += 1
        hh = 650
        def pair(c, sec, text, view, speed=1., **kw):
            ko, kn = s.clip(a, c, 'old'), s.clip(a, c, 'new')
            for i in range(round(sec * FPS)): t = i / FPS * speed; put([dict(model=m, clip=q, t=t, view=view, zoom=zz * 1.0, **kw) for m, q in ((o, ko), (n, kn))], W // 2, hh, text, True)
        ko, kn = s.clip(a, 'idle', 'old'), s.clip(a, 'idle', 'new')
        for i in range(int(3.6 * FPS)): put([dict(model=m, clip=q, t=i / FPS, view='face', az=az, zoom=z, off=off) for m, q in ((o, ko), (n, kn))], W // 2, hh, 'The face', True)
        pair('walk', 4., 'Walk, normal speed', 'side'); pair('walk', 3., 'Walk, quarter speed, from the front', 'front', .25); pair('run', 2.6, 'Run, normal speed', 'side'); pair('run', 3.2, 'Run, quarter speed', 'tq', .25)
        cues.append((k / FPS + .9, f'{R}/animals/{a}/call.mp3')); sp = s.clips[s.clip(a, 'special', 'new')]['seconds']; pair('special', min(sp, 5.), f'Special: {SPECIAL[a]}', 'tq', cy=.56 if a in tall else .47) if a not in tall else [put([dict(model=m, clip=q, t=i / FPS, view='tq', zoom=zz * 1.3, cy=.62) for m, q in ((o, s.clip(a, 'special', 'old')), (n, s.clip(a, 'special', 'new')))], W // 2, hh, f'Special: {SPECIAL[a]}', True) for i in range(int(min(sp, 5.) * FPS))]
        for c, sec, text in NEW[a]: q = s.clip(a, c, 'new'); [put([dict(model=n, clip=q, t=i / FPS, view='side' if c in ('trot', 'canter', 'stalk', 'jump', 'pounce', 'follow', 'swim', 'climb', 'perch', 'lie_down', 'get_up') else 'tq', zoom=.95 if c in HI else .72, cy=.6 if c in HI else .47)], W, hh, 'New: ' + text, False) for i in range(round(sec * FPS))]
        for e in FACES: q = s.clip(a, 'face_' + e, 'new'); [put([dict(model=n, clip=q, t=i / FPS, view='face', az=az + .1, zoom=z * .78, off=off)], W, hh, 'Face: ' + e, False) for i in range(int(1.1 * FPS))]
    return a, k, cues
if __name__ == '__main__':
    A = sys.argv[2:] or list(NAME)
    with tempfile.TemporaryDirectory() as t:
        with ProcessPoolExecutor(2) as ex: res = list(ex.map(one, [(a, t) for a in A]))
        n = 0; ins, fl = [], []
        for a, k, cues in res:
            at = n / FPS
            for i in range(k): os.rename(f'{t}/{a}_{i:05d}.jpg', f'{t}/{n:06d}.jpg'); n += 1
            for c, f in cues: j = len(fl) + 1; ins += ['-i', f]; fl.append(f'[{j}:a]aformat=channel_layouts=mono:sample_rates=44100,adelay={int((at + c) * 1000)}[s{j}]')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', f'{t}/%06d.jpg', *ins, '-filter_complex', ';'.join(fl) + ';' + ''.join(f'[s{i + 1}]' for i in range(len(fl))) + f'amix=inputs={len(fl)}:normalize=0,apad[a]', '-map', '0:v', '-map', '[a]', '-t', f'{n / FPS:.3f}', '-c:v', 'libx264', '-crf', '21', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', sys.argv[1]], check=True); print(sys.argv[1], round(n / FPS, 1), 's')
