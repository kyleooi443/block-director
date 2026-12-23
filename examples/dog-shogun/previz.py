"""Rough 3D staging of the 55 shots, for the animatic: who stands where, what they touch, where the camera is.

    blender -b --factory-startup --python-exit-code 1 -P previz.py -- street            merge the finished street into animatic/cache/street.blend (once)
    blender ... -P previz.py -- sheet bridge [34 35]                                     three pictures of each shot on that set
    blender ... -P previz.py -- render bridge [34 35]                                    every second frame of each shot

The street is the approved one. The shogun's room, the kennels and the bridge are plain blocks here: stage 5 builds them properly.
Acting is blocked from pose to pose; wind-ups, settles and exact contact also belong to stage 5. The shots are in blocking.py.
Everything is in studs. Times inside a shot run from 0 to 1, so a new voice only stretches them.
"""
import bpy, json, math, os, sys
from mathutils import Matrix, Vector
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "lib")]
import act as A, blocky as B, dog as D, decals, edo, look as L
from rig_test import make_fish

S, V = B.STUD, Vector
OUT = os.path.join(HERE, "animatic")
CACHE = os.path.join(OUT, "cache", "street.blend")


# ---------- poses: hip height, lean of hips, lean of chest, arms (forward, out, bend), feet (forward, left, up, heel) ----------

REST = ((0, 6, 12), (0, 6, 12))
FLAT = ((0, 0.5, 0, 0), (0, -0.5, 0, 0))
POSE = {"stand": (1.97, 0, 0, *REST, *FLAT),
        "wide": (1.86, 0, 0, *REST, (0.25, 0.75, 0, 0), (-0.25, -0.75, 0, 0)),
        "bow": (1.94, 26, 40, (48, 2, 14), (48, 2, 14), *FLAT),
        "lean": (1.8, 14, 22, *REST, (0.5, 0.55, 0, 0), (-0.5, -0.55, 0, 0)),
        "back": (1.88, -6, -14, *REST, (0.35, 0.55, 0, 0), (-0.45, -0.55, 0, 0)),
        "kneel": (1.335, 4, 8, *REST, (0.46, 0.5, 0, 0), (-1.74, -0.5, 0, 90)),
        "seiza": (0.98, 0, 4, (30, 0, 40), (30, 0, 40), (-1.5, 0.5, 0, 90), (-1.5, -0.5, 0, 90)),
        "kowtow": (0.98, 52, 44, (120, 4, 30), (120, 4, 30), (-1.5, 0.5, 0, 90), (-1.5, -0.5, 0, 90)),
        "floor": (0.56, -24, -6, (-40, 20, 10), (-40, 20, 10), (1.5, 0.7, 0, -20), (1.5, -0.7, 0, -20)),
        "run": (1.82, 10, 8, (50, 4, 70), (-40, 4, 70), *FLAT)}


