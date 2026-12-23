"""Where everybody stands, what they touch and where the camera is, shot by shot. Read with storyboard.md beside it.

previz.py runs shotN(s, parts) and films it. Studs; times 0 to 1 inside the shot; px is the character's own left hand, nx the right.
The street runs along X. The fish table is at (5, 9), its sign hangs at (5, 7). Looking towards +Y, right on screen is +X.
"""
import math, random
from mathutils import Matrix, Vector as V
import act as A

T = (5.0, 9.0, 2.43)   # top of the fish table
WAVE = (150, 10, 20)


def tr(*k):
    return A.Track(*k)


def sign(s, text):
    s.thing("board", (0, "at", 5, 7.1, 5.85), arg=(5.4, 1.95, text))


def kind_notice(s):   # the words on the big notice board
    s.thing("notice", (0, "at", *board(0, -0.14, 5.95), 0, 0, 156), arg=(5.9, 4.1, "BE KIND|TO ANIMALS"))


def board(x, y, z):   # a place on the notice board, in its own directions (y = -0.14: just in front)
    p = Matrix.Rotation(math.radians(156), 3, "Z") @ V((x, y, 0))
    return p.x - 19, p.y - 9.6, z


def sunlight(parts, el, az, color, power):
    import blocky as B
    o = parts["sun"]
    o.rotation_euler, o.data.color, o.data.energy = (math.radians(90 - el), 0, math.radians(az)), B.lin(color)[:3], power


NOON = (46, -50, "#FFF0D8", 9.0)
DUSK = (12, -75, "#FF9A50", 9.0)
LATE = (20, -75, "#FFD09A", 11.0)


def crowd(s, spots, at=("kuma",), face="shocked", step=0.0, late=0.15, pose="stand", **arms):
    """Onlookers, each a little later than the one before."""
    names = ("man1", "woman1", "man2", "woman2", "clerk")
    for i, (x, y, yaw) in enumerate(spots):
        f, _ = A.heading(yaw)
        t = late + 0.06 * i
        s.man(f"c{i}", [(0, pose, x, y, yaw), (t, pose, x, y, yaw), (min(1, t + 0.3), "back" if step else pose, x - f.x * step, y - f.y * step, yaw, arms)],
              [(0, "neutral"), (t, face)], [(0, at)], kind=names[i % 5])


def swing(s, who="kuma", dog="dog", slow=False, stop=0.42):
    """The frame of shots 1, 52 and 55: the pole, the dog with the fish, the crowd behind."""
    s.thing("pole", (0, "fn", s.held(who, "nx", tr((0, 112.0), (stop, 0.0, "in"), (stop + 0.1, 9.0), (stop + 0.2, 3.0)) if not slow else tr((0, 10.0), (0.5, 20.0), (1, 118.0)), "X", 0.9 if slow else 1.5)))


def fish_mouth(s, dog="dog", color="#D2483A", show=(0, 1.01)):
    return s.thing("fish", (0, f"{dog}.mouth", (0, 0, -0.05), (0, 0, 0)), arg=color, show=show)


SIDE = ((16.0, -5.8, 1.5), (9.9, 1.2, 3.0), 24)   # eye, target, lens of that frame: the dog large in front, Kuma behind it


# ---------- 1 street ----------

def shot1(s, p):
    sign(s, "LIVE FISH")
    s.man("kuma", [(0, "back", 4.2, 1.5, 90, {"nx": (158, -4, 12), "px": (70, 40, 30)}), (0.42, "lean", 5.0, 1.5, 90, {"nx": (78, 0, 4), "px": (-30, 36, 20), "ease": "in"}), (0.55, "lean", 4.85, 1.5, 90, {"nx": (84, 0, 8), "px": (-20, 30, 20)}), (1, "lean", 4.85, 1.5, 90, {"nx": (82, 0, 8), "px": (-22, 30, 20)})],
          [(0, "rage"), (0.5, "shocked")], [(0, ("dog",))])
    swing(s)
    s.dog("dog", [(0, "sit", 13.0, 0.3, 270, {"chew": 12}), (1, "sit", 13.0, 0.3, 270, {"chew": 12, "lid": 0.5})], [(0, ("kuma",))])
    fish_mouth(s)
    crowd(s, [(9.2, 6.2, -10), (0.2, 5.4, 50), (11.8, 6.8, -20)], step=0.5, late=0.4)
    e, t, l = SIDE
    s.cam((0, V(e) + V((2.2, -2.2, 0.2)), t, l), (0.42, e, t, l), (1, e, t, l), ease="in", shake=[(0.42, 0.12)])


def shot2(s, p):
    s.man("kuma", [(0, "lean", 4.85, 1.5, 90, {"nx": (82, 0, 8), "px": (-22, 30, 20)})], [(0, "shocked")], [(0, ("dog",))])
    s.thing("pole", (0, "fn", s.held("kuma", "nx", lambda u: 3 + 0.5 * math.sin(u * 60), "X", 1.5)))
    s.dog("dog", [(0, "sit", 13.0, 0.3, 270, {"chew": 12, "lid": 0.5}), (1, "sit", 13.0, 0.3, 270, {"chew": 12, "lid": 0.6})], [(0, (9.2, -1.6, 2.5))])
    fish_mouth(s)
    s.cam((0, (8.4, -5.4, 2.7), (11.7, 0.5, 2.35), 42))


def shot3(s, p):
    kind_notice(s)
    s.man("kuma", [(0, "stand", 4.6, 1.5, 90, {"nx": (82, 0, 8)}), (0.5, "stand", 4.6, 1.5, 90, {"nx": (60, 0, 20)}), (1, "stand", 4.6, 1.5, 90, {"nx": (50, 0, 30)})], [(0, "rage"), (0.35, "terrified")], [(0, (12, -1.5, 3)), (0.2, (12, -1.5, 3)), (0.5, (7, -8, 4.6)), (1, (7, -8, 4.6))])
    s.thing("pole", (0, "fn", s.held("kuma", "nx", tr((0, -5.0), (1, 20.0)), "X", 2.1)))
    crowd(s, [(1.0, 6.2, 60), (3.0, 7.0, 30)])
    s.cam((0, (9.0, -2.6, 4.7), (5.0, 1.5, 4.8), 48), (1, (8.2, -1.9, 4.7), (4.9, 1.5, 4.8), 50))


def shot4(s, p):
    kind_notice(s)
    s.man("kuma", [(0, "stand", 4.6, 2.4, 90, {"px": (-30, 8, 40), "nx": (-30, 8, 40)}), (0.3, "stand", 4.6, 2.4, 80, {"px": (-34, -8, 30), "nx": (-34, -8, 30)}), (0.6, "bow", 4.6, 2.4, 80, {"px": (-30, -8, 30), "nx": (-30, -8, 30), "waist": (0, -10, 0)}), (0.9, "stand", 4.6, 2.4, 80, {"px": (-34, -8, 30), "nx": (-34, -8, 30)})], [(0, "terrified"), (0.25, "smile")], [(0, ("lens",))])
    s.thing("pole", (0, "kuma.pole"))
    s.dog("dog", [(0, "stand", 8.6, 0.4, 92), (1, "stand", 21.6, -0.5, 94, {"gallop": True, "ease": "in"})])
    fish_mouth(s)
    crowd(s, [(1.6, 6.6, 50), (-2.0, 5.2, 70), (-1.0, -5.0, 120), (2.2, -6.4, 130)], late=0.0, face="worried")
    s.cam((0, (16.4, -1.5, 1.2), (5, 1.4, 2.7), 28), (1, (20.4, -1.7, 1.1), (8, 1.0, 2.5), 28))


# ---------- 2 shogun's room ----------

def court(s, empty=False):
    s.thing("cushion", (0, "at", 0, 17.0, 1.0))
    if not empty:
        s.thing("notice", (0, "at", 0, 14.4, 2.33, -90, 0, 0), arg=(2.2, 1.3, "BE KIND|TO ANIMALS"))


BENT = {"waist": (0, 6, 0), "nx": (46, 2, 52), "px": (34, 2, 60)}


def shot5(s, p):
    court(s)
    s.man("shogun", [(0, "seiza", 0, 17.0, 0, {"z": 1.2, **BENT}), (1, "seiza", 0, 17.0, 0, {"z": 1.2, "waist": (0, 8, 0), "nx": (50, -6, 44), "px": (34, 2, 60)})], [(0, "neutral")], [(0, (0, 14, 2.4))])
    s.thing("brush", (0, "shogun.hand_nx", (0, -0.2, -0.1), (12, 0, 0)))
    for i, x in enumerate((-5.2, 5.2)):
        s.man(f"o{i}", [(0, "seiza", x, 5, 180), (0.12 + i * 0.08, "seiza", x, 5, 180), (0.5 + i * 0.08, "kowtow", x, 5, 180), (1, "kowtow", x, 5, 180)], kind=("official", "official2")[i])
    s.cam((0, (0, -19, 10.5), (0, 13, 3.6), 36))


def shot6(s, p):
    s.thing("cushion", (0, "at", 0, 17.0, 1.0))
    s.man("shogun", [(0, "seiza", 0, 17.0, 0, {"z": 1.2, **BENT}), (0.35, "seiza", 0, 17.0, 0, {"z": 1.2, **BENT}), (0.8, "seiza", 0, 17.0, 0, {"z": 1.2, "nx": (30, 4, 70), "px": (74, -14, 20)}), (1, "seiza", 0, 17.0, 0, {"z": 1.2, "nx": (30, 4, 70), "px": (72, -14, 22)})], [(0, "neutral"), (0.4, "smile")], [(0, (0, 14, 2.4)), (0.3, (0, 14, 2.4)), (0.5, ("lens",))])
    s.thing("brush", (0, "shogun.hand_nx", (0, -0.2, -0.1), (12, 0, 0)))
    s.thing("notice", (0, "at", 0, 14.4, 2.33, -90, 0, 0), (0.35, "at", 0, 14.4, 2.33, -90, 0, 0), (0.7, "shogun.hand_px", (-1.5, -0.6, -0.3), (-14, 0, 0)), arg=(2.2, 1.3, "BE KIND|TO ANIMALS"))
    s.cam((0, (0.6, 8.0, 3.4), (0, 17, 4.4), 46), (1, (0.5, 9.0, 3.4), (0, 17, 4.4), 46))


def shot7(s, p):
    seal = lambda u: V((1.25, 14.95, 2.33 + (1.3 * (1 - min(1, u / 0.35) ** 2) if u < 0.35 else 0)))
    s.man("shogun", [(0, "seiza", 0, 16.6, 0, {"z": 1.2, "waist": (0, 14, 0)})], [(0, "neutral")], [(0, (0, 14, 2.4))], reach={"nx": lambda u: seal(u) + V((-0.1, 0.1, 1.25))})
    s.thing("seal", (0, "fn", lambda u: Matrix.Translation(seal(u))))
    s.thing("notice", (0, "at", 0, 14.4, 2.33, -90, 0, 0), arg=(3.1, 1.9, "BE KIND|TO ANIMALS| "))
    s.cam((0, (0.1, 12.7, 7.2), (0.1, 14.3, 2.4), 34), shake=[(0.35, 0.16)])


