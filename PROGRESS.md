# Progress

Phases 2–8 are built and ready for review on `remaining-animals`. Only group 2 has group approval. All new files are drafts. Existing recordings keep their prior status. Illustrative audio is synthetic, including any young calls. The models use original geometry or credited CC0 meshes. Use view.html via a local server. The movements are hand animated. No Kirin data.

## Cinematic upgrade v2 · January 2, 2027 · waiting for OK

Branch `cinematic-upgrade-v2`, made from `cinematic-upgrade-v1` at 9d93deb. Not merged into main.
- Corrections: `index_clips.py` keeps the web file (with a test in `tests/`), root motion in every exported animation that travels (checked in Blender and Three.js), softer landings, a game edition of about 2 MB, and a speed test for several animals.
- Group 2: polar bear, zebra, sheep, cow and goat rebuilt in `cinematic/`, with 138 movements and 40 faces. Their first versions are unchanged.
- Measurements, weaknesses and sizes: [cinematic/QUALITY.md](cinematic/QUALITY.md). Not yet tested on a real phone.

## Cinematic upgrade v1 · January 2, 2027 · waiting for OK

Branch `cinematic-upgrade-v1`, made from `remaining-animals`. New versions of lion, tiger, elephant, horse and arctic fox in `cinematic/`, with 122 movements and 40 faces. The first models and clips are unchanged. `play.js` gained `shift` and `reset`; older clips play as before. Start with [cinematic/README.md](cinematic/README.md) and [cinematic/QUALITY.md](cinematic/QUALITY.md). All new entries are drafts.

## New drafts · December 27, 2026

- Ankylosaurus · club swing. Six actions, four imagined effects and a narrated introduction.
- Velociraptor · feather display. Six actions, four imagined effects and a narrated introduction.
- Brachiosaurus · high reach. Six actions, four imagined effects and a narrated introduction.
- Stegosaurus · tail spikes. Six actions, four imagined effects and a narrated introduction.
- Triceratops · horn sweep. Six actions, four imagined effects and a narrated introduction.
- Tyrannosaurus rex · jaw display. Six actions, four imagined effects and a narrated introduction.
- Rebuilt the walrus with a continuous tapered body, paired muzzle pads, swept whiskers, bent tusks and articulated flippers. Travel clips depict swimming.
- Rebuilt the sloth with layered fur, a masked face, curved claws and four articulated grips on a single branch. Both travel cycles use planted grips.

### Dinosaur review

All six dinosaurs and both replacements are built and tested, pending review. The 48 animations rendered in the standalone viewer. All 38 audio clips played in the listening page. Tests sampled foot positions across both gaits and verified food contacts. The largest measured dinosaur stance drift was 0.000022 model units. The review film runs 112.7 seconds, with dinosaurs starting at 27.5 seconds. The separate review files are Animal-Islands-Review.mp4, New-Cast.html and Cast-Listening.html.

Open [the motion viewer](motion.html) and [the listening room](group12.html) via a local server. Group 12 additions are drafts. The new models, motion and synthesized foley are original. The adult and juvenile vocalizations and guide narration use OpenAI Sound, credited in the catalog. These sounds are invented. The sloth and walrus retain their existing sound sets. Colors, poses and dinosaur calls are artistic interpretations. Each character is framed independently. Fast travel is a quicker gait for the heavy quadrupeds. Rest is a crouch. Movement stays in place.

Run `python rigging/dinosaurs.py` and `python moves/dinosaur_audio.py` to regenerate the dinosaurs, movement and feeding effects. Keep the separate narrator, adult call and juvenile call MP3s. Run `python check.py`, `python rigging/check_wild.py` and `python rigging/check_dinosaurs.py` to validate files, rigs, loops, contacts and feeding anchors.

## Contact, feeding and wing revision · December 27, 2026

Open [the motion viewer](motion.html) through a local HTTP server. It has orbit controls, six actions per animal, scrubbing and speed controls. Use Feed and Replay feeding with sound to hear each synchronized effect at normal speed.

