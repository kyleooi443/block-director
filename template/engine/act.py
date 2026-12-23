"""Acting for blocky.jointed() people and dog.py dogs: control tracks, two-bone IK, springs and baking.

Everything here works in studs and seconds; bake() turns it into metres and frames. A scene script describes each
character with tracks (what the hips, chest, head, hands and feet do over time); solve_person() turns one moment into a
world matrix per joint. Hands are placed by IK from the thing they hold, and planted feet from the spot they stand on,
so contact is exact by construction; reach that falls short is recorded, never hidden (see Person.miss).
"""
import bpy, math
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from bpy_extras import anim_utils
import blocky as B

J = B.JOINT
UPPER, FORE = J["shoulder"] - J["elbow"], J["elbow"] - J["wrist"] + 0.125   # forearm length runs to the middle of the hand
THIGH, SHIN = J["hip"] - J["knee"], J["knee"] - J["ankle"]


# ---------- time ----------

def _back(u, c=1.7):
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


EASE = {"io": lambda u: u * u * (3 - 2 * u), "in": lambda u: u * u, "out": lambda u: 1 - (1 - u) ** 2, "lin": lambda u: u,
        "back": _back, "hold": lambda u: 0.0}


class Track:
    """Values over time: Track((t, value), (t, value, ease), ...). ease shapes the move that arrives at that key:
    io (default), in (speeds up: a hit), out (slows down), back (overshoots and settles), lin, hold."""

    def __init__(self, *keys):
        self.k = [(k[0], Vector(k[1]) if isinstance(k[1], (tuple, list)) else k[1], k[2] if len(k) > 2 else "io") for k in keys]
        assert all(a[0] < b[0] for a, b in zip(self.k, self.k[1:])), "keys out of order"

    def __call__(self, t):
        k = self.k
        if t <= k[0][0]:
            return k[0][1]
        for a, b in zip(k, k[1:]):
            if t < b[0]:
                return a[1] + (b[1] - a[1]) * EASE[b[2]]((t - a[0]) / (b[0] - a[0]))
        return k[-1][1]


def spring(series, dt, freq=3.0, damp=0.35):
    """Follow a list of numbers or vectors like a weight on a spring: late, overshooting, then settling."""
    w, x, v, out = 2 * math.pi * freq, series[0], series[0] * 0, []
    n = max(1, math.ceil(w * dt / 0.2))   # small steps keep it stable
    for target in series:
        for _ in range(n):
            v = v + ((target - x) * (w * w) - v * (2 * damp * w)) * (dt / n)
            x = x + v * (dt / n)
        out.append(x)
    return out


# ---------- rotation ----------

def R(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, axis)


def ypr(a):
    """Yaw (left +), pitch (forward +), roll (toward the character's left +), in degrees."""
    return R("Z", a[0]) @ R("X", a[1]) @ R("Y", a[2])


def heading(yaw):
    """(forward, left) unit vectors of somebody facing -Y turned by yaw."""
    r = R("Z", yaw)
    return r @ Vector((0, -1, 0)), r @ Vector((1, 0, 0))


def _cols(x, y, z):
    return Matrix((x, y, z)).transposed()


def two_bone(root, offset, target, a, b, pole, sign):
    """Two-bone IK. offset: where the bone's centre line starts, in the upper bone's own space. pole: which way the
    middle joint points. sign: +1 for elbows (bend forward), -1 for knees. Returns (upper, lower rotation, how far short)."""
    up, turned = Matrix.Identity(3), Vector(offset)
    for _ in range(24):   # the offset turns with the bone, so settle it by iteration; half steps, or it can swing to and fro for ever
        turned = turned.lerp(up @ offset, 0.5)
        s = root + turned
        d = target - s
        L = min(max(d.length, abs(a - b) + 0.05), a + b - 0.0002)
        n = d.normalized()
        p = (pole - n * pole.dot(n)).normalized()
        c = max(-1.0, min(1.0, (a * a + L * L - b * b) / (2 * a * L)))
        e = s + n * (a * c) + p * (a * math.sqrt(1 - c * c))
        z = (s - e) / a
        x = (p * sign).cross(z).normalized()
        up = _cols(x, z.cross(x), z)
    z2 = (e - (s + n * L)) / b
    return up, _cols(x, z2.cross(x), z2), abs(d.length - L)


