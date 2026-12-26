"""Turns an animation from a .glb into a clip, and takes pictures or a film of any clip. Needs: pip install playwright (with Chromium or Chrome), and ffmpeg for films.

python3 make_clip.py clip MODEL.glb FILE.glb[#ANIMATION] MAP ANIMAL ACTION [once]
    e.g. clip test_models/fox_simple.glb starter/mesh2motion/fox/sleep.glb fox_rig fox sleep
python3 make_clip.py pictures ANIMAL ACTION TEST_MODEL OUT.jpg      8 moments of the clip in one picture
python3 make_clip.py film ANIMAL ACTION TEST_MODEL OUT.mp4 [SECONDS]
Afterwards add or change the place in catalog.json by hand."""
import base64, http.server, json, os, subprocess, sys, tempfile, threading, functools
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.abspath(__file__))
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
def main(a):
    if len(a) < 5: sys.exit(__doc__)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=R)); threading.Thread(target=srv.serve_forever, daemon=True).start(); url = f'http://127.0.0.1:{srv.server_port}/'
    with sync_playwright() as p:
        o = dict(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'])
        try: b = p.chromium.launch(**o)
        except Exception: b = p.chromium.launch(channel='chrome', **o)
        g = b.new_page(viewport=dict(width=960, height=640)); g.on('pageerror', lambda e: print('ERROR', e))
        g.goto(url + ('convert.html' if a[0] == 'clip' else 'view.html')); g.wait_for_function("document.title=='ready'", timeout=60000)
        if a[0] == 'clip':
            f, _, n = a[2].partition('#'); c = g.evaluate('o=>convert(o)', dict(model=a[1], file=f, name=n, map=a[3], animal=a[4], action=a[5], loop='once' not in a[6:]))
            d = f'{R}/animals/{a[4]}'; os.makedirs(d, exist_ok=True); json.dump(c, open(f'{d}/{a[5]}.json', 'w'), separators=(',', ':')); print(f'animals/{a[4]}/{a[5]}.json', c['seconds'], 's,', len(c['bones']), 'bones', '+ move' if 'move' in c else ''); return
        sec = g.evaluate('([a,b,c])=>show(a,b,c)', a[1:4])
        if not sec: sys.exit('This movement is missing or held')
        g.evaluate("()=>{document.getElementById('bar').style.display='none'}"); film = a[0] == 'film'; T = float(a[5]) if len(a) > 5 else max(3, sec); n = int(T * 24) if film else 8
        with tempfile.TemporaryDirectory() as t:
            for i in range(n): open(f'{t}/{i:04d}.jpg', 'wb').write(base64.b64decode(g.evaluate("t=>{at(t);return document.getElementById('c').toDataURL('image/jpeg',.92)}", i / 24 if film else sec * i / 8).split(',')[1]))
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '24', '-i', f'{t}/%04d.jpg'] + (['-pix_fmt', 'yuv420p', '-movflags', '+faststart'] if film else ['-vf', 'scale=480:-1,tile=4x2', '-frames:v', '1']) + [a[4]], check=True)
        print(a[4])
main(sys.argv[1:])
