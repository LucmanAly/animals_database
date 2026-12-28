# Lantern Hollow

Nine Halloween characters in three families. Each file contains one 10-second dance at 24 frames per second. Choose a solo to put one character at the origin, or a family scene for the three dancers together with their animated props.

| Family | Dance | Mommy | Child | Daddy |
| --- | --- | --- | --- | --- |
| Zombie | Garden Shuffle | Dahlia | Bud | Moss |
| Skeleton | Moonbone Swing | Viola | Pip | Otto |
| Vampire | The Velvet Ball | Vesper | Fig | Lucien |

<img src="Lantern-Hollow-Families.jpg" alt="The zombie gardeners, skeleton musicians and vampire family in a moonlit forest" width="490">

## Animated models

### Zombie family

| Model | GLB | USDZ |
| --- | --- | --- |
| Dahlia | [Dahlia.glb](zombie/Dahlia.glb) | [Dahlia.usdz](zombie/Dahlia.usdz) |
| Bud | [Bud.glb](zombie/Bud.glb) | [Bud.usdz](zombie/Bud.usdz) |
| Moss | [Moss.glb](zombie/Moss.glb) | [Moss.usdz](zombie/Moss.usdz) |
| Zombie Family | [Zombie-Family.glb](zombie/Zombie-Family.glb) | [Zombie-Family.usdz](zombie/Zombie-Family.usdz) |

### Skeleton family

| Model | GLB | USDZ |
| --- | --- | --- |
| Viola | [Viola.glb](skeleton/Viola.glb) | [Viola.usdz](skeleton/Viola.usdz) |
| Pip | [Pip.glb](skeleton/Pip.glb) | [Pip.usdz](skeleton/Pip.usdz) |
| Otto | [Otto.glb](skeleton/Otto.glb) | [Otto.usdz](skeleton/Otto.usdz) |
| Skeleton Family | [Skeleton-Family.glb](skeleton/Skeleton-Family.glb) | [Skeleton-Family.usdz](skeleton/Skeleton-Family.usdz) |

### Vampire family

| Model | GLB | USDZ |
| --- | --- | --- |
| Vesper | [Vesper.glb](vampire/Vesper.glb) | [Vesper.usdz](vampire/Vesper.usdz) |
| Fig | [Fig.glb](vampire/Fig.glb) | [Fig.usdz](vampire/Fig.usdz) |
| Lucien | [Lucien.glb](vampire/Lucien.glb) | [Lucien.usdz](vampire/Lucien.usdz) |
| Vampire Family | [Vampire-Family.glb](vampire/Vampire-Family.glb) | [Vampire-Family.usdz](vampire/Vampire-Family.usdz) |

## Playback

- For Blender or Three.js, load the GLB with vertex colors enabled. In Three.js, use an `AnimationMixer` on the loaded scene and play `gltf.animations[0]`. The characters face +Z with Y up.
- For iPhone and iPad, save a USDZ to Files and open it in Quick Look. The USDZ files include color textures and use one tenth of the GLB scale for tabletop display.
- Each loop uses frames 0 through 239, with the starting pose repeated at frame 240. Motion is keyed on named objects. These models play independently of the animal clips in `play.js`.
- The forest lighting and backdrop belong to the portrait. The models are silent and ready to place in another scene.

Paths in [catalog.json](catalog.json) are relative to this directory. The [main catalog](../../catalog.json) lists the collection separately from the 40 animals. See [credits](../../CREDITS.md) for provenance.
