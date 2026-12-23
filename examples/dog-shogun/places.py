"""The shogun's audience room, the kennels and the bridge, built with the same photo textures as the street (edo.py).

Studs; the places people stand on match blocking.py.
"""
import math, random
import bpy
from mathutils import Matrix, Vector as V
import blocky as B, look as L, decals, edo
from edo import S, Boards, panel, real

PLAIN = dict(weather=0.3, tinted=True)


def lacquer(color="#120C09"):
    return B.mat(color, 0.17, extra={"Coat Weight": 0.6, "Coat Roughness": 0.06})


def flat(obs, name):
    """Melt many objects into a few meshes, one for each set of materials, in world space. The originals are removed."""
    dg, groups = bpy.context.evaluated_depsgraph_get(), {}
    for o in [o for o in obs if o.type in ("MESH", "CURVE")]:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(o.matrix_world)
        groups.setdefault(tuple(s.material.name if s.material else "" for s in o.material_slots), []).append(me)
    out, home = [], bpy.context.scene.collection
    for k, meshes in enumerate(groups.values()):
        new = [bpy.data.objects.new(f"{name} {k}", me) for me in meshes]
        for o in new:
            home.objects.link(o)
        if len(new) > 1:
            with bpy.context.temp_override(active_object=new[0], object=new[0], selected_editable_objects=new):
                bpy.ops.object.join()
        out.append(new[0])
    for o in list(obs):
        bpy.data.objects.remove(o)
    return out


def stamp(name, build):
    """Build something once in a spare collection and return its meshes, ready to be placed many times."""
    spare = bpy.data.collections.new("spare")
    bpy.context.scene.collection.children.link(spare)
    build(spare)
    bpy.context.view_layer.update()
    obs = flat(list(spare.all_objects), name)
    meshes = [o.data for o in obs]
    for o in obs:
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(spare)
    return meshes


def lay(meshes, loc, col, scale=1.0, turn=0.0, shadow=True):
    for me in meshes:
        ob = edo.put(me, loc, col, None, scale, (0, 0, turn))
        ob.visible_shadow = shadow


def sun(col, el, az, power, color):
    s = L.sun(col, el, az, power, "Key sun")
    s.data.color, s.data.angle = B.lin(color)[:3], math.radians(0.9)
    return s


def sky(turn, light, seen, tint="#FFFFFF", gamma=1.35):
    """The same photographed sky as the street, turned and tinted."""
    spare = bpy.data.collections.new("sky")
    bpy.data.objects.remove(edo.light(spare))
    bpy.data.collections.remove(spare)
    nt = bpy.context.scene.world.node_tree
    nt.nodes["Mapping"].inputs["Rotation"].default_value[2] = math.radians(turn)
    nt.nodes["Gamma"].inputs["Gamma"].default_value = gamma
    bgs = [n for n in nt.nodes if n.type == "BACKGROUND"]
    for bg, power in zip(bgs, (light, seen)):
        src = bg.inputs["Color"].links[0].from_socket
        nt.links.new(edo._mix(nt, src, B.lin(tint)), bg.inputs["Color"])
        bg.inputs["Strength"].default_value = power


# ---------- 1 the audience room ----------

def gold_leaf():
    """Squares of gold leaf, 11 cm wide, each a little different, with fine seams."""
    m = bpy.data.materials.get("Gold leaf") or bpy.data.materials.new("Gold leaf")
    nt, p = m.node_tree, B.principled(m)
    if len(nt.nodes) > 3:
        return m
    geo, sep, com, br, n = (nt.nodes.new("ShaderNode" + k) for k in ("NewGeometry", "SeparateXYZ", "CombineXYZ", "TexBrick", "TexNoise"))
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    nt.links.new(edo._math(nt, "ADD", sep.outputs["X"], sep.outputs["Y"]), com.inputs["X"])
    nt.links.new(sep.outputs["Z"], com.inputs["Y"])
    nt.links.new(com.outputs[0], br.inputs["Vector"])
    br.offset = 0.0
    for k, v in (("Scale", 1.0), ("Brick Width", 0.11), ("Row Height", 0.11), ("Mortar Size", 0.0011), ("Mortar Smooth", 1.0), ("Color1", B.lin("#E0B04C")), ("Color2", B.lin("#CF9C3C")), ("Mortar", B.lin("#A97C2C"))):
        br.inputs[k].default_value = v
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.1, 6.0
    nt.links.new(geo.outputs["Position"], n.inputs["Vector"])
    nt.links.new(edo._mix(nt, br.outputs["Color"], edo._range(nt, n.outputs["Fac"], 0.3, 0.75, 0.7, 1.12)), p.inputs["Base Color"])
    nt.links.new(edo._range(nt, n.outputs["Fac"], 0.3, 0.7, 0.5, 0.34), p.inputs["Roughness"])
    p.inputs["Metallic"].default_value = 0.35
    return m


