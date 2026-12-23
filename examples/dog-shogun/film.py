"""The film itself: the blocking of blocking.py, filmed in the finished sets with final-style light and moving air.

    blender -b --factory-startup --python-exit-code 1 -P film.py -- set bridge              build a set, melt it together, keep it in film/cache (once)
    blender ... -P film.py -- still bridge 34 35:0.8                                        one picture of a shot, at the middle or at a share of its length
    blender ... -P film.py -- half bridge [34 35]                                           every frame, 540 x 960, into film/half
    blender ... -P film.py -- full bridge [34 35]                                           every frame, 1080 x 1920, into film/full
    blender ... -P film.py -- look bridge 34 35:0.8                                         like still, in final quality

One place per run, one run at a time: the computer had 8 GB. A picture that exists is not made again, so a stopped run can go on; delete a shot's pictures to renew it.
"""
import bmesh, bpy, json, math, os, sys, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import previz as P
from previz import A, B, L, S, V, edo
import blocking, places
from shots import SHOTS, pace
from street_test import settings

FILM = os.path.join(HERE, "film")
RIM = {"street": (45, "#FFD9A0"), "room": (60, "#FFE2B4"), "kennels": (60, "#FFE0AE"), "bridge": (38, "#A9C6FF")}
FILL = {"street": (0, "#FFFFFF"), "room": (9, "#FFE9CC"), "kennels": (10, "#FFE9CC"), "bridge": (30, "#D6D2E4")}


def cache(place):
    return P.CACHE if place == "street" else os.path.join(FILM, "cache", place + ".blend")


