"""python3 check.py            faults, and how much is filled in each group
python3 check.py --credits  also writes CREDITS.md from the catalog"""
import json, os, sys
R = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(R + '/catalog.json')); bad = []; G = {}
for a in D['animals']:
    g = G.setdefault(a['group'], dict(ids=[], full=0, ready=0, draft=0, held=0, quiet=0)); g['ids'].append(a['id'])
    for field in ('model_credit','voice'):
        item = a.get(field)
        if not item or item.get('status') == 'missing': continue
        if not (item.get('public_ok') and item.get('license') and item.get('url') and os.path.isfile(os.path.join(R,item.get('file','')))):
            bad.append(a['id'] + ' invalid ' + field)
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
for a in D['animals']:  # the cinematic set: same rules, files in cinematic/
    q = a.get('cinematic')
    if not q: continue
    for k in ('model', 'web', 'lite', 'map'):
        if not os.path.isfile(os.path.join(R, q[k])): bad.append(f"{a['id']} cinematic {k}: file not found")
    for name, x in {**q['motions'], **{'face_' + n: f for n, f in q['faces'].items()}}.items():
        w = f"{a['id']} {name} (cinematic)"; p = os.path.join(R, x['file'])
        if not os.path.isfile(p): bad.append(w + ': file not found'); continue
        c = json.load(open(p))
        for b, k in {**c['bones'], **c.get('shift', {}), **({'move': c['move']} if 'move' in c else {})}.items():
            if any(len(v) != 4 for v in k) or any(k[i][0] >= k[i + 1][0] for i in range(len(k) - 1)): bad.append(f'{w}: {b} keys')
            if c['loop'] and any(abs(k[0][i] - k[-1][i]) > .02 for i in (1, 2, 3)): bad.append(f'{w}: {b} jumps where the loop closes')
print('\n'.join(bad) or 'No faults.')
for n, g in sorted(G.items()): print(f"group {n}: {g['ready']} ready, {g['draft']} draft, {g['held']} held, {g['quiet']} empty with a reason, of {g['full']}   {' '.join(g['ids'])}")
print('all:', sum(g['ready'] for g in G.values()), 'ready of', sum(g['full'] for g in G.values()))
if '--credits' in sys.argv:
    L = ['# Credits', '', 'Made by check.py from catalog.json. Keep these with any public copy, video or game that uses the files.', '', '- Animals lion, tiger, horse and arctic fox (`test_models/lion.glb`, `tiger.glb`, `horse.glb`, `fox.glb`): Grab3D, CC0 1.0, https://grab3d.com . The still models (lion, tiger, Arabian horse, arctic wolf) are AI-assisted: made with the image-to-3D tool Meshy and cleaned in Blender by Grab3D. Straightened, given bones, mouth and eyelids here; the arctic fox was shaped here from the wolf. Shops that ask about AI content (for example Steam) want to know this', '- Test animals fox_simple, dog, horse_simple, eagle_simple, snake_simple, and the movements in `starter/mesh2motion`: Mesh2Motion, CC0, https://github.com/Mesh2Motion/mesh2motion-app', '- Test animal elephant: AnimalAnimator.com, CC BY 4.0, https://github.com/animalanimator/african-elephant-rig-blender', '']
    for a in D['animals']:
        if a.get('cinematic'): q = a['cinematic']; L.append(f"- {a['name']}, cinematic version (`{q['model']}`, {len(q['motions'])} movements, {len(q['faces'])} faces): {q['by']}, {q['license']}, {q['url']}. Movements: own work, made with cinematic/anim")
        if a.get('model_credit'):
            L.append(f"- {a['name']} model: {a['model_credit']['by']}, {a['model_credit']['license']}, {a['model_credit']['url']}")
        if a.get('voice', {}).get('file'):
            v = a['voice']
            L.append(f"- {a['name']} dialogue: {v['by']}, {v['license']}, {v['url']}")
        for kind in ('motions', 'sounds'):
            for name, x in a[kind].items():
                if x['status'] in ('ready', 'draft'): L.append(f"- {a['name']}, {name}: {x.get('by') or x.get('source') or 'author on the linked page'}, {x['license']}, {x['url']}")
    open(R + '/CREDITS.md', 'w').write('\n'.join(L) + '\n')
sys.exit(bool(bad))

