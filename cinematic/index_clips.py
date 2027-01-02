"""python3 cinematic/index_clips.py      lists the clips for the viewer and writes them into catalog.json under 'cinematic'. The first motions stay as they are."""
import glob, json, os
C = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(C); o = {}; D = json.load(open(R + '/catalog.json')); URL = 'https://github.com/LucmanAly/animals_database'
for a in ('lion', 'tiger', 'elephant', 'horse', 'fox'):
    A, F = [], []
    for p in sorted(glob.glob(f'{C}/clips/{a}/*.json')):
        n = os.path.basename(p)[:-5]; c = json.load(open(p))
        if n.startswith('face_'): F.append(n[5:])
        else: A.append({k: v for k, v in dict(name=n, seconds=c['seconds'], loop=c['loop'], stride=c.get('stride'), travel=bool(c.get('travel')) or None, what=c.get('what')).items() if v is not None})
    first = ['walk', 'run', 'trot', 'canter', 'stalk', 'idle', 'eat', 'sleep', 'special']; A.sort(key=lambda x: (first.index(x['name']) if x['name'] in first else 99, x['name'])); o[a] = dict(actions=A, faces=F); q = next(x for x in D['animals'] if x['id'] == a); el = a == 'elephant'
    q['cinematic'] = dict(status='draft', model=f'cinematic/models/{a}.glb', web=f'cinematic/models/web/{a}.glb', lite=f'cinematic/models/lite/{a}.glb', map=f'cinematic/maps/{a}.json', license='CC BY 4.0' if el else 'CC0 1.0', by='AnimalAnimator.com, changed here (hair, lids, maps, picture sizes)' if el else 'Grab3D still model (AI-assisted), rebuilt here (rig, skin weights, eyes, mouth, fur, paint)', url='https://github.com/animalanimator/african-elephant-rig-blender' if el else 'https://grab3d.com', public_ok=True, motions={x['name']: dict(status='draft', file=f'cinematic/clips/{a}/{x["name"]}.json', seconds=x['seconds'], loop=x['loop'], source='made for this database (cinematic/anim)', license='own work, no outside source', url=URL, public_ok=True, **({'what': x['what']} if 'what' in x else {})) for x in A}, faces={f: dict(status='draft', file=f'cinematic/clips/{a}/face_{f}.json', license='own work, no outside source', url=URL, public_ok=True) for f in F})
json.dump(o, open(C + '/clips/index.json', 'w'), indent=1); raw = open(R + '/catalog.json').read(); json.dump(D, open(R + '/catalog.json', 'w'), indent=len(raw.split('\n')[1]) - len(raw.split('\n')[1].lstrip()) or None, ensure_ascii=False); print({a: (len(x['actions']), len(x['faces'])) for a, x in o.items()})