def mat4(r, loc):
    return Matrix.LocRotScale(loc, r.to_quaternion(), None)


# ---------- feet ----------

class Foot:
    """One foot: where it stands, and the steps it takes. Standing means standing: the sole does not move between steps.

    moves: (start, end, (x, y) or (x, y, z), yaw, lift height[, heel angle on arrival]). The heel angle tips the foot
    about its toes (90: kneeling on the toes); solve_person() raises the heel further when the leg would not reach."""

    def __init__(self, pos, yaw, moves=()):
        self.pos, self.yaw, self.moves = Vector((*pos, 0.0)[:3]), yaw, moves

    def __call__(self, t):
        p, yaw, heel = self.pos, self.yaw, 0.0
        for m in self.moves:
            t0, t1, to, y1, lift = m[:5]
            to, h1 = Vector((*to, 0.0)[:3]), (m[5] if len(m) > 5 else 0.0)
            if t >= t1:
                p, yaw, heel = to, y1, h1
            elif t > t0:
                u = EASE["io"]((t - t0) / (t1 - t0))
                q = p.lerp(to, u) + Vector((0, 0, lift * 4 * u * (1 - u)))
                tip = 30 * math.sin(math.pi * min(u * 1.6, 1)) * min(1, lift * 3) if h1 < 60 and heel < 60 else 0
                return q, yaw + (y1 - yaw) * u, heel + (h1 - heel) * u + tip, False
            else:
                break
        return p, yaw, heel, True


TOE = Vector((0, -0.5, -J["ankle"]))


def _foot(p, yaw, heel):
    """(foot rotation, ankle position) for a sole centred on p with the heel raised about the toes."""
    r = R("Z", yaw) @ R("X", heel)
    return r, p + R("Z", yaw) @ Vector((0, -0.5, 0)) - r @ TOE


# ---------- a person ----------

class Person:
    """Control tracks for one jointed body. Any track may be replaced by a function of time.

    hips: world position of the hip line. turn: hips' yaw, pitch, roll. waist: chest against hips. head: yaw, pitch, roll
    in the world, so the head stays level while the body moves. arms {side: track of (swing forward, out, elbow bend)}.
    grip {side: track 0..1}: how much the hand belongs to reach[side](t), a world point for the middle of the hand.
    elbow {side: (forward, left, up)}: which way the elbow points, in the chest's space."""

    def __init__(self, hips, turn, waist, head, feet, arms, grip=None, reach=None, knee_out=0.08):
        self.hips, self.turn, self.waist, self.head, self.feet, self.arms = hips, turn, waist, head, feet, arms
        self.grip, self.reach, self.knee_out, self.miss = grip or {}, reach or {}, knee_out, []
        self.swing, self.used = {}, {}   # how far outward each elbow begins (see _limb), and what was used


FLOOR = 0.46   # lowest height for the middle of a knee or elbow, just under half a limb's thickness


def _limb(root, off, target, a, b, pole, sign, out_dir, start=0):
    """two_bone(), with the middle joint swung outward when it would go through the floor, or when the end would not arrive
    (a target close to the shoulder, straight opposite to where the elbow points, has no solution).
    start: how far outward to begin, 0 to 10; the last value returned is the one that was used."""
    best = None
    for k in range(start, 11):
        up, low, miss = two_bone(root, off, target, a, b, pole.normalized().lerp(out_dir, k / 10), sign)
        mid = root + up @ (off + Vector((0, 0, -a)))
        wrong = (mid + low @ Vector((0, 0, -b)) - target).length - miss
        cost = max(0.0, wrong - 0.03) + (10 if mid.z < FLOOR else 0)
        if best is None or cost < best[0] - 1e-6:
            best = cost, up, low, miss, mid, k
        if cost <= 0:
            break
    return best[1:]


