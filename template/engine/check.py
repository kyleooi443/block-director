"""Measures the acting of every shot without drawing anything: sliding feet, hands that miss, elbows that jump, bodies inside each other,
heads in the lens, and faces the camera never gets to see.

    python3 run.py check [1 2]        prints one line for each fault; lengths in studs

A face that is hidden on purpose (seen from behind, a crowd): s.hidden = ("name",) in blocking.py.
"""
import bpy, itertools, json, math, os, sys
sys.dont_write_bytecode = True
ENGINE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(ENGINE), ENGINE]
import stage as P
from stage import V
import blocking
from shots import SHOTS, pace

SLIDE, MISS = 0.05, 0.25   # a planted foot may move this far in one frame; a hand may be this far from its goal


def gap(p, q, a, b):
    """Shortest distance between two line segments, sampled: good to a few hundredths of a stud, enough for an arm."""
    return min(((p.lerp(q, i / 12)) - (a.lerp(b, j / 6))).length for i in range(13) for j in range(7))


def face_state(shot, u, name, poses):
    """None: out of the picture. Otherwise whether the lens sees the face: turned less than 80 degrees away, no arm in front."""
    who, (eye, to, lens, _) = shot.people[name], shot.eye(u)
    head = poses[name]["head"]
    face = head @ V((0, -0.62, 0.5)) * who.k
    look = (to - eye).to_track_quat("-Z", "Y").inverted() @ (face - eye)
    if look.z >= 0 or abs(look.y / look.z) > 18 / lens or abs(look.x / look.z) > 18 / lens * 9 / 16:
        return None
    if (head.to_3x3() @ V((0, -1, 0))).angle(eye - face) > math.radians(80):
        return False
    near = face + (eye - face).normalized() * min(4.0, (eye - face).length)
    for other, q in poses.items():
        k = shot.people[other].k
        for side in ("px", "nx"):
            e, h = (q[j + side].to_translation() * k for j in ("fore_", "palm_"))
            a = q["arm_" + side] @ V((0.5 if side == "px" else -0.5, 0, 0)) * k   # the joint is on the arm's inner edge
            if min(gap(face, near, a, e), gap(face, near, e, h)) < 0.5 * k:
                return False
    return True


def main():
    timing = json.load(open(os.path.join(os.path.dirname(ENGINE), "animatic", "timing.json")))
    only = [int(a) for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else []
    faults = 0
    for k, info in zip(timing["shots"], SHOTS):
        n, f0, f1 = k["n"], k["f0"], k["f1"]
        if only and n not in only:
            continue
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        shot = P.Shot(n, (f1 - f0) / timing["fps"])
        shot.timing, shot.f0, shot._memo = timing, f0, {}
        getattr(blocking, f"shot{n}")(shot, {"sun": sun, "near": []})
        us = [pace(n, (f - f0) / (f1 - f0)) for f in range(f0, f1)]
        shot.settle(us)
        found, bodies = {}, {}

        def note(what, size, u):
            big, a, b = found.get(what, (0, u, u))
            found[what] = max(big, size), min(a, u), max(b, u)
        for name, who in {**shot.people, **shot.dogs}.items():
            person = name in shot.people
            poses = [who.solve(u) for u in us]
            soles = [x for x in poses[0] if x.startswith(("foot_", "paw_"))] if person else [x for x in poses[0] if "paw" in x or "foot" in x]
            if not person and any(k[4].get("ride") for k in who.keys):
                soles = []
            for j in soles:
                pts = [q[j].to_translation() * who.k for q in poses]
                low = min(p.z for p in pts)
                for u, a, b in zip(us, pts, pts[1:]):
                    if max(a.z, b.z) < low + 0.03:
                        d = math.hypot(a.x - b.x, a.y - b.y)
                        if d > SLIDE:
                            note(f"{name} {j} slides", d, u)
            if person:
                for side in ("px", "nx"):
                    elbow, palm = ([q[j + side].to_translation() * who.k for q in poses] for j in ("fore_", "palm_"))
                    for i in range(1, len(us)):
                        jump, hand = (elbow[i] - elbow[i - 1]).length, (palm[i] - palm[i - 1]).length
                        if jump > 0.35 and jump > 2.5 * hand:
                            note(f"{name} elbow {side} jumps", jump, us[i])
                for side, goal in who.reach.items():
                    f, share = (goal if isinstance(goal, tuple) else (goal, lambda u: 1.0))
                    for u, q in zip(us, poses):
                        if share(u) > 0.99:
                            d = (q["palm_" + side].to_translation() * who.k - V(f(u))).length
                            if d > MISS:
                                note(f"{name} hand {side} misses", d, u)
            bodies[name] = [(q["chest" if person else "body"].to_translation() * who.k, who.k) for q in poses]
            for u, q in zip(us, poses):
                eye = shot.eye(u)[0]
                d = (eye - q["head"].to_translation() * who.k).length
                if d < 1.1 * who.k:
                    note(f"{name} head in the lens", 1.1 - d, u)
        views = {name: [] for name in shot.people if name not in getattr(shot, "hidden", ())}
        for u in us[::5]:
            now = {name: who.solve(u) for name, who in shot.people.items()}
            for name in views:
                views[name].append(face_state(shot, u, name, now))
        for name, seen in views.items():
            seen = [x for x in seen if x is not None]
            if seen and sum(seen) < 0.4 * len(seen):
                found[f"{name} face hidden, share of the shot"] = 1 - sum(seen) / len(seen), 0, 1
        for a, b in itertools.combinations(bodies, 2):
            for u, (p, ka), (q, kb) in zip(us, bodies[a], bodies[b]):
                d, need = math.hypot(p.x - q.x, p.y - q.y), 0.6 * (ka + kb) * (1.2 if a in shot.people and b in shot.people else 0.8)
                if d < need and abs(p.z - q.z) < 1.4:
                    note(f"{a} inside {b}", need - d, u)
        for what, (size, a, b) in found.items():
            print(f"FAULT shot {n}: {what} {size:.2f} from {a:.2f} to {b:.2f}")
        faults += len(found)
        shot.drop()
    print("FAULTS", faults)


if __name__ == "__main__":
    main()
