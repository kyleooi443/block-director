"""Films the shots of blocking.py in the places of places.py. Run it through run.py, which finds Blender.

    python3 run.py film set yard                 build a place, melt it together, keep it in film/cache (again after every change to places.py)
    python3 run.py film sheet yard [1 2]         three small pictures of each shot: first, middle, last
    python3 run.py film rough yard [1 2]         every second frame, small and quick, for the animatic
    python3 run.py film still yard 1 2:0.8       one half-size picture of a shot, at the middle or at a share of its length
    python3 run.py film look yard 1 2:0.8        the same in final quality
    python3 run.py film half yard [1 2]          every frame, 540 x 960
    python3 run.py film full yard [1 2]          every frame, 1080 x 1920

One place per run and one run at a time: 8 GB of memory is not enough for two. A half or full picture that exists is not made again, so a
stopped run can go on; delete a shot's pictures to renew it. A run keeps the code it started with.
"""
import bpy, json, math, os, sys, time
sys.dont_write_bytecode = True
ENGINE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(ENGINE)
sys.path[:0] = [ROOT, ENGINE]
import animatic, blocking, blocky as B, kit, look as L, places, stage
from shots import SHOTS, pace

S, V = B.STUD, stage.V
OUT, FILM = os.path.join(ROOT, "animatic"), os.path.join(ROOT, "film")
STILLS = ("sheet", "still", "look")


def cache(place):
    return os.path.join(FILM, "cache", place + ".blend")