def _arm(P, t, side, sx, chest, rc):
    """One arm: the free pose, pulled to its target by the grip weight. Returns (shoulder, upper, fore, elbow, shortfall)."""
    sh = chest + rc @ Vector((sx, 0, J["shoulder"] - J["waist"]))
    f, o, bend = P.arms[side](t)
    ru = rc @ R("Y", -sx * o) @ R("X", -f)
    rl = ru @ R("X", -bend)
    off = Vector((sx * 0.5, 0, 0))
    elbow = sh + ru @ (off + Vector((0, 0, -UPPER)))
    w = P.grip[side](t) if side in P.grip else 0.0
    if w <= 0:
        return sh, ru, rl, elbow, 0.0
    hand = elbow + rl @ Vector((0, 0, -FORE))
    pole = (ru @ Vector((0, 1, 0))).lerp(rc @ Vector((sx * 0.25, 1, -0.5)), w)
    ru, rl, miss, elbow, k = _limb(sh, off, hand.lerp(Vector(P.reach[side](t)), w), UPPER, FORE, pole, 1, rc @ Vector((sx, 0, 0)), P.swing.get(side, 0))
    P.used[side] = k
    return sh, ru, rl, elbow, miss * w


def solve_person(P, t):
    """World matrices (studs) of every joint at time t."""
    out = {}
    hip, rp = Vector(P.hips(t)), ypr(P.turn(t))
    out["pelvis"] = mat4(rp, hip)
    chest, bend = hip + rp @ Vector((0, 0, J["waist"] - J["hip"])), P.waist(t)
    for lean in sorted(range(-40, 41), key=abs):   # half degrees: lean as little as it takes for both hands to reach
        rc = rp @ ypr((bend[0], bend[1] + lean / 2, bend[2]))
        done = {s: _arm(P, t, s, sx, chest, rc) for s, sx in (("px", 1), ("nx", -1))}
        if max(d[4] for d in done.values()) < 0.002:
            break
    else:
        rc = rp @ ypr(bend)
        done = {s: _arm(P, t, s, sx, chest, rc) for s, sx in (("px", 1), ("nx", -1))}
    out["chest"] = mat4(rc, chest)
    out["head"] = mat4(ypr(P.head(t)), chest + rc @ Vector((0, 0, J["neck"] - J["waist"])))
    for side, sx in (("px", 1), ("nx", -1)):
        # leg
        root = hip + rp @ Vector((sx * 0.5, 0, 0))
        p, yaw, heel, planted = P.feet[side](t)
        rf, ankle = _foot(p, yaw, heel)
        reach = THIGH + SHIN - 0.004
        while (ankle - root).length > reach and heel < 85 and planted:   # let the heel come up before the leg is too short
            heel += 0.5
            rf, ankle = _foot(p, yaw, heel)
        # knees point where the hips and the toes point; lying face down, that is at the floor
        pole = heading(yaw)[0] * 0.6 + rp @ Vector((sx * P.knee_out, -1, 0))
        up, low, miss, knee, _ = _limb(root, Vector((0, 0, 0)), ankle, THIGH, SHIN, pole, -1, rp @ Vector((sx, 0, 0)))
        if miss > 0.01 and planted:
            P.miss.append((round(t, 3), "leg " + side, round(miss, 3)))
        out["leg_" + side], out["shin_" + side] = mat4(up, root), mat4(low, knee)
        out["foot_" + side] = mat4(rf, knee + low @ Vector((0, 0, -SHIN)))
        sh, ru, rl, elbow, miss = done[side]
        if miss > 0.01:
            P.miss.append((round(t, 3), "arm " + side, round(miss, 3)))
        out["arm_" + side], out["fore_" + side] = mat4(ru, sh), mat4(rl, elbow)
        out["palm_" + side] = mat4(rl, elbow + rl @ Vector((0, 0, -(FORE - 0.125))))
    return out


# ---------- baking ----------

def _curves(ob, path, rows, frames):
    ad = ob.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(ob.name)
        ad.action_slot = ad.action.slots.new(id_type="OBJECT", name=ob.name)
    bag = anim_utils.action_ensure_channelbag_for_slot(ad.action, ad.action_slot)
    for i in range(len(rows[0])):
        fc = bag.fcurves.ensure(path, index=i)
        fc.keyframe_points.clear()
        fc.keyframe_points.add(len(frames))
        fc.keyframe_points.foreach_set("co", [v for f, r in zip(frames, rows) for v in (f, r[i])])
        fc.keyframe_points.foreach_set("interpolation", [1] * len(frames))   # linear: there is a key on every frame
        fc.update()


