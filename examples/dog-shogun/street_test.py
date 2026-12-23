"""Stage 3: the finished market street with its final light and everything that floats in the air.

    blender -b --factory-startup --python-exit-code 1 -P street_test.py -- still hero stall [full]     single pictures, one per view
    blender ... -P street_test.py -- render [full]                                                     the moving shot, then an mp4
"""
import bpy, math, os, subprocess, sys, time
from mathutils import Matrix, Vector
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "lib")]
import act as A, blocky as B, dog as D, edo, look as L
from act import Foot, Track
from rig_test import make_fish

S, V = B.STUD, Vector
FPS, N = 30, 180
FRAMES = list(range(1, N + 1))
T = [(f - 1) / FPS for f in FRAMES]

# ---------- the moving shot: the camera pulls back from the sign and finds the street; the dog runs out of it with a fish ----------

soft = lambda track, w=0.12: (lambda t: sum((V(track(t + w * k / 3)) for k in range(-3, 4)), V((0, 0, 0))) / 7)
cam_at = soft(Track((0.0, (16.6, 2.4, 4.5)), (0.35, (16.7, 2.4, 4.5)), (2.7, (22.6, 5.0, 2.7)), (6.0, (22.9, 5.0, 2.6))))
cam_to = soft(Track((0.0, (5.0, 5.1, 4.9)), (0.35, (5.0, 5.1, 4.9)), (2.7, (2.0, 2.5, 4.3)), (6.0, (2.0, 2.5, 4.2))))
KUMA = (9.4, 3.9)


def way(s):   # down the street and past the left of the lens
    x = s - 22
    u = max(0.0, min(1.0, (x - 4) / 18))
    y = 0.4 + 2.6 * A.EASE["io"](u)
    d = 2.6 * 6 * u * (1 - u) / 18
    return x, y, 90 + math.degrees(math.atan(d))


ran = Track((0.0, 0.0), (1.0, 5.0, "in"), (5.2, 47.0, "lin"), (6.0, 55.0, "lin"))
run = D.Run(way, lambda t: sum(ran(t + 0.06 * k / 3) for k in range(-3, 4)) / 7)