- Groups 5–8 have 20 calibrated feeding clips and 20 freshly synthesized effects. Food sits at the measured contact point or approaches it and is taken at 46% of the cycle. The flower stays in place. The food transfer is a visual approximation.
- The ostrich, flamingo, pelican, meerkat, sloth, tortoise and two crabs have revised slow and fast gaits. At 201 samples per loop, maximum drift of a tracked point during a planted phase was under 0.00006 model units. Some other vertices can intersect the ground by about 0.0012 units. The original supports have since been replaced by one branch.
- Bat wings use wrist and tip rotation. Bee and butterfly wings flex across the span and trailing edge. The flight cycles are illustrative slow motion.
- All 15 unfilled sound slots have individual explanations in the catalog and listening pages. No substitute was passed off as a juvenile or adult recording. The [turtle data](https://doi.org/10.1038/s41598-024-67501-z) have usage restrictions and the [hermit crab clip](https://freesound.org/people/RabsRich/sounds/14600/) uses Sampling+. Neither was imported.
- Run `python rigging/check_contacts.py` to verify stance drift, height, mesh clearance and loop sampling. No new draft was approved.

## Review checkpoint

The catalog covers 40 principal animals and 11 background entries. Groups 5–11 added 31 rigs and 142 clips. They have 76 playable sounds including 8 previously cataloged recordings, 57 designed effects for principal animals and 11 background effects. The 15 silent slots all have notes. No previously held recordings were used. The whale, seal and walrus have original effects instead.

Use `python -m http.server` from the repository root and open `view.html`. Select a species and action, then drag to rotate the camera. The 11 background entries have idle and special loops. Group pages 5 through 11 offer the available sounds with credits. The review package delivered separately has four group films and one combined background reel with matching offline listening pages.

Run `python check.py` and `python rigging/check_wild.py`. The second check covers the new skin weights, joint indices, inverse bind matrices, model maps, action sets and loop boundaries. See [the rebuild notes](rigging/WILD.md).

These are draft approximations. Some source meshes have limited jaw separation. Foot contact, grips, and the fit of the fins and wings need visual review. The fireflies expose and conceal their yellow markings without lighting the surroundings. Review synthetic calls as sound design. Playback and file checks do not establish authenticity.

## Group 5 — Long legs and long arms

Ostrich, Flamingo, Pelican, Meerkat, Sloth. 30 movements and 20 sounds. Listen in group5.html. Birds walk on land. The meerkat takes upright shuffling steps. The sloth follows two support rails. Resting poses are abbreviated.

## Group 6 — From land to water

Snake, Tortoise, Sea turtle, Seal, Sea lion. 30 movements and 16 sounds. Listen in group6.html. The snake undulates in place. The seal and sea lion swim. The tortoise uses separate lower legs and ankles.

## Group 7 — Ocean giants

Walrus, Dolphin, Whale, Shark, Octopus. 30 movements and 16 sounds. Listen in group7.html. Swimming is in place. Flukes, fins and arm bends are approximate.

## Group 8 — Wings and claws

Bat, Bee, Butterfly, Crab, Hermit crab. 30 movements and 13 sounds. Listen in group8.html. Wing cycles are slowed down for review. The walking crab rigs use six and eight tracked tips respectively.

## Group 9 — Small appearances

Lioness, Tree frog, Fireflies, Sea star. 8 movements and 4 sounds. Listen in group9.html. Two background loops per model. Audio provides ambient effects only.

## Group 10 — Reef swimmers

Angelfish, Sea horse, Jellyfish, Little fish. 8 movements and 4 sounds. Listen in group10.html. Two background loops per model. Audio provides ambient effects only.

## Group 11 — The reef

Giant clam, Sea anemone, Coral. 6 movements and 3 sounds. Listen in group11.html. Two background loops per model. Audio provides ambient effects only.

## Group 4

Hen, Eagle, Owl, Parrot, Penguin. 5 of 5 birds have 6 motion clips and 4 sounds each. Open group4.html for listening and view.html for the 3D models through a local HTTP server. See the credits for sources.
The existing adult calls were adjusted to about -19 LUFS. The 3 other effects for each bird are synthetic, including illustrative chick calls. All ten slots remain draft for review.
Ground movements only. Wings are folded on the source meshes. Quick steps are a faster ground gait, and eating uses raised food at the coordinates in each eat slot. Small skin intersections and stylized blinking remain possible. The eagle starter is preserved as eagle_simple.glb.
The render shows six actions per bird. No speech is included.

## Phase index

Each row is a review group. Phase 1 corresponds to catalog group 4. Background creatures need scope-specific behaviors, not the full ten-slot land animal checklist.

| Phase | Focus | Animals |
|---|---|---|
| 1 | Birds on the ground | Hen, eagle, owl, parrot, penguin |
| 2 | Group 5 | Ostrich, flamingo, pelican, meerkat, sloth |
| 3 | Group 6 | Snake, tortoise, sea turtle, seal, sea lion |
| 4 | Group 7 | Walrus, dolphin, whale, shark, octopus |
| 5 | Group 8 | Bat, bee, butterfly, crab, hermit crab |
| 6 | Land and beach extras | Lioness, tree frog, fireflies, sea star |
| 7 | Swimming extras | Angelfish, sea horse, jellyfish, little fish |
| 8 | Reef extras | Giant clam, sea anemone, coral |

## Group 3
50 draft slots across giraffe, hippo, camel, monkey, fennec. Each has six original motion clips, four designed effects and a separate spoken line in the optional `voice` field.
Calls and dialogue are synthetic story performances. No field recordings or Kirin motions were used.
Run `python3 -m http.server` and open `view.html` for motions or `group3.html` for voices.

The Little Falling Star is the 80-second review. The monkey is an olive baboon. The fennec is adapted from a kit fox.
The young animals are scaled adults. The voice and effects files are unchanged.
The new hippo and fennec walks replace the held entries. Earlier call files remain in Git history.

### Group 3 visual revision, 2026-12-26
- Giraffe — Rebuild the muzzle along the actual lip seam and fit the eyes. Reduce neck bounce and retune the folded legs.
- Hippo — Separate the teeth at the bite line. Keep belly skin independent of the legs and reduce jaw travel.
- Camel — Recess the mouth lining and remove protruding teeth. Separate the chest and forelegs and settle the kneeling pose.
- Monkey — Ground both hands. Adjust the reach and wrist angles and fit the mouth and eyes to the face.
- Fennec — Refit the eyes and jaw. Adjust ear rotation, toe clearance and resting tail position.

Review film: The Little Falling Star, revised. All 30 motions were reviewed. The jaw follows speech level and does not form individual phonemes. Tight knee and wrist folds are approximate. Run `python rigging/check_group3.py` for a sampled mesh check. It allows small toe and skin intersections with the ground.

## Group 2
Approved by Luqman on 2026-12-26. 50 ready slots across cow, sheep, goat, zebra, bear. New walks use original poses and the foot solver. No Kirin data was used.
Each animal has its own model and map. Open `view.html` for motions and `group2.html` for sound after starting a local HTTP server.
The optional `voice` field sits outside the ten slots. The cow has a performed moo only. Other dialogue is synthetic.
The sheep and goat calls are edited recordings. Their young voices are pitch effects. Remaining effects are synthetic foley.
The young animals shown in the review are scaled adults. Fur is fixed. Check the folded legs and paw contact in particular.

## Group 1
Luqman on the first version (2026-12-26): apart from the elephant the animals looked misshapen (faces, proportions, tails), redo them. Lion, tiger, horse and fox now have realistic bodies of their own, and all their 24 movements were made again by hand for these bodies. All filled places are `draft`.
- lion: special is a roar. Sounds: call, eat (a real lion), move (high grass, foley). No cub sound.
- tiger: special is a stretch and yawn. Sounds: call, eat (the lion recording), move (an animal on dry leaves). No cub sound.
- elephant: not changed. Walk, run, idle, eat converted with 6 trunk pieces; sleep and special (trunk lift) hand-made. Sounds: call, eat (a person eating an apple), move (a person in bushveld). No calf sound.
- horse: a grey Arabian; special is rearing up. Sounds: call, eat and move (real horses). No foal sound.
- fox: an arctic fox in winter coat; special is a play bow. Sounds: call, eat (a small animal), move (a dog and a person on snow). No cub sound.

Weak:
- the arctic fox was shaped from an arctic wolf model: no free realistic arctic fox was found
- fur is part of the skin, it does not move by itself
- elephant sleep: it kneels on its belly, the back feet stick out behind
- stand-in sounds are named as such in `"what"` in the catalog

## Group 1 notes at the time of the first review
- The four new models are CC0 but AI-assisted (see CREDITS.md).
- The older simple fox and horse are now `fox_simple` and `horse_simple`, with the maps `fox_rig` and `horse_rig`. Clips made for them still play.
- Baby sounds: no free real recordings of a lion cub, tiger cub, elephant calf, foal or fox cub on freesound.org. Archive.org had only non-commercial or no-derivatives files. Wikimedia Commons limits searches and could not be searched well.
- Our copies of the freesound files are cut from the mp3 previews of the site (128 kbit/s), because the originals need a login.
- The five calls of group 1 were -11 to -15 LUFS: brought to -19 and set back to `draft` until Luqman has listened. The calls of the other groups are not levelled yet.
- 10 places are `held`: 7 walks made from Kirin data (no licence stated) and the whale, seal and walrus calls (licence to be checked on the NOAA page).
- Movements and sounds were checked in pictures and by measuring, not by ear.

