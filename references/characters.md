# Stage 2: characters and props

## Bodies

`blocky.jointed()` builds one person with working hips, knees, ankles, elbows and wrists. The measures were checked against the Roblox rigs and are fixed. In studs (1 stud = 0.35 m): torso 2 x 2 x 1, arms and legs 1 x 2 x 1, a small round head; joints above the floor: ankle 0.25, knee 1.18, hip 2.0, waist 2.4, elbow 3.04, shoulder 3.76, neck 4.0. A big head or thin arms is a fault.

## Costume

Everything is an entry in `LOOKS` in `cast.py`:

- `skin, shirt, pants, trim, sash`: colours. Two people in one shot need clearly different shirt colours. Keep one strong colour for the hero in the whole film.
- `outfit`: the drawn shirt front: `rubakha, kaftan, coat, apron, hanten, suit` or `None`. A new one is an SVG branch in `decals.shirt_svg()`.
- `boots`: a colour gives closed shoes; without it the person wears straw sandals, which is wrong almost everywhere but old Japan.
- `hair` (`short, bowl, curly, topknot`), `hat` (`fur, guard, tiara, mitre, cap, top`), `beard` (`small, big, huge`), each with its colour (`top` is always black). With a hat only the hair below the rim is made, so no `topknot` under a hat.
- The same person older or changed is a second entry with the same clothes: `dict(IVAN, beard="huge")`.

New hair or hats: thick tapered locks over a smooth cap (`tube` with `radii`), domes and cylinders with a bevel. No strands, no flat cards.

## Faces

Drawn pictures on the head, 20 of them: `smile, neutral, happy, smug, relieved, worried, suspicious, angry, shocked, terrified, sneeze, rage, shriek, evil, dead, cry, strain, ouch, yell, determined`. `python3 engine/decals.py` prints the path of a page that shows them: open it in a browser and look. Change the face on the exact moment of the reaction, often in the middle of a shot. Eyes that glance aside: `(time, "neutral", 12)` in the face list; 20 for wide eyes, minus for the other side. This works for smile, smug, worried, suspicious, angry, shocked, neutral and determined.

## Props

`shot.thing(kind, ...)` already knows: pole, fish, notice, board, brush, seal, knife, hammer, coin, tub, basket, fishbasket, baby, cloth, lantern, strip, bill, scroll, roll, ledger, tray, cushion, cart, grill, fan, curtain, puff, ember, firefly. `notice` and `board` need `arg=(width, height, "TEXT")`. A new one is a function in `cast.PROPS`; its origin is the point where a hand holds it. Props are a little too big on purpose: they must read on a phone.

The dog (`shot.dog`) can stand, sit, lie, put his paws up, pull, trot and chew. Colours in `cast.DOGS`.

## Show

Block the cast as `shot1` and `shot2` in `blocking.py`, on the demo's `yard`; then `python3 run.py film set yard` and `python3 run.py film look yard 1 2`. The pictures are in `film/look/`. Show the main people side by side, facing the lens, and the hero in three-quarter view with a prop. Ask about proportions, colours and who is who.