def shot8(s, p):
    s.thing("cushion", (0, "at", -1.9, 17.0, 1.0))
    s.thing("cushion", (0, "at", 2.0, 17.0, 1.0))
    s.man("shogun", [(0, "seiza", -1.9, 17.0, 0, {"z": 1.2, "px": (50, 0, 50), "nx": (30, 0, 50)}), (1, "seiza", -1.9, 17.0, 0, {"z": 1.2, "px": (50, 0, 56), "nx": (30, 0, 50)})], [(0, "neutral")], [(0, (-9, 9, 4)), (0.45, (-9, 9, 4)), (0.75, ("lens",))])
    s.thing("fan", (0, "shogun.hand_px", (0, -0.2, 0.9), (0, 180, 0)))
    s.dog("dog", [(0, "sit", 2.0, 17.2, 0, {"z": 1.45, "lid": 0.4})], [(0, (-7, 9, 3)), (0.45, (-7, 9, 3)), (0.75, (0, 2, 4))])
    s.cam((0, (0, 4.0, 4.0), (0, 17, 4.0), 40))


def shot9(s, p):
    s.man("o0", [(0, "seiza", -5.2, 5, 180, {"pitch": 24, "waist": (0, 20, 0), "px": (80, 4, 30), "nx": (80, 4, 30)}), (0.6, "seiza", -5.2, 5, 180, {"pitch": 24, "waist": (0, 20, 0), "px": (80, 4, 30), "nx": (80, 4, 30)}), (0.95, "seiza", -5.2, 5, 180, {"pitch": 10, "px": (100, 0, 10), "nx": (70, 4, 30)})], [(0, "neutral"), (0.12, "worried", -1), (0.5, "neutral")], [(0, (-5.2, 13, 3)), (0.12, ("lens",)), (0.45, ("lens",)), (0.6, (-9, 12, 2))], kind="official")
    s.cam((0, (-4.2, 10.6, 2.3), (-5.2, 6.2, 2.7), 44))
    s.thing("notice", (0, "at", -5, 5, -4), (0.66, "fn", s.on_lens(0.68, 0.9, 2.2)), arg=(1.43, 2.33, "BE KIND|TO|ANIMALS| "), show=(0.68, 1.01))


# ---------- 3 street ----------

def ring(s, r0, r1, n=8, skip=()):
    for i in range(n):
        if i in skip:
            continue
        a = math.radians(i * 360 / n + 20)
        c, d = math.cos(a), math.sin(a)
        yaw = math.degrees(math.atan2(-c, d))
        t = 0.1 + 0.05 * (i % 4)
        s.man(f"r{i}", [(0, "stand", 3 + c * r0, 0.5 + d * r0, yaw), (t, "stand", 3 + c * r0, 0.5 + d * r0, yaw), (min(1, t + 0.55), "back", 3 + c * r1, 0.5 + d * r1, yaw, {"px": (60, 20, 60), "nx": (60, 20, 60)})],
              [(0, "worried"), (t, "shocked")], [(0, ("kuma",))], kind=("man1", "woman1", "man2", "woman2", "clerk")[i % 5])


def shot10(s, p):
    ring(s, 4.6, 6.8)
    s.man("kuma", [(0, "stand", 3, 0.5, 60, {"nx": (40, 4, 30)}), (0.5, "stand", 3, 0.5, -40, {"px": (30, 50, 20), "nx": (30, 50, 20)}), (1, "stand", 3, 0.5, -120, {"px": (40, 60, 20), "nx": (40, 60, 20)})], [(0, "worried")], [(0, (12, 3, 9)), (0.5, (0, -12, 9)), (1, (-10, -4, 9))])
    s.thing("pole", (0, "at", 5.2, -0.4, 3.0, 0, 20, 30), (0.3, "at", 5.4, -0.8, 0.14, 0, 0, 42), (0.42, "at", 5.5, -0.9, 0.5, 0, 6, 47), (0.52, "at", 5.5, -0.9, 0.14, 0, 0, 50))
    s.cam((0, (3, -5.5, 21), (3, 0.2, 1), 36), (1, (3, -6.5, 25), (3, 0.2, 1), 36))


LIST = (12.0, -3.4, 2.7)


def clerk_desk(s, done):
    root = s.thing("ledger", (0, "at", *LIST))
    s.thing("blocker", (0, "at", LIST[0], LIST[1], 2.5), arg=(4.4, 2.8, 0.3))
    if not done:
        last = next(o for o in root.children if o.get("stroke") == 12)
        s.props.append((last, [(0, "fn", lambda u: Matrix.Translation((-1.1 + 0.28 * 2, 0.75 - 1.04, 0.08)))], (0.42, 1.01), None))


def shot11(s, p):
    clerk_desk(s, False)
    nib = tr((0, (11.5, -3.3, 3.3)), (0.25, (11.46, -3.5, 2.9)), (0.45, (11.46, -3.85, 2.86)), (0.65, (11.5, -3.6, 3.2)), (1, (11.3, -3.8, 3.2)))
    s.man("clerk", [(0, "seiza", 10.5, -6.0, 176, {"z": 0.6, "waist": (0, 10, 0)})], [(0, "neutral")], [(0, LIST)], reach={"nx": lambda u: V(nib(u)) + V((0.2, -0.55, 0.6))})
    s.thing("brush", (0, "fn", lambda u: Matrix.Translation(V(nib(u)) + V((0, 0, 0.5))) @ Matrix.Rotation(math.radians(16), 4, "X")))
    s.cam((0, (10.9, -5.4, 8.6), (11.7, -3.3, 2.8), 38), (0.6, (10.9, -5.4, 8.6), (11.7, -3.3, 2.8), 38), (1, (10.9, -5.9, 8.4), (11.7, -3.9, 2.8), 38))


def shot12(s, p):
    clerk_desk(s, True)
    s.man("clerk", [(0, "seiza", 13.6, -5.4, 164, {"z": 0.6, "waist": (0, 20, 0), "px": (40, 0, 60)}), (0.3, "seiza", 13.6, -5.4, 164, {"z": 0.6, "px": (64, 0, 50)})], [(0, "neutral")], [(0, LIST), (0.2, ("kuma",))])
    s.thing("brush", (0, "clerk.hand_px", (0, 0.2, 0.2), (-50, 0, 0)))
    w = [(i * 0.1, "stand", 11.8, 3.4, 0, {"px": (70, 26 + 16 * (i % 2), 60), "nx": (70, 26 + 16 * (1 - i % 2), 60)}) for i in range(2, 10)]
    s.man("kuma", [(0, "stand", 11.8, 3.4, 0)] + w, [(0, "worried"), (0.2, "terrified")], [(0, ("clerk",)), (0.2, ("clerk",))] + [(0.2 + i * 0.11, (11.8 + (5 if i % 2 else -5), -8, 4.6)) for i in range(1, 6)])
    crowd(s, [(8.4, 8.0, 20), (15.4, 7.6, -20)], late=0.0, face="worried")
    s.cam((0, (10.6, -9.6, 5.8), (12.0, 1, 4.1), 36), (0.35, (10.8, -8.6, 5.6), (11.9, 2, 4.3), 38), (0.86, (11.6, -2.6, 4.8), (11.8, 3.4, 4.75), 44), (1, (12.4, -2.6, 4.8), (17.5, 1.0, 4.6), 34))


# ---------- 4 stall, two notices ----------

def stall(s, words, tub=None, light=NOON, parts=None):
    sign(s, words)
    if parts:
        sunlight(parts, *light)
    if tub:
        s.thing("tub", (0, "at", tub, 9.1, T[2]))


def shot13(s, p):
    stall(s, "LIVE FISH", None, NOON, p)
    low, up = {"px": (34, -2, 20), "nx": (34, -2, 20), "waist": (0, 24, 0)}, {"px": (86, -4, 18), "nx": (86, -4, 18), "waist": (0, -10, 0)}
    s.man("kuma", [(0, "lean", 4.6, 12.0, 0, low), (0.45, "back", 4.6, 12.0, 0, up), (0.7, "lean", 4.6, 11.4, 0, {"px": (62, -2, 10), "nx": (62, -2, 10)}), (1, "stand", 4.6, 11.4, 0, {"px": (40, 12, 30), "nx": (40, 12, 30)})], [(0, "strain"), (0.7, "determined")], [(0, (4.6, 6, 2)), (0.6, (4.6, 6, 2)), (0.8, (-5, 4, 6))])
    s.thing("tub", (0, "kuma.two", (0, -0.5, -0.6)), (0.7, "at", 4.6, 9.2, T[2]))
    s.dog("dog", [(0, "sit", 9.9, 6.9, 215, {"wag": 14})], [(0, (4.6, 9, 3.6))])
    s.cam((0, (3.2, -3.2, 3.4), (4.2, 9.5, 3.9), 34), (0.35, (3.2, -3.2, 3.4), (4.2, 9.5, 3.9), 34), (1, (6.4, -4.4, 3.2), (6.9, 9.5, 3.5), 33))


def shot14(s, p):
    stall(s, "LIVE FISH", 2.9, NOON, p)
    s.man("kuma", [(0, "stand", 4.9, 11.6, 0, {"nx": (60, 10, 40)}), (0.25, "stand", 4.9, 11.6, 0, {"nx": (112, 8, 24), "px": (30, 14, 60)}), (1, "stand", 4.9, 11.6, 0, {"nx": (108, 8, 26), "px": (34, 14, 60)})], [(0, "happy")], [(0, ("woman1",))])
    s.thing("fish", (0, "kuma.hand_nx", (0, -0.1, -0.7), (0, 78, 0)), arg="#7FA3B5")
    s.man("woman1", [(0, "stand", 7.6, 5.6, 160, {"px": (30, 0, 40)}), (0.4, "lean", 7.2, 6.0, 160, {"px": (84, 0, 14)})], [(0, "smile")], [(0, ("kuma",))])
    s.thing("coin", (0, "woman1.hand_px", (0, 0.2, 0.1)))
    s.cam((0, (4.9, -1.6, 4.2), (5.1, 11, 4.4), 30))
    s.thing("notice", (0, "fn", s.on_lens(0.72, 0.92)), arg=(2.2, 3.7, "NO|LIVE FISH|FOR FOOD| "), show=(0.72, 1.01))


POST = (9.0, 6.95, 4.7)