def cast(col):
    """Kuma calls his wares, sees the dog go by with his best fish, and is too late."""
    fish = make_fish("Stolen fish", "#D2483A", col)
    fish.scale = (1.3,) * 3
    hound = D.build("Dog", col)
    ears, wag = A.spring([22 + 20 * (run.body(t)[0].z - 0.93) * 4 for t in T], 1 / FPS, 4.0, 0.3), lambda t: 8 * math.sin(t * 15)
    dog = D.Dog(lambda t: run.body(t)[0], lambda t: run.body(t)[1], lambda t: run.body(t)[2], lambda t: V((run.body(t)[1][0] + 14 * math.exp(-((t - 3.45) / 0.28) ** 2), 2, 0)),
                lambda t: 12.0, lambda t: ears[max(0, min(N - 1, round(t * FPS)))], lambda t: 0.15, lambda t: (40, wag(t)), run.foot)
    poses = [D.solve(dog, t) for t in T]
    A.bake_rig(hound, poses, FRAMES, D.TREE)
    bite = Matrix.Translation((0, -0.86, -0.25)) @ Matrix.Rotation(math.radians(8), 4, "Y")
    A.bake(fish, [p["head"] @ bite for p in poses], FRAMES)
    kx, ky = KUMA
    faces = [(0.0, "happy"), (2.5, "smile"), (3.2, "neutral"), (3.42, "shocked"), (4.15, "yell"), (5.08, "neutral")]
    kuma = B.jointed("Kuma", col, hair="topknot", band="#F3EAD8", faces=list(dict.fromkeys(f for _, f in faces)))
    hips = Track((0.0, (kx, ky, 1.97)), (0.9, (kx, ky, 1.94)), (1.1, (kx, ky, 2.0)), (1.6, (kx, ky, 1.96)), (2.1, (kx, ky, 2.0)), (3.3, (kx, ky, 1.97)), (3.42, (kx - 0.15, ky + 0.1, 2.0), "out"), (3.7, (kx - 0.1, ky + 0.1, 1.88)),
                 (4.05, (kx + 0.4, ky - 0.4, 1.84)), (4.35, (kx + 0.8, ky - 0.65, 1.68)), (4.85, (kx + 0.75, ky - 0.6, 1.76)), (5.2, (kx + 0.7, ky - 0.57, 1.66)), (6.0, (kx + 0.7, ky - 0.57, 1.68)))
    turn = Track((0.0, (72, 0, 0)), (3.3, (72, 0, 0)), (3.6, (62, -4, 0)), (4.35, (70, 14, 0)), (4.85, (70, 9, 0)), (5.2, (74, 4, 0)), (6.0, (74, 5, 0)))
    waist = Track((0.0, (0, 0, 0)), (0.85, (0, 6, 0)), (1.05, (0, -9, 0)), (1.5, (0, 0, 0)), (1.9, (0, 5, 0)), (2.1, (0, -9, 0)), (2.6, (0, 0, 0)), (3.3, (0, 0, 0)), (3.45, (0, -10, 0), "out"), (3.7, (0, -6, 0)), (4.3, (0, 15, 0), "back"), (4.85, (0, 11, 0)), (5.2, (0, 19, 0), "back"), (6.0, (0, 17, 0)))
    look = Track((0.0, (78, 0, 0)), (1.05, (88, -10, 0)), (1.5, (80, 0, 0)), (2.1, (70, -10, 0)), (2.6, (72, 0, 0)))

    def head(t):
        d = run.body(min(t, 4.6))[0] - V((kx, ky, 4.2))
        aim = V((max(42, min(96, math.degrees(math.atan2(d.x, -d.y)))), min(24, math.degrees(math.atan2(-d.z, math.hypot(d.x, d.y)))), 0))
        return look(t).lerp(aim, A.EASE["io"](max(0, min(1, (t - 3.05) / 0.3)))).lerp(V((88, 4, 5)), A.EASE["io"](max(0, min(1, (t - 4.95) / 0.3))))   # at last he looks at us
    # overhead, a negative "out" carries the hand away from the head
    calls = lambda s: Track((0.0, (166, -16, 22)), (0.3, (170, -46, 6)), (0.65, (166, -14, 24)), (0.95, (170, -50, 6)), (1.3, (166, -14, 24)), (1.6, (170, -46, 6)), (1.95, (166, -16, 22)), (2.2, (160, -34, 8)), (2.6, (60, 24, 24)), (2.85, (8, 8, 12)),
                            (3.3, (6, 8, 12)), (3.46, (12, 74, 34), "back"), (3.75, (12, 66, 40)), (4.0, (20, 30, 40)), (4.35, (96, 8, 6), "back"), (4.85, (90, 10, 10)), (5.2, (14, 10, 16), "back"), (6.0, (12, 9, 14))) if s < 0 else \
        Track((0.0, (-4, 14, 60)), (2.6, (-4, 14, 60)), (3.3, (-2, 14, 50)), (3.46, (10, 76, 36), "back"), (3.75, (10, 68, 42)), (4.0, (-20, 20, 30)), (4.35, (-26, 24, 30)), (4.85, (-22, 22, 28)), (5.2, (8, 10, 14), "back"), (6.0, (8, 9, 14)))
    f, l = A.heading(72)
    spot = lambda sx: tuple((V((kx, ky, 0)) + l * sx * 0.5)[:2])
    feet = {"px": Foot(spot(1), 72, []), "nx": Foot(spot(-1), 72, [(3.85, 4.3, (kx + 1.4, ky - 1.45), 64, 0.3)])}
    man = A.Person(hips, turn, waist, head, feet, {"px": calls(1), "nx": calls(-1)})
    A.bake_rig(kuma, [A.solve_person(man, t) for t in T], FRAMES)
    A.bake_faces(kuma, faces, FRAMES, FPS)
    print("REACH", (man.miss + dog.miss) or "all feet reach")
    people = [[o for root in roots for o in [root, *root.children_recursive]] for roots in ((kuma["root"],), (hound["body"], fish))]
    return people, lambda t: V(hips(t)) + V((0, 0, 2.7))
# name: (camera, looks at, lens, focus distance in studs, f-stop)
VIEWS = {"hero": ((23, 5.6, 2.9), (-10, 0.8, 5.6), 26, 18, 4.0),
         "stall": ((13.5, -1.5, 3.4), (4.2, 9.6, 3.6), 30, 14, 2.8),
         "back": ((-34, 3.0, 4.2), (4, -1.5, 5.2), 30, 30, 5.6),
         "ground": ((20, 4.5, 0.7), (4, 4.0, 1.9), 35, 12, 2.0)}
SHOWN = {"hero": 108, "stall": 40, "back": 70, "ground": 100}   # the moment each still view shows


def settings(scene, full):
    r, e = scene.render, scene.eevee
    r.engine = "BLENDER_EEVEE"
    e.taa_render_samples = 24 if full else 16   # 48 looks the same here and takes 34 s a frame instead of 20
    e.use_raytracing = True
    e.use_volumetric_shadows, e.volumetric_tile_size, e.volumetric_samples = True, "4" if full else "8", 64
    e.volumetric_start, e.volumetric_end = 0.3, 60
    r.resolution_x, r.resolution_y = (1080, 1920) if full else (540, 960)
    r.use_motion_blur, r.motion_blur_shutter = True, 0.5
    r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 92
    scene.view_settings.look = "AgX - Medium High Contrast"
    L.glow(threshold=1.6, strength=0.22, size=8)


