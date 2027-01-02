"""python3 cinematic/verify_root.py [ids] [--json OUT]      plays the exported animations in Blender (bpy) and in Three.js (AnimationMixer) and checks that they go where the clip's travel says.
For every animation that moves the animal: where it ends, which way it faces, how far the planted feet creep over the ground, and whether both programs agree. The Actor of blend.js has to end in the same place, also when a mixer has played the root bone before."""
import json, math, os, sys
import numpy as np
C = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [C, C + '/build', C + '/anim']
from glb import Glb
B2G = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)  # Blender (z up) -> glTF (y up)
def truth(a, n): c = json.load(open(f'{C}/clips/{a}/{n}.json')); return c, np.array(c['travel'][-1][1:] if c.get('travel') else [0, c['stride'], 0], float)
def slide(P, low, high):
    """P: frames x points x 3 in the world. longest way a touching patch creeps during one contact, % of body height"""
    y = P[..., 1]; m = y.min(1); on = m < .010 * high; patch = y < m[:, None] + .006 * high; d = np.diff(P, axis=0)[..., [0, 2]]; b = patch[1:] & patch[:-1]; u = (d * b[..., None]).sum(1) / np.maximum(b.sum(1), 1)[:, None]; g = on[1:] & on[:-1] & b.any(1); r, i = 0., 0
    while i < len(g):
        j = i
        while j < len(g) and g[j]: j += 1
        if j - i > 4: q = np.cumsum(u[i + 1:j - 1], 0); r = max(r, float(np.linalg.norm(q[:, None] - q[None], axis=2).max()))
        i = max(j, i + 1)
    return 100 * r / high
def blender(a, names, sk, soles, fps=60):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = fps; bpy.ops.import_scene.gltf(filepath=f'{C}/models/{a}.glb', merge_vertices=False, bone_heuristic='TEMPERANCE'); arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); out = {}; ad = arm.animation_data_create()
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    g = Glb(f'{C}/models/{a}.glb'); jn = [g.nodes[i].get('name') for i in g.j['skins'][0]['joints']]; v, J, w = sk; conv = np.eye(4); conv[:3, :3] = B2G
    for n in names:
        act = bpy.data.actions.get(n) or next(x for x in bpy.data.actions if x.name.startswith(n + '_' + arm.name) or x.name == n); ad.action = act
        if hasattr(ad, 'action_slot') and ad.action_slot is None and len(act.slots): ad.action_slot = act.slots[0]
        f0, f1 = act.frame_range; F = np.arange(f0, f1 + 1e-3); F = F if f1 - F[-1] < 1e-3 else np.r_[F, f1]; S = {k: [] for k in soles}; end = None
        for f in F:
            bpy.context.scene.frame_set(int(f), subframe=f % 1); D = {}
            for b in arm.pose.bones: D[b.name] = conv @ np.array(arm.matrix_world @ b.matrix @ b.bone.matrix_local.inverted() @ arm.matrix_world.inverted()) @ conv.T
            M = np.stack([D.get(x, np.eye(4)) for x in jn])
            for k, ix in soles.items(): S[k].append(np.einsum('vk,vkij,vj->vi', w[ix], M[J[ix]], np.c_[v[ix], np.ones(len(ix))])[:, :3])
        out[n] = dict(end=D['root'], S={k: np.stack(x) for k, x in S.items()}, body=D[names_body[a]])
    return out
JS = '''async ([file, mapf, names, travel]) => { const { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js'), { MeshoptDecoder } = await import('three/addons/libs/meshopt_decoder.module.js'), { Actor, inPlace } = await import('./blend.js'); const L = new GLTFLoader(); L.setMeshoptDecoder(MeshoptDecoder); const gl = await L.loadAsync('../' + file), map = await (await fetch('../' + mapf)).json(), mx = new T.AnimationMixer(gl.scene), o = {};
 const body = gl.scene.getObjectByName(T.PropertyBinding.sanitizeNodeName(map.body)), rb = gl.scene.getObjectByName('root'), rest = body.getWorldPosition(new T.Vector3());
 const face = b => { const q = b.getWorldQuaternion(new T.Quaternion()), f = new T.Vector3(0, 0, 1).applyQuaternion(q); return Math.atan2(f.x, f.z); };
 for (const n of names) { const c = gl.animations.find(x => x.name === n); mx.stopAllAction(); const a = mx.clipAction(c); a.setLoop(T.LoopOnce); a.clampWhenFinished = true; a.reset().play(); mx.setTime(0); mx.update(c.duration); gl.scene.updateMatrixWorld(true); const p = rb.getWorldPosition(new T.Vector3()); o[n] = { mixer: [p.x, p.z, face(rb)], left: inPlace(c).tracks.filter(t => t.name.startsWith('root')).length }; }
 const fresh = async () => { const g2 = await L.loadAsync('../' + file); return g2; };
 const g2 = await fresh(), high = rest.y; for (const [n, f] of Object.entries(travel)) { const clip = await (await fetch('../' + f)).json(), A = new Actor(T, g2, map); A.rootBone.position.set(3, 0, 3); A.rootBone.rotation.y = 1; A.play(clip); for (let i = 0; i < Math.ceil(clip.seconds * 60) + 2; i++) { A.rootBone.position.x += .01; A.update(Math.min(1 / 60, 1)); } A.root.updateMatrixWorld(true); const r = A.rootBone.getWorldPosition(new T.Vector3()); (o[n] ??= {}).actor = [r.x, r.z, A.root.rotation.y]; A.rig.reset(); A.hold(); A.root.remove(g2.scene); }
 return o; }'''