def shot15(s, p):
    stall(s, "LIVE FISH", 2.9, NOON, p)
    hits = [0.3, 0.48, 0.66]
    arm = [(0, "lean", 11.7, 6.0, 285, {"nx": (95, 0, 50), "px": (70, 0, 20)})]
    for h in hits:
        arm += [(h - 0.07, "back", 11.7, 6.0, 285, {"nx": (128, 0, 40), "px": (70, 0, 20)}), (h, "lean", 11.7, 6.0, 285, {"nx": (84, 0, 18), "px": (70, 0, 20), "ease": "in"})]
    s.man("official", arm + [(0.9, "stand", 11.7, 6.0, 285)], [(0, "neutral")], [(0, POST)])
    s.thing("hammer", (0, "fn", s.held("official", "nx", tr(*[(t, v) for h in hits for t, v in ((h - 0.07, 100.0), (h, 12.0))]), "Z", 0.3)))
    s.thing("notice", (0, "at", *POST), arg=(1.9, 2.4, "NO|LIVE FISH|FOR FOOD| "))
    s.man("kuma", [(0, "stand", 7.0, 11.6, 10, {"nx": (108, 8, 26)}), (0.45, "stand", 7.0, 11.6, 20, {"nx": (104, 8, 26)}), (0.75, "back", 7.0, 11.6, 30, {"nx": (40, 10, 30)})], [(0, "happy"), (0.5, "shocked")], [(0, ("woman1",)), (0.4, ("woman1",)), (0.55, POST)])
    s.thing("fish", (0, "kuma.hand_nx", (0, -0.1, -0.7), (0, 78, 0)), arg="#7FA3B5")
    s.man("woman1", [(0, "lean", 4.8, 5.9, 200, {"px": (84, 0, 14)}), (0.55, "lean", 4.8, 5.9, 200, {"px": (84, 0, 14)}), (0.8, "stand", 4.6, 5.2, 220, {"px": (40, 0, 90)})], [(0, "smile")], [(0, ("kuma",)), (0.5, POST)])
    s.thing("coin", (0, "woman1.hand_px", (0, 0.2, 0.1)))
    s.cam((0, (9.0, 4.5, 4.7), (9.0, 7, 4.7), 35), (0.14, (9.0, 4.5, 4.7), (9.0, 7, 4.7), 35), (0.5, (8.6, -5.4, 4.0), (8.6, 9, 3.9), 30), (1, (8.6, -5.8, 4.0), (8.6, 9, 3.9), 30))


BOARD = (5.0, 8.7, 2.5)


def chopping(s):
    s.thing("blocker", (0, "at", *BOARD), arg=(3.0, 1.7, 0.16))
    s.thing("fish", (0, "at", 5.0, 8.7, 2.75, 90, 0, 0), arg="#7FA3B5")


def shot16(s, p):
    stall(s, "LIVE FISH", 1.9, NOON, p)
    chopping(s)
    s.man("kuma", [(0, "lean", 5.2, 11.6, 0, {"nx": (70, 0, 16)}), (0.22, "lean", 5.2, 11.3, 0, {"nx": (50, 0, 14), "ease": "in"}), (0.4, "lean", 5.2, 11.3, 0, {"nx": (50, 0, 14)}), (0.8, "back", 5.2, 11.3, 0, {"nx": (150, 14, 30), "ease": "back"}), (1, "back", 5.2, 11.3, 0, {"nx": (146, 14, 34)})], [(0, "determined"), (0.4, "evil")], [(0, BOARD)])
    s.thing("knife", (0, "at", 4.2, 9.4, 2.75, 0, 0, 10), (0.3, "fn", s.held("kuma", "nx", tr((0.2, 0.0), (0.8, 70.0)), "X", 0.1)))
    s.cam((0, (5.9, 5.4, 3.0), (4.7, 10, 3.5), 28), (0.35, (5.9, 5.4, 3.0), (4.7, 10, 3.5), 28), (0.8, (5.9, 5.2, 2.9), (4.8, 11, 5.0), 27), (1, (5.9, 5.2, 2.9), (4.8, 11, 5.0), 27))


def shot17(s, p):
    sunlight(p, *NOON)   # the sign is left out here: the camera looks down through it
    chopping(s)
    h = tr((0, 1.6), (0.3, 0.7, "in"), (0.42, 0.85), (0.55, 0.72), (1, 0.74))
    s.thing("knife", (0, "fn", lambda u: Matrix.Translation((3.3, 8.7, 2.95 + h(u))) @ Matrix.Rotation(math.radians(0.8 * math.sin(u * 70) if u > 0.4 else 0), 4, "Y")))
    s.man("kuma", [(0, "lean", 5.2, 11.3, 0)], [(0, "evil"), (0.45, "shocked")], [(0, BOARD), (0.3, BOARD), (0.5, (5.2, 4, 4.6))], reach={"nx": lambda u: V((3.2, 8.95, 3.15 + h(u)))})
    s.thing("notice", (0, "at", 11.0, 8.35, 3.2, -62, 0, 0), (0.12, "at", 11.0, 8.35, 3.2, -62, 0, 0), (0.3, "at", 5.2, 8.35, 3.2, -62, 0, 0), arg=(3.2, 1.3, "NO RUSHING|TO KILL THEM"))
    s.man("official", [(0, "lean", 10.4, 9.3, 270)], [(0, "neutral")], [(0, BOARD)], reach={"nx": tr((0, (7.6, 8.9, 4.5)), (0.18, (7.6, 8.9, 4.7)), (0.3, (6.9, 8.6, 3.3), "in"), (1, (6.9, 8.6, 3.3)))})
    s.cam((0, (5.4, 2.0, 6.4), (5.3, 9, 3.7), 38))


def shot18(s, p):
    sunlight(p, *NOON)
    chopping(s)
    s.man("official", [(0, "lean", 9.0, 11.3, 270, {"px": (30, 0, 60), "nx": (60, 0, 40)}), (0.5, "lean", 8.0, 11.3, 270, {"waist": (0, 6, 0), "px": (30, 0, 60), "nx": (66, 0, 36)})], [(0, "neutral")], [(0, ("kuma",))])
    s.thing("notice", (0, "official.hand_nx", (-0.5, -0.3, 0.1), (-10, 0, 0)), arg=(1.7, 1.5, "NO|RUSHING"))
    s.man("kuma", [(0, "back", 4.4, 11.4, 84, {"nx": (166, 12, 14)}), (0.35, "back", 4.4, 11.4, 84, {"nx": (162, 12, 14)}), (1, "stand", 4.4, 11.4, 84, {"nx": (40, 8, 40)})], [(0, "strain"), (0.75, "neutral")], [(0, ("official",))])
    s.thing("knife", (0, "fn", s.held("kuma", "nx", tr((0.3, 55.0), (1, -40.0)), "X", 0.1)))
    s.cam((0, (6.3, 0.0, 4.3), (6.3, 11.4, 4.2), 32), (1, (6.3, 1.2, 4.3), (6.3, 11.4, 4.2), 33))


def shot19(s, p):
    sunlight(p, *NOON)
    s.thing("tub", (0, "at", 2.6, 9.1, T[2]))
    s.thing("tub", (0, "at", 7.4, 9.1, T[2]))
    hold = {"px": (66, -8, 24), "nx": (66, -8, 24)}
    s.man("kuma", [(0, "stand", 5, 5.4, 0, hold), (0.45, "stand", 5, 5.4, 0, hold), (0.75, "stand", 5, 5.6, 0, {"px": (172, -6, 6), "nx": (172, -6, 6)}), (1, "stand", 5, 5.4, 0, {"px": (20, 14, 30), "nx": (20, 14, 30)})], [(0, "neutral")], [(0, ("lens",))])
    s.thing("board", (0, "kuma.two", (0, -0.25, -0.3)), (0.8, "at", 5, 7.1, 5.85), arg=(5.4, 1.95, "PETS"))
    s.cam((0, (5.0, -4.2, 4.2), (5, 6, 4.3), 36), (0.4, (5.0, -4.2, 4.2), (5, 6, 4.3), 36), (1, (5.0, -4.8, 4.0), (5, 6.4, 5.0), 36))


# ---------- 5 stall, the dog ----------

def shot20(s, p):
    stall(s, "PETS", 4.2, LATE, p)
    path = tr((0, (9.6, 1.6)), (0.6, (8.0, 3.8)), (1, (8.0, 3.8)))
    s.dog("dog", [(0, "stand", 9.9, 0.6, 150, {"ears": -6}), (0.6, "stand", 8.3, 2.7, 150, {"ears": -6}), (0.75, "stand", 8.3, 2.7, 150, {"ears": 34}), (1, "stand", 8.3, 2.7, 150, {"ears": 30})], [(0, (4.4, 9.4, 3.6))])
    s.man("kuma", [(0, "lean", 4.4, 11.6, -20, {"nx": (40, 0, 40), "px": (40, 0, 40)}), (0.6, "lean", 4.4, 11.6, -20, {"nx": (44, 0, 40), "px": (36, 0, 40)}), (0.8, "stand", 4.4, 11.6, 20)], [(0, "neutral"), (0.66, "suspicious")], [(0, (3, 8, 3)), (0.58, (3, 8, 3)), (0.72, (8.6, 2, 2.6))])
    s.cam((0, (11.9, -4.6, 4.3), (5.8, 10.5, 3.7), 29), (0.6, (10.3, -2.5, 4.3), (5.7, 11, 3.7), 30), (1, (10.3, -2.5, 4.3), (5.7, 11, 3.7), 30))


def feed(s, p):
    stall(s, "PETS", 2.4, LATE, p)


def shot21(s, p):
    feed(s, p)
    s.man("kuma", [(0, "stand", 6.4, 4.6, 92, {"px": (40, 0, 30)}), (0.5, "lean", 6.6, 4.6, 92, {"px": (70, 0, 4)}), (1, "lean", 6.6, 4.6, 92, {"px": (72, 0, 4)})], [(0, "suspicious")], [(0, (9, -6, 4)), (0.3, (9, -6, 4)), (0.55, ("dog",))])
    s.thing("fish", (0, "kuma.hand_px", (0.5, 0, 0.0), (0, 20, 0)), arg="#8FA6B5", scale=0.8)
    s.dog("dog", [(0, "sit", 11.8, 5.2, 270), (0.6, "sit", 11.6, 5.2, 270, {"ears": -8, "jaw": 20, "wag": 20})], [(0, ("kuma", "palm_px"))])
    s.cam((0, (15.0, 2.6, 4.6), (8.2, 4.8, 3.4), 34))