def pine(aspect, trunk, pads, seed):
    """An old pine in the manner of the Kano school: a thick bent trunk and flat pads of needles. Units: 100 = the height."""
    r, W = random.Random(seed), 100 * aspect
    f = [f'<g transform="scale({512 / W:.4f} 5.12)" stroke-linecap="round" stroke-linejoin="round" fill="none">']

    def limb(pts, w):
        d = "M" + " ".join(f"{x:.1f} {y:.1f}" for x, y in pts[:1]) + "".join(f" Q{a[0]:.1f} {a[1]:.1f} {(a[0] + b[0]) / 2:.1f} {(a[1] + b[1]) / 2:.1f}" for a, b in zip(pts[1:], pts[2:])) + f" L{pts[-1][0]:.1f} {pts[-1][1]:.1f}"
        for c, k in (("#2A1A10", 1.0), ("#5A3C26", 0.86), ("#7A5536", 0.45)):
            f.append(f'<path d="{d}" stroke="{c}" stroke-width="{w * k:.1f}"/>')
        for a, b in zip(pts, pts[1:]):   # scales of bark
            for _ in range(int(math.dist(a, b) / 1.6)):
                t, o = r.random(), r.uniform(-0.36, 0.36) * w
                x, y = a[0] + (b[0] - a[0]) * t + o * 0.6, a[1] + (b[1] - a[1]) * t + o
                f.append(f'<path d="M{x - 1.1:.1f} {y:.1f} q1.1 {r.uniform(1, 1.9):.1f} 2.2 0" stroke="#2A1A10" stroke-width="0.35"/>')
    for pts, w in trunk:
        limb(pts, w)
    for x, y, w in pads:
        h = w * 0.36
        blobs = [(x + k * w * 0.3, y - abs(k) * -h * 0.28 + r.uniform(-1, 1), w * 0.27, h * 0.55) for k in (-1.1, -0.4, 0.35, 1.05)]
        for c, g in (("#12261A", 0.9), ("#2C5238", 0.0), ("#3F6E49", -1.6)):
            f += [f'<ellipse cx="{a:.1f}" cy="{b + min(0, g):.1f}" rx="{p + g:.1f}" ry="{q + g * 0.8:.1f}" fill="{c}"/>' for a, b, p, q in blobs]
        for a, b, p, q in blobs:
            for _ in range(int(p * q * 1.1)):
                u, v = r.uniform(-0.95, 0.95), r.uniform(-0.9, 0.9)
                if u * u + v * v < 0.95:
                    s = r.uniform(1.0, 2.1)
                    t = math.radians(r.gauss(-90, 38))
                    f.append(f'<path d="M{a + u * p:.1f} {b + v * q:.1f} l{s * math.cos(t):.1f} {s * math.sin(t):.1f}" stroke="{r.choice(("#12261A", "#1D3A27", "#6E9A68"))}" stroke-width="0.28"/>')
    return "".join(f) + "</g>"


def painting(name, svg, w, h, loc, col, turn=0):
    ob = edo.sign(name, svg, (w, h), loc, col, None, (0, 0, turn))
    p = B.principled(ob.active_material)
    p.inputs["Roughness"].default_value = 0.8
    return ob


