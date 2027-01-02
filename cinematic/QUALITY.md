# Quality assessment

Numbers: `verify.py`, on the real skin, 240 samples a second, in % of body height. Judgements are by eye from rendered pictures, and are mine: nobody else has reviewed them yet.

| Movement | Foot slides, worst step | Foot under the ground | Largest jump of joint speed, rad/s per 1/60 s |
|---|---|---|---|
| Lion walk | 6.2 → 1.4 | 2.7 → 0.1 | 10 → 4 |
| Tiger walk | 36.8 → 1.1 | 5.8 → 0.1 | 14 → 8 |
| Elephant walk | 14.1 → 1.7 | 0.8 → 0.0 | 5 → 7 |
| Horse walk | 6.0 → 1.2 | 2.5 → 0.1 | 9 → 7 |
| Fox walk | 43.6 → 3.9 | 7.7 → 0.1 | 12 → 11 |
| Lion run | 7.6 → 1.6 | 3.4 → 0.9 | 20 → 38 |
| Tiger run | 21.7 → 2.0 | 5.9 → 0.6 | 20 → 23 |
| Elephant run | 7.3 → 1.6 | 1.1 → 0.1 | 8 → 8 |
| Horse run | 16.6 → 1.8 | 3.7 → 0.5 | 28 → 33 |
| Fox run | 25.5 → 3.7 | 8.3 → 1.7 | 32 → 38 |

The last column got **worse** in the lion, tiger, horse and fox runs and the elephant walk. The strides are longer and the feet really stop on the ground, so the elbows brake harder on landing.

## Found in the first versions
- Skin tore at the belly and rump of the horse and behind the tiger's thighs. Cause: skin weights that changed abruptly.
- Eyes were flat painted pictures. Mouths were open strips with holes, and loose teeth.
- Runs had short steps. The cats' backs hardly bent and the shoulder blades did not move.
- Elephant: 76 of 107 bones were not connected, among them those that keep the joints full, the eyelids and the ear folds.
- Fox: fur like roof shingles, a seam around the chest, the face of a wolf and a crooked tail.

## Three passes on each animal
| | 1 | 2 | 3 |
|---|---|---|---|
| Lion | new rig, eyes, mouth, mane | inside-out eye, hair through the lips, hind feet lying flat in the walk | push-off from the hock, forelegs reach in the gallop, stray short hairs removed |
| Tiger | new rig, eyes, colour from traffic orange to ochre | yellow paint left under the eye, red lip corners, dragging toes | posture from measured angles, dark flecks on the muzzle removed, paw swat dropped |
| Elephant | every bone connected, hair, lashes | fewer hairs, lashes on the lid edge | lag of the trunk and ears, gaits checked against plate 733 |
| Horse | new rig, hanging tail, strands | hair over the eyes, teeth showing, lumpy tail root | hind hooves pass outside the fore hooves, smoother landing |
| Fox | new face, straight tail, fur | dark crest, lumpy body | sleeping pose with a twisted head made again |

A last pass on all but the elephant: the skin around the eyes and lips drifted off the eyeballs when the head turned and left a white gap. It now belongs to the skull alone. The dark colour on the fox's and tiger's eyelids was extended too.

## Assessment, 0 to 10 (my judgement)
| | Look | Walk and run | Other actions | Face |
|---|---|---|---|---|
| Lion | 5 → 8.5 | 4 → 8 | 5 → 7.5 | 2 → 7.5 |
| Tiger | 5 → 8 | 4 → 8.5 | 5 → 7.5 | 2 → 7.5 |
| Elephant | 8 → 8.5 | 7 → 8 | 5 → 7.5 | 2 → 5.5 |
| Horse | 5 → 7.5 | 4 → 8.5 | 4 → 7 | 2 → 6 |
| Fox | 3 → 7.5 | 4 → 7 | 4 → 7 | 2 → 6.5 |

10 would be a hero animal in a feature film. This is not that: see below.

## Remaining weaknesses
**All**
- No muscle or skin simulation. Skin stretches smoothly, but muscles do not bulge and skin does not slide or wrinkle.
- Forelegs still snap a little on landing in the runs.
- The movements are made by rules and by hand, not captured from real animals. Small irregularities of a living animal are missing.
- Fur is stiff. It follows the skin; only mane, tail and belly swing. Strands show as single blades in extreme close-up.
- Ears, tails and feet can touch or cross the body: there is no collision test apart from the ground.
- File size: masters 9 to 30 MB, web 5 to 13 MB, lite 3 to 6 MB. Not tested on a real phone.

**Lion** The short coat is a picture, not hair. The lower mane can stand off the chest in the gallop.
**Tiger** The forelegs have almost no stripes: the sculpt came that way.
**Elephant** Lips and cheeks move little, so happy and sad look alike: read its mood from ears and trunk. The trunk tip comes near the mouth when it eats, not always into it.
**Horse** The mane is half sculpture, half strands. The root of the tail is too high and bushy. With the mouth wide open the lips look stiff. Folding the forelegs when it lies down is approximate.
**Fox** Still a reshaped wolf: legs too long and body not round enough for a real arctic fox. Feet slide up to 4%, more than the others. It sleeps half curled, not in a closed ring with the tail over the nose.

**Left out** Scratching with a hind leg and a playful paw swat were made and dropped, because the leg looked broken. Elephants do not trot, gallop or jump, so those are missing on purpose. Horse and elephant do not sit.