def bake(ob, mats, frames, parent=None, scale=None):
    """Key an object on every frame. mats: world matrices in studs. parent: the parent's matrices, if it has one."""
    ob.rotation_mode, locs, quats = "QUATERNION", [], []
    for i, m in enumerate(mats):
        l = parent[i].inverted() @ m if parent else m
        q = l.to_quaternion()
        if quats and q.dot(quats[-1]) < 0:
            q.negate()
        locs.append(l.to_translation() * B.STUD)
        quats.append(q)
    _curves(ob, "location", locs, frames)
    _curves(ob, "rotation_quaternion", quats, frames)
    if scale:
        _curves(ob, "scale", scale, frames)


def show(ob, rows, frames):
    """Key an object's visibility: rows of True (seen) or False."""
    _curves(ob, "hide_render", [[0.0 if r else 1.0] for r in rows], frames)
    _curves(ob, "hide_viewport", [[0.0 if r else 1.0] for r in rows], frames)


PARENT = {"pelvis": None, "chest": "pelvis", "head": "chest"}
for _s in ("px", "nx"):
    PARENT.update({"leg_" + _s: "pelvis", "shin_" + _s: "leg_" + _s, "foot_" + _s: "shin_" + _s, "arm_" + _s: "chest",
                   "fore_" + _s: "arm_" + _s, "palm_" + _s: "fore_" + _s})


def bake_rig(parts, solved, frames, tree=PARENT):
    """Key every joint of a rig. solved: one dict of world matrices per frame."""
    for k, par in tree.items():
        bake(parts[k], [s[k] for s in solved], frames, [s[par] for s in solved] if par else None)


def bake_faces(parts, cues, frames, fps):
    """cues: (time, face key) in order. One face is visible at a time; the swap is a hard cut, as Roblox does it."""
    for key, ob in parts["faces"].items():
        rows = []
        for f in frames:
            now = [c[1] for c in cues if c[0] <= (f - 1) / fps + 1e-6]
            rows.append((now[-1] if now else cues[0][1]) == key)
        show(ob, rows, frames)


def overlaps(scene, pairs, frames):
    """Which parts pass through each other: {(pair name, part, part): [frames]}. pairs: (name, objects, objects)."""
    geo, hits = {}, {}
    for _, a, b in pairs:
        for o in (*a, *b):
            geo.setdefault(o, ([v.co.copy() for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons], max(v.co.length for v in o.data.vertices)))
    for f in frames:
        scene.frame_set(f)
        trees = {}

        def tree(o):
            if o not in trees:
                trees[o] = BVHTree.FromPolygons([o.matrix_world @ v for v in geo[o][0]], geo[o][1])
            return trees[o]
        for name, a, b in pairs:
            for x in a:
                for y in b:
                    near = (x.matrix_world.translation - y.matrix_world.translation).length < (geo[x][2] + geo[y][2]) * 1.4
                    if near and not x.hide_render and not y.hide_render and tree(x).overlap(tree(y)):
                        hits.setdefault((name, x.name, y.name), []).append(f)
    return hits


if __name__ == "__main__":   # self-check: blender -b -P engine/act.py
    for tgt in ((1.4, -1.0, 3.0), (1.2, -0.6, 2.6), (2.2, 0.3, 3.4)):
        sh, off = Vector((1, 0, J["shoulder"])), Vector((0.5, 0, 0))
        u, l, miss = two_bone(sh, off, Vector(tgt), UPPER, FORE, Vector((0, 1, -0.5)), 1)
        end = sh + u @ (off + Vector((0, 0, -UPPER))) + l @ Vector((0, 0, -FORE))
        assert miss == 0 and (end - Vector(tgt)).length < 1e-3, (tgt, end, miss)
        bend = (u.transposed() @ l) @ Vector((0, 0, -1))
        assert abs(bend.x) < 1e-4 and bend.y <= 1e-6, "elbow bends the wrong way"
    s = spring([0.0] * 5 + [1.0] * 200, 1 / 30)
    assert max(s) > 1.05 and abs(s[-1] - 1) < 0.01
    f = Foot((0, 0), 0, [(1, 2, (1, 0), 0, 0.3)])
    assert f(0.5)[0] == f(1.0)[0] and f(2.5)[0].x == 1 and not f(1.5)[3]
    print("act.py self-check passed")
