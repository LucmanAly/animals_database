# Groups 5–11

The checked-in GLBs and JSON clips work without the build tools. To regenerate an original mesh and its clips, run from the repository root with NumPy, SciPy and Pillow installed.

```sh
python rigging/wild.py ostrich
python moves/wild_audio.py ostrich
python rigging/refine.py
python moves/feeding.py
python check.py --credits
python rigging/check_contacts.py
python rigging/check_wild.py
```

The audio builder also needs FFmpeg. It makes effects only. It does not replace the field recordings. It writes synthetic calls for the seal, walrus and whale to effect.mp3 to keep those files separate from the held recordings.

## Contact conventions

Run `refine.py` after rebuilding base meshes and clips. It adds missing joints and upgrades the original clips. Running it again on the revised clips skips them. The feeding builder regenerates all 20 designed feeding tracks. Renderers should use the optional `meal` data in the eat clip with `contact.js`, binding accessories before the first call to play. The model stays in place. For travel, multiply stride by body height and advance along travelAxis, which defaults to z. The crabs move sideways along x. The stance fraction is the part of each cycle that a limb is planted.

## Imported shapes

Each imported source GLB had CC0-1.0 metadata. These are AI-assisted meshes from Grab3D. See CREDITS.md for model pages. Obtain the GLB from the corresponding page and compare its SHA-256 to the value below before regenerating a rig. Keep the large originals outside the checkout. Changed downloads need a fresh license and rig check.

| Catalog ID | Source filename | Original SHA-256 |
|---|---|---|
| meerkat | meerkat.glb | `62ac975f534a80bde96a4743d6e332d91bfa8107cdd1c65c4533a265f3c4e93d` |
| turtle | sea-turtle.glb | `6dd9de4459fb02b567a1e07eb142c70ced4305ca87b4d0479a53a28f8eb03b94` |
| seal | seal.glb | `c57b156060292757daa4e87658dd5627778bc2187b5884e66145ebd57de41661` |
| dolphin | dolphin.glb | `f974e6a33796161ba0cf0b1a18b9435ad9ba3dc7e72fe61b75491bf0273778be` |
| whale | humpback-whale.glb | `87367750a87132ff11c2c208348147c2b727bda2f4df9e7135af334dc078348f` |
| shark | great-white-shark.glb | `7524e5a6fb410e5d5246dc4a96789c1303857fa0344f97d02dd73bb7d529f7c6` |
| octopus | octopus.glb | `23b343b71be34672a25b8107abb6a91d54d712eb98061e85d05f8082920521e0` |
| butterfly | butterfly.glb | `9afa2d440d0dd05bd54c52dd27cf295960401973c789f1d74f02aaca5946b27a` |
| redcrab | crab.glb | `6aebb245bc9faf7934dd44af26b2303d0021692ff2f680cd4105c6001cb7a77f` |
| jellyfish | jellyfish.glb | `1aff1fc50a7ab787d416fef5a10e28906abe926b17072cb1d1df873251de42bc` |
| littlefish | clownfish.glb | `276a0870343ca8e554ad5042d4aec69094c2a86170a41b19043f1bc63a039255` |

The optional preparation script lists the Node dependencies. For example, with sea-turtle.glb in the sibling src directory, run the following.

```sh
export ANIMAL_SRC=../src
node rigging/prepare/wild.mjs sea-turtle
python rigging/wild.py turtle
python rigging/refine.py
```

The animation builder expects a single triangle primitive with one JPEG texture for imported meshes. Original shapes use vertex colors. Loop timing and the in-place poses live in wild.py. The generator does not assign approval status. Recheck credits and keep regenerated work in draft pending review.

For the current sloth and walrus, run `python rigging/collection.py sloth walrus` after any legacy generation or refinement. This supersedes the older shapes, grips and motion tracks.