names_body = {}
def main(ids):
    from shoot import Studio
    import verify
    rep = {}; bad = 0
    with Studio() as s:
        for a in ids:
            g = Glb(f'{C}/models/{a}.glb'); m = json.load(open(f'{C}/maps/{a}.json')); nm = [n.get('name') for n in g.nodes]; names_body[a] = m['body']; hi = g.world[nm.index(m['body'])][1, 3]; mv = [x['name'] for x in g.j['animations'] if x.get('extras', {}).get('motion') == 'root']; b = verify.Body(a, 'new'); base = lambda n: n[:-5] if n.endswith('_root') else n; bl = blender(a, mv, (b.v0, b.jw, b.ww), b.soles); trav = {n: f'cinematic/clips/{a}/{n}.json' for n in mv if not n.endswith('_root')}; js = {e: s.g.evaluate(JS, [f'cinematic/models/{d}{a}.glb', f'cinematic/maps/{a}.json', mv, trav if e == 'master' else {}]) for e, d in (('master', ''), ('web', 'web/'), ('lite', 'lite/')) if os.path.exists(f'{C}/models/{d}{a}.glb')}
            for n in mv:
                c, t = truth(a, base(n)); want = np.array([t[0] * hi, t[1] * hi, t[2]]); E = bl[n]['end']; got = np.array([E[0, 3], E[2, 3], math.atan2(E[0, 2], E[2, 2])]); wrap = lambda d: np.abs(np.array([d[0] / hi * 100, d[1] / hi * 100, math.degrees((d[2] + math.pi) % TAU - math.pi)])); e = wrap(got - want); q = {k: wrap(np.array(x[n]['mixer']) - want) for k, x in js.items()}; ac = js['master'][n].get('actor'); ea = wrap(np.array(ac) - want) if ac else None; sl = max(slide(x, 0, hi) for x in bl[n]['S'].values()); sink = -100 * min(x[..., 1].min() for x in bl[n]['S'].values()) / hi
                ok = max(e.max(), *(x.max() for x in q.values()), 0 if ea is None else ea.max()) < 1 and all(x[n]['left'] == 0 for x in js.values()); bad += not ok
                rep[f'{a}/{n}'] = r = dict(ahead=round(float(t[1]), 3), turn=round(math.degrees(t[2]), 1), blender_end=[round(float(x), 3) for x in e], three_end={k: [round(float(y), 3) for y in x] for k, x in q.items()}, actor_end=None if ea is None else [round(float(x), 3) for x in ea], blender_slide=round(sl, 2), blender_sink=round(float(sink), 2), ok=bool(ok)); print(f'{a:9}{n:16} ahead {t[1]:5.2f} turn {math.degrees(t[2]):6.1f} | off in Blender {e.max():.3f} Three {max(x.max() for x in q.values()):.3f} Actor {"-" if ea is None else round(float(ea.max()), 3)} | slide {sl:.2f} sink {sink:.2f} {"" if ok else "WRONG"}', flush=True)
    return rep, bad
TAU = 2 * math.pi
if __name__ == '__main__':
    ids = [x for x in sys.argv[1:] if x[0] != '-' and not x.endswith('.json')] or [x[:-5] for x in sorted(os.listdir(C + '/maps'))]; rep, bad = main(ids); print('wrong:', bad, 'of', len(rep)); '--json' in sys.argv and json.dump(rep, open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1); sys.stdout.flush(); os._exit(bool(bad))