def io(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def hit(x):
    """A move as a body makes it: a small wind-up, the move, a small overshoot, then rest."""
    x = max(0.0, min(1.0, x))
    wind = -0.07 * math.sin(math.pi * x / 0.2) if x < 0.2 else 0.0
    over = 0.10 * math.sin(math.pi * (x - 0.66) / 0.17) * math.exp(-6 * (x - 0.66)) if x > 0.66 else 0.0
    return io((x - 0.1) / 0.62) + wind + over


def step(a, b, raw, first, lift):
    """One foot on its way from a to b while the body shifts: one foot goes first, the other follows. Returns (place, height, share)."""
    far = math.hypot(a.x - b.x, a.y - b.y)
    if far < 0.04:
        return a.lerp(b, io(raw)), 0.0, io(raw)
    w = io((raw - (0.0 if first else 0.45)) / 0.55)
    return a.lerp(b, w), min(lift, far * 0.6) * math.sin(math.pi * w), w


def keyed(keys, u):
    """(a, b, eased share between them) for keys that start with their time."""
    if u <= keys[0][0]:
        return keys[0], keys[0], 0.0
    for a, b in zip(keys, keys[1:]):
        if u < b[0]:
            return a, b, (u - a[0]) / (b[0] - a[0])
    return keys[-1], keys[-1], 0.0


def mix(a, b, w):
    return tuple(x + (y - x) * w for x, y in zip(a, b))


def gait(s, dist, off, stride, duty, lift):
    """Where a foot is along a walk of length dist when the body has gone s: (distance, height). Planted feet stay put."""
    n_all = max(1, round(dist / stride))
    stride = dist / n_all

    def plant(n):
        k = n + off
        return 0.0 if k <= 0.01 else dist if k >= n_all - 0.5 else min(dist, (k + duty / 2) * stride)
    u = s / stride - off
    n = math.floor(u)
    u -= n
    if u < duty:
        return plant(n), 0.0
    e = (u - duty) / (1 - duty)
    a, b = plant(n), plant(n + 1)
    return a + (b - a) * io(e), (lift * math.sin(math.pi * e) if b - a > 0.05 else 0.0)


class Actor:
    """keys: (time, pose, x, y, yaw, {options}). Options: z (floor height), hip, pitch, waist (yaw, pitch, roll), px and nx (arms), ease."""

    def __init__(self, rig, keys, face=(), look=(), k=1.0, reach=None):
        self.rig, self.k, self.face, self.look, self.reach = rig, k, list(face) or [(0, "neutral")], list(look), reach or {}
        self.swing = {}
        self.keys = []
        for key in keys:
            u, pose, x, y, yaw = key[:5]
            o = key[5] if len(key) > 5 else {}
            p = POSE[pose]
            w = o.get("waist", (0, 0, 0))
            self.keys.append((u, V((x / k, y / k, o.get("z", 0.0) / k)), yaw, o.get("hip", p[0]), o.get("pitch", p[1]), (w[0], w[1] + p[2], w[2]), o.get("px", p[3]), o.get("nx", p[4]), p[5], p[6], o.get("ease", "io")))

    def state(self, u):
        a, b, raw = keyed(self.keys, u)
        w = A.EASE[b[10]](raw)
        g = hit(raw) if b[10] == "io" and (b[0] - a[0]) * self.scene.dur > 0.2 else w   # chest and arms; hips and feet stay calm
        dist = ((b[1] - a[1]) * V((1, 1, 0))).length
        pos, yaw = a[1].lerp(b[1], w), a[2] + (b[2] - a[2]) * w
        hip, walking = a[3] + (b[3] - a[3]) * w, dist > 0.7
        s = dist * w
        swing = 0.0
        if walking:
            hip -= 0.1 * math.sin(math.pi * raw) ** 0.5 - 0.05 * abs(math.sin(2 * math.pi * s / 3.4))
            swing = math.sin(2 * math.pi * s / 3.4) * math.sin(math.pi * raw) ** 0.5
        feet = {}
        for side, i, off in (("px", 8, 0.0), ("nx", 9, 0.5)):
            fa, fb = a[i], b[i]
            lift = 0.0
            if walking:
                d, lift = gait(s, dist, off, 3.4, 0.55, 0.4)
                base = a[1].lerp(b[1], d / dist)
                f = mix(fa, fb, d / dist)
                yw = a[2] + (b[2] - a[2]) * d / dist
                fwd, left = A.heading(yw)
                at = base + fwd * f[0] + left * f[1]
            else:
                ends = []
                for key, q in ((a, fa), (b, fb)):
                    fwd, left = A.heading(key[2])
                    ends.append(key[1] + fwd * q[0] + left * q[1])
                at, lift, wf = step(*ends, raw, (off == 0) == (b[2] >= a[2]), 0.28)
                f, yw = mix(fa, fb, wf), a[2] + (b[2] - a[2]) * wf
            feet[side] = (at + V((0, 0, f[2] + lift)), yw, f[3] + 25 * min(1, lift / 0.15), lift == 0 and f[3] < 60)
        px, nx = mix(a[6], b[6], g), mix(a[7], b[7], g)
        free = lambda arm, k: (arm[0] + k * 34 * swing, arm[1], arm[2] + 14 * abs(swing)) if arm[1] < 12 and abs(arm[0]) < 60 else arm
        waist = mix(a[5], b[5], g)
        breath = math.sin(u * self.scene.dur * 2.1 + self.keys[0][1].x)   # nobody is ever quite still
        return pos, yaw, hip + 0.012 * breath, a[4] + (b[4] - a[4]) * w, (waist[0], waist[1] + 0.7 * breath, waist[2]), free(px, -1), free(nx, 1), feet

    def solve(self, u):
        pos, yaw, hip, pitch, waist, px, nx, feet = self.state(u)
        back = -0.3 if pitch > 20 and hip > 1.5 else 0.0
        fwd, _ = A.heading(yaw)
        hips = pos + fwd * back + V((0, 0, hip))
        head = V((yaw + waist[0] * 0.6, (pitch + waist[1]) * 0.45, 0))
        if self.look:
            a, b, raw = keyed(self.look, u)
            w = io(raw * 2.2)   # heads turn fast, then rest

            def aim(v):
                if v is None:
                    return head
                return self._to(hips, self.scene.point(v, u) if isinstance(v[0], str) else v)
            h1, h2 = aim(a[1]), aim(b[1])
            h2 = V((h1.x + (h2.x - h1.x + 180) % 360 - 180, h2.y, h2.z))
            head = h1.lerp(h2, w)
        turn = (head.x - yaw - waist[0] + 180) % 360 - 180   # necks stop at 75 degrees
        head.x = yaw + waist[0] + max(-75, min(75, turn))
        P = A.Person(lambda t: hips, lambda t: (yaw, pitch, 0), lambda t: waist, lambda t: head, {s: (lambda t, s=s: feet[s]) for s in feet}, {"px": lambda t: px, "nx": lambda t: nx},
                     {s: (lambda t, r=r: r[1](u) if isinstance(r, tuple) else 1.0) for s, r in self.reach.items()}, {s: (lambda t, r=r: V((r[0] if isinstance(r, tuple) else r)(u)) / self.k) for s, r in self.reach.items()})
        P.swing = self.swing
        out = A.solve_person(P, 0)
        self.used = P.used
        return out

    def approach(self, us):
        """Stand as close as the hands need: shift the whole person until the worst reach of the shot fits the arm."""
        for _ in range(12):
            far, move = 0.02, None
            for u in us:
                for side, goal in self.reach.items():
                    f, share = goal if isinstance(goal, tuple) else (goal, lambda u: 1.0)
                    if share(u) > 0.99:
                        d = V(f(u)) / self.k - self.solve(u)["arm_" + side].to_translation()
                        flat = math.hypot(d.x, d.y)
                        if d.length - 1.7 > far and flat > 0.6:
                            far, move = d.length - 1.7, V((d.x, d.y, 0)) / flat * min(d.length - 1.7, flat - 0.5)
            if move is None:
                return
            self.keys = [(q[0], q[1] + move, *q[2:]) for q in self.keys]

    def _to(self, hips, p):
        d = V(p[:3]) / self.k - (hips + V((0, 0, 2.6)))
        return V((math.degrees(math.atan2(d.x, -d.y)), math.degrees(-math.atan2(d.z, math.hypot(d.x, d.y))) * 0.8, 0))


# dog poses: spine height, pitch, flex, front feet (forward, up), hind feet forward
DOG = {"stand": (1.08, 0, 0, (0, 0), 0.0), "sit": (0.78, -36, -6, (-0.1, 0), 0.3), "lie": (0.5, 0, 0, (0.55, 0), 0.45), "paws": (1.62, -52, -8, (0.35, 2.45), 0.0),
       "reach": (1.02, 4, 6, (0, 0), 0.0), "up": (1.9, -20, 0, (0.1, 1.1), 0.2), "pull": (0.92, -10, -8, (0.3, 0), 0.1)}
TROT = {"hl": 0.0, "fr": 0.05, "hr": 0.5, "fl": 0.55}


class Hound:
    """keys: (time, pose, x, y, yaw, {options}). Options: z (what it stands on), head (yaw, pitch, roll) from the body, jaw, ears, lid, gallop, ease."""

    def __init__(self, rig, keys, look=(), k=1.0):
        self.rig, self.k, self.look, self.face, self.sway = rig, k, list(look), None, None
        self.keys = [(q[0], V((q[2] / k, q[3] / k, (q[5] if len(q) > 5 else {}).get("z", 0.0) / k)), q[4], DOG[q[1]], q[5] if len(q) > 5 else {}) for q in keys]

    def solve(self, u):
        a, b, raw = keyed(self.keys, u)
        w = A.EASE[b[4].get("ease", "io")](raw)
        num = lambda n, d: a[4].get(n, d) + (b[4].get(n, d) - a[4].get(n, d)) * w
        dist = ((b[1] - a[1]) * V((1, 1, 0))).length
        pos, yaw, s, moving = a[1].lerp(b[1], w), a[2] + (b[2] - a[2]) * w, dist * w, dist > 0.5 and not b[4].get("ride")
        z, pitch, flex, hind = (a[3][i] + (b[3][i] - a[3][i]) * w for i in (0, 1, 2, 4))
        front = mix(a[3][3], b[3][3], w)
        fast = b[4].get("gallop", False)
        stride, duty, lift, ph = (3.6, 0.2, 0.42, D.PHASE) if fast else (2.0, 0.5, 0.25, TROT)
        if moving:
            q = 2 * math.pi * s / stride
            z += (0.07 if fast else 0.03) * math.sin(q * (1 if fast else 2)) - 0.12 * math.sin(math.pi * raw) ** 0.5
            pitch += 7 * math.sin(q + 0.6) if fast else 0
            flex += 11 * math.sin(q - 1.4) if fast else 0
        feet = {}
        for l, (sx, r) in D.LEGS.items():
            if moving:
                d, up = gait(s, dist, ph[l], stride, duty, lift)
                base, yw = a[1].lerp(b[1], d / dist), a[2] + (b[2] - a[2]) * d / dist
                fwd, left = A.heading(yw)
                f = front if l[0] == "f" else (hind, 0)
                at, high = base + fwd * (f[0] - r[1]) + left * sx * r[0], f[1]
            else:
                ends, tall = [], []
                for key in (a, b):
                    fwd, left = A.heading(key[2])
                    f = key[3][3] if l[0] == "f" else (key[3][4], 0)
                    ends.append((pos if b[4].get("ride") else key[1]) + fwd * (f[0] - r[1]) + left * sx * r[0])   # on a cart the paws go where the cart goes
                    tall.append(f[1])
                at, up, wf = step(*ends, raw, l in ("fl", "hr"), 0.2)
                high = tall[0] + (tall[1] - tall[0]) * wf
            feet[l] = (at + V((0, 0, high + up)), 45 * min(1, up * 3))
        spine = pos + V((0, 0, z)) + (self.sway(u) if self.sway else V((0, 0, 0)))
        h = mix(a[4].get("head", (0, 0, 0)), b[4].get("head", (0, 0, 0)), io(raw))
        head = V((yaw + h[0], h[1] + (pitch if moving else 0) * 0.2, h[2]))
        if self.look:
            la, lb, r2 = keyed(self.look, u)

            def aim(v):
                if v is None:
                    return head
                p = self.scene.point(v, u) if isinstance(v[0], str) else v
                d = V(p[:3]) / self.k - (spine + A.heading(yaw)[0] * 0.8 + V((0, 0, 0.7)))
                return V((math.degrees(math.atan2(d.x, -d.y)), -math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))), 0))
            h1, h2 = aim(la[1]), aim(lb[1])
            h2.x = h1.x + (h2.x - h1.x + 180) % 360 - 180
            head = h1.lerp(h2, io(r2 * 2))
            head.x = yaw + max(-100, min(100, (head.x - yaw + 180) % 360 - 180))
        wag = num("wag", 0) * math.sin(u * self.scene.dur * 14)
        jaw = num("jaw", 4) + num("chew", 0) * (0.5 + 0.5 * math.sin(u * self.scene.dur * 16))
        dog = D.Dog(lambda t: spine, lambda t: (yaw, pitch, 0), lambda t: flex, lambda t: head, lambda t: jaw, lambda t: num("ears", 8) + (18 if fast and moving else 0), lambda t: num("lid", 0.15), lambda t: (40, wag), lambda t, l: feet[l])
        return D.solve(dog, 0)


