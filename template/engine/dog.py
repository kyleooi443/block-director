"""A blocky street dog with legs, spine, neck, ears, tail, jaw and eyelids. act.py's IK and baking move it.

Sizes are in studs, as in blocky.py. It is our own design in the same block style (a curled-tail Japanese village dog), not a
Roblox asset. It faces -Y with its feet on the floor. The dark ear and the patch on that eye are its "familiar face".
"""
import math
from mathutils import Matrix, Vector
import blocky as B
import act as A

S = B.STUD
STAND = 1.1                                    # height of the spine joint when standing
HIND, FRONT = (0.25, 0.66, -0.14), (0.27, -0.6, -0.18)   # leg roots from the spine joint (x is mirrored)
UP, LOW, PAW = 0.45, 0.43, 0.13                # upper leg, lower leg, ankle height
NECK, HEAD = (0, -0.74, 0.26), (0, -0.2, 0.34)  # neck joint on the chest; head joint on the neck
LEGS = {"hl": (1, HIND), "hr": (-1, HIND), "fl": (1, FRONT), "fr": (-1, FRONT)}
TREE = {"body": None, "chest": "body", "neck": "chest", "head": "neck", "jaw": "head", "lid": "head", "ear_l": "head", "ear_r": "head",
        "tail1": "body", "tail2": "tail1", "tail3": "tail2"}
for _l, (_sx, _r) in LEGS.items():
    TREE.update({f"up_{_l}": "chest" if _l[0] == "f" else "body", f"low_{_l}": f"up_{_l}", f"paw_{_l}": f"low_{_l}"})


def build(name, col, fur="#C27A3E", cream="#F2E2C6", dark="#4B3526"):
    """Returns the joints (empties), keyed as in TREE, plus mouth: an empty between the jaws for what it carries."""
    P, f, c, d = {}, B.mat(fur, 0.75, extra={"Sheen Weight": 0.35}), B.mat(cream, 0.8, extra={"Sheen Weight": 0.35}), B.mat(dark, 0.75)
    ink = B.mat("#121010", 0.2, extra={"Coat Weight": 0.5})
    for k, par in TREE.items():
        P[k] = B.empty(f"{name} {k}", col, P[par] if par else None)

    def block(n, size, loc, m, par, bevel=0.014, rot=(0, 0, 0)):
        return B.box(f"{name} {n}", [v * S for v in size], [v * S for v in loc], col, m, P[par], rot, bevel)

    def along(n, w, h, length, m, par, sign):   # a body block lying along Y from its joint, rounded at the joint
        ob = B.limb(f"{name} {n}", w, h, h / 2, length, col, m, P[par], round_top=True, bevel=0.02)
        ob.rotation_euler[0] = math.radians(90 * sign)
        return ob
    along("rump", 0.82, 0.8, 0.95, f, "body", 1)
    along("ribs", 0.92, 0.94, 0.92, f, "chest", -1)
    block("belly", (0.6, 0.8, 0.12), (0, 0.45, -0.39), c, "body")
    block("bib", (0.62, 0.14, 0.7), (0, -0.9, -0.06), c, "chest", 0.02)
    block("neck block", (0.58, 0.6, 0.72), (0, -0.04, 0.12), f, "neck", 0.02, (28, 0, 0))
    block("skull", (0.92, 0.78, 0.76), (0, -0.24, 0.1), f, "head", 0.03)
    block("cheeks", (0.97, 0.36, 0.34), (0, -0.4, -0.1), c, "head", 0.025)
    block("snout", (0.46, 0.46, 0.27), (0, -0.82, -0.04), c, "head", 0.022)
    B.ball(f"{name} nose", (0.2 * S, 0.14 * S, 0.14 * S), (0, -1.05 * S, 0.07 * S), col, ink, P["head"])
    block("chin", (0.4, 0.44, 0.1), (0, -0.2, -0.05), c, "jaw", 0.012)
    block("tongue", (0.26, 0.4, 0.04), (0, -0.2, 0.015), B.mat("#E8605A", 0.4), "jaw", 0.006)
    for sx, ear in ((1, "ear_l"), (-1, "ear_r")):
        if sx < 0:   # the familiar patch round one eye
            block("patch", (0.36, 0.05, 0.42), (-0.27, -0.622, 0.2), d, "head", 0.008)
        B.ball(f"{name} eye {sx}", (0.17 * S, 0.07 * S, 0.23 * S), (sx * 0.25 * S, -0.645 * S, 0.17 * S), col, ink, P["head"])
        B.ball(f"{name} glint {sx}", (0.05 * S, 0.03 * S, 0.06 * S), ((sx * 0.25 + 0.03) * S, -0.678 * S, 0.22 * S), col, B.mat("#FFFFFF", 0.2), P["head"])
        B.ball(f"{name} brow {sx}", (0.15 * S, 0.09 * S, 0.09 * S), (sx * 0.23 * S, -0.655 * S, 0.395 * S), col, c, P["head"])
        block(f"lid {sx}", (0.24, 0.07, 0.14), (sx * 0.25, -0.655, 0.36), d if sx < 0 else f, "lid", 0.006)
        m = d if sx < 0 else f
        B.hull(f"{name} ear {sx}", [(x * S, y * S, z * S) for x, y, z in ((-0.17, -0.08, 0), (0.17, -0.08, 0), (-0.17, 0.1, 0), (0.17, 0.1, 0),
               (-0.04 + sx * 0.03, -0.04, 0.4), (0.04 + sx * 0.03, 0.04, 0.4))], (0, 0, 0), col, m, P[ear])
        B.hull(f"{name} inner ear {sx}", [(x * S, y * S, z * S) for x, y, z in ((-0.1, -0.1, 0.04), (0.1, -0.1, 0.04), (sx * 0.03, -0.062, 0.3),
               (-0.1, -0.07, 0.04), (0.1, -0.07, 0.04))], (0, 0, 0), col, c, P[ear], bevel=0.002)
    for k, (w, ln) in enumerate(((0.3, 0.36), (0.27, 0.34), (0.22, 0.3)), 1):
        B.limb(f"{name} tail block {k}", w, w, w / 2, ln, col, f if k < 3 else c, P[f"tail{k}"], round_top=True, bevel=0.015)
    for l, (sx, r) in LEGS.items():
        w = 0.36 if l[0] == "h" else 0.32
        B.limb(f"{name} thigh {l}", w, w + 0.08, 0.2, UP, col, f, P["up_" + l], round_top=True)
        B.limb(f"{name} shank {l}", w - 0.05, w - 0.04, 0.15, LOW + 0.03, col, c, P["low_" + l], round_top=True)
        block(f"paw {l}", (w, 0.46, 0.2), (0, -0.06, 0.1 - PAW), c, "paw_" + l, 0.016)
    P["mouth"] = B.empty(f"{name} mouth", col, P["head"], (0, -0.86 * S, -0.2 * S))
    return P


