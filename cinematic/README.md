# Cinematic set: lion, tiger, elephant, horse, arctic fox

Rebuilt models, rigs and movements for five animals. The first versions in `test_models/`, `maps/` and `animals/` are unchanged.
Everything here is `draft` until Luqman has looked at it.

| Want to | Use |
|---|---|
| Compare before and after | `python3 -m http.server` in the repository root, then open `cinematic/viewer.html` (`?lite` for phones) |
| Use an animal in Blender, Unity or with `AnimationMixer` | `models/<id>.glb`: all movements and faces are inside as glTF animations, 30 or 60 fps |
| Use it in a Three.js game | `blend.js` with the clips in `clips/<id>/` |
| Save memory on a phone | `models/lite/<id>.glb`: 1024 px pictures, a third to half of the fur, same bones and clips |
| Switch the fur off | `model.getObjectByName('coat_fur').visible = false` |
| Build it all again | `sh cinematic/make_all.sh` (about 7 minutes on two cores) |

```js
import { Actor } from './cinematic/blend.js';
const gltf = await loader.loadAsync('cinematic/models/lite/lion.glb'), a = new Actor(THREE, gltf, await get('cinematic/maps/lion.json'));
scene.add(a.root); a.play(idle); a.face(happy);
a.play(walkStart); a.onend = c => c.next === 'walk' && a.play(walk, { fade: .05 });
// every frame: a.update(deltaSeconds)  (also moves a.root, so the feet stay where they are put)
```

## Clip format
The same as in `BRIEF.md`, so `play.js` plays these clips. Three optional additions:
- `shift`: `{ bone: [[time, x, y, z], ...] }` slides a bone (shoulder blades, lips, brows). 1 = height of the body bone.
- `travel`: `[[time, side, ahead, turn], ...]` how the game must move the animal during a start, stop, turn or leap. Steady gaits use `stride` as before.
- `face: true`: only the face moves. Play it after the body clip.

Steady gaits start when the left hind foot lands (horse canter and gallop: the right hind), which lets `blend.js` keep them in step.

`oldClip(clip, lids, id)` in `blend.js` adapts one of the first clips to a new model (eyelids turn on another axis; the horse's tail now hangs at rest).

## What is where
`build/` models (`species.py` has the numbers of each animal) · `anim/` movement (`engine.py` joints and springs, `gaits.py` walks and runs, `locomotion.py` and `runs.py` their numbers, `poses.py`, `plan.py` steps in the world, `actions.py` all other actions and faces) · `verify.py` measures clips on the real skin · `shoot.py`, `film.py`, `studio.html` pictures and film · `report.json` all measurements · `RESEARCH.md` sources · `QUALITY.md` assessment and weaknesses.
Python packages: numpy, scipy, numba, pillow, trimesh, rtree, embreex, playwright.

`before_after.mp4` is the before-and-after film, 171 s, made by `film.py`. It is joined from two renders and compressed further.