# ---------- people ----------

LOOKS = {"kuma": dict(hair="topknot", band="#F3EAD8"),
         "oldkuma": dict(hair="topknot", band="#F3EAD8", hair_color="#A9A6A0"),
         "midkuma": dict(hair="topknot", band="#F3EAD8", hair_color="#5B5651"),
         "official": dict(hair="topknot", shirt="#3A3D46", pants="#6A6459", trim="#15161A", sash="#1E1E24"),
         "official2": dict(hair="topknot", shirt="#4A4238", pants="#2E2A28", trim="#1A1613", sash="#6A2A22", skin="#E6B27E"),
         "elder": dict(hair="topknot", shirt="#3A3D46", pants="#6A6459", trim="#15161A", sash="#1E1E24", hair_color="#C9C6C0"),
         "shogun": dict(hair="topknot", shirt="#4B2B63", pants="#E4DCCB", trim="#C9A23F", sash="#C9A23F"),
         "clerk": dict(hair="topknot", shirt="#59626B", pants="#33383E", trim="#22262A", sash="#22262A", skin="#E9BC8C"),
         "man1": dict(hair="topknot", shirt="#7A5A3A", pants="#3F3328", trim="#3A2818", sash="#2E4A3A"),
         "man2": dict(hair="topknot", shirt="#4E6B54", pants="#2E3A32", trim="#22302A", sash="#C9A45C", skin="#DDA873"),
         "woman1": dict(hair="short", shirt="#A8503C", pants="#A8503C", trim="#5A2018", sash="#E0C58A"),
         "woman2": dict(hair="short", shirt="#6C7FA8", pants="#6C7FA8", trim="#33406A", sash="#B85C6A", skin="#E9BC8C"),
         "teen": dict(hair="bowl", shirt="#C9803A", pants="#4A3A2C", trim="#7A4216", sash="#2C4A6E"),
         "child": dict(hair="bowl", shirt="#C9803A", pants="#4A3A2C", trim="#7A4216", sash="#2C4A6E")}
SIZE = {"child": 0.66, "teen": 0.78}
MARKS = {"dog": {}, "olddog": dict(cream="#EDE6DA", fur="#B98558"), "pup": {}, "dog2": dict(fur="#8C8378", dark="#8C8378"), "dog3": dict(fur="#E4D6BC", dark="#E4D6BC"), "dog4": dict(fur="#5B4636", dark="#5B4636")}


def scaled(P, k, names):
    """Grow or shrink a rig: its joints are keyed in its own studs, so only the top joint's parent needs the scale."""
    if k != 1.0:
        holder = B.empty("holder", P[names[0]].users_collection[0])
        holder.scale = (k,) * 3
        P[names[0]].parent = holder


# ---------- things people touch ----------