def room(col):
    """The shogun's end of a castle audience room, after the rooms that still stand in Nijo Castle. The shogun faces -Y, the garden and the sun are at -X."""
    black, dull, gilt, gold = lacquer(), B.mat("#1A100B", 0.6), B.mat("#C9993A", 0.3, 1.0), gold_leaf()
    straw = real("rough_linen", (0.60, 0.53, 0.25), uv=False, scale=2.4, dye=True, weather=0.45, bump=1.6)
    edge = real("rough_linen", (0.11, 0.085, 0.055), uv=False, scale=4.0, dye=True, weather=0.0)
    r, bd = random.Random(4), Boards(11)
    for z, y0, rows in ((0.0, -27, 8), (1.0, 13.25, 3)):   # mats of 1.76 x 0.88 m with cloth edges that lead to the shogun
        for i in range(12):
            for j in range(rows):
                x, y = -13.75 + i * 2.5, y0 + 2.5 + j * 5
                ob = panel("mat", (2.48, 4.98, 0.2), (x, y, z - 0.1), col, straw, bevel=0.008)
                k = 1 + r.uniform(-0.13, 0.13)
                ob.data.color_attributes["Tint"].data.foreach_set("color", [k, k, k * r.uniform(0.94, 1.0), 1.0] * len(ob.data.loops))
                for s in (-1, 1):
                    panel("mat edge", (0.15, 4.98, 0.2), (x + s * 1.165, y, z - 0.094), col, edge, bevel=0.004)
    panel("step", (30, 0.55, 1.04), (0, 13.22, 0.5), col, black, bevel=0.02)
    panel("under", (30, 13, 0.8), (0, 19.5, 0.4), col, black, bevel=0)
    # the painted wall and the side walls
    panel("gold wall", (30, 0.3, 14), (0, 25.2, 7.6), col, gold, bevel=0)
    panel("over the transom", (30, 0.2, 1.2), (0, 13.2, 14.2), col, black, bevel=0)
    painting("great pine", pine(30 / 12.2, [([(22, 101), (34, 84), (30, 66), (52, 52), (78, 46), (104, 30), (138, 26)], 15), ([(58, 52), (44, 34), (58, 20), (72, 14)], 7), ([(96, 36), (128, 44), (168, 40), (196, 50)], 7), ([(128, 26), (160, 16), (190, 20)], 5)],
                                [(30, 58, 34), (66, 14, 46), (40, 32, 36), (112, 20, 48), (96, 44, 34), (150, 15, 44), (188, 22, 40), (168, 40, 48), (206, 50, 40), (222, 34, 30)], 3), 30, 12.2, (0, 25.02, 7.1), col)
    for j in range(8):
        y = -23.5 + j * 7
        panel("sliding wall", (0.2, 6.6, 9.6), (15.0, y, 4.9 + (y > 13) * 1.0), col, gold, bevel=0)
        for z in (0.12, 9.72):
            panel("frame", (0.3, 6.6, 0.24), (14.95, y, z + (y > 13) * 1.0), col, black)
        for o in (-3.3, 0, 3.3):
            panel("frame", (0.3, 0.2 + 0.06 * (o == 0), 9.6), (14.95, y + o, 4.9 + (y > 13) * 1.0), col, black)
        for o in (-0.5, 0.5):
            B.cyl("pull", 0.2 * S, 0.06 * S, (14.84 * S, (y + o) * S, (4.2 + (y > 13)) * S), col, gilt, rot=(0, 90, 0), n=24)
        panel("upper wall", (0.3, 6.6, 3.4), (15.0, y, 11.9), col, edo.plaster("white"), bevel=0)
    bent = pine(2.05, [([(60, 101), (74, 70), (62, 48), (96, 36), (140, 40), (190, 28)], 12), ([(80, 44), (60, 28), (84, 14)], 6)], [(52, 46, 36), (88, 14, 44), (120, 34, 40), (160, 40, 40), (186, 26, 38), (136, 16, 34)], 8)
    for y in (-13, 7):
        painting("side pine", bent, 19.6, 9.5, (14.86, y, 4.95), col, 90 + 180)
    for x in (-15, 15):   # pillars with gilt nail covers, long beams
        for j in range(9):
            y = -27 + j * 7 if j < 8 else 25
            bd.add("pale", (0.62, 0.62, 13.8), (x, y, 6.9), vary=0.05)
            for z in (10.0, 3.4):
                B.cyl("nail cover", 0.2 * S, 0.72 * S, (x * S, y * S, z * S), col, gilt, rot=(0, 90, 0), n=6)
        for z in (10.0, 13.5):
            bd.add("pale", (0.5, 52, 0.7), (x, -1, z), vary=0.02)
    for z, h in ((10.15, 0.7), (13.5, 0.7)):
        bd.add("pale", (30, 0.5, h), (0, 13.2, z), vary=0.02)
    for k in range(100):   # the open lattice over the step
        panel("transom", (0.09, 0.12, 2.6), (-14.8 + k * 0.3, 13.2, 11.8), col, black, bevel=0)
    for z in (11.2, 12.4):
        panel("transom", (29.6, 0.14, 0.1), (0, 13.2, z), col, gilt, bevel=0)
    # ceiling: lacquered beams, a painted square in every field
    coffer = ('<rect width="512" height="512" fill="#B08431"/><rect x="18" y="18" width="476" height="476" fill="none" stroke="#5C3A17" stroke-width="8"/><circle cx="256" cy="256" r="172" fill="#1F4A4A" stroke="#E0BC6A" stroke-width="12"/>'
              + "".join(f'<g transform="rotate({a} 256 256)"><path d="M256 236 C206 190 222 120 256 108 C290 120 306 190 256 236Z" fill="{c}" stroke="#E8CB86" stroke-width="5"/></g>' for a, c in zip(range(0, 360, 45), ("#A8452F", "#D8C9A0") * 4)) + '<circle cx="256" cy="256" r="30" fill="#E0BC6A"/>')
    top = edo.sign("ceiling", coffer, (30, 52.5), (0, -0.9, 14.3), col, None, (90, 0, 0))
    top.data.uv_layers[0].data.foreach_set("uv", [0, 0, 10, 0, 10, 17.5, 0, 17.5])
    top.visible_shadow = True
    for i in range(11):
        panel("ceiling beam", (0.3, 52.4, 0.2), (-15 + i * 3, -1, 14.15), col, dull, bevel=0.01)
    for j in range(18):
        panel("ceiling beam", (30, 0.3, 0.2), (0, -27.1 + j * 3, 14.15), col, dull, bevel=0.01)
    panel("roof", (34, 56, 0.3), (0, -1, 14.8), col, black, bevel=0)
    # paper screens on the garden side; one pair is open
    white = edo.paper(0.55)
    for j in range(8):
        y = -23.5 + j * 7
        low = (y > 13) * 1.0
        bd.add("pale", (0.5, 7, 0.22), (-15, y, 0.02 + low), vary=0.03)
        shut = [y - 1.65, y + 1.65] if j != 4 else [y + 1.9, y + 2.2]   # the open pair stands stacked at one side
        for q, c in enumerate(shut):
            x = -15.06 - 0.16 * q
            panel("paper", (0.03, 3.1, 7.5), (x, c, 5.95 + low), col, white, bevel=0)
            panel("skirt", (0.1, 3.1, 1.9), (x, c, 1.2 + low), col, real("hinoki_planks", (1.0, 0.92, 0.8), uv=False, scale=1.2, **PLAIN), bevel=0)
            for o in (-1.6, 1.6):
                bd.add("pale", (0.16, 0.2, 9.6), (x, c + o, 4.95 + low), vary=0.04)
            for z in (0.2, 2.2, 9.7):
                bd.add("pale", (0.16, 3.2, 0.2), (x, c, z + low), vary=0.04)
            for o in (-0.8, 0.0, 0.8):
                bd.add("pale", (0.09, 0.07, 7.5), (x + 0.05, c + o, 5.95 + low), vary=0.04)
            for k in range(1, 7):
                bd.add("pale", (0.09, 3.1, 0.07), (x + 0.05, c, 2.2 + k * 1.07 + low), vary=0.04)
    # veranda and garden
    for k in range(6):
        bd.add("grey", (0.86, 52, 0.25), (-15.9 - k * 0.9, -1, -0.15), vary=0.12)
    panel("eave", (9, 56, 0.4), (-19, -1, 14.4), col, real("weathered_planks", (1.4, 1.2, 1.0), uv=False, scale=1.0, **PLAIN), rot=(0, -16, 0), bevel=0)
    panel("gravel", (70, 120, 0.2), (-56, 0, -1.6), col, real("dirt_floor", (2.6, 2.5, 2.3), uv=False, scale=1.6, weather=0.1, tinted=False, sat=0.2), bevel=0)
    panel("garden wall", (0.8, 120, 7), (-60, 0, 2), col, edo.plaster("white"), bevel=0)
    for k in range(14):
        edo.put(edo.stones()[k % 5], (-24 - r.random() * 18, -16 + k * 3.4, -1.3), col, None, r.uniform(1.5, 6), (0, 0, r.uniform(0, 360)))
    edo.tree("garden pine", (-42, 17, -1.5), col, 13, 21, "pine")
    bd.finish("room boards", col)
    # what stands in the room
    top = 2.3
    panel("desk", (3.6, 1.7, 0.16), (0, 14.4, top - 0.1), col, black, bevel=0.02)
    for sx in (-1, 1):
        panel("desk leg", (0.16, 1.5, 1.2), (sx * 1.6, 14.4, 1.6), col, black, bevel=0.02)
        for sy in (-1, 1):
            panel("desk corner", (0.3, 0.2, 0.18), (sx * 1.68, 14.4 + sy * 0.78, top - 0.1), col, gilt, bevel=0.004)
        x = sx * 9.5   # tall oil lamps
        B.cyl("lamp foot", 0.6 * S, 0.14 * S, (x * S, 16 * S, 1.08 * S), col, black, n=32)
        B.cyl("lamp stem", 0.07 * S, 3.6 * S, (x * S, 16 * S, 2.9 * S), col, black, n=16)
        B.cyl("lamp dish", 0.2 * S, 0.14 * S, (x * S, 16 * S, 4.75 * S), col, gilt, r2=0.42 * S, n=32)
        B.ball("flame", (0.14 * S, 0.14 * S, 0.34 * S), (x * S, 16 * S, 5.0 * S), col, L.emissive("flame", "#FFB04A", 9.0))
    panel("ink stone", (0.5, 0.75, 0.14), (-1.35, 14.5, top + 0.05), col, B.mat("#23262B", 0.35), bevel=0.01)
    for sx in (-1, 1):   # sword stand
        panel("sword stand", (0.14, 0.5, 1.5), (5.6 + sx * 0.8, 22.5, 1.75), col, black, bevel=0.01)
    for z, l in ((2.3, 3.4), (1.8, 2.6)):
        pts = [((5.6 + (t - 0.5) * l) * S, 22.35 * S, (z + 0.22 * (1 - (2 * t - 1) ** 2) - 0.1) * S) for t in (0, 0.25, 0.5, 0.75, 1)]
        B.tube("scabbard", pts, 0.085 * S, col, black)
        B.tube("grip", [pts[-1], (pts[-1][0] + 0.75 * S, pts[-1][1], pts[-1][2] - 0.1 * S)], 0.09 * S, col, real("rough_linen", (0.5, 0.45, 0.4), uv=False, scale=5.0, dye=True))
        B.cyl("guard", 0.2 * S, 0.05 * S, pts[-1], col, gilt, rot=(0, 80, 0), n=24)
    bowl = (-6.2, 21.5)   # incense
    B.cyl("burner", 0.34 * S, 0.5 * S, (bowl[0] * S, bowl[1] * S, 1.9 * S), col, B.mat("#5A4630", 0.4, 0.9), r2=0.5 * S, n=32)
    panel("burner stand", (1.2, 1.2, 0.6), (*bowl, 1.3), col, black, bevel=0.02)
    for name, at, to, power, size, color in (("room fill", (2, -14, 12), (0, 12, 2), 170, 6, "#EFE6D8"), ("gold bounce", (0, 10, 3), (0, 25, 8), 340, 5, "#FFD08A"), ("light pool", (-6, 8, 13), (0, 17, 3), 90, 1.5, "#FFE0A8")):
        lamp = B.area(name, col, [c * S for c in at], [c * S for c in to], power, size, B.lin(color)[:3])
        lamp.data.use_shadow = False
    haze = L.haze(col, (30 * S, 54 * S, 14 * S), (0, -1 * S, 7 * S), 0.014, "#FFE3BC")
    next(n for n in haze.active_material.node_tree.nodes if n.type == "VOLUME_SCATTER").inputs["Anisotropy"].default_value = 0.5
    sky(40, 0.5, 0.9)
    return sun(col, 30, -90, 34, "#FFCF90")


