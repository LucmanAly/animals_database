# Cinematic set: lion, tiger, elephant, horse, arctic fox, polar bear, zebra, sheep, cow, goat

Rebuilt models, rigs and movements for ten animals. The first versions in `test_models/`, `maps/` and `animals/` are unchanged.
Everything here is `draft` until Luqman has looked at it.

| Want to | Use |
|---|---|
| Compare before and after | `python3 -m http.server` in the repository root, then open `cinematic/viewer.html` (`?lite` for phones) |
| Show an animal on a website or in a game, full quality | `models/web/<id>.glb`: 5 to 17 MB, same triangles, fur, bones and clips as the masters; needs the Meshopt decoder, see below |
| Edit an animal in Blender or Unity | `models/<id>.glb`, the masters, 9 to 36 MB: all movements and faces are inside as glTF animations, 30 or 60 fps |
| Use it in a Three.js game | `blend.js` with the clips in `clips/<id>/` |
| Save memory on a phone | `models/lite/<id>.glb`, 3 to 8 MB, same decoder: 1024 px pictures, a third to half of the fur, same bones and clips |
| Show several animals at once in a game | `models/game/<id>.glb`, about 2 MB, same decoder: 40,000 to 61,000 triangles, 4 or 5 draw calls, same bones and clips |
| Test the speed on your own device | `cinematic/bench.html` |
| Switch the fur off | `model.getObjectByName('coat_fur').visible = false` |
| Build it all again | `sh cinematic/make_all.sh` (about 30 minutes on two cores) |

```js
import { Actor } from './cinematic/blend.js'; import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
loader.setMeshoptDecoder(MeshoptDecoder);  // needed for models/web and models/lite
const gltf = await loader.loadAsync('cinematic/models/lite/lion.glb'), a = new Actor(THREE, gltf, await get('cinematic/maps/lion.json'));
scene.add(a.root); a.play(idle); a.face(happy);
a.play(walkStart); a.onend = c => c.next === 'walk' && a.play(walk, { fade: .05 });
// every frame: a.update(deltaSeconds)  (also moves a.root, so the feet stay where they are put)
```

## Movement through the world
The GLB files hold a bone called `root`. Every animation that travels comes twice, so Blender, Unity and Three.js can use either:

| | Moves the animal | Stays on the spot |
|---|---|---|
| Starts, stops, turns, leaps | `jump` | `jump_inplace` |
| Steady gaits | `walk_root` | `walk` |

The `Actor` in `blend.js` moves the animal itself and holds the root bone still, so nothing moves twice. For a mixer of your own use `inPlace(clip)`. `verify_root.py` plays all 95 in Blender and Three.js and compares where the animal ends: 0 wrong.

Three movements need something around them: `swim` (`water`, height of the surface), `perch` (`ledge`, height of the rock, and `ledge_at`, where it begins) and `climb` (`slope`, in radians: tilt animal and ground). Heights and distances are in body heights. `light.js` shows how. `follow` is the sheep's walk in a flock; give each sheep its own start time.

## How the small files are made
`build/compress.mjs` (Node): geometry and clips packed with `EXT_meshopt_compression`, positions in 16 bits, pictures as WebP. No triangles, hairs, bones or clips are removed. `compare.py` takes the same seven pictures of two files and measures the difference; whole-animal views come out at SSIM 0.995 or higher (1 = identical), extreme close-ups at 0.968 or higher. Merging small triangles was tried and left out: 5% smaller, but it changed the faces.
The Python package of Blender 5.3.1 has no Meshopt decoder and cannot open the small files, so use the masters there. Memory on the graphics card stays about the same: only the download shrinks.

## Clip format
The same as in `BRIEF.md`, so `play.js` plays these clips. Optional additions:
- `shift`: `{ bone: [[time, x, y, z], ...] }` slides a bone (shoulder blades, lips, brows). 1 = height of the body bone.
- `travel`: `[[time, side, ahead, turn], ...]` how the game must move the animal during a start, stop, turn or leap. Steady gaits use `stride` as before.
- `face: true`: only the face moves. Play it after the body clip.

Steady gaits start when the left hind foot lands (horse canter and gallop: the right hind), which lets `blend.js` keep them in step.

`oldClip(clip, lids, id)` in `blend.js` adapts one of the first clips to a new model (eyelids turn on another axis; the horse's tail now hangs at rest).

## What is where
`build/` models (`species.py` has the numbers of each animal) · `anim/` movement (`engine.py` joints and springs, `gaits.py` walks and runs, `locomotion.py` and `runs.py` their numbers, `poses.py`, `plan.py` steps in the world, `actions.py` all other actions and faces) · `verify.py` measures clips on the real skin · `shoot.py`, `film.py`, `studio.html` pictures and film · `report.json` all measurements (`report_v1.json` those of version 1, `report_root.json` root motion, `report_bench.json` speed) · `RESEARCH.md` sources · `QUALITY.md` assessment and weaknesses.
Python packages: numpy, scipy, numba, pillow, trimesh, rtree, embreex, playwright.

`before_after_2.mp4` is the before-and-after film of group 2, `before_after.mp4` (171 s) the one of group 1, both made by `film.py`. Group 1 is shown as it was in version 1. It is joined from two renders and compressed further.