def prop(kind, col, arg=None):
    """Simple stand-ins, one root empty each, in studs around the grip."""
    root = B.empty(kind, col)
    s = lambda *a: tuple(v * S for v in a)
    skin = dict(uv=False, tinted=False)
    wood, pale, ink = edo.real("weathered_planks", (1.35, 1.05, 0.78), scale=1.5, weather=0.5, **skin), edo.real("rough_linen", (0.9, 0.82, 0.66), scale=2.2, dye=True, weather=0.3, bump=0.35, **skin), B.mat("#1B1512", 0.6)
    weave = lambda rgb, scale=3.0: edo.real("rough_linen", rgb, scale=scale, dye=True, weather=0.3, **skin)
    if kind == "pole":   # long axis X
        edo.bamboo("pole", (-2.8, 0, 0), (2.8, 0, 0), 0.13, col, root)
        for x in (-2.7, 2.7):
            B.cyl("pole end", 0.17 * S, 0.14 * S, s(x, 0, 0), col, wood, root, rot=(0, 90, 0))
    elif kind == "fish":
        f = make_fish("fish", arg or "#D2483A", col)
        f.parent, f.scale = root, (1.25,) * 3
    elif kind == "notice":   # faces -Y
        w, h, text = arg
        B.box("sheet", s(w, 0.05, h), (0, 0, 0), col, pale, root, bevel=0)
        edo.sign("words", edo.lettering(text, aspect=w / h), (w * 0.8, h * 0.84), (0, -0.04, 0), col, root)
    elif kind == "board":
        w, h, text = arg
        B.box("board", s(w, 0.16, h), (0, 0, 0), col, edo.real("hinoki_planks", (1.0, 0.86, 0.66), scale=1.1, weather=0.4, **skin), root)
        edo.sign("words", edo.lettering(text, aspect=w / h), (w * 0.9, h * 0.86), (0, -0.1, 0), col, root)
    elif kind == "brush":
        B.cyl("brush", 0.07 * S, 1.3 * S, s(0, 0, 0.45), col, B.mat("#A77B45", 0.6), root)
        B.cyl("hair", 0.03 * S, 0.4 * S, s(0, 0, -0.38), col, ink, root, r2=0.1 * S)
    elif kind == "seal":
        B.box("seal", s(0.5, 0.5, 1.1), s(0, 0, 0.55), col, B.mat("#B3261E", 0.4), root)
    elif kind == "knife":   # blade along X, edge down
        B.box("blade", s(1.7, 0.06, 0.62), s(1.2, 0, -0.1), col, B.mat("#C9CED6", 0.2, 0.9), root, bevel=0.004)
        B.box("handle", s(0.9, 0.22, 0.26), s(-0.1, 0, 0.08), col, wood, root)
    elif kind == "hammer":
        B.cyl("handle", 0.09 * S, 1.6 * S, s(0, 0, 0.5), col, wood, root)
        B.cyl("head", 0.26 * S, 0.9 * S, s(0, 0, 1.25), col, B.mat("#5B5F66", 0.5, 0.6), root, rot=(90, 0, 0))
    elif kind == "coin":
        B.cyl("coin", 0.22 * S, 0.06 * S, (0, 0, 0), col, B.mat("#B98A3A", 0.35, 0.8), root, rot=(90, 0, 0))
    elif kind == "tub":
        edo.tub("tub", 1.1, 1.0, (0, 0, 0), col, root, "water")
        for i in range(3):
            f = make_fish(f"tub fish {i}", ("#D2483A", "#7FA3B5", "#8FB0A8")[i], col)
            f.parent, f.location, f.rotation_euler = root, s(0.4 * math.cos(i * 2.1), 0.4 * math.sin(i * 2.1), 0.95), (1.2, 0, i * 2.1)
    elif kind == "basket":
        edo.basket("basket", 1.0, 1.0, (0, 0, 0), col, root)
    elif kind == "fishbasket":
        edo.basket("basket", 0.9, 0.9, (0, 0, 0), col, root)
        for i in range(4):
            f = make_fish(f"basket fish {i}", ("#D2483A", "#7FA3B5")[i % 2], col)
            f.parent, f.location, f.rotation_euler = root, s(0.3 * math.cos(i * 1.6), 0.3 * math.sin(i * 1.6), 0.95), (1.3, 0.2, i * 1.6)
    elif kind == "baby":   # a basket with a wrapped baby in it, head toward -X
        edo.basket("cradle", 1.15, 0.9, (0, 0, 0), col, root, tall=1.0)
        B.ball("bundle", s(1.7, 1.2, 0.9), s(0.15, 0, 0.8), col, weave((0.82, 0.72, 0.5)), root)
        head = B.empty("baby head", col, root, s(-0.52, 0, 0.98))
        head.rotation_euler, head.scale = (math.radians(-58), 0, math.radians(90)), (0.5,) * 3
        for k, f in enumerate(("neutral", "smile")):
            sk = B.cyl("baby " + f, B.HEAD_R, B.HEAD_H, (0, 0, 0), col, B.decal_mat("#F2C48D", decals.png(decals.face_svg(f)), B.HEAD_R, -0.03), head, bevel=B.HEAD_ROUND, segs=12)
            sk["face"] = f
        B.blob("baby hair", [((0, 0.02, 0.19), 0.1), ((0, -0.06, 0.2), 0.06)], col, ink, head)
    elif kind == "babyhand":
        B.limb("small arm", 0.42, 0.42, 0.1, 1.1, col, weave((0.82, 0.72, 0.5)), root)
        B.limb("small hand", 0.4, 0.4, 0.0, 0.3, col, B.mat("#F2C48D", 0.5), root).location = s(0, 0, -1.1)
    elif kind == "cloth":
        B.ball("cloth", s(2.1, 1.9, 0.5), (0, 0, 0), col, weave((0.6, 0.5, 0.32)), root)
    elif kind == "lantern":
        B.cyl("stick", 0.06 * S, 1.6 * S, s(0, -0.6, 0), col, wood, root, rot=(90, 0, 0))
        B.cyl("paper", 0.42 * S, 1.1 * S, s(0, -1.35, -0.75), col, L.emissive("lantern glow", "#FF9A3C", 2.2), root, bevel=0.06).visible_shadow = False
        for z in (-0.18, -1.32):
            B.cyl("rim", 0.3 * S, 0.1 * S, s(0, -1.35, z), col, ink, root)
        lamp = L.practical(col, (0, 0, 0), "#FFA24C", 190, 0.06, "Lantern light")
        lamp.parent, lamp.location = root, s(0, -1.35, -0.75)
    elif kind == "strip":   # the bill: hangs from the grip, grows with its own key
        B.box("strip", s(1.5, 0.04, 1.0), s(0, 0, -0.5), col, pale, root, bevel=0)
        for k in range(12):
            B.box(f"line {k}", s(1.1 - 0.3 * (k % 3), 0.02, 0.028), s(0, -0.03, -0.06 - k * 0.077), col, ink, root, bevel=0)
    elif kind == "bill":
        B.box("bill", s(1.1, 0.12, 0.8), (0, 0, 0), col, pale, root, bevel=0.004)
        edo.sign("bill words", edo.lettering("BILL", aspect=1.4), (0.9, 0.64), (0, -0.07, 0), col, root)
    elif kind == "scroll":   # paper between two rods, faces -Y
        w, h, text = arg or (2.2, 1.5, "")
        B.box("paper", s(w, 0.04, h), (0, 0, 0), col, pale, root, bevel=0)
        for sx in (-1, 1):
            B.cyl("rod", 0.1 * S, (h + 0.5) * S, s(sx * w / 2, 0, 0), col, B.mat("#6E2A20", 0.5), root)
        if text:
            edo.sign("scroll words", edo.lettering(text, aspect=w / h), (w * 0.82, h * 0.86), (0, -0.035, 0), col, root)
    elif kind == "roll":
        B.cyl("roll", 0.26 * S, 2.2 * S, (0, 0, 0), col, pale, root, rot=(0, 90, 0))
    elif kind == "ledger":   # lies flat, read from -Y; arg: strokes on the last line
        B.box("ledger", s(3.2, 2.4, 0.14), (0, 0, 0), col, pale, root)
        for i in range(13):
            x, y = -1.1 + (i % 5) * 0.28 + (0.35 if i % 5 == 4 else 0) * 0, 0.75 - (i // 5) * 0.52
            m = B.box(f"stroke {i}", s(0.07, 0.36, 0.02), s(x + 0.0, y, 0.08), col, ink, root, bevel=0)
            m["stroke"] = i
        for i, t in enumerate(("13", "14")):
            edo.sign("no " + t, edo.lettering(t, aspect=1.3), (0.6, 0.46), (1.15, 0.0 - i * 0.62, 0.085), col, root, rot=(-90, 0, 0))
        B.box("empty line", s(1.7, 0.03, 0.02), s(-0.3, -0.86, 0.08), col, ink, root, bevel=0)
    elif kind == "tray":   # lacquer tray with a dish; arg: what is in it
        B.box("tray", s(1.7, 1.3, 0.14), s(0, 0, 0.07), col, B.mat("#7A1F18", 0.25), root, bevel=0.02)
        B.cyl("bowl", 0.36 * S, 0.34 * S, s(0, 0, 0.3), col, B.mat("#1F1B1A", 0.3), root, r2=0.52 * S)
        if arg == "sardines":
            for i in range(3):
                f = make_fish(f"sardine {i}", "#8FA6B5", col)
                f.parent, f.location, f.scale, f.rotation_euler = root, s(-0.28 + i * 0.28, 0, 0.6), (0.9,) * 3, (0, math.radians(-78), math.radians(90))
        else:
            B.ball("food", s(0.96, 0.96, 0.6), s(0, 0, 0.46), col, B.mat("#FBF6EA" if arg == "rice" else "#9A5A2E", 0.8), root)
    elif kind == "cushion":
        B.box("cushion", s(2.4, 2.4, 0.45), s(0, 0, 0.22), col, weave(tuple(B.lin(arg or "#8E2F3A")[:3]), 4.0), root, bevel=0.06)
        for sx in (-1, 1):
            for sy in (-1, 1):
                B.ball("tassel", s(0.24, 0.24, 0.24), s(sx * 1.2, sy * 1.2, 0.2), col, B.mat("#D8B24A", 0.6), root)
    elif kind == "cart":   # rolls along +X, shafts forward
        B.box("bed", s(6, 3.2, 0.25), s(0, 0, 1.9), col, wood, root)
        for sy in (-1, 1):
            B.box("shaft", s(5.2, 0.2, 0.2), s(5.2, sy * 1.25, 2.0), col, wood, root)
            B.cyl("wheel", 1.6 * S, 0.24 * S, s(-0.4, sy * 1.85, 1.6), col, edo.real("weathered_planks", (0.75, 0.6, 0.48), scale=1.2, weather=0.8, **skin), root, rot=(90, 0, 0))
            B.cyl("hub", 0.4 * S, 0.4 * S, s(-0.4, sy * 1.85, 1.6), col, wood, root, rot=(90, 0, 0))
            for a in range(4):
                B.box("spoke", s(2.9, 0.3, 0.2), s(-0.4, sy * 1.85, 1.6), col, edo.real("hinoki_planks", (0.95, 0.74, 0.5), scale=1.2, weather=0.5, **skin), root, rot=(0, 45 * a, 0))
        B.box("bar", s(0.2, 2.7, 0.2), s(7.6, 0, 2.0), col, wood, root)
    elif kind == "grill":
        B.box("grill", s(3.4, 1.4, 1.0), (0, 0, 0), col, B.mat("#4A4440", 0.9), root)
        B.box("coals", s(3.1, 1.1, 0.1), s(0, 0, 0.5), col, L.emissive("coals", "#FF6A24", 3.0), root)
        for i in range(4):
            B.box(f"eel {i}", s(0.55, 1.5, 0.16), s(-1.2 + i * 0.8, 0, 0.66), col, B.mat("#6B3316", 0.25), root, bevel=0.02)
    elif kind == "fan":
        B.cyl("fan", 0.6 * S, 0.05 * S, s(0, 0, -0.8), col, pale, root, rot=(90, 0, 0))
        B.cyl("handle", 0.06 * S, 0.9 * S, s(0, 0, -0.1), col, wood, root)
    elif kind == "curtain":   # faces -Y, hangs from the grip
        for i in range(4):
            B.box(f"strip {i}", s(1.5, 0.1, 4.6), s(-2.3 + i * 1.53, 0, -2.3), col, weave((0.022, 0.055, 0.12)), root)
    elif kind == "puff":
        B.ball("puff", s(1, 1, 1), (0, 0, 0), col, B.mat("#E2C79E", 1.0), root)
    elif kind == "ember":
        B.ball("ember", s(0.07, 0.07, 0.07), (0, 0, 0), col, L.emissive("ember", "#FF7A22", 9.0), root)
    elif kind == "firefly":
        B.ball("firefly", s(0.13, 0.13, 0.13), (0, 0, 0), col, L.emissive("firefly", "#D8FF7A", 4.0), root)
    elif kind == "blocker":   # a flat colour: light sinking, or an unlit foreground
        B.box("table edge", s(*arg), (0, 0, 0), col, wood, root)
    else:
        raise KeyError(kind)
    return root


def rot(r):
    return (A.R("Z", r[2]) @ A.R("Y", r[1]) @ A.R("X", r[0])).to_4x4()


# ---------- a shot ----------

class Shot:
    def __init__(self, n, dur):
        self.n, self.dur, self.people, self.dogs, self.props = n, dur, {}, {}, []
        self.col = bpy.data.collections.new(f"shot {n}")
        bpy.context.scene.collection.children.link(self.col)

    # building blocks used by blocking.py
    def man(self, name, keys, face=((0, "neutral"),), look=(), kind=None, reach=None):
        kind = kind or name
        faces = [(f[0], f[1] if len(f) == 2 else (f[1], f[2])) for f in face]
        rig = B.jointed(f"{name} {self.n}", self.col, faces=list(dict.fromkeys(f for _, f in faces)), **LOOKS[kind])
        k = SIZE.get(kind, 1.0)
        scaled(rig, k, ["root"])
        a = self.people[name] = Actor(rig, keys, faces, look, k, reach)
        a.scene = self
        return a

    def dog(self, name, keys, look=(), kind="dog", k=1.0):
        rig = D.build(f"{name} {self.n}", self.col, **MARKS[kind])
        scaled(rig, k, ["body"])
        h = self.dogs[name] = Hound(rig, keys, look, k)
        h.scene = self
        return h

    def thing(self, kind, *binds, arg=None, show=(0, 1.01), scale=None):
        """binds: (time, how, ...). how: "at" x y z rx ry rz | a part: "kuma.palm_px" (dx dy dz) (rx ry rz) | "kuma.two" | "kuma.pole"."""
        self.props.append((prop(kind, self.col, arg), binds, show, scale))
        return self.props[-1][0]

    def cam(self, *keys, ease="io", shake=()):
        """keys: (time, eye, target, lens). Eye and target are points, or (dx, dy, dz, "name") to ride along with somebody."""
        self.camera, self.ease, self.shake = keys, ease, shake

    # solving
    def part(self, name, joint, u):
        who = self.people.get(name) or self.dogs[name]
        if self._memo.get((name, u)) is None:
            self._memo[name, u] = who.solve(u)
        m = self._memo[name, u]
        k = who.k
        if joint == "mouth":
            q = m["head"] @ Matrix.Translation((0, -0.86, -0.2))
        else:
            q = m[joint]
        return Matrix.LocRotScale(q.to_translation() * k, q.to_quaternion(), None)

    def point(self, v, u):
        """("kuma",) is a face; ("kuma", "palm_px") a joint; ("lens",) the camera."""
        if v[0] == "lens":
            return self.eye(u)[0]
        if len(v) > 1:
            return self.part(v[0], v[1], u).to_translation()
        who = self.people.get(v[0])
        if who:
            pos, yaw, hip, *_ = who.state(u)   # not the solved head: two people may look at each other
            return (pos + V((0, 0, hip + 2.6))) * who.k
        h = self.dogs[v[0]]
        a, b, raw = keyed(h.keys, u)
        p = a[1].lerp(b[1], io(raw))
        return (p + A.heading(a[2])[0] * 1.0 + V((0, 0, 1.7))) * h.k

    def eye(self, u):
        a, b, raw = keyed(self.camera, u)
        w = A.EASE[self.ease](raw)

        def spot(p):
            if len(p) == 4:
                who = self.people.get(p[3]) or self.dogs.get(p[3])
                base = who.state(u)[0] * who.k if p[3] in self.people else self.part(p[3], "body", u).to_translation() * V((1, 1, 0)) if p[3] in self.dogs else self.bound(p[3], u)
                return base + V(p[:3])
            return V(p)
        at, to = spot(a[1]).lerp(spot(b[1]), w), spot(a[2]).lerp(spot(b[2]), w)
        for t0, amp in self.shake:   # a hit: one bounce that dies in a few frames
            x = (u - t0) * self.dur
            if 0 <= x < 0.3:
                at = at + V((0, 0, -amp * math.exp(-x * 14) * math.cos(x * 60)))
        roll = (a[4] if len(a) > 4 else 0) + ((b[4] if len(b) > 4 else 0) - (a[4] if len(a) > 4 else 0)) * w
        return at, to, a[3] + (b[3] - a[3]) * w, roll

    def bind(self, b, u):
        how = b[1]
        if how == "at":
            v = (*b[2:], 0, 0, 0)[:6]
            return Matrix.Translation(v[:3]) @ rot(v[3:6])
        if how == "fn":
            return b[2](u)
        who, joint = how.split(".")
        off, r = (b[2] if len(b) > 2 else (0, 0, 0)), (b[3] if len(b) > 3 else (0, 0, 0))
        if joint.startswith("hand_"):   # at the hand, turned as the world is
            return Matrix.Translation(self.part(who, "palm_" + joint[5:], u) @ V((0, 0, -0.2)) + V(off)) @ rot(r)
        if joint == "two":   # between the hands, upright, facing the way the chest faces
            p, q = (self.part(who, "palm_" + s, u) @ V((0, 0, -0.15)) for s in ("px", "nx"))
            c = self.part(who, "chest", u).to_euler("ZXY").z
            return Matrix.Translation((p + q) / 2) @ Matrix.Rotation(c, 4, "Z") @ Matrix.Translation(off) @ rot(r)
        if joint == "pole":   # along the line through both hands
            p, q = (self.part(who, "palm_" + s, u) @ V((0, 0, -0.2)) for s in ("px", "nx"))
            x = (p - q).normalized()
            return Matrix.Translation((p + q) / 2) @ x.to_track_quat("X", "Z").to_matrix().to_4x4() @ Matrix.Translation(off)
        return self.part(who, joint, u) @ Matrix.Translation(off) @ rot(r)

    def held(self, who, side, pitch, axis="X", slide=0.0, turn=lambda u: 0.0):
        """A long thing in one hand, pointing forward and up by pitch(u) degrees. axis: the thing's own long axis."""
        base = A.R("Z", -90) if axis == "X" else A.R("X", 90)
        along = V((slide, 0, 0)) if axis == "X" else V((0, 0, slide))

        def f(u):
            a = self.people[who]
            p = self.part(who, "palm_" + side, u) @ V((0, 0, -0.16))
            r = A.R("Z", a.state(u)[1] + turn(u)) @ A.R("X", -pitch(u)) @ base
            return Matrix.Translation(p + r @ along) @ r.to_4x4()
        return f

    def on_lens(self, t0, t1, d=3.4, tilt=4):
        """Paper that flies in from the right at t0 and lies flat on the lens at t1."""
        def f(u):
            at, to, lens, _ = self.eye(u)
            q = (to - at).to_track_quat("-Z", "Y").to_matrix()
            w = A._back(max(0.0, min(1.0, (u - t0) / (t1 - t0))), 1.0)
            off = V((4.5 * (1 - w), -0.8 * (1 - w), -d * lens / 35))
            return Matrix.Translation(at + q @ off) @ (q @ A.R("Z", tilt + 30 * (1 - w)) @ A.R("X", -90)).to_4x4()
        return f

    def at(self, word):
        """When a word is first spoken, as a moment of this shot."""
        said = next(t for ln in self.timing["lines"] for w, t in zip(ln.get("text", "").split(), ln["words"]) if w.strip(".,").lower() == word)
        return (said * self.timing["fps"] - self.f0) / (self.dur * self.timing["fps"])

    def placed(self, binds, u):
        a, b, raw = keyed(binds, u)
        ma = self.bind(a, u)
        if a is b:
            return ma
        if a[1] == "at" and b[1] == "at":
            w = io(raw)
        else:   # a new hold: swap over in the last tenth of a second before it
            w = io(1 - (b[0] - u) * self.dur / 0.12)
        if w <= 0:
            return ma
        mb = self.bind(b, u)
        return Matrix.LocRotScale(ma.to_translation().lerp(mb.to_translation(), w), ma.to_quaternion().slerp(mb.to_quaternion(), w), None)

    def settle(self, us):
        self._memo = {}
        for who in self.people.values():
            if who.reach:
                who.approach(us[::2])
                most = {}
                for u in us:   # one elbow direction for the whole shot, so that no elbow jumps
                    who.solve(u)
                    most = {side: max(most.get(side, 0), k) for side, k in who.used.items()}
                who.swing = most
        self._memo = {}

    def bake(self, frames, us):
        """frames: scene frame numbers. us: the moment of the shot (0 to 1) at each of them."""
        self.settle(us)
        for who in (*self.people.values(), *self.dogs.values()):
            poses = [who.solve(u) for u in us]
            if isinstance(who, Actor):
                A.bake_rig(who.rig, poses, frames)
                for key, ob in who.rig["faces"].items():
                    A.show(ob, [[c[1] for c in who.face if c[0] <= u + 1e-6][-1] == key for u in us], frames)
            else:
                A.bake_rig(who.rig, poses, frames, D.TREE)
        for root, binds, show, scale in self.props:
            mats = [self.placed(binds, u) for u in us]
            sc = [tuple(scale(u)) if callable(scale) else scale if isinstance(scale, tuple) else (scale or 1,) * 3 for u in us]
            A.bake(root, mats, frames, scale=sc)
            seen = [show[0] <= u < show[1] for u in us]
            if not all(seen):
                for o in root.children_recursive:
                    if o.type in ("MESH", "CURVE", "LIGHT"):
                        A.show(o, seen, frames)
        cam = bpy.data.objects.new(f"cam {self.n}", bpy.data.cameras.new(f"cam {self.n}"))
        self.col.objects.link(cam)
        cam.data.clip_start, cam.data.clip_end, cam.rotation_mode = 0.02, 400, "QUATERNION"
        eyes = [self.eye(u) for u in us]
        A._curves(cam, "location", [e[0] * S for e in eyes], frames)
        A._curves(cam, "rotation_quaternion", [(e[1] - e[0]).to_track_quat("-Z", "Y") @ Matrix.Rotation(math.radians(e[3]), 3, "Z").to_quaternion() for e in eyes], frames)
        cam.data["lenses"] = [e[2] for e in eyes]
        self.lenses = [e[2] for e in eyes]
        return cam

    def drop(self):
        for o in list(self.col.all_objects):
            bpy.data.objects.remove(o)
        bpy.data.collections.remove(self.col)
        for pool in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights, bpy.data.actions):   # materials stay: they are shared
            for d in [d for d in pool if not d.users]:
                pool.remove(d)