# ---------- 2 the kennels ----------

def shed(seed, w=13.0, d=7.0):
    """A new timber kennel: board walls, three barred openings, a board roof held by stones."""
    def build(col):
        bd, r = Boards(seed), random.Random(seed)
        for sx in (-1, -0.34, 0.34, 1):
            for sy in (-1, 1):
                bd.add("pale", (0.42, 0.42, 5.2), (sx * (w / 2 - 0.2), sy * (d / 2 - 0.2), 2.6), vary=0.06)
        for k in range(7):
            z = 0.4 + k * 0.72
            bd.add("pale", (w, 0.12, 0.7), (0, d / 2 - 0.1, z))
            for sx in (-1, 1):
                bd.add("pale", (0.12, d, 0.7), (sx * (w / 2 - 0.1), 0, z))
            if k < 2 or k > 4:
                bd.add("pale", (w, 0.12, 0.7), (0, -d / 2 + 0.1, z))
        for k in range(int(w / 0.55)):
            x = -w / 2 + 0.4 + k * 0.55
            if abs((x + w / 2) % (w / 3) - w / 6) > 1.0:
                bd.add("tan", (0.16, 0.16, 2.4), (x, -d / 2 + 0.1, 2.7))
        bd.finish("shed", col, bevel=0.004)
        panel("dark", (w - 0.6, 0.1, 5), (0, 0.6, 2.6), col, B.mat("#1E140C", 1.0), bevel=0)
        panel("floor straw", (w - 0.4, d - 0.4, 0.2), (0, 0, 0.1), col, real("rough_linen", (1.2, 1.0, 0.55), uv=False, scale=1.5, dye=True), bevel=0)
        edo.roof("shed roof", w, d, 5.1, col, None, seed, 1.3, 0.42)
    return build