def shot22(s, p):
    feed(s, p)
    point = {"px": (88, 0, 2), "nx": (20, 10, 60)}
    for i, (n, x, y, yaw, t) in enumerate((("man1", 2.0, 5.6, 80, 0.12), ("woman2", 4.4, 11.8, 24, 0.2), ("man2", 11.0, 11.4, -50, 0.28), ("woman1", 12.6, 4.4, 275, 0.36))):
        s.man(n, [(0, "lean", x, y, yaw, {"hip": 0.75, "pitch": 30}), (t, "lean", x, y, yaw, {"hip": 0.75, "pitch": 30}), (t + 0.16, "stand", x, y, yaw, {**point, "ease": "back"}), (1, "lean", x, y, yaw, point)], [(0, "neutral"), (t, "happy")], [(0, ("kuma",))])
    s.man("kuma", [(0, "lean", 6.9, 4.8, 60, {"px": (70, 0, 4)}), (0.35, "lean", 6.9, 4.8, 60, {"px": (70, 0, 4)}), (0.58, "back", 6.9, 4.8, 20, {"px": (-40, -14, 40), "nx": (40, 20, 70), "ease": "back"}), (1, "stand", 6.9, 4.8, 0, {"px": (-40, -14, 40), "nx": (34, 14, 60)})], [(0, "neutral"), (0.35, "shocked")], [(0, (9, 5, 2)), (0.35, (1, 4, 5)), (0.6, (12, 4, 5)), (0.85, ("lens",))])
    s.thing("fish", (0, "kuma.hand_px", (0.4, 0, 0.0), (0, 20, 0)), arg="#8FA6B5", scale=0.8)
    s.dog("dog", [(0, "sit", 9.6, 3.4, 290)], [(0, ("kuma", "palm_px"))])
    s.cam((0, (7.2, -4.2, 4.0), (7.2, 6, 3.8), 32), (0.3, (7.2, -6.6, 4.0), (7.2, 6, 3.7), 31), (1, (7.2, -7.0, 4.0), (7.2, 6, 3.7), 31))


def tug(s, u0=0.0, u1=1.0):
    pull = lambda u: 0.22 * math.sin(u * 14)
    s.man("kuma", [(0, "back", 6.3, 4.6, 90, {"waist": (0, -8, 0)})], [(0, "strain")], [(0, ("dog",))], reach={"px": lambda u: V((8.75 + pull(u), 4.95, 2.35)), "nx": lambda u: V((8.6 + pull(u), 4.25, 2.35))})
    s.thing("fish", (0, "fn", lambda u: Matrix.Translation((9.25 + pull(u), 4.6, 2.3)) @ Matrix.Rotation(math.radians(8), 4, "Y")), arg="#8FA6B5", scale=1.1)
    s.dog("dog", [(0, "pull", 11.45, 4.6, 270, {"jaw": 10, "lid": 0.5})], [(0, (6.3, 4.6, 2.0))]).sway = lambda u: V((pull(u), 0, 0))   # only the bodies go to and fro: the paws hold on


def shot23(s, p):
    feed(s, p)
    tug(s)
    s.cam((0, (9.2, -5.6, 1.9), (8.9, 4.6, 2.7), 25))


def shot24(s, p):
    feed(s, p)
    s.man("official", [(0, "lean", 15.5, 6.6, 270), (0.22, "lean", 10.6, 6.6, 270, {"waist": (0, 14, 0), "nx": (70, 0, 30)}), (1, "lean", 10.6, 6.6, 270, {"waist": (0, 14, 0), "nx": (70, 0, 30)})], [(0, "neutral")], [(0, ("kuma",))])
    s.thing("notice", (0, "official.hand_nx", (-0.9, -0.5, 0.7)), arg=(1.6, 1.5, "FEED|THEM"))
    s.man("kuma", [(0, "back", 6.3, 4.6, 90, {"px": (70, 0, 4), "nx": (70, 0, 4)}), (0.25, "back", 6.3, 4.6, 80, {"px": (80, 30, 4), "nx": (80, 30, 4)}), (0.6, "floor", 5.4, 4.4, 60, {"ease": "in"}), (0.7, "floor", 5.4, 4.4, 60, {"hip": 0.75}), (0.8, "floor", 5.4, 4.4, 60)], [(0, "shocked"), (0.55, "ouch"), (0.75, "cry")], [(0, ("official",)), (0.5, ("official",)), (0.75, ("lens",))])
    s.dog("dog", [(0, "pull", 11.4, 4.4, 270), (0.3, "stand", 11.4, 4.2, 240), (0.45, "stand", 11.8, 3.4, 120), (1, "stand", 20, 1.5, 95, {"ease": "in"})])
    s.thing("fish", (0, "dog.mouth"), arg="#8FA6B5", scale=1.1)
    s.cam((0, (8.8, -8.2, 3.4), (8.8, 5, 3.1), 28))
    s.thing("curtain", (0, "at", 17.4, -4.6, 7.2), (0.7, "at", 17.4, -4.6, 7.2), (1, "at", 9.4, -4.8, 7.2), show=(0.7, 1.01))


# ---------- 6 kennels ----------

def shot25(s, p):
    sunlight(p, 34, -60, "#FFE9C4", 12)
    s.man("kuma", [(0, "stand", 25.4, 13.2, 0, {"nx": (96, 16, 10), "px": (96, 16, 10)}), (0.35, "stand", 25.4, 11.4, 10, {"nx": (84, 46, 10), "px": (84, 46, 10)}), (1, "stand", 25.4, 11.2, 20, {"px": (40, 12, 60), "nx": (40, 12, 60)})], [(0, "suspicious"), (0.68, "happy")], [(0, ("lens",)), (0.35, ("official",)), (0.6, (28, 7.4, 3.4)), (0.8, ("lens",))])
    s.thing("curtain", (0, "at", 25.4, 11.9, 7.2), (0.1, "at", 25.4, 11.9, 7.2), (0.35, "at", 22.2, 11.7, 7.2), scale=lambda u: (1 - 0.6 * min(1, max(0, (u - 0.1) / 0.25)), 1, 1))
    s.man("official", [(0, "stand", 28.5, 10.2, 322), (0.3, "bow", 28.5, 10.2, 322), (0.5, "stand", 28.5, 10.2, 322, {"px": (74, -6, 20), "nx": (74, -6, 20)})], [(0, "smile")], [(0, ("kuma",))])
    s.thing("scroll", (0, "official.two", (0, -0.3, 0)), arg=(2.0, 1.6, ""), show=(0.42, 1.01))
    s.cam((0, (25.2, 0.6, 4.2), (26.2, 12, 4.2), 32), (1, (25.2, 1.8, 4.4), (26.3, 12, 4.4), 32))


def shot26(s, p):
    for i, (x, y) in enumerate(((-8, 9.4), (6, 10.2), (16, 9.4))):
        k = [(0, "lean", x, y, 180, {"nx": (120, 0, 40)})]
        for j in range(4):
            k += [(0.1 + j * 0.24 + i * 0.03, "lean", x, y, 180, {"nx": (135, 0, 40)}), (0.2 + j * 0.24 + i * 0.03, "lean", x, y, 180, {"nx": (80, 0, 20), "ease": "in"})]
        s.man(f"m{i}", k, kind=("man1", "man2", "clerk")[i])
        s.thing("hammer", (0, "fn", s.held(f"m{i}", "nx", lambda u: 40.0, "Z", 0.3)))
    s.man("puller", [(0, "run", -6, -2, 90), (1, "run", 2, -2, 90, {"ease": "lin"})], [(0, "determined")], kind="man1")
    s.thing("cart", (0, "fn", lambda u: Matrix.Translation((-12.6 + 8 * u, -2, 0))))
    s.cam((0, (2, -11.8, 4.5), (3, 10, 4), 26), (0.2, (2, -11.8, 4.5), (3, 10, 4), 26), (1, (8, -26, 27), (16, 40, 2), 30))
    s.each = lambda u, scene, parts: setattr(scene.camera.data, "clip_start", 1.05)   # in metres: the rising camera goes through the roof of the outer wall


def cushion_cart(s, f):
    s.thing("cart", (0, "fn", lambda u: Matrix.Translation(f(u))))
    s.thing("cushion", (0, "fn", lambda u: Matrix.Translation(V(f(u)) + V((-1.0, 0, 2.02)))), arg="#8E2F3A")


CART = (-2.0, 0.0, 0.0)


def shot27(s, p):
    cushion_cart(s, lambda u: V(CART))
    z = tr((0, 0.3), (0.2, 0.2), (0.6, 2.7), (0.8, 2.5), (1, 2.5))
    x = tr((0, 2.4), (0.4, 1.6), (0.75, -3.0))
    s.dog("dog", [(i / 12, "stand", x(i / 12), 0, 270, {"z": z(i / 12), "head": (30, 10, 0), "lid": 0.5}) for i in range(13)])
    hand = lambda dy: lambda u: V((x(u) + 0.1, dy, z(u) + 0.85))
    s.man("official", [(0, "lean", 2.2, 1.9, 0, {"hip": 1.2, "waist": (0, 36, 0)}), (0.2, "lean", 2.2, 1.9, 0, {"hip": 1.2, "waist": (0, 36, 0)}), (0.4, "lean", 1.6, 1.9, 0, {"waist": (0, 14, 0)}), (0.75, "lean", -3.0, 1.8, 0)], [(0, "strain"), (0.8, "neutral")], [(0, ("dog",))], reach={"px": (hand(0.5), tr((0, 1.0), (0.78, 1.0), (0.9, 0.0))), "nx": (lambda u: hand(0.5)(u) + V((-0.4, 0, 0)), tr((0, 1.0), (0.78, 1.0), (0.9, 0.0)))})
    s.man("official2", [(0, "lean", 5.2, 0, 270), (0.4, "lean", 4.4, 0.2, 270), (0.75, "stand", 3.2, 0.4, 270), (1, "bow", 3.2, 0.4, 270)], [(0, "strain"), (0.8, "neutral")], [(0, ("dog",))])
    s.cam((0, (0.9, -11.8, 2.6), (0.9, 0, 2.4), 25), (0.7, (0.0, -11.8, 3.6), (0.0, 0, 3.6), 26), (1, (0.0, -11.8, 3.6), (0.0, 0, 3.6), 26))


def shot28(s, p):
    cushion_cart(s, lambda u: V(CART))
    s.dog("dog", [(0, "sit", -2.9, -0.1, 180, {"z": 2.5, "ears": -4}), (0.55, "sit", -2.9, -0.1, 180, {"z": 2.5}), (0.75, "sit", -2.9, -0.1, 180, {"z": 2.5, "head": (-80, -14, 0), "jaw": 44, "lid": 1.0, "ears": 30}), (0.92, "sit", -2.9, -0.1, 180, {"z": 2.5, "head": (-80, -8, 0), "jaw": 44, "lid": 1.0, "ears": 30}), (1, "sit", -2.9, -0.1, 180, {"z": 2.5, "head": (-80, 0, 0), "jaw": 4})])
    up = {"px": (72, -6, 20), "nx": (72, -6, 20)}
    s.man("official", [(0, "stand", -0.9, 4.6, 6, up), (0.4, "stand", -0.9, 4.6, 6, up), (0.75, "bow", -0.9, 4.6, 6, {"px": (110, -6, 20), "nx": (110, -6, 20)}), (1, "bow", -0.9, 4.6, 6, {"px": (110, -6, 20), "nx": (110, -6, 20)})], [(0, "neutral")], [(0, ("dog",))])
    s.thing("scroll", (0, "official.two", (0, -0.35, 0.2)), arg=(2.9, 1.7, "HONOURABLE|DOG"))
    s.cam((0, (-2.0, -8.9, 6.4), (-1.3, 3, 4.5), 33))


