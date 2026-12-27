"""Makes the film of a group: every animal with its name, its movements and its sounds. Needs playwright (Chromium) and ffmpeg.
python3 make_film.py GROUP OUT.mp4            the whole film
python3 make_film.py GROUP OUT.jpg            one picture of every movement, to look at first
Add a line to SHOW for each new animal."""
import base64, functools, http.server, json, os, subprocess, sys, tempfile, threading
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(R + '/catalog.json')); FPS = 24
# model, food on the ground and how far ahead it lies, the movement that the call belongs to, a note on the screen
SHOW = dict(lion=('lion', 'meat', 1.05, 'special', ''), tiger=('tiger', 'meat', 1.05, 'idle', ''), elephant=('elephant', '', 0, 'special', ''), horse=('horse', 'grass', .62, 'special', ''), fox=('fox', 'berries', 1.2, 'idle', ''))
SHOW.update(cow=('cow','grass',.79,'special',''), sheep=('sheep','grass',.59,'idle',''), goat=('goat','leaves',.71,'idle',''), zebra=('zebra','grass',.52,'special',''), bear=('bear','fish',.97,'idle',''))
SHOW.update(giraffe=('giraffe','branch',.57,'idle',''),hippo=('hippo','rushes',.95,'special',''),camel=('camel','bush',1.04,'idle',''),monkey=('monkey','figs',.62,'special',''),fennec=('fennec','dates',.99,'idle',''))
SHOW.update(hen=('hen','seeds',.664,'special',''),eagle=('eagle','fish',.738,'special',''),owl=('owl','beetle',.523,'idle',''),parrot=('parrot','papaya',.739,'special',''),penguin=('penguin','fish',.747,'idle',''))
SECONDS = dict(idle=5.0, walk=3.0, run=2.6, eat=4.0, sleep=2.6, special=4.6); NAMES = dict(idle='Standing', walk='Walking', run='Running', eat='Eating', sleep='Sleeping')
def close(t): u = min(1, max(0, (t - 2.4) / 1.2)); return 1 - u * u * (3 - 2 * u)  # begins at the face, then shows the whole animal
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
def one(a, url, folder, stills):
    model, food, ahead, call, note = SHOW[a['id']]; cues = []; k = 0; at = 0.
    with sync_playwright() as p:
        o = dict(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'])
        try: b = p.chromium.launch(**o)
        except Exception: b = p.chromium.launch(executable_path=os.environ.get('CHROME', '/opt/pw-browsers/chromium'), **o)
        g = b.new_page(viewport=dict(width=1280, height=720)); g.on('pageerror', lambda e: print('ERROR', e)); g.goto(url + 'film.html'); g.wait_for_function("document.title=='ready'"); g.evaluate('a=>load(...a)', [model, a['habitat']])
        for act, m in a['motions'].items():
            if m['status'] not in ('draft', 'ready'): continue
            long = g.evaluate('f=>clip(f)', m['file']); T = min(SECONDS[act], long) if act == 'special' else SECONDS[act]
            if act == 'eat' and food: g.evaluate('a=>food(...a)', [food, ahead])
            S = [(kind, a['sounds'][kind]) for kind in (['call'] if act == call else []) + (['move'] if act in ('walk', 'run') else ['eat'] if act == 'eat' else ['baby'] if a['group']==4 and act in ('special','idle') and act!=call else []) if a['sounds'][kind]['status'] in ('draft', 'ready')]
            for kind, s in S: cues.append((at + (.9 if act == 'special' else .3 if kind == 'call' else 0), s['file'], T, kind))
            says = '' if not S else {'call': 'call'}.get(S[0][0], S[0][1].get('what', '')); start = 2. if act == 'eat' and a['id'] == 'elephant' else 0
            for i in (([12] if act == 'idle' else [int(T * FPS * .45)]) if stills else range(round(T * FPS))):
                e = i / FPS; g.evaluate('a=>shot(...a)', [e + (start + 2.5 if start else 0), a['name'], NAMES.get(act, m.get('what', '').capitalize()), says, note, min(1, e / .25 + .15) if act == 'idle' else 1, 1.3 if (a['id'], act) in [('horse','special'),('goat','special')] else 1, close(e) if act == 'idle' else 0])  # the rearing horse needs more room
                open(f'{folder}/{a["id"]}_{k:05d}.jpg', 'wb').write(base64.b64decode(g.evaluate('pic()').split(',')[1])); k += 1
            at += round(T * FPS) / FPS
    print(a['id'], k, 'pictures', flush=True); return a['id'], k, at, cues
def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    out = sys.argv[2]; stills = out.endswith('.jpg'); A = [a for a in D['animals'] if a['group'] == int(sys.argv[1])]
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=R)); threading.Thread(target=srv.serve_forever, daemon=True).start(); url = f'http://127.0.0.1:{srv.server_port}/'
    with tempfile.TemporaryDirectory() as t:
        with ThreadPoolExecutor(3) as ex: res = list(ex.map(lambda a: one(a, url, t, stills), A))
        n = 0; at = 0.; ins, fl = [], []
        for id, k, sec, cues in res:
            for i in range(k): os.rename(f'{t}/{id}_{i:05d}.jpg', f'{t}/{n:05d}.jpg'); n += 1
            for c, f, T, kind in cues:
                j = len(fl) + 1; ins += ['-i', f'{R}/{f}']; cut = '' if kind == 'call' else f'atrim=0:{T},afade=t=out:st={T - .3:.2f}:d=0.3,'; fl.append(f'[{j}:a]aformat=channel_layouts=mono:sample_rates=44100,{cut}adelay={int((at + c) * 1000)}[s{j}]')
            at += sec
        if stills: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{t}/%05d.jpg', '-vf', f'scale=640:-1,tile=6x{len(A)}', '-frames:v', '1', out], check=True)
        else: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', f'{t}/%05d.jpg', *ins, '-filter_complex', ';'.join(fl) + ';' + ''.join(f'[s{i + 1}]' for i in range(len(fl))) + f'amix=inputs={len(fl)}:normalize=0,apad[a]', '-map', '0:v', '-map', '[a]', '-t', f'{at:.3f}', '-c:v', 'libx264', '-crf', '20', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', out], check=True)
    print(out, round(at, 1), 'seconds')
main()

