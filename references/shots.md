# Stage 4: storyboard, acting, camera

## The list (`shots.py`)

A shot starts on a word: `(line, word)`, both counted from 0. So the picture follows any new voice. Average 1.3 to 1.8 seconds, none under 0.35. A shot keeps its number for good; to cut one, set its cue to `None` and take its number out of `sounds.py`. Every camera move has a reason in brackets: follow, reveal, react. No reason, no move. Mix sizes: never three shots of the same size in a row. About a third of the shots do not move.

Then `python3 run.py voice scratch` and `python3 run.py animatic timing`.

## Blocking (`blocking.py`)

Times run from 0 to 1 inside the shot. Places in studs. yaw 0 looks to the front (-Y), 90 to the right of the screen, 270 to the left.

- `s.man(name, keys, faces, looks, kind=, reach=)`. A key is `(time, pose, x, y, yaw, {options})`. Poses: `stand, wide, bow, lean, back, kneel, seiza, kowtow, floor, run`. More than 0.7 studs between two keys becomes a walk, about 3 to 5 studs a second.
- `px` is the person's own left arm, `nx` the right: `(forward, outward, elbow)` in degrees. Better: `reach={"px": point over time}`; the body steps closer if the arm is too short.
- `s.thing(kind, (time, "at", x, y, z, rx, ry, rz))` or `(time, "ivan.hand_px", offset, turn)`. Two entries hand a thing over.
- `s.cam((time, eye, target, lens), ...)`, `shake=[(time, size)]` for a hit. `s.at("word")` gives the moment a word is spoken; do not use it in a shot that has a `PACE`.
- `film.py` makes the picture portrait: the picture is tall, so people side by side need depth, one nearer than the other.

## Acting that reads

1. Before a move the body winds up, after it it overshoots and settles. The engine does that between two keys at least 0.2 s apart.
2. One idea a shot. First the eyes move, then the head, then the body: give the look an earlier time than the pose.
3. **Faces must be seen.** Side on, the near arm covers the face. Act with the arm farther from the lens, turn people about three-quarters, let them look a little past their partner towards the lens. `check` reports a hidden face.
4. Others react a few frames after the hero, each a little later.
5. A joke needs stillness: hold the camera and everybody else.
6. The hero moves in one direction of the screen; the law comes from the other.

## Order of work

Block five to eight shots, `film sheet`, look, correct, go on. Then `python3 run.py check` until `FAULTS 0`. A face hidden on purpose: `s.hidden = ("guard",)`. The check does not see a dull shot, a hand through a table, or an empty picture: look at the sheet for that.

A place that is not built yet gets a stand-in in `places.py` under its final name: a ground `panel`, plain boxes for walls and doors at the right size, `kit.sky` and one `kit.sun`. It is replaced in stage 5.

Then `film rough PLACE` for each place, `animatic cut`. Look at the cut's pictures at each caption: does the caption cover a face or a sign? Lower it with `LOW` (the normal height is `centre` in `brand.py`). An action too early or late for its word: `PACE`.

Show `animatic/animatic.mp4` and say that the voice is only a stand-in.