# ---------- sets ----------

def sunlight(col, el, az, power, color, name="Key sun"):
    s = L.sun(col, el, az, power, name)
    s.data.color, s.data.angle = B.lin(color)[:3], math.radians(1.2)
    return s


def plain_sky(top, strength):
    w = bpy.data.worlds.new("plain")
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = B.lin(top), strength
    bpy.context.scene.world = w


def set_room(col):
    """The audience room as blocks: straw mats, a raised end, paper screens on the sun side, a painted wall. The shogun faces -Y."""
    b = lambda n, size, at, c, **k: B.box(n, [v * S for v in size], [v * S for v in at], col, B.mat(c, 0.85), **k)
    for i in range(6):
        for j in range(8):
            b(f"mat {i} {j}", (4.92, 4.92, 0.2), (-12.5 + i * 5, -24 + j * 5, -0.1), "#C9BD8A" if (i + j) % 2 else "#BFB27E", bevel=0)
    b("dais", (30, 12, 0.9), (0, 19, 0.45), "#4A2E1E")
    b("dais mat", (29, 11.4, 0.1), (0, 19, 0.95), "#C9BD8A", bevel=0)
    b("gold wall", (30, 0.3, 14), (0, 25, 7), "#B98F3C")
    trunk = B.mat("#4F3A28", 0.9)
    B.tube("painted pine", [(x * S, 24.8 * S, z * S) for x, z in ((-11, 1.5), (-9.5, 5), (-6, 7), (-2, 9.5), (4, 10.5))], 0.35 * S, col, trunk)
    for i, (x, z, r) in enumerate(((-10, 8, 2.2), (-5, 9.6, 2.4), (0, 11.6, 2.2), (5, 11.2, 2.4), (9, 9.6, 1.8))):
        B.ball(f"needles {i}", (2 * r * S, 0.2 * S, 1.3 * r * S), (x * S, 24.75 * S, z * S), col, B.mat("#3F5A3C", 0.9))
    for sx in (-1, 1):
        for j in range(8):
            b(f"post {sx} {j}", (0.5, 0.5, 14), (sx * 15, -25 + j * 7, 7), "#3C2517")
            if sx > 0:
                b(f"panel {j}", (0.2, 6.5, 14), (15, -21.5 + j * 7, 7), "#A9854A")
            else:   # paper screens, one slid open: the bar of sun comes through there
                if j != 4:
                    B.box(f"paper {j}", (0.1 * S, 6.5 * S, 11 * S), (-15 * S, (-21.5 + j * 7) * S, 5.5 * S), col, edo.paper(0.5), bevel=0)
                for k in range(5):
                    b(f"lattice {j} {k}", (0.16, 0.12, 11), (-14.9, -24.2 + j * 7 + k * 1.4 if j != 4 else -24.2 + 35 + k * 0.2, 5.5), "#3C2517", bevel=0)
        b(f"beam {sx}", (0.8, 54, 0.9), (sx * 15, 0, 13.6), "#3C2517")
    b("ceiling", (31, 54, 0.3), (0, 0, 14.4), "#6A4C30", bevel=0)
    b("desk", (3.4, 1.6, 0.2), (0, 14.4, 2.2), "#2A1712")
    for sx in (-1, 1):
        b(f"desk leg {sx}", (0.2, 1.5, 1.2), (sx * 1.5, 14.4, 1.6), "#2A1712")
    lamp = B.area("room fill", col, (0, -10 * S, 12 * S), (0, 12 * S, 2 * S), 320, 6, B.lin("#DCE4EE")[:3])
    lamp.data.use_shadow = False
    plain_sky("#AFC3DA", 0.55)
    return {"sun": sunlight(col, 30, -90, 9, "#FFE2B0")}