def shot29(s, p):
    x = lambda u: -22 + 26 * u
    f = lambda u: V((x(u) - 6.1, 0, 0.06 * abs(math.sin(u * 22))))
    cushion_cart(s, f)
    arm = {"px": (4, 0, 8), "nx": (4, 0, 8), "ease": "lin"}
    s.man("kuma", [(0, "run", x(0), 0, 90, arm), (1, "run", x(1), 0, 90, arm)], [(0, "happy")], [(0, (60, -4, 6)), (0.6, (60, -4, 6)), (0.78, ("lens",))], reach={"px": lambda u: V((x(u) + 0.3, 1.25, 2.1)), "nx": lambda u: V((x(u) + 0.3, -1.25, 2.1))})
    s.dog("dog", [(i / 10, "sit", x(i / 10) - 7.1, 0, 90, {"z": 2.5, "jaw": 24, "ears": 22, "ease": "lin", "ride": True}) for i in range(11)])
    s.cam((0, (-3.2, -12.4, 3.0, "kuma"), (-3.4, 0, 3.2, "kuma"), 25), (0.5, (-2.6, -12.2, 3.2, "kuma"), (-3.2, 0, 3.2, "kuma"), 25), (0.82, (6.4, -3.6, 4.0, "kuma"), (-0.4, 0, 4.0, "kuma"), 32), (1, (6.4, -3.4, 4.0, "kuma"), (-0.4, 0, 4.1, "kuma"), 33))


# ---------- 7 the bill ----------

def shot30(s, p):
    w = [(i * 0.08, "stand", 0, 0, 16, {"px": (150, 10 + 34 * (i % 2), 14)}) for i in range(0, 7)]
    s.man("kuma", w + [(0.62, "stand", 0, 0, 16, {"px": (128, 22, 30)}), (0.85, "stand", 0, 0, 16, {"px": (84, 10, 50)}), (1, "stand", 0, 0, 16, {"px": (84, 10, 50)})], [(0, "happy"), (0.85, "neutral")], [(0, (12, -8, 4)), (0.6, (12, -8, 4)), (0.85, (1.7, -2.2, 3.4))])
    s.man("official", [(0, "stand", 7.2, 0.8, 270), (0.4, "stand", 4.5, 0.8, 270, {"nx": (110, 0, 20)}), (0.6, "stand", 4.5, 0.8, 270, {"nx": (122, 0, 14)}), (0.85, "bow", 4.8, 0.8, 270)], [(0, "neutral")], [(0, ("kuma",))])
    s.thing("bill", (0, "official.hand_nx", (-0.3, -0.2, 0.2)), (0.62, "kuma.hand_px", (0, -0.35, 0.3)))
    s.cam((0, (2.0, -10.5, 4.2), (2.0, 0, 4.0), 32))


def paper_len(u):
    return 0.5 + 3.9 * A.EASE["io"](min(1, max(0, (u - 0.12) / 0.4)))


def shot31(s, p):
    hold = {"px": (72, -10, 24), "nx": (72, -10, 24)}
    s.man("kuma", [(0, "stand", 0, 0, 0, hold), (1, "stand", 0, 0, 0, hold)], [(0, "neutral"), (0.2, "worried"), (0.45, "shocked")], [(0, (0, -2, 3.6)), (0.3, (0, -2, 2)), (1, (0, -5, 0))])
    s.thing("strip", (0, "kuma.two", (0, -0.2, 0.3)), scale=lambda u: (1.3, 1, paper_len(u)))
    s.thing("strip", (0, "at", 0, -1.75, 0.06, -90, 0, 0), show=(0.5, 1.01), scale=lambda u: (1.3, 1, 0.05 + 6.5 * A.EASE["io"](min(1, max(0, (u - 0.5) / 0.45)))))
    s.cam((0, (1.2, -9.6, 4.4), (0, 0, 4.3), 38), (0.2, (1.2, -9.6, 4.4), (0, 0, 4.3), 38), (0.85, (1.6, -12.0, 3.6), (0, -2.6, 1.4), 36), (1, (1.6, -12.0, 3.6), (0, -2.6, 1.4), 36))


def shot32(s, p):
    rice, paste, fish = s.at("rice"), s.at("bean"), s.at("sardines")
    s.thing("cushion", (0, "at", 0, -2.2, 0), arg="#8E2F3A")
    s.dog("dog", [(0, "sit", 0, -2.0, 0, {"z": 0.45, "lid": 0.3}), (fish, "sit", 0, -2.0, 0, {"z": 0.45, "lid": 0.3}), (fish + 0.08, "sit", 0, -2.0, 0, {"z": 0.45, "ears": -8})], [(0, (0, -12, 2.6)), (rice, (-1.8, -5, 0.5)), (paste, (0, -5, 0.5)), (fish - 0.2, (0, -12, 2.6)), (fish, (1.8, -5, 0.5))])
    for what, t, x in (("rice", rice, -1.85), ("paste", paste, 0.0), ("sardines", fish, 1.85)):
        s.thing("tray", (0, "at", 7, -4.9, 1.2), (max(0.001, t - 0.07), "at", 7, -4.9, 1.2), (t + 0.02, "at", x, -4.9, 0.0), arg=what, show=(t - 0.07, 1.01))
    ends = [(rice, -1.85), (paste, 0.0), (fish, 1.85)]

    def arm(u):
        for t, x in ends:
            if t - 0.07 <= u < t + 0.09:
                w = A.EASE["io"](min(1, max(0, (u - t + 0.07) / 0.09))) * (1 - A.EASE["io"](max(0, (u - t - 0.02) / 0.07)))
                return V((7.0 - 1.7 * w, -4.9, 1.3 - 0.6 * w))   # he gives it a push; the tray slides on
        return V((7.0, -4.9, 1.3))
    s.man("official", [(0, "kneel", 6.3, -4.4, 270, {"waist": (0, 36, 0)})], [(0, "neutral")], [(0, (0, -4.9, 0.5))], reach={"px": arm})
    hold = {"px": (62, -12, 40), "nx": (62, -12, 40)}
    s.man("kuma", [(0, "stand", 0.3, 2.2, 0, hold)], [(0, "neutral"), (min(0.999, fish + 0.1), "shocked")], [(0, (0.3, -1, 3.4)), (fish + 0.04, (0.3, -1, 3.4)), (min(1, fish + 0.14), (1.8, -5, 0.5))])
    s.thing("strip", (0, "kuma.two", (0, -0.2, 0.3)), scale=(1.3, 1, 3.6))
    s.cam((0, (0, -12.2, 3.9), (0, 0, 2.7), 27))


def shot33(s, p):
    hold = {"px": (62, -12, 40), "nx": (62, -12, 40)}
    s.man("kuma", [(0, "stand", 0.3, 2.2, 0, hold)], [(0, "neutral"), (0.45, "dead")], [(0, (1.8, -5, 0.5)), (0.15, (1.8, -5, 0.5)), (0.5, ("lens",))])
    s.thing("strip", (0, "kuma.two", (0, -0.2, 0.3)), scale=(1.3, 1, 3.6))
    s.cam((0, (0.9, -5.6, 4.8), (0.3, 2.2, 4.6), 46), (1, (0.9, -4.8, 4.8), (0.3, 2.2, 4.7), 46))
    sun0 = p["sun"].data.energy

    def each(u, scene, parts):
        w = A.EASE["io"](min(1, max(0, (u - 0.35) / 0.6)))
        parts["sun"].data.energy = sun0 * (1 - 0.95 * w)
        for n in scene.world.node_tree.nodes:
            if n.type == "BACKGROUND":
                n.inputs["Strength"].default_value = n.get("was", n.inputs["Strength"].default_value) * (1 - 0.7 * w) if "was" in n else n.inputs["Strength"].default_value
                n["was"] = n.get("was", n.inputs["Strength"].default_value)
    s.each = each


# ---------- 8 bridge ----------

def fireflies(s, box, n=12, seed=1):
    import random
    r = random.Random(seed)
    for i in range(n):
        c = V([r.uniform(a, b) for a, b in box])
        a, b = r.uniform(0, 6), r.uniform(1.2, 2.4)
        s.thing("firefly", (0, "fn", lambda u, c=c, a=a, b=b: Matrix.Translation(c + V((0.9 * math.sin(a + u * s.dur * b), 0.6 * math.cos(a * 2 + u * s.dur * b), 0.5 * math.sin(a * 3 + u * s.dur * b * 1.3))))), scale=lambda u, a=a: (0.55 + 0.45 * math.sin(a * 5 + u * s.dur * 3),) * 3)


BASKET = (7.6, 0.2, 0.0)
LAMP = {"px": (52, 6, 24)}


def lantern(s, *binds):
    s.thing("lantern", *(binds or ((0, "kuma.hand_px", (0, 0, 0), (0, 0, 90)),)))


def shot34(s, p):
    dz = lambda x: p["deck"](x) - 1.6
    s.man("kuma", [(i / 4, "stand", -9 + i * 1.5, 0, 90, {**LAMP, "nx": (60, 0, 110), "z": dz(-9 + i * 1.5), "ease": "lin"}) for i in range(5)], [(0, "neutral")])
    lantern(s)
    s.thing("pole", (0, "fn", lambda u: Matrix.Translation(s.part("kuma", "chest", u).to_translation() + V((0.2, -0.9, 1.75)))))
    s.thing("basket", (0, "fn", lambda u: Matrix.Translation(s.part("kuma", "chest", u).to_translation() + V((-2.2, -0.9, -0.9)))), scale=0.8)
    s.cam((0, (-7.5, -46, -4.6), (-5.0, 0, 5.0), 30), (1, (-5.5, -46, -4.6), (-3.0, 0, 5.0), 30))
    fireflies(s, ((-18, 8), (-24, -8), (-4, 5)), 14)


