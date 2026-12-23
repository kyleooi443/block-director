"""Where everybody stands, what they touch and where the camera is, shot by shot. Read with storyboard.md beside it.

film.py runs shotN(s, parts) and films it; s is a stage.Shot. Studs; times 0 to 1 inside the shot; px is the character's own left hand, nx the right.
yaw: 0 faces the camera side (-Y), 90 faces +X (right on screen), 270 faces -X. A grown-up is 5.2 studs tall; eyes are at about 4.6.
"""
from mathutils import Vector as V
import act as A


def tr(*k):   # a value over time: tr((0, a), (0.4, b, "in"), (1, c)); numbers or points
    return A.Track(*k)


GUARD = (6.4, 5.0, 290)
MEET = (4.1, 3.9, 3.3)   # where the two hands meet
# Side on, the near arm covers the face: act with the arm farther from the lens, and stand people so that each face is turned at least a little to it.
CHEAT = (6.0, 0.9, 4.3)   # where Ivan looks when he talks to the guard: a little towards the lens, as stage actors do
GUARD_CHEAT = (3.2, 0.6, 4.3)   # the same for the guard


def shot1(s, p):
    grab = {"px": (64, -16, 96)}
    s.man("ivan", [(0, "stand", 0.2, 3.0, 80), (0.5, "stand", 1.6, 3.0, 80), (0.68, "back", 1.3, 3.0, 70, grab), (1, "back", 1.3, 3.0, 70, grab)], [(0, "happy"), (0.52, "shocked")], [(0, CHEAT)],
          reach={"px": (lambda u: V((2.2, 3.1, 3.35)), tr((0, 0), (0.52, 0), (0.68, 1), (1, 1)))})   # his beard
    s.man("guard", [(0, "stand", *GUARD), (0.4, "wide", *GUARD, {"nx": (84, 0, 6)}), (1, "wide", *GUARD, {"nx": (86, 0, 6)})], [(0, "neutral")], [(0, GUARD_CHEAT)])
    s.cam((0, (6.6, -8.6, 2.2), (3.1, 4.0, 3.9), 26), (0.6, (6.2, -7.0, 2.2), (3.4, 4.0, 3.7), 27), (1, (6.2, -7.0, 2.2), (3.4, 4.0, 3.7), 27))


def shot2(s, p):
    s.man("ivan", [(0, "stand", 1.9, 3.0, 75)], [(0, "worried")], [(0, (4.4, 1.6, 3.4)), (0.7, CHEAT)], reach={"px": tr((0, (3.2, 3.6, 4.2)), (0.4, V(MEET) + V((-0.1, 0, 0.75)), "in"), (1, V(MEET) + V((-0.6, 0, 0.8))))})
    s.man("guard", [(0, "stand", *GUARD)], [(0, "neutral"), (0.6, "smug")], [(0, MEET), (0.6, GUARD_CHEAT)], reach={"nx": lambda u: V(MEET)})
    lies = (4.05, 3.85, 3.42, 90, 0, 0)
    s.thing("coin", (0, "ivan.hand_px", (0.1, -0.2, -0.1)), (0.45, "at", *lies), (1, "at", *lies))
    s.cam((0, (5.4, -5.8, 4.6), (3.9, 3.6, 4.0), 29), (1, (5.4, -5.5, 4.6), (3.8, 3.6, 4.0), 29))


def shot3(s, p):
    s.man("ivan", [(0, "stand", 1.6, 3.0, 10)], [(0, "happy")], [(0, (3.0, 0.6, 4.6)), (0.6, (3.0, 0.6, 4.6)), (0.9, ("lens",))], reach={"px": tr((0, (2.9, 1.7, 2.6)), (0.35, (3.1, 1.9, 4.1)), (1, (3.1, 1.9, 4.15)))})
    s.thing("token", (0, "ivan.hand_px", (0, -0.35, 0.7), (0, 0, 4)))
    s.cam((0, (2.2, -4.6, 4.0), (2.1, 2.6, 4.3), 36), (1, (2.3, -3.4, 4.1), (2.2, 2.6, 4.4), 37))


def shot4(s, p):
    s.cam((0, (-1.6, -2.8, 2.4), (-4.4, 8.6, 5.0), 34, 5), (1, (-2.2, -0.4, 2.8), (-4.5, 8.6, 5.0), 36, 2))


def shot5(s, p):
    s.man("ivan", [(0, "stand", 1.7, 2.0, 30)], [(0, "neutral"), (0.55, "smug")], [(0, (6.0, -2.5, 4.8)), (0.45, (6.0, -2.5, 4.8)), (0.75, ("lens",))])
    s.man("guard", [(0, "stand", 5.2, 4.8, 330)], [(0, "suspicious")], [(0, ("ivan",))])
    s.cam((0, (3.6, -6.4, 4.4), (3.3, 3.0, 4.1), 30))


def shot6(s, p):
    s.man("ivan", [(0, "stand", 7.6, 9.5, 0), (1, "stand", 7.6, 1.5, 0)], [(0, "smug")], [(0, ("lens",))], kind="ivan2")
    s.man("guard", [(0, "stand", 11.4, 6.4, 290)], [(0, "suspicious"), (0.35, "shocked")], [(0, ("ivan", "chest"))])
    s.cam((0, (7.0, -4.2, 2.0), (8.3, 9.0, 4.4), 26), (1, (9.0, -7.4, 2.0), (8.4, 3.0, 3.9), 26))
