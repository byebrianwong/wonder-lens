# Model kits

The furniture, street pieces, rocks and desert plants are modelled by Python scripts in Blender and saved as small
model files that the game loads. Everything else in the game is still built in the browser. The models are original,
generic pieces; none copies a film's prop.

| Kit | What is in it | Used by |
| --- | --- | --- |
| `furniture` | bistro chair and table, bar stool, bench, bar front, bottle shelves, cup, wine, palm, coat stand, globe lamp | Amélie |
| `cafe` | coffee machine, display counter, shop window, ceiling beam | Amélie |
| `roofs` | chimney wall and stack, dormer, roof window, vents, aerial, roof terrace, parked car | Amélie |
| `room` | bookcase, television set, quilt, window leaf, curtain pole | Amélie |
| `home` | wardrobe, dresser, nightstand, iron bed, armchair, sofa, radiator, vase, table lamp, skirting, cornice | Amélie, Zubrowka |
| `street` | lamp post, bollard, park bench, crate, barrel, luggage, porter's trolley, tub tree, flower bucket | Amélie |
| `land` | boulders with and without snow, slab, crag, saguaros, barrel cactus, log | Zubrowka |

Each kit is 95 to 220 KB to download, and a world only loads the kits it names.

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
