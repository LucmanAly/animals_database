# Animals database: brief

Owner: Luqman. Read this, then `PROGRESS.md`. Nothing else is needed.

## What this is
A **standalone database** of animal movements and sounds: walking, running, eating, sleeping, calls, eating sounds. Any video or game can use it later. It is not part of any game: do not open, read or change any other repository or project of Luqman's.

40 animals, each with 10 places: 6 movements (`idle walk run eat sleep special`) and 4 sounds (`call baby eat move`). `special` is one thing the animal is known for, such as a play bow, a stretch or a trunk lift.

## Work in groups of 5, and wait for Luqman's OK
| Group | Animals |
|---|---|
| 1 | lion, tiger, elephant, horse, fox |
| 2 | cow, sheep, goat, zebra, bear |
| 3 | giraffe, hippo, camel, monkey, fennec |
| 4 | hen, eagle, owl, parrot, penguin |
| 5 | ostrich, flamingo, pelican, meerkat, sloth |
| 6 | snake, tortoise, turtle, seal, sealion |
| 7 | walrus, dolphin, whale, shark, octopus |
| 8 | bat, bee, butterfly, redcrab, hermit |

For each group:
1. Do one animal at a time, all 10 places. Commit and push after each animal.
2. A place that cannot be filled honestly stays `missing` with a `"note"` that says why, for example `"quiet animal"`.
3. When all 5 are done, **show** Luqman:
   - one film (mp4, 1 to 2 minutes): each animal with its name, its movements and its sounds
   - one page to listen to: every new sound with a play button, its name and licence
   - at most 8 lines: what is filled, what is not and why, what looks weak
4. Write "waiting for OK on group N" in `PROGRESS.md`, push, and **stop. Do not begin the next group, not even its research, until Luqman says OK.** Silence is not an OK.
5. If he asks for changes, make them, show the changed parts, and wait again.
6. After his OK, set the drafts he accepted to `ready`, note the OK and its date in `PROGRESS.md`, and begin the next group.

Inside a group, do not stop for small questions: choose, and note it.

## What is here
- `catalog.json`: the database. A place is `missing`, `draft` (made, waits for his OK), `ready`, or `held` (made, but its licence is not cleared, so the file is not here).
- `animals/<id>/`: clips (`.json`) and sounds (`.mp3`).
- `play.js`: plays a clip on any rigged animal in Three.js. `maps/`: which library bone is which bone in a model.
- `view.html`: preview page. `make_clip.py`: turns an animation from a `.glb` into a clip, and makes pictures and films of a clip (run it without anything after it for help).
- `pose.py` and `moves/`: movements made by hand. You say where the body, head and feet are, `pose.py` works out the joints and keeps the feet on the ground. `python3 pose.py moves/group1.py lion walk`.
- `make_film.py` and `film.html`: the film of a group. `python3 make_film.py 1 OUT.mp4`.
- `make_sound.py`: cuts a sound and brings it to -19 LUFS. `sounds/eat/`: eating sounds that animals share.
- `check.py`: finds faults and counts. `python3 check.py --credits` also writes `CREDITS.md`.
- `test_models/`: lion, tiger, horse, arctic fox (CC0, see Models), elephant (CC BY 4.0), and simple ones: fox_simple, horse_simple, dog, eagle_simple, snake_simple (CC0).
- `rigging/`: gives a still model bones, a mouth that opens and eyelids that close. `starter/mesh2motion/`: free fox, horse, bird and snake movements. `lib/three`: Three.js, MIT.

## Cinematic set
Lion, tiger, elephant, horse, arctic fox, polar bear, zebra, sheep, cow and goat also have a rebuilt version in `cinematic/` (see `cinematic/README.md`). Use it for films and close-ups.

## Clip format
JSON: `animal`, `action`, `seconds`, `loop`, `bones: { name: [[time, x, y, z], ...] }`, and `move` if the body shifts. Turns in radians away from the resting pose, about the animal's own axes: x to its left, y up, z forward. In `move`, 1 is the height of the body bone above the ground.

Four legs: `body chest neck neck_2 head jaw lid_l lid_r ear_l ear_r tail tail_2 tail_3 tail_tip`, for each leg from top to bottom `front_leg front_elbow front_knee front_foot` and `back_leg back_knee back_hock back_foot` with `_l` or `_r` behind it, and `trunk_1` to `trunk_6` for the elephant. Bones that a model does not have are skipped.