def build(place):
    col = bpy.context.scene.collection
    places.BUILD[place](col)
    loose = ("near", "moon", "star", "river", "Haze", "Steam", "Mote")
    bpy.context.view_layer.update()
    once = [o for o in col.all_objects if o.type in ("MESH", "CURVE") and o.data.users == 1 and not o.name.startswith(loose)]
    places.flat(once, place)
    for o in [o for o in col.all_objects if o.type == "EMPTY" and not o.children]:
        bpy.data.objects.remove(o)
    os.makedirs(os.path.dirname(cache(place)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=cache(place))
    print("BUILT", place, len(bpy.data.objects), "objects")


def clear_doorway():
    """Takes one basket out of the finished street: Kuma steps out of the shop where it stands (shot 25)."""
    for o in [o for o in bpy.data.objects if o.name.startswith("Street part") and o.data.materials[0].name in ("#4A331C", "#9A794A", "#C69C60", "#E5B46F", "#B28C56")]:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        at = [(v, o.matrix_world @ v.co / S) for v in bm.verts]
        bmesh.ops.delete(bm, geom=[v for v, q in at if math.hypot(q.x - 26.2, q.y - 11.7) < 1.3 and q.z < 1.5], context="VERTS")
        bm.to_mesh(o.data)
        bm.free()


def air(place, col):
    """What hangs in the air of a place all the time."""
    if place == "street":
        edo.mist(col)
        edo.motes(col, 320, 2, (-24, 14))
        edo.steam("Steam far", (-40, -10.8, 2.8), col, (3.4, 3.0, 8.5), 2.4)
        edo.steam("Steam near", (12.2, 8.8, 2.25), col, (2.4, 2.4, 6.0), 2.6)
    elif place == "room":
        edo.motes(col, 420, 3, (-14, 9))
    elif place == "kennels":
        edo.motes(col, 420, 4, (-34, 30))


def petals(place, shot, frames, fps, low):
    """Petals for one shot. None of them ever crosses a face or the captions."""
    span = shot.dur * fps
    u = lambda f: shot.pace(max(0.0, min(1.0, (f - shot.f0) / span)))
    k16 = 16 / 9

    def spot(p, f):
        at, to, lens, _ = shot.eye(u(f))
        q = (to - at).to_track_quat("-Z", "Y").to_matrix().transposed() @ (V(p) - at)
        k = lens / 18 / max(1e-3, -q.z)
        return q.x * k * k16, q.y * k, -q.z, lens

    def clear(f, p):
        x, y, d, lens = spot(p, f)
        if d < 0.6 or max(abs(x), abs(y)) > 1.05:
            return d > -0.6 and d < 0.9   # right at the lens: a blot, not a petal
        size = 0.1 * lens / 18 / d
        if 1 - 2 * low - 0.16 < y < 1 - 2 * low + 0.12 and size > 0.012:
            return True
        for name in shot.people:
            fx, fy, fd, _ = spot(shot.point((name,), u(f)), f)
            r = 0.8 * lens / 18 / fd
            if fd > 0 and d < fd + 0.5 and abs(x - fx) < r * k16 + size * k16 and abs(y - fy) < r + size:
                return True
        return False
    eye = shot.eye(0.5)[0]
    bodies = [lambda t, w=w: shot.part(w, "chest" if w in shot.people else "body", round(u(t * fps + 1), 4)).to_translation() for w in (*shot.people, *shot.dogs)]
    box, n = (((-34, 34), (-11, 12), 11.0), 420) if place == "street" else (((-36, 10), (-9, 26), 9.0), 130)
    return edo.petals(shot.col, frames, fps, bodies[:5], n, box, 5 + shot.n, (tuple(eye), 14), clear)


def lamps(place, shot):
    """A rim from behind and a soft fill from the camera, both on the shot's first person."""
    lead = next(iter(shot.people), None) or next(iter(shot.dogs), None)
    if not lead:
        return
    p, eye = shot.point((lead,), 0.5), shot.eye(0.5)[0]
    back = ((p - eye) * V((1, 1, 0))).normalized()
    side = V((-back.y, back.x, 0))
    for name, (watt, color), at, size in (("rim", RIM[place], p + back * 4.5 - side * 3 + V((0, 0, 4)), 1.2), ("fill", FILL[place], eye + side * 2.5 + V((0, 0, 1.5)), 2.5)):
        if watt:
            lamp = B.area(f"{name} {shot.n}", shot.col, [c * S for c in at], [c * S for c in p], watt, size, B.lin(color)[:3])
            lamp.data.use_shadow = False


def name(f):
    return f"{int(f):05d}" + (f"{f % 1:.2f}"[1:] if f % 1 else "") + ".jpg"


def main():
    import animatic
    args = sys.argv[sys.argv.index("--") + 1:]
    mode, place = args[:2]
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    if mode == "set":
        return build(place)
    cut = json.load(open(os.path.join(P.OUT, "timing.json")))
    # half-size pictures keep the timing they were first made with; animatic.recycled() says which of them the film shows
    timing = cut if mode in ("full", "look") else json.load(open(os.path.join(FILM, "half", "timing.json")))
    shown = sorted({float(name) for name in animatic.recycled(cut)}) if mode == "half" else []
    fps = timing["fps"]
    todo = [(int(a.split(":")[0]), float(a.split(":")[1]) if ":" in a else 0.5) for a in args[2:]] or [(s["n"], 0.5) for s in SHOTS if s["set"] == place]
    assert {n for n, _ in todo} <= {s["n"] for s in SHOTS if s["set"] == place}, f"not all of {todo} are in the {place}"
    bpy.ops.wm.open_mainfile(filepath=cache(place))
    scene = bpy.context.scene
    final = mode in ("full", "look")
    settings(scene, final)
    if not final:   # a third faster with 8 GB of memory, and no visible loss at this size
        bpy.context.preferences.system.gl_texture_limit, scene.eevee.taa_render_samples = "CLAMP_1024", 12
    scene.render.use_persistent_data = True
    if place == "street":
        clear_doorway()
    air(place, scene.collection)
    motes = [o for o in scene.objects if o.name.startswith("Mote")]
    parts = {"sun": next(o for o in scene.objects if o.type == "LIGHT" and o.data.type == "SUN"), "deck": places.deck, "near": [o for o in scene.objects if o.name.startswith("near")]}
    base = (parts["sun"].rotation_euler.copy(), tuple(parts["sun"].data.color), parts["sun"].data.energy)
    out = os.path.join(FILM, {"still": "still"}.get(mode, mode))
    os.makedirs(out, exist_ok=True)
    for n, share in todo:
        t0, k = time.time(), next(k for k in timing["shots"] if k["n"] == n)
        f0, f1 = k["f0"], k["f1"]
        parts["sun"].rotation_euler, parts["sun"].data.color, parts["sun"].data.energy = base
        frames = list(range(f0, f1))
        want = [f0 + round(share * (f1 - f0 - 1))] if mode in ("still", "look") else [f for f in (shown or frames) if f0 <= f < f1 and not os.path.exists(os.path.join(out, name(f)))]
        if not want:
            continue
        shot = P.Shot(n, (f1 - f0) / fps)
        shot.timing, shot.f0, shot.pace = timing, f0, (lambda u, n=n: pace(n, u)) if final else (lambda u: u)
        for o in parts["near"]:
            o.hide_render = n != 34
        getattr(blocking, f"shot{n}")(shot, parts)
        us = [shot.pace((f - f0) / (f1 - f0)) for f in frames]
        cam = shot.bake(frames, us)
        lamps(place, shot)
        gone = petals(place, shot, list(range(f0 - 20, f1)), fps, animatic.LOW.get(n, 0.68)) if place in ("street", "bridge") else 0
        if place == "street" and n not in (50, 51):   # at the notice board the rays only fog the paper
            edo.shafts(shot.col, tuple(shot.eye(0.5)[0]))
            for o in [o for o in shot.col.objects if o.name.startswith("Shaft")]:   # a ray across the lens would fog the picture
                a, b, c, d = (v.co / S for v in o.data.vertices)
                low, line = (a + b) / 2, ((c + d) / 2 - (a + b) / 2).normalized()
                if any(((e - low) - line * (e - low).dot(line)).length < 4 for e in (shot.eye(x)[0] for x in (0, 0.5, 1))):
                    bpy.data.objects.remove(o)
        scene.camera = cam
        scene.frame_set(f0)
        eye = shot.eye(0.5)[0] * S
        for o in motes:   # a speck close to the lens is a blot
            o.hide_render = (o.matrix_world.translation - eye).length < 2.2
        ready = time.time()
        for f in want:
            i, part = int(f) - f0, f % 1
            cam.data.lens = shot.lenses[i] + (part and part * (shot.lenses[i + 1] - shot.lenses[i]))
            scene.frame_set(int(f), subframe=part)
            if hasattr(shot, "each"):
                shot.each(shot.pace((f - f0) / (f1 - f0)), scene, parts)
            path = os.path.join(out, f"{n:02d}.jpg" if mode in ("still", "look") else name(f))
            scene.render.filepath = path if mode in ("still", "look") else path + ".part.jpg"
            bpy.ops.render.render(write_still=True)
            if mode not in ("still", "look"):   # a picture counts only when it is whole
                os.replace(path + ".part.jpg", path)
        shot.drop()
        print(f"SHOT {n} {len(want)} pictures {time.time() - t0:.0f} s ({(time.time() - ready) / len(want):.1f} s each), {gone} petals kept away", flush=True)


if __name__ == "__main__":
    main()
