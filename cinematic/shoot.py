"""Pictures from the studio. Import Studio, or: python3 cinematic/shoot.py MODEL CLIP OUT.jpg [views] [n]"""
import base64, functools, http.server, json, os, sys, threading
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
    def end_headers(s): s.send_header('Cache-Control', 'no-store'); super().end_headers()
MAP = lambda a, v: f'maps/{a}_rig.json' if a == 'elephant' and v == 'old' else f'maps/{a}.json' if v == 'old' else f'cinematic/maps/{a}.json'
MODEL = lambda a, v: f'test_models/{a}.glb' if v == 'old' else f'cinematic/models/{a}.glb'
CLIP = lambda a, c, v: f'animals/{a}/{c}.json' if v == 'old' else f'cinematic/clips/{a}/{c}.json'
class Studio:
    def __enter__(s):
        s.srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=R)); threading.Thread(target=s.srv.serve_forever, daemon=True).start(); s.p = sync_playwright().start()
        o = dict(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'])
        try: s.b = s.p.chromium.launch(**o)
        except Exception: s.b = s.p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), **o)
        s.g = s.b.new_page(); s.g.on('pageerror', lambda e: print('PAGE ERROR', e)); s.g.on('console', lambda m: print('console', m.text) if m.type == 'error' else None)
        s.g.goto(f'http://127.0.0.1:{s.srv.server_port}/cinematic/studio.html'); s.g.wait_for_function("document.title=='ready'"); s.have = {}; s.clips = {}; return s
    def __exit__(s, *a): s.b.close(); s.p.stop(); s.srv.shutdown()
    def load(s, a, v='old'):
        k = a + ':' + v
        if k not in s.have: s.have[k] = s.g.evaluate('a=>load(...a)', [k, MODEL(a, v), MAP(a, v)])
        return k
    def clip(s, a, c, v='old'):
        k = f'{a}:{c}:{v}'
        if k not in s.clips: s.clips[k] = s.g.evaluate('a=>clip(...a)', [k, CLIP(a, c, v)])
        return k
    def draw(s, cells, path, W=480, H=340, cols=4, q=.9):
        s.g.evaluate('a=>draw(...a)', [cells, W, H, cols]); d = s.g.evaluate('q=>pic("image/jpeg",q)', q); b = base64.b64decode(d.split(',')[1])
        if path: open(path, 'wb').write(b)
        return b
    def strip(s, a, c, path, v='old', views=('side',), n=8, W=480, H=340, cols=None, **kw):
        m, k = s.load(a, v), s.clip(a, c, v); T = s.clips[k]; loop = T['loop']; cells = [dict(model=m, clip=k, t=T['seconds'] * i / (n if loop else n - 1), view=w, label=f'{c} {i}/{n} {w}', **kw) for w in views for i in range(n)]
        return s.draw(cells, path, W, H, cols or n // (2 if len(views) == 1 and n >= 8 else 1))
if __name__ == '__main__':
    with Studio() as s: s.strip(sys.argv[1], sys.argv[2], sys.argv[3], *(sys.argv[4:5] or ['old']), views=(sys.argv[5] if len(sys.argv) > 5 else 'side').split(','), n=int((sys.argv[6:7] or [8])[0]))