def set_kennels(col):
    """The kennels as blocks: a gate, a long yard, rows of thatched sheds with fences. The cart road runs along +X."""
    b = lambda n, size, at, c, **k: B.box(n, [v * S for v in size], [v * S for v in at], col, B.mat(c, 0.9), **k)
    B.box("ground", (500 * S, 500 * S, 0.1), (60 * S, 60 * S, -0.05), col, L.pbr("DirtRoad", "#C2A075", 0.95, "plain", 3.0, 0.2), bevel=0)
    for row in range(7):
        for k in range(9):
            x, y = -40 + k * 17, 15 + row * 17
            b(f"shed {row} {k}", (13, 7, 5), (x, y, 2.5), ("#A98454", "#B8925E", "#9A784C")[(row + k) % 3], bevel=0)
            B.hull(f"thatch {row} {k}", [((x + sx * 7.6) * S, (y + sy * 4.8) * S, 4.8 * S) for sx in (-1, 1) for sy in (-1, 1)] + [((x + sx * 6) * S, y * S, 8.6 * S) for sx in (-1, 1)], (0, 0, 0), col, B.mat(("#C9AE74", "#BFA268")[(row * 3 + k) % 2], 0.95))
            for j in range(3):
                b(f"door {row} {k} {j}", (2.4, 0.2, 3), (x - 4 + j * 4, y - 3.55, 1.5), "#3A2A1C", bevel=0)
    for k in range(60):
        b(f"fence {k}", (0.3, 0.3, 3), (-48 + k * 2.4, 8.6, 1.5), "#8A6A42", bevel=0)
    for z in (1.1, 2.3):
        b(f"fence rail {z}", (146, 0.2, 0.25), (24, 8.5, z), "#8A6A42", bevel=0)
    for sx in (-1, 1):
        b(f"gate post {sx}", (1.2, 1.2, 13), (-22 + sx * 6, -13, 6.5), "#4E331F")
    b("gate beam", (17, 1.2, 1.2), (-22, -13, 12.4), "#4E331F")
    b("gate beam 2", (14, 0.8, 0.8), (-22, -13, 10.2), "#4E331F")
    for k in range(12):
        b(f"wall {k}", (6, 0.6, 6), (-34 - k * 6.2, -13, 3), "#D8CBB0", bevel=0)
        b(f"wall b {k}", (6, 0.6, 6), (-10 + k * 6.2, -13, 3), "#D8CBB0", bevel=0)
    L.proc_sky(38, 60, 0.2)
    return {"sun": sunlight(col, 38, -120, 8, "#FFE7C2")}


