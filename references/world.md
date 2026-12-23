# Stages 3 and 5: places and textures

The look: blocky toy people in a world that seems photographed. The people are smooth and clean; the place has grain, seams, wear and dirt. That contrast is the style, so never leave a wall or a floor in one flat colour.

## How a place is built

Copy the pattern of `yard` in `places.py`. In this order:

1. **Collect three to five references** of the real place and time (museum photos, prints). Write in one line each what makes it recognisable: the roof, the gate, the ground. Nothing from memory alone.
2. **Ground.** `real("dirt_floor", tint, uv=False, scale=0.42, weather=0.9, tinted=False)` on a panel larger than any view.
3. **Big shapes from single pieces of wood.** `Boards(seed)`: `add(kind, size, place, turn)`, then `finish(name, col)`. Kinds: `dark, grey, pale, tan`. Every board shows its own board of the photo. Plaster walls: `panel(name, size, place, col, plaster("clay"))`. On a plain `B.box` use `real(..., uv=False, tinted=False)`, or it comes out black.
4. **Repeat with `stamp` and `lay`.** Build a house, barrel or tree once, place it many times, turned and scaled. This is what keeps rendering fast.
5. **Signs.** `sign(name, lettering("TWO|LINES", aspect=w/h), (w, h), place, col)`. English, two or three words, large. Foreign words must be checked by a source before they are painted.
6. **Life at the edges:** `grasses()`, `stones()`, barrels, bales, ropes, gathered along walls, thin in the open. Leave the place where people act empty.
7. **Behind it all** something far: roofs, trees, hills. No view may end in a bare horizon.
8. **Light.** Exactly one `kit.sun`, low (12 to 46 degrees) and from the side, plus `kit.sky` and thin `kit.mist`. Rim and fill for the people go in `SETS`. Each place gets its own hour and colour, and the most important one a colour that no other has.

Sizes: a grown-up is 5.2 studs tall, a door 6.5 to 7, a room 9 to 11, a street 20 wide.

## Textures

`library/polyhaven` has eight CC0 textures, two models and one sky: weathered_planks, wood_planks_grey, hinoki_planks, dirt_floor, clay_plaster, beige_wall_001, rough_linen, sakura_bark; stones and grass; a cloudy blue sky. `kit.real(name, tint, ...)` makes a material: `tint` colours it, `dye=True` keeps only the weave (cloth in any colour), `splash` adds mud near the ground, `weather` adds stains, `see` lets light through.

For stone, brick, thatch, tile or snow first try `look.pbr()` for things far away. For anything near the lens get a real texture from polyhaven.com: 2k Diffuse, nor_gl and Rough as JPG, saved as `assets/polyhaven/tex/NAME/NAME_Diffuse_2k.jpg` and so on. The list with sizes and checksums is `https://api.polyhaven.com/files/NAME`. Give the user the names and the total size, and wait for the yes. Then log it in `assets/ASSETS.md`.

## Traps

- Two faces in the same plane flicker. Boards avoid it by themselves; anything else needs 0.02 studs between.
- Sun power above 11 with a pale ground burns the picture out. Look at a face in the sun before you go on.
- `kit.roof` lays bamboo poles and stones on the shingles; for other countries pass `weights=False`. `kit.eave` and the `curtain` prop are Japanese shop parts.
- Things that move by themselves (`cloth` in the wind, `steam`, `motes`) go in the place's `air` function, not in `build`, which melts and freezes everything. `air` is not in `sheet` and `rough`.
- Trees and grass cost more time than any quality setting. 16 trees near the lens doubled a render.
- `film set` must run again after every change, or you look at the old place.
- Things called `near ...` stay separate, so that one shot can hide them.

## Show

Give two or three shots `set` = the new place, run `animatic timing`, `film set PLACE`, `film look PLACE N`. Show two or three `film look` pictures with people in them: the widest view, and one close enough to judge the wood and the ground. Compare them with `examples/demo.jpg` first; if the place looks emptier or flatter, go on working before you show it.