def shot35(s, p):
    s.thing("baby", (0, "at", *BASKET, 0, 0, 180))
    s.thing("cloth", (0, "at", BASKET[0], BASKET[1], 1.12))
    s.man("kuma", [(0, "stand", -8, 1.2, 90, LAMP), (0.6, "stand", -2.6, 1.0, 90, LAMP), (0.8, "back", -2.6, 1.0, 90, {"px": (70, 6, 14)})], [(0, "neutral")], [(0, (4, 0, 4)), (0.55, (4, 0, 4)), (0.75, BASKET)])
    lantern(s)
    s.cam((0, (12.2, -2.4, 1.2), (1.0, 0.8, 2.4), 28))
    fireflies(s, ((-6, 9), (-4, 5), (1, 6)), 8, 2)


def shot36(s, p):
    s.thing("baby", (0, "at", *BASKET, 0, 0, 180))
    s.thing("cloth", (0, "at", BASKET[0], BASKET[1], 1.12))
    s.man("kuma", [(0, "stand", 3.4, 0.3, 90, LAMP), (0.6, "lean", 4.1, 0.3, 90, {"px": (74, 4, 20)})], [(0, "suspicious")], [(0, BASKET)])
    lantern(s)
    s.cam((0, (8.9, -1.5, 1.7), (4.4, 0.3, 4.0), 30), (1, (8.4, -1.4, 1.8), (4.6, 0.3, 4.1), 31))


def shot37(s, p):
    baby = s.thing("baby", (0, "at", *BASKET, 0, 0, 180))
    for o in baby.children_recursive:
        if o.get("face"):
            s.props.append((o, [(0, "fn", lambda u: Matrix.Identity(4))], (0, 0.6) if o["face"] == "neutral" else (0.6, 1.01), None))
    s.thing("cloth", (0, "at", BASKET[0], BASKET[1], 1.2), (0.1, "at", BASKET[0], BASKET[1], 1.3), (0.45, "at", BASKET[0] - 2.2, BASKET[1] - 0.3, 2.1, 0, 40, 0))
    s.man("kuma", [(0, "kneel", 3.9, 0.3, 90, {"waist": (0, -14, 0), "px": (60, 14, 10)})], [(0, "shocked")], [(0, BASKET)], reach={"nx": tr((0, (6.8, -0.4, 1.4)), (0.1, (6.8, -0.4, 1.5)), (0.45, (5.6, -0.6, 2.2)))})
    s.cam((0, (7.3, 0.2, 5.6), (7.95, 0.2, 0.9), 34), (1, (7.3, 0.2, 5.2), (7.95, 0.2, 0.9), 34))
    s.thing("lantern", (0, "at", 5.6, 2.5, 3.2, 0, 0, 120))


DOWN = (5.4, -2.2, 1.5)


def shot38(s, p):
    s.thing("baby", (0, "at", *BASKET, 0, 0, 180))
    s.man("kuma", [(0, "lean", 4.2, 0.3, 90, {"px": (60, 8, 14), "nx": (60, 0, 20)}), (0.35, "kneel", 5.0, 0.3, 90, {"nx": (54, 4, 20)}), (1, "kneel", 5.0, 0.3, 90, {"waist": (0, 10, 0), "nx": (34, 4, 40), "px": (34, 4, 40)})], [(0, "shocked"), (0.3, "worried")], [(0, BASKET)])
    s.thing("lantern", (0, "kuma.hand_nx", (0, 0, 0), (0, 0, 90)), (0.42, "at", 6.6, -2.0, 1.35, 0, 0, 90))
    slow = lambda x0: [(0, "lean", x0, 3.0, 90, {"pitch": 18, "nx": (40, 0, 60)}), (1, "lean", x0 + 4.2, 3.0, 90, {"pitch": 18, "nx": (40, 0, 60), "ease": "lin"})]
    s.man("man2", slow(-3.2), [(0, "cry")], [(0, (9, 3, 1))])
    s.man("woman1", [(0, "stand", -4.8, 3.9, 90, {"nx": (70, -20, 30)}), (1, "stand", -0.6, 3.9, 90, {"nx": (70, -20, 30), "ease": "lin"})], [(0, "worried")], [(0, ("man2",))])
    s.cam((0, (12.4, -7.2, 1.9), (4.0, 1.4, 2.9), 32), (1, (11.4, -6.4, 1.9), (3.8, 1.4, 2.9), 32))
    fireflies(s, ((-4, 9), (-4, 5), (1, 6)), 8, 3)


def shot39(s, p):
    s.thing("baby", (0, "at", *BASKET, 0, 0, 180))
    s.man("kuma", [(0, "kneel", 5.3, 0.5, 90, {"waist": (0, 14, 0)})], [(0, "worried")], [(0, BASKET)], reach={"nx": tr((0, (6.4, -0.35, 2.3)), (0.4, (7.12, -0.45, 1.6)))})
    s.thing("babyhand", (0, "at", 7.95, -0.5, 1.3, 0, 195, 0), (0.3, "at", 7.95, -0.5, 1.3, 0, 160, 0), (0.5, "at", 7.95, -0.5, 1.3, 0, 185, 0), (0.7, "at", 7.95, -0.5, 1.3, 0, 118, 0), (0.8, "at", 7.95, -0.5, 1.3, 0, 124, 0), scale=0.62)
    s.thing("lantern", (0, "at", 5.6, -3.8, 1.35, 0, 0, 90))
    s.cam((0, (9.6, -5.4, 3.0), (7.95, -0.3, 1.2), 57), (1, (9.5, -5.2, 3.0), (7.95, -0.3, 1.2), 57))


def shot40(s, p):
    s.thing("baby", (0, "at", *BASKET, 0, 0, 180))
    s.man("kuma", [(0, "kneel", 5.0, 0.3, 70, {"nx": (40, 4, 30), "px": (40, 4, 30)}), (0.5, "kneel", 5.0, 0.3, 70, {"waist": (-24, 0, 0)}), (0.9, "kneel", 5.0, 0.3, 70, {"waist": (24, 0, 0)})], [(0, "worried")], [(0, (4, -8, 4)), (0.12, (4, -8, 4)), (0.35, (-8, -10, 4)), (0.55, (-8, -10, 4)), (0.8, (24, -2, 4))])
    s.thing("lantern", (0, "at", 6.6, -2.0, 1.35, 0, 0, 90))
    s.cam((0, (8.6, -9.6, 2.8), (5.8, 0.3, 2.9), 34))
    fireflies(s, ((-4, 9), (-4, 5), (1, 6)), 8, 4)


def shot41(s, p):
    up = {"px": (46, -8, 62), "nx": (46, -8, 62)}
    low = {"px": (58, -2, 6), "nx": (58, -2, 6), "waist": (0, 22, 0)}
    s.man("kuma", [(0, "kneel", 5.2, 0.3, 80, {"waist": (0, 6, 0)}), (0.14, "kneel", 5.2, 0.3, 80, low), (0.22, "kneel", 5.2, 0.3, 80, low), (0.5, "kneel", 5.2, 0.3, 80, {**up, "waist": (0, -2, 0)}), (1, "kneel", 5.2, 0.3, 80, {**up, "waist": (0, 2, 0)})], [(0, "worried"), (0.42, "relieved"), (0.8, "smile")], [(0, BASKET), (0.3, (7, -0.4, 1)), (0.55, (6.5, -1.6, 2.6))])
    s.thing("baby", (0, "at", *BASKET, 0, 0, 180), (0.24, "kuma.two", (0, -0.3, -0.9), (0, 0, 90)))
    s.thing("lantern", (0, "at", 7.6, -2.6, 1.35, 0, 0, 90))
    s.cam((0, (9.8, -9.4, 2.6), (5.6, 0.2, 2.9), 36), (1, (9.4, -8.6, 2.6), (5.5, 0.2, 3.0), 36))
    fireflies(s, ((-2, 10), (-5, 5), (1, 6)), 14, 5)


def shot42(s, p):
    up = {"px": (46, -8, 62), "nx": (46, -8, 62)}
    s.man("kuma", [(0, "kneel", 5.2, 0.3, 40, up)], [(0, "smile"), (0.4, "neutral"), (0.72, "relieved")], [(0, (6, -1.6, 2.4)), (0.5, (6, -1.6, 2.4)), (0.6, ("lens",)), (0.75, (6, -2.4, 2.2))])
    s.thing("baby", (0, "kuma.two", (0, -0.3, -0.9), (0, 0, 90)))
    s.dog("pup", [(0, "sit", 6.6, -1.1, 20, {"z": 1.7, "ears": 30}), (0.16, "sit", 6.6, -1.1, 20, {"z": 1.7, "ears": 30}), (0.32, "sit", 6.6, -1.1, 20, {"z": 2.5, "ears": -6, "ease": "back"}), (0.55, "sit", 6.6, -1.1, 20, {"z": 2.45, "head": (10, 0, 16)}), (1, "sit", 6.6, -1.1, 20, {"z": 2.45, "head": (10, 0, 16)})], kind="pup", k=0.48)
    s.thing("lantern", (0, "at", 8.4, -2.8, 1.35, 0, 0, 90))
    s.cam((0, (8.6, -7.0, 3.6), (5.6, 0, 3.4), 40), (0.4, (8.4, -6.0, 3.5), (5.8, -0.4, 3.3), 42), (0.9, (8.4, -5.8, 3.5), (5.8, -0.4, 3.3), 42), (1, (8.8, -5.8, 3.5), (13, -3.0, 3.6), 34))


# ---------- 9 stall, 1707 ----------

def embers(s, x, y, z, n=16, seed=1):
    """Sparks from a grill. They rise, drift behind the cook's fan and shrink to nothing, so none reaches a face or a caption."""
    rnd = random.Random(seed)
    for _ in range(n):
        dx, dy, life, born, turn = rnd.uniform(-1.2, 1.2), rnd.uniform(-0.2, 0.5), rnd.uniform(0.7, 1.3), rnd.random(), rnd.uniform(0, 6)

        def at(u, dx=dx, dy=dy, life=life, born=born, turn=turn):
            a = (born + u * s.dur / life) % 1
            return Matrix.Translation(V((x + dx + 0.5 * a + 0.12 * math.sin(turn + 9 * a), y + dy + 0.9 * a, z + 2.3 * a))) @ Matrix.Scale(max(0.02, (1 - a) ** 0.7), 4)
        s.thing("ember", (0, "fn", at))


def grillset(s, parts, words):
    sunlight(parts, *DUSK)
    if words:
        sign(s, words)
    s.thing("grill", (0, "at", 4.6, 9.0, T[2] + 0.5))
    embers(s, 4.6, 9.0, T[2] + 0.9, seed=s.n)


def fanning(x, y, n=7):
    return [(i / n, "stand", x, y, 0, {"nx": (56 + 22 * (i % 2), 4, 44), "px": (36, 8, 50)}) for i in range(n + 1)]