def some_dog(pose, look, marks):
    def build(col):
        import act as A, dog as D, previz
        rig = D.build("extra", col, **previz.MARKS[marks])
        h = previz.Hound(rig, [(0, pose, 0, 0, 0, {"head": look, "lid": 0.2, "jaw": 14 if pose == "stand" else 4})])
        h.scene = type("Still", (), {"dur": 1.0})
        A.bake_rig(rig, [h.solve(0.0)], [1], D.TREE)
        bpy.context.scene.frame_set(1)
    return build


def kennels(col):
    """The government kennels of 1695 as a long yard with rows of new timber sheds, fences, a gate and far too many dogs."""
    r = random.Random(9)
    dirt = real("dirt_floor", (1.25, 1.16, 1.0), uv=False, scale=0.42, weather=0.9, tinted=False, sat=0.72, bump=1.6)
    panel("ground", (700, 700, 0.1), (60, 120, -0.05), col, dirt, bevel=0)
    kinds = [stamp(f"shed {s}", shed(s)) for s in (1, 2, 3)]
    for row in range(8):
        for k in range(10):
            lay(kinds[(row * 2 + k) % 3], (-48 + k * 17 + r.uniform(-0.3, 0.3), 15 + row * 17, 0), col)
    bd = Boards(5)
    for y, x0, x1 in [(8.6, -52, 120)] + [(y, -52, 104) for y in (24.5, 41.5, 58.5)]:
        n = int((x1 - x0) / 3.4)
        for k in range(n + 1):
            bd.add("pale", (0.36, 0.36, 3.3 + r.uniform(-0.1, 0.1)), (x0 + k * 3.4, y, 1.6), (r.uniform(-1.5, 1.5), r.uniform(-1.5, 1.5), 0))
        for z in (1.1, 2.4):
            for k in range(n):
                edo.bamboo("fence rail", (x0 + k * 3.4 - 0.3, y - 0.24, z + r.uniform(-0.05, 0.05)), (x0 + k * 3.4 + 3.7, y - 0.24, z + r.uniform(-0.05, 0.05)), 0.11, col)
    for k in range(-9, 22):   # the outer wall of boards with a small roof
        if abs(k * 6 + 22) > 8:
            for j in range(8):
                bd.add("dark", (0.74, 0.14, 5.2), (k * 6 - 2.6 + j * 0.75, -13, 2.7))
            bd.add("dark", (6.1, 1.5, 0.12), (k * 6, -13.5, 5.6), (24, 0, 0))
            bd.add("dark", (6.1, 1.5, 0.12), (k * 6, -12.5, 5.6), (-24, 0, 0))
    for sx in (-1, 1):
        bd.add("dark", (1.3, 1.3, 13), (-22 + sx * 6, -13, 6.5))
    bd.add("dark", (18, 1.2, 1.3), (-22, -13, 12.4))
    bd.add("dark", (14, 0.8, 0.9), (-22, -13, 10.2))
    bd.finish("yard boards", col)
    tub = stamp("trough", lambda c: edo.tub("trough", 1.1, 1.1, (0, 0, 0), c, fill="water"))
    bale = stamp("bale", lambda c: edo.bale("bale", (0, 0, 0), c))
    crate = stamp("pail", lambda c: edo.basket("pail", 0.7, 0.9, (0, 0, 0), c))
    for k in range(11):
        lay(tub, (-44 + k * 13.5, 10.4 + r.uniform(-0.3, 0.5), 0), col)
    for x, y, a in ((-13, 10, 8), (-11.2, 10.4, -6), (21, 10.2, 4), (38, 10, 12), (40, 10.3, -8), (-31, 10, 0)):
        lay(bale, (x, y, 0.75), col, 1.0, a)
    for x, y in ((-9.0, 9.6), (23.5, 9.8), (11, 10)):
        lay(crate, (x, y, 0), col)
    pack = [stamp(f"dog {i}", some_dog(p, h, m)) for i, (p, h, m) in enumerate((("stand", (30, 0, 0), "dog2"), ("sit", (-20, -8, 0), "dog3"), ("lie", (10, 10, 0), "dog4"), ("stand", (-35, 10, 0), "dog3"), ("sit", (25, -20, 0), "dog"), ("lie", (-30, 4, 0), "dog2")))]
    for k in range(34):   # the ones that got out, all watching the road
        lay(pack[(k * 5 + k // 3) % 6], (-48 + k * 3.3 + r.uniform(-0.7, 0.7), r.uniform(5.7, 7.4), 0), col, r.uniform(0.85, 1.2), r.uniform(-50, 50))
    rut = real("dirt_floor", (0.82, 0.74, 0.62), uv=False, scale=0.5, weather=0.9, tinted=False, sat=0.72)
    for y in (-1.85, 1.85):
        for k in range(60):   # wheel tracks, pressed deeper here and there
            panel("rut", (4.1, 0.3 + r.uniform(0, 0.16), 0.02), (-100 + k * 4, y + r.uniform(-0.05, 0.05), r.uniform(-0.004, 0.0)), col, rut, bevel=0)
    taken = [(-8, 9.4), (6, 10.2), (16, 9.4)]   # the men with hammers
    for k in range(210):
        lane = (k % 5) % 4
        for _ in range(20):
            x, y = r.uniform(-46, 100 if lane else 60), (r.uniform(9.6, 10.8) if lane == 0 else 24.5 + (lane - 1) * 17 + r.uniform(-4.2, 4.2))
            if all(math.dist((x, y), q) > (3.0 if lane == 0 else 2.2) for q in taken):
                taken.append((x, y))
                lay(pack[r.randrange(6)], (x, y, 0), col, r.uniform(0.85, 1.2), r.uniform(0, 360), shadow=lane < 2)
                break
    for k in range(240):   # tufts along posts and walls, stones, loose straw
        x, y = r.uniform(-50, 70), r.choice((8.5, 11.2, -12.4, 24.4)) + r.gauss(0, 0.25)
        edo.put(edo.grasses()[k % len(edo.grasses())], (x, y, 0), col, None, r.uniform(0.5, 1.1), (0, 0, r.uniform(0, 360)))
    for k in range(90):
        edo.put(edo.stones()[k % 5], (r.uniform(-46, 60), r.uniform(-12, 10), 0.02), col, None, r.uniform(0.25, 0.8), (0, 0, r.uniform(0, 360)))
    straw = B.mat("#D2B267", 0.9)
    wisp = stamp("wisp", lambda c: [B.tube("wisp", [(q.gauss(0, 0.11), q.gauss(0, 0.11), 0.003), (q.gauss(0, 0.11), q.gauss(0, 0.11), 0.008)], 0.0016, c, straw) for q in (random.Random(n) for n in range(22))])
    for k in range(70):
        lay(wisp, (r.uniform(-46, 60), r.choice((r.uniform(-9, 8), r.uniform(8.8, 11))), 0.02), col, r.uniform(0.8, 1.6), r.uniform(0, 360), False)
    wood = [stamp(f"pine {s}", lambda c, s=s: edo.tree(f"pine {s}", (0, 0, 0), c, 15, s, "pine")) for s in (31, 34)]
    for k in range(26):
        lay(wood[k % 2], (-110 + k * 13 + r.uniform(-4, 4), 160 + r.uniform(-8, 14), -0.5), col, r.uniform(1.2, 1.9), r.uniform(0, 360), False)
    sky(139.75 - 60, 0.75, 0.95)
    edo.mist(col, 0.0045)
    return sun(col, 38, -120, 11, "#FFDDA8")


# ---------- 3 the bridge at dusk ----------

def deck(x):
    return 1.6 * (1 - (x / 34) ** 2)


def river():
    m = bpy.data.materials.new("River")
    nt, p = m.node_tree, B.principled(m)
    for k, v in (("Base Color", B.lin("#0E1E2C")), ("Roughness", 0.07), ("Specular IOR Level", 0.9)):
        p.inputs[k].default_value = v
    geo, mp, b = (nt.nodes.new("ShaderNode" + k) for k in ("NewGeometry", "Mapping", "Bump"))
    mp.inputs["Scale"].default_value = (0.45, 1.5, 1.0)   # long ripples across the stream
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    h = []
    for scale, speed in ((1.1, 0.010), (4.5, 0.022)):
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.noise_dimensions = "4D"
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, 3.0
        n.inputs["W"].driver_add("default_value").driver.expression = f"frame * {speed}"
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        h.append(n.outputs["Fac"])
    nt.links.new(edo._math(nt, "ADD", h[0], edo._math(nt, "MULTIPLY", h[1], 0.35)), b.inputs["Height"])
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 0.5, 0.12
    nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    return m


def dusk():
    """The last light: the sky close to the horizon turns from blue to a dim rose."""
    nt = bpy.context.scene.world.node_tree
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    low = edo._range(nt, sep.outputs["Z"], 0.02, 0.42, 1.0, 0.0)
    for bg in [n for n in nt.nodes if n.type == "BACKGROUND"]:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["B"].default_value = B.lin("#C9808A")
        nt.links.new(low, mix.inputs["Factor"])
        nt.links.new(bg.inputs["Color"].links[0].from_socket, mix.inputs["A"])
        nt.links.new(mix.outputs["Result"], bg.inputs["Color"])


def house(seed, lit):
    def build(col):
        r, bd = random.Random(seed), Boards(seed)
        w, d, h = 9 + seed % 3, 8, 7.5 + seed % 2
        for k in range(int(w / 0.8) + 1):
            bd.add("dark", (0.76, 0.14, h), (-w / 2 + k * 0.8, -d / 2, h / 2))
        for sx in (-1, 1):
            for k in range(10):
                bd.add("dark", (0.14, 0.78, h), (sx * w / 2, -d / 2 + 0.4 + k * 0.8, h / 2))
        for k, (x, z) in enumerate(((-w / 4, 2.2), (w / 4, 2.2), (0, 5.6))):
            panel("window", (2.4, 0.1, 1.9), (x, -d / 2 - 0.1, z), col, edo.paper(5.0) if k in lit else B.mat("#141A22", 0.8), bevel=0)
            for q in range(7):
                bd.add("dark", (0.1, 0.1, 2.0), (x - 1.2 + q * 0.4, -d / 2 - 0.2, z))
        bd.finish("house", col, bevel=0)
        edo.roof("house roof", w, d, h, col, None, seed, 1.6, 0.42)
    return build


def bridge(col):
    """An ordinary timber bridge over a canal at dusk: arched deck, plain square posts, dark water, lit windows, a moon.
    Objects whose name starts with "near" are the rail on the camera's side."""
    r, bd, near = random.Random(6), Boards(8), Boards(9)
    B.box("river", (500 * S, 400 * S, 0.1), (0, 0, -7 * S), col, river(), bevel=0)
    slope = lambda x: math.degrees(math.atan(-3.2 * x / 34 ** 2))
    for k in range(76):
        x = -34 + k * 0.9
        bd.add("grey", (0.85, 9.2 + r.uniform(-0.15, 0.15), 0.3), (x, 0, deck(x) - 1.75), (0, -slope(x), 0), vary=0.2)
    for sy in (-1, 1):
        rail = near if sy < 0 else bd
        for k in range(13):
            x = -33 + k * 5.5
            rail.add("dark", (0.56, 0.56, 4.5), (x, sy * 4.3, deck(x) + 0.35), vary=0.08)
            rail.add("dark", (0.78, 0.78, 0.16), (x, sy * 4.3, deck(x) + 2.66), vary=0.08)
            if k < 12:
                for z, t, h in ((2.1, 0.42, 0.3), (0.9, 0.2, 0.34), (-1.3, 0.5, 0.34)):
                    for q in range(2):
                        m = x + 1.375 + q * 2.75
                        rail.add("dark", (2.78, t, h), (m, sy * 4.3, deck(m) + z), (0, -slope(m), 0), vary=0.05)
        for k in range(25):
            x = -33 + k * 2.75
            bd.add("dark", (2.85, 0.6, 0.8), (x, sy * 2.9, deck(x) - 2.3), (0, -slope(x), 0))
    for k in range(5):
        x = -24 + k * 12
        for y in (-3.4, 0, 3.4):
            bd.add("dark", (0.85, 0.85, 8), (x, y, deck(x) - 6.4), (y * 1.2, 0, 0))
        for z in (-2.9, -5.0):
            bd.add("dark", (0.6, 9.4, 0.7), (x, 0, deck(x) + z))
    bd.finish("bridge boards", col)
    for ob in near.finish("near rail", col):
        ob.name = "near rail"
    soil = real("dirt_floor", (0.9, 0.85, 0.75), uv=False, scale=0.5, weather=0.6, tinted=False)
    for side in (-1, 1):
        panel("bank", (90, 400, 6), (side * 79.5, 0, -4.7), col, soil, bevel=0)
    panel("far bank", (400, 90, 5), (0, 104, -5.6), col, soil, bevel=0)
    for k in range(230):   # stone walls along the water
        if k < 130:
            side, y = (-1, 1)[k % 2], r.uniform(-60, 62)
            at = (side * (34.2 - r.random() * 0.5), y, -6.6 + r.random() * 4.6)
        else:
            at = (r.uniform(-36, 36), 59 + r.random() * 0.5, -6.6 + r.random() * 3.4)
        edo.put(edo.stones()[k % 5], at, col, None, r.uniform(4, 8.5), (r.uniform(0, 360), r.uniform(0, 360), r.uniform(0, 360)), "wall stone")
    homes = [stamp(f"house {s}", house(s, lit)) for s, lit in ((1, (0, 2)), (2, ()), (3, (1,)), (4, (2,)))]
    for k in range(34):
        lay(homes[(k * 3 + k // 4) % 4], (-150 + k * 9.6 - 110 * 0 + r.uniform(-1, 1), 66 + 12 * (k % 2) + r.uniform(-1, 2), -3.2), col, 1.0, r.uniform(-5, 5), False)
    for side, n in ((-1, 5), (1, 5)):
        for k in range(n):
            lay(homes[(k + side) % 4], (side * (45 + 2 * (k % 2)), 14 + k * 10.5, -1.8), col, 1.0, -side * 90, False)
    edo.tree("bank cherry", (-38, 9, -1.9), col, 15, 12, "cherry", lean=(0.16, 0))
    for k in range(170):
        side = (-1, 1)[k % 2]
        edo.put(edo.grasses()[k % len(edo.grasses())], (side * (34.6 + r.random() * 3), r.choice((r.uniform(-30, -5), r.uniform(5, 40))), -1.75), col, None, r.uniform(1.0, 2.6), (0, 0, r.uniform(0, 360)))
    hull = [(x * S, y * S, z * S) for x, y, z in ((-7, 0, 0.9), (7, 0, 1.1), (-5, 1.3, 0.5), (5, 1.3, 0.6), (-5, -1.3, 0.5), (5, -1.3, 0.6), (-4.5, 0.8, -0.3), (4.5, 0.8, -0.3), (-4.5, -0.8, -0.3), (4.5, -0.8, -0.3))]
    B.hull("boat", hull, (13 * S, 30 * S, -6.7 * S), col, real("weathered_planks", (1.3, 1.1, 0.9), uv=False, scale=1.0, **PLAIN), rot=(0, 0, 12))
    edo.lantern("boat lantern", (9, 29.4, -3.8), col, None, 0.4, 1.0, 5.0)
    moon = B.ball("moon", (8 * S, 0.5 * S, 8 * S), (-30 * S, 120 * S, 44 * S), col, L.emissive("moon", "#FFF1CE", 5.0))
    moon.visible_shadow = False
    star = L.emissive("star", "#DCE8FF", 4.0)
    dot = stamp("star", lambda c: B.ball("star", (0.05, 0.05, 0.05), (0, 0, 0), c, star))
    for k in range(120):
        a, e = math.radians(r.uniform(-65, 65)), math.radians(r.uniform(14, 62))
        lay(dot, (190 * math.sin(a) * math.cos(e), 190 * math.cos(a) * math.cos(e), 190 * math.sin(e)), col, r.uniform(0.6, 2.2), 0, False)
    sky(-60, 0.55, 0.60, "#7C9BE0", 1.0)
    dusk()
    return sun(col, 28, 150, 2.2, "#9DB9E6")


# ---------- references kept with the code that uses them ----------

BUILD = {"room": room, "kennels": kennels, "bridge": bridge}