def set_bridge(col):
    """The bridge as blocks: an arched plank deck along X with rails, dark water, far houses with a few lights."""
    b = lambda n, size, at, c, **k: B.box(n, [v * S for v in size], [v * S for v in at], col, B.mat(c, 0.85), **k)
    B.box("water", (400 * S, 300 * S, 0.1), (0, 0, -7 * S), col, B.mat("#22384F", 0.06, 0.0, extra={"Specular IOR Level": 0.8}), bevel=0)
    deck, near = (lambda x: 1.6 * (1 - (x / 34) ** 2)), []
    for k in range(76):
        x = -34 + k * 0.9
        b(f"plank {k}", (0.84, 9, 0.35), (x, 0, deck(x) - 1.78), ("#7A6250", "#6E5848", "#836B57")[k % 3], bevel=0.01)
    for sy in (-1, 1):
        for k in range(13):
            x = -33 + k * 5.5
            post = b(f"rail post {sy} {k}", (0.5, 0.5, 4.2), (x, sy * 4.3, deck(x) + 0.5), "#4A3426")
            cap = B.ball(f"cap {sy} {k}", (0.7 * S, 0.7 * S, 0.8 * S), (x * S, sy * 4.3 * S, (deck(x) + 2.9) * S), col, B.mat("#3A4A44", 0.4, 0.5))
            near += [post, cap] if sy < 0 else []
        for z in (0.6, 1.9):
            rail = B.tube(f"rail {sy} {z}", [((-33 + i * 3.3) * S, sy * 4.3 * S, (deck(-33 + i * 3.3) + z) * S) for i in range(21)], 0.17 * S, col, B.mat("#4A3426", 0.8))
            near += [rail] if sy < 0 else []
    for k in range(5):
        for sy in (-1, 1):
            b(f"pile {k} {sy}", (0.8, 0.8, 9), (-24 + k * 12, sy * 3.2, -5.2), "#3E2C20")
    for side in (-1, 1):
        b(f"bank {side}", (60, 300, 6), (side * 64, 0, -4.6), "#2B3138", bevel=0)
    for k in range(26):
        x, y = -95 + k * 7.6, 62 + 7 * ((k * 5) % 3)
        h = 7 + (k * 7) % 4
        b(f"house {k}", (7, 7, h), (x, y, h / 2 - 5), "#27303D", bevel=0)
        B.hull(f"house roof {k}", [((x + sx * 4.4) * S, (y + sy * 4.6) * S, (h - 5) * S) for sx in (-1, 1) for sy in (-1, 1)] + [((x + sx * 3) * S, y * S, (h - 2.4) * S) for sx in (-1, 1)], (0, 0, 0), col, B.mat("#1E2632", 0.9))
        if k % 3 == 0:
            B.box(f"window {k}", (1.2 * S, 0.1 * S, 1.4 * S), (x * S, (y - 3.6) * S, (h / 2 - 5) * S), col, L.emissive("window", "#FFB663", 4.0), bevel=0)
    b("far bank", (260, 60, 4), (0, 86, -6.5), "#242C36", bevel=0)
    B.ball("moon", (9 * S, 0.5 * S, 9 * S), (-30 * S, 120 * S, 44 * S), col, L.emissive("moon", "#F4EBD0", 3.0))
    plain_sky("#5F80AE", 1.0)
    return {"sun": sunlight(col, 28, 150, 1.6, "#9DB9E6"), "deck": deck, "near": near}