def build(place):
    col = bpy.context.scene.collection
    places.SETS[place]["build"](col)
    bpy.context.view_layer.update()
    kit.flat([o for o in col.all_objects if o.type in ("MESH", "CURVE") and o.data.users == 1 and not o.name.startswith("near")], place)   # few big meshes draw three times faster
    for o in [o for o in col.all_objects if o.type == "EMPTY" and not o.children]:
        bpy.data.objects.remove(o)
    os.makedirs(os.path.dirname(cache(place)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=cache(place))
    print("BUILT", place, len(bpy.data.objects), "objects")


def settings(scene, mode):
    r, e, small = scene.render, scene.eevee, mode in ("sheet", "rough")
    final = mode in ("full", "look")
    r.engine = "BLENDER_EEVEE"
    e.taa_render_samples = 6 if small else 24 if final else 12   # 48 looked the same as 24
    e.use_raytracing, e.shadow_resolution_scale = not small, 0.25 if small else 1.0
    e.use_volumetric_shadows, e.volumetric_tile_size, e.volumetric_samples = not small, "4" if final else "8", 64
    e.volumetric_start, e.volumetric_end = 0.3, 60
    r.resolution_x, r.resolution_y = (1080, 1920) if final else (540, 960)
    r.use_motion_blur, r.motion_blur_shutter, r.use_persistent_data = not small, 0.5, True
    r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 92
    scene.view_settings.look = "AgX - Medium High Contrast"
    if not final:
        bpy.context.preferences.system.gl_texture_limit = "CLAMP_1024"
    if not small:
        L.glow(threshold=1.6, strength=0.22, size=8)


def lamps(place, shot):
    """A rim from behind and a soft fill from the camera, both on the shot's first person."""
    lead = next(iter(shot.people), None) or next(iter(shot.dogs), None)
    if not lead:
        return
    p, eye = shot.point((lead,), 0.5), shot.eye(0.5)[0]
    back = ((p - eye) * V((1, 1, 0))).normalized()
    side = V((-back.y, back.x, 0))
    for name, at, size in (("rim", p + back * 4.5 - side * 3 + V((0, 0, 4)), 1.2), ("fill", eye + side * 2.5 + V((0, 0, 1.5)), 2.5)):
        watt, color = places.SETS[place].get(name, (0, "#FFFFFF"))
        if watt:
            lamp = B.area(f"{name} {shot.n}", shot.col, [c * S for c in at], [c * S for c in p], watt, size, B.lin(color)[:3])
            lamp.data.use_shadow = False


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    mode, place = args[:2]
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    if mode == "set":
        return build(place)
    cut = json.load(open(os.path.join(OUT, "timing.json")))
    timing = animatic.made(cut) if mode == "half" else cut   # half-size pictures keep the timing they were first made with, so that they can be used again
    if mode == "full":
        animatic.same_timing(cut)
    shown = sorted({float(x) for x in animatic.recycled(cut)}) if mode == "half" else []
    fps = timing["fps"]
    here = [s["n"] for s in SHOTS if s["set"] == place]
    todo = [(int(a.split(":")[0]), float(a.split(":")[1]) if ":" in a else 0.5) for a in args[2:]] or [(n, 0.5) for n in here]
    assert {n for n, _ in todo} <= set(here), f"not all of {todo} are in {place}, which has {here}"
    bpy.ops.wm.open_mainfile(filepath=cache(place))
    scene = bpy.context.scene
    settings(scene, mode)
    if mode not in ("sheet", "rough") and places.SETS[place].get("air"):
        places.SETS[place]["air"](scene.collection)
    motes = [o for o in scene.objects if o.name.startswith("Mote")]
    sun = next(o for o in scene.objects if o.type == "LIGHT" and o.data.type == "SUN")
    parts = {"sun": sun, "near": [o for o in scene.objects if o.name.startswith("near")]}   # "near ...": things blocking.py may hide
    base = (sun.rotation_euler.copy(), tuple(sun.data.color), sun.data.energy)
    out = os.path.join(OUT, "frames" if mode == "rough" else "sheet") if mode in ("sheet", "rough") else os.path.join(FILM, mode)
    os.makedirs(out, exist_ok=True)
    for n, share in todo:
        t0, k, now = time.time(), next(k for k in timing["shots"] if k["n"] == n), next(k for k in cut["shots"] if k["n"] == n)
        f0, f1 = k["f0"], k["f1"]
        sun.rotation_euler, sun.data.color, sun.data.energy = base
        for o in parts["near"]:
            o.hide_render = False
        frames = list(range(f0, f1))
        path = lambda f: os.path.join(out, f"{n:02d}{''}.jpg" if mode in ("still", "look") and share == 0.5 else f"{n:02d}-{share:.2f}.jpg" if mode in ("still", "look") else f"{n:02d}-{f - f0:03d}.jpg" if mode == "sheet" else animatic.name(f))
        want = {"sheet": sorted({f0, (f0 + f1) // 2, f1 - 1}), "rough": list(range(f0 + f0 % 2, f1, 2))}.get(mode) or \
            ([f0 + round(share * (f1 - f0 - 1))] if mode in STILLS else [f for f in (shown or frames) if f0 <= f < f1 and not os.path.exists(path(f))])
        if not want:
            continue
        shot = stage.Shot(n, (f1 - f0) / fps)
        was = k.get("was")   # a picture added later must match its neighbours, so the shot keeps the words it was first made with
        shot.timing, shot.f0, shot.dur = ({**cut, "lines": was["lines"]}, was["f0"], (f1 - f0) / fps) if was else (cut, now["f0"], (now["f1"] - now["f0"]) / fps)
        paced = (lambda u: u) if mode == "half" else (lambda u: pace(n, u))   # animatic.recycled() paces the half-size pictures
        getattr(blocking, f"shot{n}")(shot, parts)
        us = [paced((f - f0) / (f1 - f0)) for f in frames]
        cam = shot.bake(frames, us)
        lamps(place, shot)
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
                shot.each(us[i], scene, parts)
            scene.render.filepath = path(f) + ".part.jpg"
            bpy.ops.render.render(write_still=True)
            os.replace(path(f) + ".part.jpg", path(f))   # a picture counts only when it is whole
            if mode == "rough" and f + 1 < timing["frames"]:   # on twos: the next frame is the same picture
                with open(path(f), "rb") as a, open(path(f + 1), "wb") as z:
                    z.write(a.read())
        shot.drop()
        print(f"SHOT {n} {len(want)} pictures {time.time() - t0:.0f} s ({(time.time() - ready) / len(want):.1f} s each)", flush=True)


if __name__ == "__main__":
    main()
