"""The places. SETS: one entry a place, with the function that builds it, the rim and fill light for the people (watts, colour), and the air.

Studs. Looking towards +Y, right on screen is +X. Build with kit.py; every build function must make exactly one sun.
Things called "near ..." stay separate objects, so that blocking.py can hide them in a shot: parts["near"].
"""
import random
import blocky as B, kit
from kit import Boards, S, grasses, lay, lettering, panel, plaster, put, real, roof, sign, stamp, stones


def house(seed):
    """A log house, front at y = 0 facing -Y: every log is its own piece of wood."""
    def build(col):
        bd, w, deep, top = Boards(seed), 12.0, 9.0, 7.4
        z = 0.4
        while z < top:
            for y in (0, deep):
                bd.add("dark", (w + 1.0, 0.62, 0.62), (0, y, z), vary=0.3)
            for x in (-w / 2, w / 2):
                bd.add("dark", (0.62, deep + 1.0, 0.62), (x, deep / 2, z + 0.3), vary=0.3)
            z += 0.6
        for x in (-3.2, 3.2):   # windows with painted shutters
            bd.add("pale", (2.4, 0.3, 2.6), (x, -0.32, 4.2))
            B.box("pane", (1.7 * S, 0.1 * S, 1.9 * S), (x * S, -0.5 * S, 4.2 * S), col, B.mat("#2A2520", 0.15))
            bd.add("pale", (0.14, 0.14, 1.9), (x, -0.56, 4.2))
            bd.add("pale", (1.7, 0.14, 0.14), (x, -0.57, 4.3))
            for sx in (-1, 1):
                B.box("shutter", (0.9 * S, 0.12 * S, 2.6 * S), ((x + sx * 1.7) * S, -0.42 * S, 4.2 * S), col, B.mat("#3F6E78", 0.7))
        bd.finish("logs", col)
        roof("house", w, deep, top, col, B.empty("house roof", col), seed, over=1.5, pitch=0.75, weights=False)
    return build


def yard(col):
    r = random.Random(4)
    dirt = real("dirt_floor", (0.8, 0.72, 0.62), uv=False, scale=0.42, weather=0.9, tinted=False, sat=0.7, bump=1.6)
    panel("ground", (700, 700, 0.1), (0, 100, -0.05), col, dirt, bevel=0)
    bd = Boards(3)
    x = -34.0
    while x < 40:   # the stockade: split logs of uneven height, open at the gate
        wide = r.uniform(0.75, 1.05)
        if not 5.2 < x < 12.4:
            bd.add("dark" if r.random() < 0.7 else "grey", (wide, 0.8, r.uniform(8.2, 9.4)), (x, 11 + r.uniform(-0.1, 0.1), 4.2), (r.uniform(-1, 1), r.uniform(-1.2, 1.2), 0), vary=0.3)
        x += wide * 0.97
    for z in (2.4, 6.4):
        bd.add("dark", (38.6, 0.35, 0.6), (-14.4, 10.4, z))
        bd.add("dark", (27, 0.35, 0.6), (26.4, 10.4, z))
    for px in (4.9, 12.9):
        bd.add("dark", (1.3, 1.3, 12.5), (px, 10.8, 6.2))
    bd.add("dark", (10.6, 1.2, 1.1), (8.9, 10.8, 11.6))
    bd.add("dark", (9.4, 0.8, 0.7), (8.9, 10.8, 9.6))
    for px in (-7.6, -1.6):   # the notice board
        bd.add("dark", (0.5, 0.5, 7.4), (px, 9.0, 3.7))
    for k in range(5):
        bd.add("pale", (6.6, 0.24, 0.92), (-4.6, 8.7, 3.0 + k * 0.94))
    for sy, a in ((-1, 28), (1, -28)):
        bd.add("dark", (8.0, 1.5, 0.16), (-4.6, 8.9 + sy * 0.6, 7.9), (a, 0, 0))
    bd.finish("yard wood", col)
    sign("notice", lettering("BEARD|TAX", aspect=1.35), (5.4, 4.0), (-4.6, 8.52, 4.9), col, ink="#7A1410")
    homes = [stamp(f"house {s}", house(s)) for s in (1, 2)]
    for k, (hx, hy, a) in enumerate(((3, 30, 8), (19, 26, -12), (-16, 24, 6), (35, 34, -8), (-34, 32, 12), (11, 50, 0))):
        lay(homes[k % 2], (hx, hy, 0), col, 1.0, a)
    barrel = stamp("barrel", lambda c: kit.tub("barrel", 1.1, 2.2, (0, 0, 0), c, flare=1.0))
    bale = stamp("bale", lambda c: kit.bale("bale", (0, 0, 0), c))
    for bx, by in ((15.4, 9.0), (17.6, 9.3), (-11.5, 9.2)):
        lay(barrel, (bx, by, 0), col, r.uniform(0.95, 1.1), r.uniform(0, 360))
    for bx, by, a in ((-14.5, 9.0, 8), (20.6, 9.0, -10)):
        lay(bale, (bx, by, 0.75), col, 1.0, a)
    for k in range(150):   # weeds and stones gather along the wall, a few lie in the open
        x, y = r.uniform(-32, 38), r.gauss(10.0, 0.4) if k < 110 else r.uniform(-6, 8)
        if not (4 < x < 13.5 and y > 8.5):
            put(r.choice(grasses()), (x, y, 0), col, None, r.uniform(0.7, 1.6) if k < 110 else r.uniform(0.3, 0.6), (0, 0, r.uniform(0, 360)))
            put(r.choice(stones()), (x + r.uniform(-1, 1), y + r.uniform(-0.8, 0.4), 0.02), col, None, r.uniform(0.15, 0.6), (0, 0, r.uniform(0, 360)))
    pines = [stamp(f"pine {s}", lambda c, s=s: kit.tree(f"pine {s}", (0, 0, 0), c, 17, s, "pine")) for s in (31, 34)]
    for k in range(12):
        lay(pines[k % 2], (-60 + k * 11 + r.uniform(-3, 3), 66 + r.uniform(-5, 8), -0.4), col, r.uniform(1.2, 1.8), r.uniform(0, 360), False)
    kit.sky(100, 0.8, 0.95)
    kit.mist(col, 0.004)
    return kit.sun(col, 34, -42, 9, "#FFE0B4")


def yard_air(col):
    kit.motes(col, 160, x_range=(-14, 18))


SETS = {"yard": dict(build=yard, air=yard_air, rim=(200, "#FFD9A0"), fill=(30, "#DCE6FF"))}
