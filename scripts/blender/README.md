# Model kits

The furniture, street pieces, rocks, desert plants and some of the Ghibli world's characters are modelled by Python scripts in Blender and saved as small
model files that the game loads. Everything else in the game is still built in the browser. The furniture, street
and land pieces are generic; none copies a film's prop.

| Kit | What is in it | Used by |
| --- | --- | --- |
| `furniture` | bistro chair and table, bar stool, bench, bar front, bottle shelves, cup, wine, palm, coat stand, globe lamp | Amélie |
| `cafe` | coffee machine, display counter, shop window, ceiling beam | Amélie |
| `roofs` | chimney wall and stack, dormer, roof window, vents, aerial, roof terrace, parked car | Amélie |
| `room` | bookcase, television set, quilt, window leaf, curtain pole | Amélie |
| `home` | wardrobe, dresser, nightstand, iron bed, armchair, sofa, radiator, vase, table lamp, skirting, cornice | Amélie, Zubrowka |
| `street` | lamp post, bollard, park bench, crate, barrel, luggage, porter's trolley, tub tree, flower bucket | Amélie |
| `catbus` | the Catbus in pieces: body, head, two rows of teeth, whiskers, ear, eye, leg, tail, mouse, sign | Catbus to Anywhere |
| `totoro` | body, arm, foot and ear, each also as `_small` with larger, fewer tufts for Chu and Chibi | Catbus to Anywhere |
| `castle` | the parts of Howl's castle that stand out from its painted walls, and its legs | Catbus to Anywhere |
| `spirits` | No-Face's cloak, mask and arm; the Radish Spirit's body and arm | Catbus to Anywhere |
| `robot` | the robot of Laputa in pieces: head, body, arm and leg segments, fingers, patches of moss, a nest | Catbus to Anywhere |
| `haku` | the dragon's head and legs (his body and mane are drawn in code, so that they can bend) | Catbus to Anywhere |
| `howl` | everything that furnishes the room in Howl's castle, in one piece, and a door leaf | Catbus to Anywhere |
| `aburaya` | the bathhouse: tiled roofs, timber and balconies, the entrance porch, a stone lantern, tubs | Catbus to Anywhere |
| `land` | boulders with and without snow, slab, crag, saguaros, barrel cactus, log | Zubrowka |

The Amélie and Zubrowka kits are 95 to 220 KB to download, `castle` and `totoro` 320 to 380 KB, `catbus` about 590 KB, `spirits`, `robot` and `haku` 110 to 125 KB, `howl` about 330 KB and `aburaya` about 400 KB, and a world only loads the kits it names.

## Building

Blender itself is not needed, only its Python module:

```bash
pip install bpy
```

```bash
python scripts/blender/build.py
```

Name kits to build only those (`build.py home street`). It takes 5 to 30 seconds a kit. The results go to
`src/models/<kit>.kit` and are committed, so nobody needs `bpy` to run or build the game. `--blend` also saves
`scripts/blender/<kit>.blend` for looking at the models in Blender. Packing runs `npx @gltf-transform/cli`, which
is downloaded the first time.

## Adding a model

1. Write a function in `kits/<kit>.py` that draws on a `Model` (`box`, `lathe`, `tube`, `prism`, `grid`, `cushion`,
   `ribbed`; see `kit.py`), and call `both(name, fn)` in that file's `build()`.
2. Build the kit, and add the model's colours to `LOOKS` in `src/dev/models.ts`.
3. Look at it in `/gallery.html?w=models&c=<kit>` with the dev server running. `c=<kit> far` shows the simple versions.
4. Place it with `placeModel(name, look, placements)` or `model(name, look, scale)` from `src/engine/Models.ts`, and
   name the kit in the world's `models` list.

A new kit also goes in the `Kit` type in `src/engine/Models.ts`.

## Creatures

`pelt.py` has the tools for furry and organic shapes. A body is a distance function made of soft blobs (`ellipsoid`,
`capsule`, `blend`, `carve`); `surface` finds its skin, and `Pelt.fur` lays tufts of fur over it. Each tuft is a curved leaf
of three triangles that runs with the coat (`flow`) and takes a slot, length and width from `look`. It is lit with the
normal of the skin under it, so a coat shades as one soft shape.

A creature is modelled in pieces, each with its origin at the joint that moves it. `skinModels` (`src/engine/SkinModel.ts`)
puts the pieces on a `Rig` and merges them into one skinned mesh per material: the whole Catbus is two draw calls and a sign.
These shapes are written down twice and must stay the same: the Catbus's mouth line (`mouth_line` in `kits/catbus.py`,
`mouthLine` in `catbus.ts`) and Totoro's outline (`BODY` in `kits/totoro.py` and `totoro.ts`). So are No-Face's outline
(`NOFACE` in `kits/spirits.py` and `spirits.ts`) and the bathhouse's floors (`TIERS` in `kits/aburaya.py`, `tiers` in `bathhouse.ts`).

## How the models are made

- Axes are the game's: x right, y up, +z towards the viewer. Units are metres. The origin is on the floor, and the
  front faces +z. The hanging lamp and the cornice have theirs at the ceiling.
- Parts belong to named slots (`wood`, `metal`, `seat`). The game fills each slot with a colour or a material, so one
  chair can be painted differently in two places.
- Vertex colour holds a grey shade only: soft shadow where parts meet, worked out by casting rays, and slightly
  lighter edges. It multiplies the slot's colour.
- `both` makes two versions: `name`, and `name@1` with fewer segments for copies further away. `Model.seg` and `self.q`
  scale the segment counts. `rock` makes its simpler version by reducing the same boulder further.
- A `.kit` is a gzipped `.glb` with meshopt compression. `gunzip -c home.kit > home.glb` opens one in other tools.
