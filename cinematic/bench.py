"""python3 cinematic/bench.py [OUT.json]      bench.html without a screen. The browser draws in SOFTWARE on the processor here: the milliseconds only compare the editions with each other, they say nothing about a phone or a graphics card."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from shoot import Studio
with Studio() as s:
    s.g.set_default_timeout(900000); s.g.goto(f'http://127.0.0.1:{s.srv.server_port}/cinematic/bench.html'); s.g.wait_for_selector('body[data-ready]'); chip = s.g.evaluate('chip'); out = []
    for ed in ('web', 'lite', 'game'):
        for n in (1, 5, 10): q = s.g.evaluate('a=>test(...a)', [ed, n, 12]); q.pop('fps'); out.append({k: round(v, 2) if isinstance(v, float) else v for k, v in q.items()}); print(out[-1], flush=True)
    s.g.screenshot(path='/tmp/bench.png'); json.dump(dict(graphics=chip, size='1280x720, one shadow 1024', note='software rendering on two processor cores; not a real device', runs=out), open(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)) + '/report_bench.json', 'w'), indent=1); print(chip)