def on_screen(p, at, to, lens):
    """Where a point lands in the picture: x and y from -1 to 1 (y up), and its distance."""
    m = (V(to) - V(at)).to_track_quat("-Z", "Y").to_matrix().transposed()
    q = m @ (V(p) - V(at))
    k = lens / 18 / max(1e-3, -q.z)
    return q.x * k * 16 / 9, q.y * k, -q.z


def keep_clear(face):
    """True where a petal would cover Kuma's face or the captions (a band 62 to 73% down the picture)."""
    def f(frame, p):
        t = (frame - 1) / FPS
        x, y, d = on_screen(p, cam_at(t), cam_to(t), 26)
        if d < 0.5 or max(abs(x), abs(y)) > 1.05:
            return False
        size = 0.1 * 26 / 18 / d   # a petal's size against half the picture's height
        fx, fy, fd = on_screen(face(t), cam_at(t), cam_to(t), 26)
        r = 0.75 * 26 / 18 / fd
        return (d < fd and abs(y - fy) < r + size and abs(x - fx) < (r + size) * 16 / 9) or (size > 0.018 and -0.46 - size < y < -0.24 + size and abs(x) < 0.85) or size > 0.12
    return f


def moving_camera(col):
    cam = camera(col, "hero")
    cam.name = "Moving shot"
    quats = [(cam_to(t) - cam_at(t)).to_track_quat("-Z", "Y") for t in T]
    A._curves(cam, "location", [cam_at(t) * S for t in T], FRAMES)
    A._curves(cam, "rotation_quaternion", quats, FRAMES)
    cam.data.dof.focus_distance = 13 * S
    return cam


def camera(col, name):
    p, q, lens, focus, stop = VIEWS[name]
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    col.objects.link(cam)
    cam.data.lens, cam.data.clip_start, cam.data.clip_end = lens, 0.05, 400
    cam.location = V(p) * S
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (V(q) - V(p)).to_track_quat("-Z", "Y")
    cam.data.dof.use_dof, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = True, focus * S, stop
    return cam


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    full = "full" in args
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    scene = bpy.context.scene
    t0 = time.time()
    scene.frame_start, scene.frame_end, scene.render.fps = 1, N, FPS
    edo.street(scene.collection)
    people, face = cast(scene.collection)
    gone = edo.petals(scene.collection, FRAMES, FPS, n=520, movers=[lambda t: run.body(t)[0], lambda t: V(KUMA + (2.5,))], near=((22.9, 5.0, 2.6), 26), keep_clear=keep_clear(face))
    print(f"PETALS left out because they would cover a face or the captions: {gone}")
    rig = L.cast_rig(scene.collection, people[0] + people[1], rim="#FFC58A", power=0.22)
    lead = bpy.data.collections.new("Rim receivers")   # the dog runs through the rim light's beam, which would bleach it
    for o in people[0]:
        if o.type in ("MESH", "CURVE"):
            lead.objects.link(o)
    for lamp in rig[1:]:
        lamp.data.use_shadow, lamp.light_linking.receiver_collection = False, lead
    print(f"BUILT {len(scene.objects)} objects in {time.time() - t0:.0f} s")
    settings(scene, full)
    out = os.path.join(HERE, "test", "street")
    os.makedirs(out, exist_ok=True)
    if args[0] == "render":
        scene.camera = moving_camera(scene.collection)
        for f in FRAMES:
            L.aim_rig(rig, cam_at((f - 1) / FPS) * S, (face((f - 1) / FPS) - V((0, 0, 1.2))) * S, f)
        out = os.path.join(HERE, "test", "street-full" if full else "street-half")
        os.makedirs(out, exist_ok=True)
        for f in FRAMES:
            scene.render.filepath = os.path.join(out, f"{f:04d}.jpg")
            if not os.path.exists(scene.render.filepath):
                scene.frame_set(f)
                bpy.ops.render.render(write_still=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(out, "%04d.jpg"), "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", os.path.join(HERE, "test", f"street{'' if full else '-half'}.mp4")], check=True)
        return
    for name in [a for a in args[1:] if a in VIEWS or a.isdigit()]:
        if name.isdigit():   # a frame of the moving shot
            f = int(name)
            scene.camera = moving_camera(scene.collection)
            L.aim_rig(rig, cam_at((f - 1) / FPS) * S, (face((f - 1) / FPS) - V((0, 0, 1.2))) * S)
        else:
            f = SHOWN[name]
            scene.camera = camera(scene.collection, name)
            L.aim_rig(rig, scene.camera.location, (face((f - 1) / FPS) - V((0, 0, 1.2))) * S)
        scene.frame_set(f)
        scene.render.filepath = os.path.join(out, f"{name}{'-full' if full else ''}.jpg")
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"RENDERED {name} in {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()