def merge_street():
    """Build the approved street once and merge its 9,600 objects, which makes a rough frame three times faster."""
    col = bpy.context.scene.collection
    edo.street(col)
    for o in list(col.all_objects):
        if o.name.startswith(("Steam", "Haze", "Shaft", "Mote", "Sun ribbon", "Alley cherry")) or "ine" in o.name.split(" ")[0] + (o.name.split(" ") + [""])[1] and "pine" in o.name.lower() or (o.type == "LIGHT" and o.data.type != "SUN") or o.name.startswith(("Stall sign", "Sign cord", "Fish tub 0", "Fish tub 1", "Stall basket", "Notice text")):
            bpy.data.objects.remove(o)
    dg, groups, old = bpy.context.evaluated_depsgraph_get(), {}, []
    for o in col.all_objects:
        if o.type in ("MESH", "CURVE") and "herry" not in o.name:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            me.transform(o.matrix_world)
            groups.setdefault(tuple(s.material.name if s.material else "" for s in o.material_slots), []).append(me)
            old.append(o)
    for k, meshes in enumerate(groups.values()):
        obs = [bpy.data.objects.new(f"Street part {k}", me) for me in meshes]
        for o in obs:
            col.objects.link(o)
        if len(obs) > 1:
            with bpy.context.temp_override(active_object=obs[0], object=obs[0], selected_editable_objects=obs):
                bpy.ops.object.join()
    for o in old:
        bpy.data.objects.remove(o)
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=CACHE)
    print("MERGED", len(bpy.data.objects), "objects")


# ---------- rendering ----------

def quick_settings(scene):
    r, e = scene.render, scene.eevee
    r.engine, e.taa_render_samples, e.use_raytracing, e.shadow_resolution_scale = "BLENDER_EEVEE", 6, False, 0.25
    r.resolution_x, r.resolution_y, r.use_motion_blur, r.use_persistent_data = 540, 960, False, True
    r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 90
    scene.view_settings.look = "AgX - Medium High Contrast"


def main():
    import blocking, time
    from shots import SHOTS
    args = sys.argv[sys.argv.index("--") + 1:]
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    if args[0] == "street":
        return merge_street()
    timing = json.load(open(os.path.join(OUT, "timing.json")))
    place = args[1]
    todo = [int(a) for a in args[2:]] or [s["n"] for s in SHOTS if s["set"] == place]
    assert set(todo) <= {s["n"] for s in SHOTS if s["set"] == place}, f"not all of {todo} are in the {place}"
    if place == "street":
        bpy.ops.wm.open_mainfile(filepath=CACHE)
    scene = bpy.context.scene
    quick_settings(scene)
    parts = {"room": set_room, "kennels": set_kennels, "bridge": set_bridge}[place](scene.collection) if place != "street" else {"sun": next(o for o in scene.objects if o.type == "LIGHT")}
    base = (parts["sun"].rotation_euler.copy(), tuple(parts["sun"].data.color), parts["sun"].data.energy)
    for n in todo:
        t0, k = time.time(), next(k for k in timing["shots"] if k["n"] == n)
        f0, f1 = k["f0"], k["f1"]
        parts["sun"].rotation_euler, parts["sun"].data.color, parts["sun"].data.energy = base
        shot = Shot(n, (f1 - f0) / timing["fps"])
        shot.timing, shot.f0 = timing, f0
        for o in parts.get("near", ()):   # the rail between us and the bridge is taken away once we are on it
            o.hide_render = n != 34
        getattr(blocking, f"shot{n}")(shot, parts)
        if args[0] == "sheet":
            frames = sorted({f0, (f0 + f1) // 2, f1 - 1})
        else:
            frames = list(range(f0 + f0 % 2, f1, 2))
        us = [(f - f0) / (f1 - f0) for f in frames]
        cam = shot.bake(frames, us)
        scene.camera = cam
        out = os.path.join(OUT, "sheet" if args[0] == "sheet" else "frames")
        os.makedirs(out, exist_ok=True)
        for i, f in enumerate(frames):
            cam.data.lens = shot.lenses[i]
            scene.frame_set(f)
            if hasattr(shot, "each"):
                shot.each(us[i], scene, parts)
            path = os.path.join(out, f"{n:02d}-{i}.jpg" if args[0] == "sheet" else f"{f:05d}.jpg")
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            if args[0] != "sheet" and f + 1 < timing["frames"]:   # on twos: the next frame is the same picture
                with open(path, "rb") as a, open(os.path.join(out, f"{f + 1:05d}.jpg"), "wb") as z:
                    z.write(a.read())
        shot.drop()
        print(f"SHOT {n} {len(frames)} pictures {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
