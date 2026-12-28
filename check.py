"""python3 check.py            faults, and how much is filled in each group
python3 check.py --credits  also writes CREDITS.md from the catalog"""
import json, os, sys
R = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(R + '/catalog.json')); bad = []; G = {}
for a in D['animals']:
    g = G.setdefault(a['group'], dict(ids=[], full=0, ready=0, draft=0, held=0, quiet=0)); g['ids'].append(a['id'])
    for kind in ('motions', 'sounds'):
        for name, x in a[kind].items():
            w = f"{a['id']} {name} ({kind})"; g['full'] += 1; s = x['status']
            if s == 'missing': g['quiet'] += 'note' in x; continue
            if s not in ('ready', 'draft', 'held'): bad.append(w + ': unknown status'); continue
            g[s] += 1; p = os.path.join(R, x.get('file', '?'))
            if s == 'held':
                if os.path.exists(p): bad.append(w + ': held, but the file is here')
                continue
            for k in ('file', 'license', 'url', 'public_ok'):
                if k not in x: bad.append(f'{w}: no {k}')
            if not x.get('public_ok'): bad.append(w + ': not cleared for public use, must be held')
            if not os.path.isfile(p): bad.append(w + ': file not found'); continue
            if kind == 'motions':
                c = json.load(open(p)); tracks = dict(c['bones'], **({'move': c['move']} if 'move' in c else {}))
                for b, k in tracks.items():
                    if any(len(q) != 4 for q in k) or any(k[i][0] >= k[i + 1][0] for i in range(len(k) - 1)): bad.append(f'{w}: {b} keys')
                    if any(abs(v) > 3.2 for q in k for v in q[1:]): bad.append(f'{w}: {b} turns or moves too far')
                    if c['loop'] and any(abs(k[0][i] - k[-1][i]) > .02 for i in (1, 2, 3)): bad.append(f'{w}: {b} jumps where the loop closes')
# Standalone animated models have their own catalogs and never count toward animal groups.
for collection in D.get('character_collections', []):
    path = os.path.join(R, collection['file'])
    if not collection.get('public_ok') or not collection.get('license'):
        bad.append(f"{collection['id']}: missing clearance or licence")
    if not os.path.isfile(path):
        bad.append(f"{path}: catalog not found")
        continue
    with open(path) as f:
        catalog = json.load(f)
    files = [catalog['preview']]
    for family in catalog['families']:
        for model in family['models']:
            if not model.get('public_ok'):
                bad.append(f"{model['id']}: not cleared for public use")
            files.extend([model['glb'], model['usdz']])
    for filename in files:
        if not os.path.isfile(os.path.join(os.path.dirname(path), filename)):
            bad.append(f"{collection['id']}: {filename} not found")
print('\n'.join(bad) or 'No faults.')
for n, g in sorted(G.items()): print(f"group {n}: {g['ready']} ready, {g['draft']} draft, {g['held']} held, {g['quiet']} empty with a reason, of {g['full']}   {' '.join(g['ids'])}")
print('all:', sum(g['ready'] for g in G.values()), 'ready of', sum(g['full'] for g in G.values()))
if '--credits' in sys.argv:
    L = ['# Credits', '', 'Made by check.py from catalog.json. Keep these with any public copy, video or game that uses the files.', '', '- Animals lion, tiger, horse and arctic fox (`test_models/lion.glb`, `tiger.glb`, `horse.glb`, `fox.glb`): Grab3D, CC0 1.0, https://grab3d.com . The still models (lion, tiger, Arabian horse, arctic wolf) are AI-assisted: made with the image-to-3D tool Meshy and cleaned in Blender by Grab3D. Straightened, given bones, mouth and eyelids here; the arctic fox was shaped here from the wolf. Shops that ask about AI content (for example Steam) want to know this', '- Test animals fox_simple, dog, horse_simple, eagle, snake, and the movements in `starter/mesh2motion`: Mesh2Motion, CC0, https://github.com/Mesh2Motion/mesh2motion-app', '- Test animal elephant: AnimalAnimator.com, CC BY 4.0, https://github.com/animalanimator/african-elephant-rig-blender', '']
    for a in D['animals']:
        for kind in ('motions', 'sounds'):
            for name, x in a[kind].items():
                if x['status'] in ('ready', 'draft'): L.append(f"- {a['name']}, {name}: {x.get('by') or x.get('source') or 'author on the linked page'}, {x['license']}, {x['url']}")
    for collection in D.get('character_collections', []):
        L.append(f"\n- [{collection['name']}]({collection['url']}) — {collection['source']}. Licence recorded as {collection['license']}.")
    open(R + '/CREDITS.md', 'w').write('\n'.join(L) + '\n')
sys.exit(bool(bad))
