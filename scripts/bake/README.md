# Baked light

A room's soft light can be worked out in Blender ahead of time instead of being guessed at live. `src/engine/Baked.ts`
loads the result, two small pictures for each room in `src/bakes/`:

- `<room>.light.webp`: the light that reaches each wall, floor and ceiling from the lamps and windows, and what bounces.
- `<room>.room.webp`: the view all round from the middle of the room, which polished surfaces reflect.

The sun's direct light is not in the pictures. It stays live, so moving things still cast shadows.

So far only the café hall uses this (`src/worlds/amelie/sets/cafe.ts`).

## Baking

Bake again when the room's walls, furniture, lamps or sun change. It takes about 3 minutes on 4 cores.

```bash
pip install bpy pillow
npm run dev
node scripts/bake/dump.mjs amelie cafe -285 /tmp/cafe.json
python scripts/bake/bake.py cafe /tmp/cafe.json --samples 40
```

`dump.mjs` needs Playwright, like `scripts/shoot.mjs`. It writes out the room's triangles and colours as the game built
them, without the characters. The strength of each room's sun, lamps and windows is in `ROOMS` in `bake.py`. The sun
there should be the one in the world's lighting keys times the `sun` option of the room's materials.

To see a room without its pictures, add `bakes=0` to a `shot.html` address.

## Adding a room

1. Make its walls from boxes, give them `bakedMaterial(room, box, { patch: true, ... })`, and pass them to `layLight`.
2. Give its furniture `bakedMaterial` without `patch`.
3. Name the room's group, add it to `ROOMS`, bake, and list it in the world's `bakes`.
