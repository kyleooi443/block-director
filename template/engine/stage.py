"""The stage: poses, walking, reaching, dogs, things to hold, and the Shot that blocking.py directs.

Everything is in studs. Times inside a shot run from 0 to 1, so a new voice only stretches them.
px is the character's own left side, nx the right. The people are in cast.py, the places in places.py, the shots in blocking.py.
"""
import math
import bpy
from mathutils import Matrix, Vector
import act as A, blocky as B, dog as D, decals, kit, look as L
import cast
from kit import make_fish

S, V = B.STUD, Vector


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
    if kind in cast.PROPS:   # this film's own things win over the ones below
        cast.PROPS[kind](root, col, arg)
        return root
    s = lambda *a: tuple(v * S for v in a)
    skin = dict(uv=False, tinted=False)
    wood, pale, ink = kit.real("weathered_planks", (1.35, 1.05, 0.78), scale=1.5, weather=0.5, **skin), kit.real("rough_linen", (0.9, 0.82, 0.66), scale=2.2, dye=True, weather=0.3, bump=0.35, **skin), B.mat("#1B1512", 0.6)
    weave = lambda rgb, scale=3.0: kit.real("rough_linen", rgb, scale=scale, dye=True, weather=0.3, **skin)
    if kind == "pole":   # long axis X
        kit.bamboo("pole", (-2.8, 0, 0), (2.8, 0, 0), 0.13, col, root)
        for x in (-2.7, 2.7):
            B.cyl("pole end", 0.17 * S, 0.14 * S, s(x, 0, 0), col, wood, root, rot=(0, 90, 0))
    elif kind == "fish":
        f = make_fish("fish", arg or "#D2483A", col)
        f.parent, f.scale = root, (1.25,) * 3
    elif kind == "notice":   # faces -Y
        w, h, text = arg
        B.box("sheet", s(w, 0.05, h), (0, 0, 0), col, pale, root, bevel=0)
        kit.sign("words", kit.lettering(text, aspect=w / h), (w * 0.8, h * 0.84), (0, -0.04, 0), col, root)
    elif kind == "board":
        w, h, text = arg
        B.box("board", s(w, 0.16, h), (0, 0, 0), col, kit.real("hinoki_planks", (1.0, 0.86, 0.66), scale=1.1, weather=0.4, **skin), root)
        kit.sign("words", kit.lettering(text, aspect=w / h), (w * 0.9, h * 0.86), (0, -0.1, 0), col, root)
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
        kit.tub("tub", 1.1, 1.0, (0, 0, 0), col, root, "water")
        for i in range(3):
            f = make_fish(f"tub fish {i}", ("#D2483A", "#7FA3B5", "#8FB0A8")[i], col)
            f.parent, f.location, f.rotation_euler = root, s(0.4 * math.cos(i * 2.1), 0.4 * math.sin(i * 2.1), 0.95), (1.2, 0, i * 2.1)
    elif kind == "basket":
        kit.basket("basket", 1.0, 1.0, (0, 0, 0), col, root)
    elif kind == "fishbasket":
        kit.basket("basket", 0.9, 0.9, (0, 0, 0), col, root)
        for i in range(4):
            f = make_fish(f"basket fish {i}", ("#D2483A", "#7FA3B5")[i % 2], col)
            f.parent, f.location, f.rotation_euler = root, s(0.3 * math.cos(i * 1.6), 0.3 * math.sin(i * 1.6), 0.95), (1.3, 0.2, i * 1.6)
    elif kind == "baby":   # a basket with a wrapped baby in it, head toward -X
        kit.basket("cradle", 1.15, 0.9, (0, 0, 0), col, root, tall=1.0)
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
        kit.sign("bill words", kit.lettering("BILL", aspect=1.4), (0.9, 0.64), (0, -0.07, 0), col, root)
    elif kind == "scroll":   # paper between two rods, faces -Y
        w, h, text = arg or (2.2, 1.5, "")
        B.box("paper", s(w, 0.04, h), (0, 0, 0), col, pale, root, bevel=0)
        for sx in (-1, 1):
            B.cyl("rod", 0.1 * S, (h + 0.5) * S, s(sx * w / 2, 0, 0), col, B.mat("#6E2A20", 0.5), root)
        if text:
            kit.sign("scroll words", kit.lettering(text, aspect=w / h), (w * 0.82, h * 0.86), (0, -0.035, 0), col, root)
    elif kind == "roll":
        B.cyl("roll", 0.26 * S, 2.2 * S, (0, 0, 0), col, pale, root, rot=(0, 90, 0))
    elif kind == "ledger":   # lies flat, read from -Y; arg: strokes on the last line
        B.box("ledger", s(3.2, 2.4, 0.14), (0, 0, 0), col, pale, root)
        for i in range(13):
            x, y = -1.1 + (i % 5) * 0.28 + (0.35 if i % 5 == 4 else 0) * 0, 0.75 - (i // 5) * 0.52
            m = B.box(f"stroke {i}", s(0.07, 0.36, 0.02), s(x + 0.0, y, 0.08), col, ink, root, bevel=0)
            m["stroke"] = i
        for i, t in enumerate(("13", "14")):
            kit.sign("no " + t, kit.lettering(t, aspect=1.3), (0.6, 0.46), (1.15, 0.0 - i * 0.62, 0.085), col, root, rot=(-90, 0, 0))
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
            B.cyl("wheel", 1.6 * S, 0.24 * S, s(-0.4, sy * 1.85, 1.6), col, kit.real("weathered_planks", (0.75, 0.6, 0.48), scale=1.2, weather=0.8, **skin), root, rot=(90, 0, 0))
            B.cyl("hub", 0.4 * S, 0.4 * S, s(-0.4, sy * 1.85, 1.6), col, wood, root, rot=(90, 0, 0))
            for a in range(4):
                B.box("spoke", s(2.9, 0.3, 0.2), s(-0.4, sy * 1.85, 1.6), col, kit.real("hinoki_planks", (0.95, 0.74, 0.5), scale=1.2, weather=0.5, **skin), root, rot=(0, 45 * a, 0))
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
        rig = B.jointed(f"{name} {self.n}", self.col, faces=list(dict.fromkeys(f for _, f in faces)), **cast.LOOKS[kind])
        k = cast.SIZE.get(kind, 1.0)
        scaled(rig, k, ["root"])
        a = self.people[name] = Actor(rig, keys, faces, look, k, reach)
        a.scene = self
        return a

    def dog(self, name, keys, look=(), kind="dog", k=1.0):
        rig = D.build(f"{name} {self.n}", self.col, **cast.DOGS[kind])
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
        """When a word is next spoken after this shot begins, as a moment of this shot."""
        start = self.f0 / self.timing["fps"] - 0.1
        said = next((t for ln in self.timing["lines"] for w, t in zip(ln.get("text", "").split(), ln.get("words", ())) if t >= start and w.strip(".,?!;:\"'").lower() == word.lower()), None)
        assert said is not None, f"shot {self.n}: the word {word!r} is not spoken after its start"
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
                    A.show(ob, [([c[1] for c in who.face if c[0] <= u + 1e-6] or [who.face[0][1]])[-1] == key for u in us], frames)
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