class Dog:
    """Control tracks: pos (spine joint, world), turn (yaw, pitch, roll), flex (chest pitch), head (world yaw, pitch, roll), jaw and
    ears (degrees open, degrees back), lid (0 open to 1 shut), tail (curl, wag in degrees), feet(t, leg) -> (point, paw pitch)."""

    def __init__(self, pos, turn, flex, head, jaw, ears, lid, tail, feet):
        self.pos, self.turn, self.flex, self.head, self.jaw, self.ears = pos, turn, flex, head, jaw, ears
        self.lid, self.tail, self.feet, self.miss = lid, tail, feet, []


def solve(D, t):
    out, V, m4 = {}, Vector, A.mat4
    p, rb = V(D.pos(t)), A.ypr(D.turn(t))
    rc = rb @ A.R("X", D.flex(t))
    out["body"], out["chest"] = m4(rb, p), m4(rc, p)
    rh = A.ypr(D.head(t))
    neck = p + rc @ V(NECK)
    rn = (rc.to_quaternion().slerp(rh.to_quaternion(), 0.5)).to_matrix()
    head = neck + rn @ V(HEAD)
    out["neck"], out["head"] = m4(rn, neck), m4(rh, head)
    out["jaw"] = m4(rh @ A.R("X", D.jaw(t)), head + rh @ V((0, -0.58, -0.2)))
    out["lid"] = m4(rh, head + rh @ V((0, 0, -0.2 * D.lid(t))))
    for sx, k in ((1, "ear_l"), (-1, "ear_r")):
        out[k] = m4(rh @ A.R("X", -D.ears(t)) @ A.R("Y", sx * 8), head + rh @ V((sx * 0.3, -0.16, 0.45)))
    curl, wag = D.tail(t)
    r, at = rb @ A.R("Y", wag) @ A.R("X", 180 - 25 + curl * 0.2), p + rb @ V((0, 0.84, 0.28))
    for k, ln in ((1, 0.36), (2, 0.34), (3, 0.0)):   # the tail curls forward over the back
        out[f"tail{k}"] = m4(r, at)
        at = at + r @ V((0, 0, -ln))
        r = r @ A.R("X", curl) @ A.R("Y", wag * 0.5)
    for l, (sx, root) in LEGS.items():
        r, at = (rc if l[0] == "f" else rb), None
        at = p + r @ V((sx * root[0], root[1], root[2]))
        foot, tip = D.feet(t, l)
        rp = A.R("Z", D.turn(t)[0]) @ A.R("X", tip)
        ankle = V(foot) + V((0, 0, PAW))
        fwd, _ = A.heading(D.turn(t)[0])
        # front legs fold forward at the wrist, hind legs fold back at the hock
        up, low, miss = A.two_bone(at, V((0, 0, 0)), ankle, UP, LOW, (fwd if l[0] == "f" else -fwd) + V((0, 0, 0.05)), -1 if l[0] == "f" else 1)
        if miss > 0.03 and foot[2] == 0 and tip == 0:   # a paw on the ground
            D.miss.append((round(t, 3), l, round(miss, 3)))
        knee = at + up @ V((0, 0, -UP))
        out["up_" + l], out["low_" + l] = m4(up, at), m4(low, knee)
        out["paw_" + l] = m4(rp, knee + low @ V((0, 0, -LOW)))
    return out