A walk or run stays in one place. `stride`, if it is there, is how far the animal should travel in one loop (1 = the height of the body bone), so that the feet do not slide.

Birds use body → neck → head → jaw, lid_l and lid_r under head, tail and wing_l / wing_r under body, and bird_leg → bird_hock → bird_foot under body with _l or _r for each side. Positive pitch tips the bill down. The Group 4 clips use folded wings and ground locomotion. Run python moves/group4.py hen to rebuild a set of clips.

Before the first snake or sea animal: choose a small set of names for that body, write it here, add it to the parent list `UP` in `convert.html`, make its map, and add it to `RIG` in `view.html`.

## Sources, best first
| Source | Use it for | Licence |
|---|---|---|
| Mesh2Motion, github.com/Mesh2Motion/mesh2motion-app | most movements | CC0 (a few models differ: see its RigConfig.ts) |
| AnimalAnimator, github.com/animalanimator and animalanimator.com | elephant; look for other animals | CC BY 4.0, credit needed |
| animaJS, github.com/maxliebscher/animaJS | farm animals, birds | MIT, read THIRD_PARTY.md |
| Kirin / AiM3D, github.com/briannlongzhao/kirin | only to look at how a real animal steps | dataset licence not stated: **nothing made from it goes in here** |
| freesound.org, Wikimedia Commons, NPS, NOAA | sounds | differs for each file |

- No movement for an animal? Begin from the nearest one in `moves/` and change its character: cow, zebra, sheep and goat from the horse. Do not only copy it, and fit it to the animal's own model.
- Do not use MoCapAnything (a part is for non-commercial use only) or AnimalSyn3D (no licence). Ask Luqman before installing UniMate.
- Real animals step back foot, then the front foot of the same side about a quarter of a cycle later, then the other side.

## Models
Luqman wants animals that **look like the real animal: face, proportions, tail**. Do not paint one animal as another and do not use cartoon models in what you show him (his feedback of 2026-12-26). The elephant is the measure.
- Good free still models: grab3d.com (CC0; `https://grab3d.com/dl/<name>/<name>.glb`, the licence is in the zip). They are AI-assisted: say so in the credits. Check the licence of each one again.
- Steps: make it light (`rigging/prepare/simp.mjs`), make it stand straight with the head forward (`straight.py`; `fox.py` turned the wolf into an arctic fox), collect (`collect.py`), then `python3 rigging/body.py <id>`: joints, mouth line and eyes of each animal are in the table `A` at the top. It writes `test_models/<id>.glb` and `maps/<id>.json`. The scripts in `prepare/` were used once and are kept as an example.
- In these models the mouth rests closed. Eyes close with `lid_l` and `lid_r`: x -0.55, for the horse y 0.55 and -0.55.

## A movement is good when
- `check.py` shows no faults, and you looked at the 8 pictures of `make_clip.py pictures`: feet on the ground, no broken joint, mouth right, no jump where it loops.
- Eating: the mouth, trunk or beak really reaches the food, and it chews. Sleeping: legs folded, body on the ground.
- It suits children of 3 to 5. No attack, hurt or death.

## A sound is good when
- Its licence is CC0, public domain or CC BY, checked **on the source page**. No "non-commercial". Cow and giraffe are share-alike now: look for replacements.
- Trimmed, no speech or traffic, about -19 LUFS, mp3, usually under 4 seconds.
- You cannot judge it by ear, so it is `draft` until Luqman has listened. Never pass off a made-up sound as a real recording.
- Eating sounds: about 8 good kinds for all animals (soft grass, leaves, crunchy fruit, meat, fish gulp, seeds pecked, slurp, tiny nibble) in `sounds/eat/`, linked from each animal.

## Rules
- **This repository is public.** Push only files with a cleared licence and `"public_ok": true`. A file stays in the history even after it is deleted.
- `held` places: make them new from a free source, or clear the licence on the source page.
- Keep `PROGRESS.md` and `CREDITS.md` up to date with every push. Leave no unpushed work when usage runs low.


## Extended rigs

Group 5 waders use neck, neck_2, nape, head. For swimmers use body, head, jaw, tail, tail_2, tail_tip and fin_l / fin_r. The snake uses a chain of spine segments. Arms are numbered from the mantle outward. The converter populates the parent list from each model's mapped ancestors. Ground clips stay in place. For water and air, walk and run mean cruise and burst. Sleep is a rest loop.
