"""python3 cinematic/site.py OUT_FOLDER      the viewer and the speed test as one folder to put online. Clips and maps are packed into one file per animal."""
import json, os, shutil, sys
C = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(C); W = sys.argv[1]; I = json.load(open(C + '/clips/index.json')); J = lambda p: json.load(open(f'{R}/{p}'))
def change(s, *q):
    for a, b in q: assert a in s, a[:80]; s = s.replace(a, b)
    return s
GET = r"""pack = {}, get = f => pack[f] ??= fetch(ROOT + f).then(r => r.json()), json = async f => { const q = f.match(/^(animals|cinematic\/clips)\/(\w+)\/(\w+)\.json$/), m = f.match(/^(cinematic\/)?maps\/([a-z]+?)(_rig)?\.json$/); return q ? (await get(`clips_${q[2]}.json`))[(q[1] === 'animals' ? 'old/' : 'new/') + q[3]] : m ? (await get(`map_${m[2]}.json`))[m[1] ? 'new' : 'old'] : get(f); }"""
ABOUT = '<meta name="claude:search" content="Before-and-after viewer for ten 3D animals: lion, tiger, elephant, horse, arctic fox, polar bear, zebra, sheep, cow and goat. Pick an animal, a movement, a face, a speed and a version, and turn the camera to compare the first model with the rebuilt one side by side. Includes a speed test.">'
for d in ('cinematic/models', 'test_models', 'lib/three/addons'): os.makedirs(f'{W}/{d}', exist_ok=True)
v = change(open(C + '/viewer.html').read(), ('and after</title>', 'and after</title>' + ABOUT), ('"../lib/', '"./lib/'), ("'../play.js'", "'./play.js'"), ("'./light.js'", "'./cinematic/light.js'"), ("ROOT || '../'", "ROOT || './'"), (" || location.search.includes('lite')", ''), ("'cinematic/clips/index.json'", "'index_clips.json'"), ('json = async f => (await fetch(ROOT + f)).json()', GET), ('animals_database.</p>', 'animals_database. <a href="bench.html">Speed test with several animals</a></p>')); open(W + '/index.html', 'w').write(v)
b = change(open(C + '/bench.html').read(), ('"../lib/', '"./lib/'), ("'./blend.js'", "'./cinematic/blend.js'"), ("'./light.js'", "'./cinematic/light.js'"), ("ROOT || '../'", "ROOT || './'"), ('json = async f => (await fetch(ROOT + f)).json()', GET), ('runs on.</p>', 'runs on. <a href="index.html">Back to the viewer</a></p>')); open(W + '/bench.html', 'w').write(b)
for a in I:
    d = {f'old/{x}': J(f'animals/{a}/{x}.json') for x in ('idle', 'walk', 'run', 'eat', 'sleep', 'special')}; d.update({f'new/{f[:-5]}': J(f'cinematic/clips/{a}/{f}') for f in sorted(os.listdir(f'{C}/clips/{a}'))}); json.dump(d, open(f'{W}/clips_{a}.json', 'w'), separators=(',', ':'))
    json.dump(dict(old=J(f'maps/{a}_rig.json' if a == 'elephant' else f'maps/{a}.json'), new=J(f'cinematic/maps/{a}.json')), open(f'{W}/map_{a}.json', 'w')); shutil.copy(f'{R}/test_models/{a}.glb', f'{W}/test_models/{a}.glb')
    for e in ('web', 'lite', 'game'): os.makedirs(f'{W}/cinematic/models/{e}', exist_ok=True); shutil.copy(f'{C}/models/{e}/{a}.glb', f'{W}/cinematic/models/{e}/{a}.glb')
json.dump(I, open(W + '/index_clips.json', 'w')); shutil.copy(C + '/blend.js', W + '/cinematic'); shutil.copy(C + '/light.js', W + '/cinematic'); shutil.copy(R + '/play.js', W)
for q in ('three.module.min.js', 'three.core.min.js', 'LICENSE', 'addons/loaders/GLTFLoader.js', 'addons/libs/meshopt_decoder.module.js', 'addons/utils/BufferGeometryUtils.js', 'addons/utils/SkeletonUtils.js'):
    if os.path.exists(f'{R}/lib/three/{q}'): os.makedirs(os.path.dirname(f'{W}/lib/three/{q}'), exist_ok=True); shutil.copy(f'{R}/lib/three/{q}', f'{W}/lib/three/{q}')