def shot43(s, p):
    grillset(s, p, "EEL")
    s.man("kuma", fanning(3.6, 11.7), [(0, "neutral")], [(0, (4.6, 9, 3)), (0.55, (4.6, 9, 3)), (0.75, (9, 6.6, 4.6))], kind="midkuma")
    s.thing("fan", (0, "kuma.hand_nx", (0, -0.2, 0)))
    s.man("child", [(0, "stand", 6.9, 11.0, 0, {"z": 1.5, "px": (60, 0, 30), "nx": (60, 0, 30)}), (1, "stand", 6.9, 11.0, 0, {"z": 1.5, "px": (70, 0, 20), "nx": (50, 0, 40)})], [(0, "smile")], [(0, (4.6, 9, 3)), (0.6, (4.6, 9, 3)), (0.8, (9, 6.6, 4.6))])
    hits = [0.45, 0.62, 0.8]
    arm = [(0, "lean", 11.8, 6.0, 285, {"nx": (110, 0, 50), "px": (70, 0, 20)})]
    for h in hits:
        arm += [(h - 0.07, "back", 11.8, 6.0, 285, {"nx": (128, 0, 40), "px": (70, 0, 20)}), (h, "lean", 11.8, 6.0, 285, {"nx": (84, 0, 18), "px": (70, 0, 20), "ease": "in"})]
    s.man("official", arm, [(0, "neutral")], [(0, POST)], kind="official2")
    s.thing("hammer", (0, "fn", s.held("official", "nx", tr(*[(t, v) for h in hits for t, v in ((h - 0.07, 100.0), (h, 12.0))]), "Z", 0.3)))
    s.thing("notice", (0, "at", *POST), arg=(1.9, 2.4, "NO|EEL"))
    s.cam((0, (3.4, -3.6, 3.9), (5.0, 10, 4.1), 34), (0.3, (3.4, -3.6, 3.9), (5.0, 10, 4.1), 34), (0.7, (7.6, -5.4, 3.9), (8.0, 9, 4.1), 30), (1, (7.6, -5.4, 3.9), (8.0, 9, 4.1), 30))


def shot44(s, p):
    grillset(s, p, None)
    s.thing("board", (0, "at", 5, 7.1, 5.85), arg=(5.4, 1.95, "EEL"), show=(0, 0.42))
    s.thing("board", (0, "at", 5, 7.1, 5.85), arg=(5.4, 1.95, "CONGER EEL"), show=(0.42, 1.01))
    nib = tr((0, (2.9, 6.8, 5.6)), (0.12, (2.8, 6.8, 5.9)), (0.24, (3.1, 6.8, 5.5)), (0.36, (3.2, 6.8, 5.9)), (0.5, (2.9, 5.4, 4.9)))
    s.man("child", [(0, "stand", 1.7, 5.6, 165, {"z": 2.1}), (0.4, "stand", 1.7, 5.6, 165, {"z": 2.1}), (0.58, "stand", 1.7, 5.6, 12, {"z": 2.1, "ease": "back"})], [(0, "determined"), (0.5, "smug")], [(0, (4, 6.8, 6)), (0.45, (4, 6.8, 6)), (0.6, ("lens",))], reach={"nx": lambda u: V(nib(u)) + V((-0.1, 0.1, -0.75))})
    s.thing("brush", (0, "fn", lambda u: Matrix.Translation(V(nib(u)) + V((0, -0.1, -0.3))) @ Matrix.Rotation(math.radians(150), 4, "X")))
    s.man("kuma", fanning(7.0, 11.7), [(0, "neutral"), (0.5, "smug")], [(0, ("child",)), (0.45, ("child",)), (0.6, ("lens",))], kind="midkuma")
    s.thing("tub", (0, "at", 1.7, 5.6, 0), scale=1.05)
    s.thing("tub", (0, "at", 1.7, 5.6, 2.1, 180, 0, 0), scale=1.05)
    s.thing("fan", (0, "kuma.hand_nx", (0, -0.2, 0)))
    s.cam((0, (5.0, -4.6, 3.4), (4.9, 8, 4.5), 32))


def shot45(s, p):
    grillset(s, p, None)
    s.dog("dog", [(0, "paws", 7.6, 11.9, 0, {"lid": 0.2, "jaw": 4}), (0.5, "paws", 7.6, 11.9, 0, {"lid": 0.2, "jaw": 16}), (1, "paws", 7.6, 11.9, 0, {"lid": 0.3, "jaw": 4})], [(0, (4.6, 9, 3.2)), (0.2, (4.6, 9, 3.2)), (0.5, (5, 2, 4))], kind="olddog")
    s.cam((0, (6.4, 2.6, 4.2), (6.3, 10, 3.7), 33), (0.72, (6.4, 2.6, 4.2), (6.3, 10, 3.7), 33), (1, (7.0, 2.6, 4.2), (13.5, 8, 3.8), 30))


def shot46(s, p):
    sunlight(p, *DUSK)
    for i, (x, kind) in enumerate(((18.5, "man1"), (24.0, "woman2"), (29.5, "man2"), (35.0, "woman1"))):
        s.thing("blocker", (0, "at", x, 8.6, 1.2), arg=(4.2, 2.0, 2.3))
        s.thing("grill", (0, "at", x, 8.6, 2.85))
        embers(s, x, 8.6, 3.25, 9, i)
        s.thing("board", (0, "at", x, 7.4, 1.5), arg=(3.9, 1.4, "CONGER EEL"))
        s.man(f"m{i}", fanning(x, 11.2, 5 + i % 2), [(0, "neutral")], [(0, (x - 6 + 4 * (i % 2), 2, 14))], kind=kind)
        s.thing("fan", (0, f"m{i}.hand_nx", (0, -0.2, 0)))
    s.cam((0, (17.0, -2.6, 3.6), (20.5, 9, 3.4), 32), (1, (29.0, -2.6, 3.6), (32.5, 9, 3.4), 32), ease="io")


def shot47(s, p):
    sunlight(p, *DUSK)
    s.thing("blocker", (0, "at", 35.0, 8.6, 1.2), arg=(4.2, 2.0, 2.3))
    s.thing("grill", (0, "at", 35.0, 8.6, 2.85))
    s.thing("board", (0, "at", 35.0, 7.4, 1.5), arg=(3.9, 1.4, "CONGER EEL"))
    s.man("m3", fanning(34.2, 11.2, 8), [(0, "neutral"), (0.3, "worried")], [(0, (30, 2, 12)), (0.3, ("official",)), (0.55, (30, 2, 12))], kind="woman1")
    sniff = {"px": (44, 0, 70), "nx": (44, 0, 70)}
    s.man("official", [(0, "stand", 38.6, 7.2, 300, sniff), (0.15, "lean", 38.2, 7.4, 300, {**sniff, "waist": (0, 14, 0)}), (0.3, "stand", 38.4, 7.2, 330, sniff), (0.42, "stand", 38.4, 7.0, 350, {"px": (64, -10, 40), "nx": (70, -20, 40)}), (0.52, "stand", 38.4, 7.0, 350, {"px": (64, -10, 40), "nx": (62, -6, 46)}), (0.62, "stand", 38.4, 7.0, 350, {"px": (64, -10, 40), "nx": (70, -20, 40)}), (0.8, "lean", 38.4, 6.8, 350, {"px": (90, 0, 4), "nx": (30, 4, 30)})], [(0, "neutral"), (0.1, "suspicious")], [(0, (35, 8.6, 3.6)), (0.3, (35, 8.6, 3.6)), (0.42, (38, 5, 3)), (0.75, ("lens",))], kind="official2")
    s.thing("notice", (0, "official.hand_px", (-0.5, -0.4, 0.2), (-30, 0, 0)), (0.78, "fn", s.on_lens(0.76, 0.9)), arg=(2.2, 3.6, "NO EEL|CALLED|CONGER| "), show=(0.32, 1.01), scale=lambda u: (0.55 + 0.45 * min(1, max(0, (u - 0.7) / 0.15)),) * 3)
    s.thing("brush", (0, "official.hand_nx", (0.2, -0.3, 0), (20, 0, 0)), show=(0.32, 0.72))
    s.cam((0, (37.8, -3.2, 4.0), (37.9, 8, 4.1), 31))


# ---------- 10 the end of the law ----------

def shot48(s, p):
    sunlight(p, 46, -78, "#E4E2DE", 4)
    court(s, True)
    for i, x in enumerate((-5.2, 5.2)):
        s.man(f"o{i}", [(0, "seiza", x, 5, 180, {"pitch": 10}), (0.2 + i * 0.1, "seiza", x, 5, 180, {"pitch": 10}), (0.7 + i * 0.1, "kowtow", x, 5, 180)], kind=("elder", "official2")[i])
    s.cam((0, (0, -19, 10.5), (0, 13, 3.6), 36))


def shot49(s, p):
    sunlight(p, 46, -78, "#E4E2DE", 4)
    up = {"px": (62, -8, 40), "nx": (62, -8, 40)}
    s.man("elder", [(0, "seiza", -2.4, 6, 10, up), (1, "seiza", -2.4, 6, 10, {**up, "waist": (0, 8, 0)})], [(0, "cry")], [(0, (-2.2, 2.6, 2.4))])
    s.thing("scroll", (0, "elder.two", (0, -0.3, 0.25), (-16, 0, 0)), arg=(2.2, 1.6, "KEEP|THE LAWS"))
    rolls = lambda i: {"px": (54 + 10 * (i % 2), -10, 50), "nx": (54 + 10 * (1 - i % 2), -10, 50)}
    s.man("official2", [(i / 8, "seiza", 3.2, 6, -8, rolls(i)) for i in range(9)], [(0, "neutral")], [(0, ("elder",)), (0.45, ("elder",)), (0.52, (-4, 4, 2)), (0.6, ("elder",)), (0.7, ("lens",))])
    s.thing("roll", (0, "official2.two", (0, -0.3, 0.3)))
    s.thing("strip", (0, "official2.two", (0, -0.3, 0.2)), scale=lambda u: (1.4, 1, 2.0 - 1.6 * u))
    s.cam((0, (-2.2, -3.6, 3.2), (-2.3, 6, 3.1), 36), (0.35, (-2.2, -3.6, 3.2), (-2.3, 6, 3.1), 36), (0.75, (2.4, -3.6, 3.2), (3.0, 6, 3.1), 36), (1, (2.4, -3.6, 3.2), (3.0, 6, 3.1), 36))


def at_board(x, y, z, tilt=0):
    return (*board(x, y, z), 0, tilt, 156)


PAPERS = [(-1.7, 6.9, "NO LIVE|FISH", 0.12), (0.2, 7.0, "NO|RUSHING", 0.24), (1.9, 6.8, "NO|EEL", 0.34), (-1.8, 5.0, "FEED|THEM", 0.46), (1.9, 4.9, "NO EEL AS|CONGER", 0.58)]