# ---------- gallop ----------

PHASE = {"hl": 0.0, "hr": 0.12, "fl": 0.5, "fr": 0.62}


class Run:
    """A gallop along a path. path(s) -> (x, y, yaw) at distance s; where(t) -> s. The feet depend on distance, not on
    time, so a paw on the ground stays put whatever the speed does. feet0 {leg: point}: where the paws stand at the start."""

    def __init__(self, path, where, stride=3.6, duty=0.17, lift=0.42, feet0=None, t0=0.0):
        self.path, self.where, self.stride, self.duty, self.lift, self.feet0 = path, where, stride, duty, lift, feet0
        self.u0 = {l: where(t0) / stride - PHASE[l] for l in LEGS}

    def _plant(self, n, leg):
        if self.feet0 and n <= math.floor(self.u0[leg]):
            return Vector(self.feet0[leg])
        x, y, yaw = self.path((n + PHASE[leg] + self.duty / 2) * self.stride)
        fwd, left = A.heading(yaw)
        sx, r = LEGS[leg]
        return Vector((x, y, 0)) + fwd * -r[1] + left * sx * r[0]

    def foot(self, t, leg):
        u = self.where(t) / self.stride - PHASE[leg]
        n = math.floor(u)
        u -= n
        if u < self.duty:
            return self._plant(n, leg), 0.0
        a = self.duty
        if self.feet0 and n == math.floor(self.u0[leg]):   # the first swing starts from standing, part way through the cycle
            a = max(a, self.u0[leg] - n)
        u = (u - a) / (1 - a)
        e = u * u * (3 - 2 * u)
        return self._plant(n, leg).lerp(self._plant(n + 1, leg), e) + Vector((0, 0, self.lift * math.sin(math.pi * u))), 55 * math.sin(math.pi * u)

    def body(self, t):
        """(position, turn, flex) of the body: it dips on the front legs, floats when all four are gathered, leans into bends."""
        s = self.where(t)
        a = 2 * math.pi * s / self.stride
        x, y, yaw = self.path(s)
        lean = 0.3 * (self.path(s + 0.6)[2] - self.path(s - 0.6)[2])
        return (Vector((x, y, 0.93 + 0.07 * math.sin(a - 0.9))), Vector((yaw, 7 * math.sin(a + 0.6), lean)), 13 * math.sin(a - 1.4))


def stand(x, y, yaw):
    """Where the four paws stand under a body at (x, y)."""
    fwd, left = A.heading(yaw)
    return {l: Vector((x, y, 0)) + fwd * -r[1] + left * sx * r[0] for l, (sx, r) in LEGS.items()}