def shot50(s, p):
    s.thing("notice", (0, "at", *at_board(0.1, -0.16, 5.0)), arg=(1.7, 1.6, "CARE FOR|CHILDREN"))
    hands = {}
    for i, (x, z, text, t) in enumerate(PAPERS):
        a, b = board(x, -0.2, z), board(x + 1.2, -3.0, z + 1.6)
        far = board(x + 9, -9 - i, z + 5 + i)
        s.thing("notice", (0, "at", *a, 0, 0, 156), (t, "at", *a, 0, 0, 156), (t + 0.14, "at", *b, 30, 20, 130), (min(1, t + 0.42), "at", *far, 140, 80, 40), arg=(1.6, 1.5, text))
        hands[i] = (t, V(a))

    def grab(idx, rest):
        def f(u):
            for i in idx:
                t, q = hands[i]
                if u < t + 0.1:
                    w = A.EASE["io"](min(1, max(0, (u - t + 0.12) / 0.12)))
                    return V(rest).lerp(q + V((0.15, 0.35, -0.85)), w)
            return V(rest)
        return f
    for name, lx, idx, kind in (("a", -3.0, (0, 3), "man1"), ("b", 3.0, (2, 4), "official2")):
        q = board(lx, -3.0, 0)
        t = hands[idx[0]][0]   # the first paper hangs high: a hop
        s.man(name, [(0, "lean", q[0], q[1], -24), (t - 0.09, "lean", q[0], q[1], -24, {"hip": 1.5}), (t, "stand", q[0], q[1], -24, {"z": 1.1, "ease": "out"}), (t + 0.07, "stand", q[0], q[1], -24, {"z": 1.1}), (t + 0.2, "lean", q[0], q[1], -24, {"hip": 1.6, "ease": "in"}), (t + 0.32, "lean", q[0], q[1], -24)], [(0, "happy")], [(0, board(0, 0, 6))], kind=kind, reach={"px" if lx < 0 else "nx": grab(idx, board(lx, -2.0, 3.9))})
    e = board(1.2, -15.0, 2.6)
    s.cam((0, e, board(0, 0, 5.2), 34), (0.4, e, board(0, 0, 5.4), 34), (1, e, board(0.8, 0, 7.0), 34))


def shot51(s, p):
    s.thing("notice", (0, "at", *at_board(0.1, -0.16, 5.0)), arg=(1.7, 1.6, "CARE FOR|CHILDREN"))
    c = V(board(0.1, -0.3, 5.0))
    q, k, m = board(-1.6, -2.8, 0), board(2.2, -3.9, 0), board(3.6, -2.4, 0)
    s.man("hand", [(0, "stand", m[0], m[1], -10), (0.45, "stand", m[0], m[1], -10), (0.7, "stand", *board(9, -4, 0)[:2], -110)], [(0, "neutral")], [(0, tuple(c))], kind="official2", reach={"px": (tr((0, tuple(c + V((-1.75, 0.65, 0.1)))), (0.2, tuple(c + V((-1.2, 0.5, 0.0)))), (1, tuple(c + V((-1.2, 0.5, 0.0))))), tr((0, 1.0), (0.4, 1.0), (0.5, 0.0)))})
    s.man("teen", [(0, "lean", q[0], q[1], -30, {"z": 0.9}), (1, "stand", q[0], q[1], -30, {"z": 0.9})], [(0, "determined"), (0.7, "smile")], [(0, tuple(c)), (0.62, tuple(c)), (0.8, ("kuma",))], reach={"nx": (tr((0, tuple(c + V((0.5, 0.1, -0.8)))), (0.3, tuple(c + V((0.5, 0.1, -0.8)))), (0.48, tuple(c + V((0.35, 0.2, -0.45)))), (0.6, tuple(c + V((0.3, 0.2, -0.1)))), (0.72, tuple(c + V((0.35, 0.2, -0.45))))), lambda u: 1.0)})
    s.man("kuma", [(0, "stand", k[0], k[1], 38)], [(0, "smile")], [(0, ("teen",))], kind="oldkuma")
    e0, e1 = board(1.2, -4.8, 5.2), board(-4.6, -11.5, 4.6)
    s.cam((0, e0, tuple(c), 36), (0.3, e0, tuple(c), 36), (0.85, e1, board(0.7, -2.0, 4.3), 32), (1, e1, board(0.7, -2.0, 4.3), 32))


# ---------- 11 street, 1709 ----------

def shot52(s, p):
    sign(s, "OK, IT'S EEL")
    s.man("kuma", [(0, "stand", 4.4, 1.5, 90, {"nx": (30, 4, 20)}), (0.45, "stand", 4.4, 1.5, 90, {"nx": (40, 4, 30)}), (1, "back", 4.2, 1.5, 90, {"nx": (150, -4, 14), "px": (60, 36, 30)})], [(0, "neutral"), (0.4, "determined")], [(0, ("dog",))], kind="oldkuma")
    swing(s, slow=True)
    s.dog("dog", [(0, "sit", 13.0, 0.3, 270, {"chew": 12, "lid": 0.5}), (1, "sit", 13.0, 0.3, 270, {"chew": 12, "lid": 0.5})], [(0, ("kuma",))], kind="olddog")
    fish_mouth(s)
    crowd(s, [(0.2, 5.4, 50), (12.6, 7.0, -20)], face="neutral")
    sh = {"px": (30, 40, 70), "nx": (30, 40, 70)}
    s.man("official", [(0, "stand", 9.6, 6.2, -10), (0.5, "stand", 9.6, 6.2, -10), (0.65, "stand", 9.6, 6.2, -10, {**sh, "ease": "back"}), (0.85, "stand", 9.6, 6.2, -10, sh), (1, "stand", 9.6, 6.2, -10)], [(0, "neutral")], [(0, ("kuma",)), (0.5, ("lens",))], kind="elder")
    e, t, l = SIDE
    s.cam((0, V(e) + V((1.6, -1.6, 0.2)), t, l), (1, e, t, l))


def fishpile(s):
    s.thing("fishbasket", (0, "at", 5.6, -0.9, 0))


def shot53(s, p):
    sign(s, "OK, IT'S EEL")
    fishpile(s)
    s.thing("pole", (0, "at", 2.6, -0.6, 0.14, 0, 0, 16))
    s.man("kuma", [(0, "kneel", 4.4, 1.4, 90, {"nx": (40, 4, 30)}), (0.4, "kneel", 4.4, 1.4, 90, {"nx": (64, 2, 8)}), (1, "kneel", 4.4, 1.4, 90, {"nx": (64, 2, 8)})], [(0, "neutral"), (0.3, "smile")], [(0, ("dog",))], kind="oldkuma")
    s.thing("fish", (0, "kuma.hand_nx", (0.5, 0, 0.1), (0, 10, 0)), arg="#D2483A")
    s.dog("dog", [(0, "stand", 12.6, 1.0, 270), (0.85, "stand", 8.9, 1.0, 270, {"wag": 24}), (1, "reach", 8.6, 1.0, 270, {"wag": 24, "jaw": 24})], [(0, ("kuma", "palm_nx"))], kind="olddog")
    s.cam((0, (8.0, -9.0, 1.9), (6.8, 1.4, 2.6), 28))


def shot54(s, p):
    fishpile(s)
    s.man("kuma", [(0, "kneel", 4.4, 1.4, 90, {"nx": (64, 2, 8)}), (0.4, "kneel", 4.4, 1.4, 90, {"nx": (50, 2, 20)})], [(0, "smile"), (0.8, "neutral")], [(0, ("dog",))], kind="oldkuma")
    s.thing("fish", (0, "kuma.hand_nx", (0.5, 0, 0.1), (0, 10, 0)), (0.22, "dog.mouth"), arg="#D2483A")
    s.thing("fish", (0, "at", 5.6, -0.9, 1.0, 0, -60, 0), (0.68, "dog.mouth", (0, -0.1, 0.22), (0, 0, 10)), arg="#7FA3B5")
    s.dog("dog", [(0, "reach", 8.6, 1.0, 270, {"jaw": 24}), (0.22, "reach", 8.5, 1.0, 270, {"jaw": 10}), (0.4, "reach", 8.2, 0.2, 250, {"jaw": 10}), (0.66, "reach", 7.5, -0.5, 258, {"jaw": 26, "head": (0, 26, 0)}), (0.85, "stand", 7.9, -0.4, 262, {"jaw": 12})], [(0, ("kuma", "palm_nx")), (0.3, (5.6, -0.9, 1.4)), (0.7, (5.6, -0.9, 1.4)), (0.9, (9, -8, 2.2))], kind="olddog")
    s.cam((0, (7.4, -7.4, 2.1), (6.4, 0.6, 2.3), 33), (1, (7.2, -7.2, 2.0), (6.3, 0, 2.1), 33))


def shot55(s, p):
    sign(s, "OK, IT'S EEL")
    s.man("kuma", [(0, "kneel", 4.4, 1.4, 90, {"nx": (40, 4, 30)}), (0.3, "kneel", 4.4, 1.4, 90, {"nx": (20, 4, 20)}), (0.62, "lean", 4.2, 1.5, 90, {"nx": (40, 4, 20)}), (1, "back", 4.2, 1.5, 90, {"nx": (158, -4, 12), "px": (70, 40, 30)})], [(0, "smile"), (0.25, "suspicious"), (0.55, "rage")], [(0, ("dog",)), (0.1, ("dog",)), (0.22, ("lens",)), (0.42, ("dog",))], kind="oldkuma")
    s.thing("pole", (0, "at", 3.6, -0.6, 0.14, 0, 0, 10), (0.45, "at", 3.6, -0.6, 0.14, 0, 0, 10), (0.6, "fn", s.held("kuma", "nx", tr((0.5, 10.0), (1, 112.0)), "X", 2.1)))
    s.dog("dog", [(0, "stand", 9.4, 0.8, 262, {"jaw": 12}), (0.5, "stand", 9.4, 0.8, 262, {"jaw": 12}), (0.62, "stand", 10.2, 0.8, 120), (1, "stand", 15.0, 0.4, 92, {"gallop": True, "ease": "in"})], [(0, ("kuma",)), (0.45, ("kuma",)), (0.6, None)], kind="olddog")
    fish_mouth(s)
    s.thing("fish", (0, "dog.mouth", (0, -0.1, 0.22), (0, 0, 10)), arg="#7FA3B5")
    crowd(s, [(9.2, 6.2, -10), (0.2, 5.4, 50), (11.8, 6.8, -20)], late=0.6)
    e, t, l = SIDE
    s.cam((0, (9.6, -4.6, 3.4), (4.8, 1.4, 3.6), 40), (0.35, (9.6, -4.6, 3.4), (4.8, 1.4, 3.7), 40), (1, V(e) + V((2.2, -2.2, 0.2)), t, l))
