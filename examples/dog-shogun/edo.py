"""The Edo market street, 1687. Built in studs, like act.py; +X runs down the street, +Y is Kuma's side.

What is true to the period (from the film's research, which is not in this repo):
  - ordinary streets were 5 to 6 ken wide: the two rows of shops stand 28 studs (9.8 m) apart
  - shops have board roofs held down by stones; tile was only allowed on storehouses, so only the white one has it
  - eaves over the street hang on brackets, 3 shaku (2.6 studs) deep, with no posts
  - buckets, rakes and hooks stand ready for fires, and a gate closes the block at night
  - the cherry is a mountain cherry: white flowers and bronze leaves together

Every board is its own block of wood and shows one real board from the photo texture, so seams, nails and knots are real.
"""
import bpy, bmesh, math, os, random, zlib
import numpy as np
from mathutils import Euler, Matrix, Vector
import blocky as B, decals, look as L

S, V = B.STUD, Vector
HERE = os.path.dirname(os.path.abspath(__file__))
PH = os.path.join(HERE, "assets", "polyhaven")
HALF = 14.0               # from the middle of the street to the shop fronts
SUN_AZ, SUN_EL = 15, 17   # degrees off the street toward -Y, and above the horizon; the sun stands at the -X end
TO_SUN = V((-math.cos(math.radians(SUN_AZ)) * math.cos(math.radians(SUN_EL)), -math.sin(math.radians(SUN_AZ)) * math.cos(math.radians(SUN_EL)), math.sin(math.radians(SUN_EL))))


def seed_of(name):   # hash() of a string changes with every run of Python; this does not
    return zlib.crc32(name.encode()) % 9999


# ---------- materials ----------


def _mix(nt, a, b, fac=1.0, kind="MULTIPLY"):
    """Colour mix node; a, b and fac are sockets or values. Returns the colour socket."""
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type, m.blend_type = "RGBA", kind
    for i, v in ((0, fac), (6, a), (7, b)):
        if isinstance(v, bpy.types.NodeSocket):
            nt.links.new(v, m.inputs[i])
        else:
            m.inputs[i].default_value = v
    return m.outputs[2]


def _range(nt, x, a, b, c, d):
    m = nt.nodes.new("ShaderNodeMapRange")
    for i, v in enumerate((a, b, c, d)):
        m.inputs[i + 1].default_value = v
    nt.links.new(x, m.inputs[0])
    return m.outputs[0]


def _math(nt, op, *xs):
    m = nt.nodes.new("ShaderNodeMath")
    m.operation = op
    for i, x in enumerate(xs):
        if isinstance(x, bpy.types.NodeSocket):
            nt.links.new(x, m.inputs[i])
        else:
            m.inputs[i].default_value = x
    return m.outputs[0]


_mats = {}


def real(tid, tint=(1, 1, 1), uv=True, scale=1.0, dye=False, sat=1.0, weather=0.6, splash=0.0, rough=1.0, bump=1.0, tinted=True, see=0.0):
    """A photo material. uv: use the mesh's own UVs (boards, cloth) instead of box projection in metres.
    dye: keep only the weave of the photo and colour it with tint. splash: mud thrown up the lowest 0.6 m by rain.
    see: share of light that shines through (cloth, paper)."""
    key = (tid, tuple(tint), uv, scale, dye, sat, weather, splash, rough, bump, tinted, see)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(f"{tid} {len(_mats)}")
    nt, p = m.node_tree, B.principled(m)
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale,) * 3
    nt.links.new(tc.outputs["UV" if uv else "Object"], mp.inputs["Vector"])

    def tex(kind, space):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = L._img(os.path.join(PH, "tex", tid, f"{tid}_{kind}_2k.jpg"), space)
        if not uv:
            t.projection, t.projection_blend = "BOX", 0.25
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t.outputs["Color"]
    c = tex("Diffuse", "sRGB")
    if dye or sat != 1.0:
        h = nt.nodes.new("ShaderNodeHueSaturation")
        h.inputs["Saturation"].default_value = 0.0 if dye else sat
        h.inputs["Value"].default_value = 2.0 if dye else 1.0   # the linen photo is mid-bright, so lift it before dyeing
        nt.links.new(c, h.inputs["Color"])
        c = h.outputs["Color"]
    c = _mix(nt, c, (*tint, 1.0))
    if tinted:   # each board or panel is a little lighter or darker than the next
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = "Tint"
        c = _mix(nt, c, at.outputs["Color"])
    if weather:
        c = L._weather(nt, c, weather)
    r = _math(nt, "MULTIPLY", tex("Rough", "Non-Color"), rough)
    if splash:
        geo, sep, n = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 5.0, 5.0
        nt.links.new(geo.outputs["Position"], sep.inputs[0])
        nt.links.new(geo.outputs["Position"], n.inputs["Vector"])
        edge = _math(nt, "ADD", sep.outputs["Z"], _math(nt, "MULTIPLY", n.outputs["Fac"], -0.5))
        c = _mix(nt, c, B.lin("#8A6A48"), _range(nt, edge, -0.25, 0.25, splash, 0.0), "MIX")
    nt.links.new(c, p.inputs["Base Color"])
    nt.links.new(r, p.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = bump
    nt.links.new(tex("nor_gl", "Non-Color"), nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    if see:
        tr, mx = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMixShader")
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        nt.links.new(c, tr.inputs["Color"])
        mx.inputs[0].default_value = see
        nt.links.new(p.outputs[0], mx.inputs[1])
        nt.links.new(tr.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs["Surface"])
    _mats[key] = m
    return m


# photo, boards across one tile, share of the tile before the first seam, grain runs up the picture
WOOD = {"dark": ("weathered_planks", 9, 37 / 600, True), "grey": ("wood_planks_grey", 5, 0.0, True), "pale": ("hinoki_planks", 13, 0.0, False)}
PAINT = {"dark": dict(tint=(1.75, 1.5, 1.28), splash=0.55), "grey": dict(tint=(2.1, 1.95, 1.75)), "pale": dict(tint=(0.95, 0.88, 0.78), sat=0.62, splash=0.35),
         "tan": dict(tint=(1.15, 1.02, 0.78), sat=0.6)}


def wood_mat(kind):
    return real(WOOD["pale" if kind == "tan" else kind][0], **PAINT[kind])


class Boards:
    """Collects boards into one mesh per kind of wood. Grain follows the longest side, and each board is one board of the photo."""

    def __init__(self, seed=0):
        self.r, self.k, self.n = random.Random(seed), {}, 0

    def add(self, kind, size, loc, rot=(0, 0, 0), vary=0.12, m=None):
        v, f, uv, tint = self.k.setdefault(kind, ([], [], [], []))
        _, n, first, up = WOOD["pale" if kind == "tan" else kind]
        mat = (m or Matrix()) @ Matrix.Translation(loc) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()
        self.n += 1
        size = [x + 0.002 + 0.03 * (self.n * g % 1) for x, g in zip(size, (0.618, 0.755, 0.570))]   # up to 1 cm off, so two boards never share a plane and flicker
        order = sorted(range(3), key=lambda i: size[i])
        thin, wide, grain = order
        board, slide, shade = self.r.randrange(n), self.r.random(), 1 + self.r.uniform(-vary, vary)
        base = len(v)
        co = [[(c >> i & 1) * 2 - 1 for i in range(3)] for c in range(8)]
        v += [tuple((mat @ V([c[i] * size[i] / 2 for i in range(3)])) * S) for c in co]
        tile = n * max(size[wide], 0.3) * S   # metres of real wood in one tile at this board's scale
        for a in range(3):
            b, c = (a + 1) % 3, (a + 2) % 3
            for s in (-1, 1):
                ring = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                face = []
                for x, y in (ring if s > 0 else ring[::-1]):
                    q = [0, 0, 0]
                    q[a], q[b], q[c] = s, x, y
                    face.append(sum((q[i] > 0) << i for i in range(3)))
                    across = q[wide] * 0.47 if a != wide else q[thin] * 0.47 * size[thin] / size[wide]
                    along = q[grain] * size[grain] / 2 * S / tile if a != grain else q[thin] * size[thin] / 2 * S / tile
                    uu, vv = first + (board + 0.5 + across) / n, slide + along
                    uv.append((uu, vv) if up else (vv, uu))
                f.append([base + i for i in face])
                tint += [shade] * 4

    def finish(self, name, col, parent=None, bevel=0.005):
        out = []
        for kind, (v, f, uv, tint) in self.k.items():
            me = bpy.data.meshes.new(f"{name} {kind}")
            me.from_pydata(v, [], f)
            me.uv_layers.new(name="UV").data.foreach_set("uv", [x for p in uv for x in p])
            me.color_attributes.new("Tint", "FLOAT_COLOR", "CORNER").data.foreach_set("color", [x for t in tint for x in (t, t, t, 1.0)])
            me.materials.append(wood_mat(kind))
            ob = B.place(bpy.data.objects.new(me.name, me), col, parent, (0, 0, 0), (0, 0, 0))
            if bevel:
                b = ob.modifiers.new("Bevel", "BEVEL")
                b.width, b.segments, b.limit_method = bevel, 1, "ANGLE"
            out.append(ob)
        return out


def panel(name, size, loc, col, m, parent=None, rot=(0, 0, 0), bevel=0.01):
    """A plain block in studs (plaster, paper, dark insides)."""
    ob = B.box(name, [s * S for s in size], [x * S for x in loc], col, m, parent, rot, bevel, 2)
    ob.data.color_attributes.new("Tint", "FLOAT_COLOR", "CORNER").data.foreach_set("color", [1.0] * 4 * len(ob.data.loops))
    return ob


def plaster(kind):
    return real("clay_plaster", (2.5, 2.35, 2.1), uv=False, scale=0.5, weather=0.8, splash=0.5, bump=1.4) if kind == "clay" else \
        real("beige_wall_001", (2.0, 2.15, 2.4), uv=False, scale=0.5, weather=0.5, splash=0.4)


def paper(glow=0.0):
    glow = round(glow, 2)   # Blender crashes on a name that ends in a dot and more than nine digits
    m = B.mat("#EFD9AE", 0.9, name=f"Paper {glow}", extra={"Emission Color": B.lin("#FFA54A"), "Emission Strength": glow})
    return m


# ---------- cloth ----------

def cloth(name, w, h, loc, col, dye, parent=None, rot=(0, 0, 0), slits=1, mark=None, sway=0.1, folds=3.0, phase=0.0, see=0.35):
    """Hanging cloth, pinned along the top, w wide and h deep (studs). slits: how many panels. It swings in the wind by itself."""
    nx, nz, r = 10 * slits + 1, 14, random.Random(seed_of(name))
    v, f, uv = [], [], []
    for s in range(slits):
        pw = w / slits
        base, ph = len(v), r.uniform(0, 6)
        for j in range(nz):
            d = j / (nz - 1)
            for i in range(11):
                x = -w / 2 + pw * (s + 0.01 + 0.98 * i / 10)
                fold = 0.07 * math.sin(folds * 2 * math.pi * i / 10 + ph) * (0.4 + 0.6 * d) + 0.05 * d * math.sin(i * 1.7 + ph * 2)
                v.append((x * S, fold * S, -h * d * S))
                uv.append((x * S * 1.3, -h * d * S * 1.3))
        f += [(base + j * 11 + i, base + (j + 1) * 11 + i, base + (j + 1) * 11 + i + 1, base + j * 11 + i + 1) for j in range(nz - 1) for i in range(10)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    layer = me.uv_layers.new(name="UV")
    for loop in me.loops:
        layer.data[loop.index].uv = uv[loop.vertex_index]
    me.shade_smooth()
    me.materials.append(real("rough_linen", B.lin(dye)[:3], dye=True, weather=0.35, tinted=False, see=see, bump=0.7))
    ob = B.place(bpy.data.objects.new(name, me), col, parent, [x * S for x in loc], rot)
    g = ob.vertex_groups.new(name="Free")
    for i, co in enumerate(v):
        g.add([i], min(1.0, (-co[2] / (h * S)) ** 1.5), "REPLACE")
    tex = bpy.data.textures.get("Breeze") or bpy.data.textures.new("Breeze", "CLOUDS")
    tex.noise_scale = 0.9
    wind = bpy.data.objects.new(f"{name} wind", None)   # the noise slides through the cloth; moving it is what makes the cloth swing
    col.objects.link(wind)
    wind.hide_viewport = wind.hide_render = True
    for i, speed in ((0, 1.1), (2, 0.5)):
        d = wind.driver_add("location", i).driver
        d.expression = f"frame * {speed / 30:.4f} + {phase + i:.2f}"
    mod = ob.modifiers.new("Wind", "DISPLACE")
    mod.texture, mod.texture_coords, mod.texture_coords_object = tex, "OBJECT", wind
    mod.direction, mod.strength, mod.mid_level, mod.vertex_group = "Y", sway * 10 * S, 0.45, "Free"
    if mark:
        sign(f"{name} mark", mark, (h * 0.62, h * 0.62), (0, -0.14, -h * 0.5), col, ob, ink="#F2E8D2")
    return ob


# ---------- painted signs ----------

ROUGH_INK = ('<filter id="r" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="0.045" numOctaves="3" seed="4"/>'
             '<feDisplacementMap in="SourceGraphic" scale="9"/></filter>')


def lettering(big, small="", ink="#1B1512", aspect=2.4):
    """Brush lettering: English large, checked Japanese small at the right. aspect: width / height of the sign it is made for."""
    lines, W = big.split("|"), 512 * aspect   # drawn at the sign's own shape, then squeezed onto the square picture
    main = W - (150 if small else 0)
    size = min(470 / len(lines), (main - 50) / (0.58 * max(map(len, lines))))
    out = [f'<g transform="scale({1 / aspect:.4f} 1)"><g filter="url(#r)" fill="{ink}" font-weight="900">']
    for i, t in enumerate(lines):
        y = 256 + (i - (len(lines) - 1) / 2) * 440 / len(lines) + size * 0.36
        out.append(f'<text x="{main / 2 + 8:.0f}" y="{y:.0f}" text-anchor="middle" font-family="Marker Felt" font-size="{size:.0f}">{t}</text>')
    h = 440 / max(3, len(small) or 1)
    for i, t in enumerate(small):
        out.append(f'<text x="{W - 84:.0f}" y="{256 + (i - (len(small) - 1) / 2) * h * 1.04 + h * 0.36:.0f}" text-anchor="middle" font-family="YuKyokasho" font-size="{h:.0f}">{t}</text>')
    return ROUGH_INK + "".join(out) + "</g></g>"


CREST = {"wave": '<path d="M40 330 A216 216 0 0 1 472 330 L400 330 A144 144 0 0 0 112 330 Z M170 330 A86 86 0 0 1 342 330 Z" fill="INK"/>',
         "drop": '<path d="M256 40 C330 170 400 240 400 330 A144 144 0 0 1 112 330 C112 240 182 170 256 40 Z" fill="INK"/>',
         "bars": '<rect x="70" y="90" width="372" height="70" fill="INK"/><rect x="70" y="221" width="372" height="70" fill="INK"/><rect x="70" y="352" width="372" height="70" fill="INK"/>',
         "ring": '<circle cx="256" cy="256" r="170" fill="none" stroke="INK" stroke-width="62"/>',
         "fish": '<path d="M60 256 C140 130 300 130 380 240 L460 170 L440 256 L460 342 L380 272 C300 382 140 382 60 256 Z" fill="INK"/>'}   # invented shop marks, not family crests


def sign(name, svg, size, loc, col, parent=None, rot=(0, 0, 0), ink="#1B1512"):
    """A drawing laid on a surface: transparent except for the ink. svg: a drawing, or the name of a shop mark."""
    path = decals.png(CREST[svg].replace("INK", ink) if svg in CREST else svg, 1024)
    m = bpy.data.materials.get("ink " + path) or bpy.data.materials.new("ink " + path)
    nt, p = m.node_tree, B.principled(m)
    if not any(n.type == "TEX_IMAGE" for n in nt.nodes):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(path, check_existing=True)
        n = nt.nodes.new("ShaderNodeTexNoise")   # worn ink: thin patches let the wood show
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 9.0, 6.0
        nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
        nt.links.new(_math(nt, "MULTIPLY", t.outputs["Alpha"], _range(nt, n.outputs["Fac"], 0.25, 0.45, 0.8, 1.0)), p.inputs["Alpha"])
        p.inputs["Roughness"].default_value, p.inputs["Specular IOR Level"].default_value = 0.95, 0.05   # soot ink is matt: no sheen seen from the side
        m.surface_render_method = "DITHERED"
    w, h = size[0] * S / 2, size[1] * S / 2
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UV").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    me.materials.append(m)
    ob = B.place(bpy.data.objects.new(name, me), col, parent, [x * S for x in loc], rot)
    ob.visible_shadow = False
    return ob


# ---------- small things ----------

def stones():
    """The five photo-scanned stones, thinned to a few hundred faces and made the size of a head."""
    if "Stone 0" not in bpy.data.meshes:
        old = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(PH, "models", "namaqualand_stones_01", "namaqualand_stones_01_1k.gltf"))
        for i, ob in enumerate(sorted((o for o in set(bpy.data.objects) - old if o.type == "MESH"), key=lambda o: o.name)):
            mod = ob.modifiers.new("Thin", "DECIMATE")
            mod.ratio = 500 / len(ob.data.polygons)
            me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            c = sum((v.co for v in me.vertices), V()) / len(me.vertices)
            me.transform(Matrix.Scale(0.24 / max(ob.dimensions), 4) @ Matrix.Translation(-c))
            me.name = f"Stone {i}"
        for ob in set(bpy.data.objects) - old:
            bpy.data.objects.remove(ob)
    return [bpy.data.meshes[f"Stone {i}"] for i in range(5)]


def grasses():
    if "Grass 0" not in bpy.data.meshes:
        old = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(PH, "models", "grass_medium_01", "grass_medium_01_1k.gltf"))
        keep = [o for o in sorted(set(bpy.data.objects) - old, key=lambda o: o.name) if any(k in o.name for k in ("small", "tall", "mid_c"))]
        for i, ob in enumerate(keep):
            ob.data.name = f"Grass {i}"
            ob.data.use_fake_user = True
        for ob in set(bpy.data.objects) - old:
            bpy.data.objects.remove(ob)
    return [m for m in bpy.data.meshes if m.name.startswith("Grass ")]


def put(mesh, loc, col, parent=None, scale=1.0, rot=(0, 0, 0), name=None):
    ob = B.place(bpy.data.objects.new(name or mesh.name, mesh), col, parent, [x * S for x in loc], rot)
    ob.scale = scale if isinstance(scale, tuple) else (scale,) * 3
    return ob


def rope(name, pts, r, col, parent=None, color="#C9AE78"):
    return B.tube(name, [V(p) * S for p in pts], r * S, col, B.mat(color, 0.95), parent)


def tub(name, r, h, loc, col, parent=None, fill=None, staves=18, flare=1.12, rot=(0, 0, 0)):
    """A coopered wooden tub: separate staves, two bamboo hoops. fill: 'water' or None (you see the bottom)."""
    root = B.empty(name, col, parent, [x * S for x in loc], rot)
    bd = Boards(seed_of(name))
    for i in range(staves):
        a = 2 * math.pi * i / staves
        bd.add("pale" if i % 5 else "tan", (2 * math.pi * r * 1.06 / staves * 1.03, 0.11, h), (0, 0, 0),
               m=Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((0, -r * (1 + flare) / 2, h / 2)) @ Matrix.Rotation(math.atan2(r * (flare - 1), h), 4, "X"))
    bd.add("pale", (r * 1.9, r * 1.9, 0.08), (0, 0, 0.12))
    bd.finish(name, col, root, 0.004)
    for z in (0.22, 0.74):
        rr = r * (1 + (flare - 1) * z) + 0.08
        B.tube(f"{name} hoop {z}", [(rr * S * math.cos(k * math.pi / 8), rr * S * math.sin(k * math.pi / 8), (z * h + 0.02 * (k % 2)) * S) for k in range(16)], 0.055 * S, col, B.mat("#8C7A3E", 0.7), root, cyclic=True)
    if fill:
        rr = r * (1 + (flare - 1) * 0.82)
        B.cyl(f"{name} water", rr * S, 0.02, (0, 0, h * 0.82 * S), col, water(), root, n=32)
    return root


def water():
    if "Water" not in bpy.data.materials:
        m = bpy.data.materials.new("Water")
        nt, p = m.node_tree, B.principled(m)
        for k, v in (("Base Color", B.lin("#27424A")), ("Roughness", 0.04), ("Alpha", 0.62), ("Specular IOR Level", 0.8)):
            p.inputs[k].default_value = v
        tc, n, b = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        n.noise_dimensions = "4D"
        n.inputs["Scale"].default_value, b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 9.0, 0.35, 0.02
        n.inputs["W"].driver_add("default_value").driver.expression = "frame * 0.03"
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
        m.surface_render_method = "BLENDED"
    return bpy.data.materials["Water"]


def basket(name, r, h, loc, col, parent=None, color="#B98A4C", tall=1.1):
    """Woven for real: thin courses that pass in front of one stake and behind the next."""
    root = B.empty(name, col, parent, [x * S for x in loc])
    n, stakes = max(6, round(h / 0.1)), 20
    reeds = [B.mat(B.shade(color, k), 0.8) for k in (0.78, 1.0, 1.16, 0.9)]
    at = lambda k, q, off: ((r * (1 + (tall - 1) * k / n) + off) * S * math.cos(q), (r * (1 + (tall - 1) * k / n) + off) * S * math.sin(q), (k + 0.5) * h / n * S)
    for k in range(n):
        B.tube(f"{name} {k}", [at(k, math.pi * a / stakes, (0, 0.05, 0, -0.05)[(a + 2 * k) % 4]) for a in range(2 * stakes)], h / n * 0.5 * S, col, reeds[k % 4], root, cyclic=True).data.resolution_u = 2
    for a in range(stakes):
        q = 2 * math.pi * (a + 0.25) / stakes
        B.tube(f"{name} stake {a}", [at(-0.4, q, 0), at(n, q, 0)], 0.035 * S, col, reeds[0], root).data.resolution_u = 1
    for z in (0, n - 0.2):
        B.tube(f"{name} rim {z}", [at(z, math.pi * a / 8, 0.02) for a in range(16)], 0.085 * S, col, reeds[2], root, cyclic=True)
    B.cyl(f"{name} inside", r * 0.95 * S, h * 0.9 * S, (0, 0, h * 0.45 * S), col, B.mat("#4A331C", 0.95), root, r2=r * tall * 0.93 * S, n=24)
    return root


def bamboo(name, p, q, r, col, parent=None, color="#B7A468"):
    """A bamboo pole from p to q: a swelling and a dark line at every joint."""
    p, q = V(p), V(q)
    n = max(2, round((q - p).length / 1.15))
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", r * S, 5, True
    sp, rows = cu.splines.new("POLY"), []
    for k in range(n):
        for u, w in ((0.0, 0.94), (0.03, 1.12), (0.07, 0.98), (0.5, 0.95), (0.96, 0.98)):
            rows.append((p.lerp(q, (k + u) / n), w * (1 - 0.12 * k / n)))
    sp.points.add(len(rows) - 1)
    for a, (c, w) in zip(sp.points, rows):
        a.co, a.radius = (*(c * S), 1), w
    m = bpy.data.materials.get("Bamboo " + color)
    if not m:
        m = bpy.data.materials.new("Bamboo " + color)
        nt, b = m.node_tree, B.principled(m)
        tc, no = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 6.0, 6.0
        nt.links.new(tc.outputs["Object"], no.inputs["Vector"])
        nt.links.new(_mix(nt, B.lin(B.shade(color, 0.62)), B.lin(color), _range(nt, no.outputs["Fac"], 0.35, 0.62, 0.0, 1.0), "MIX"), b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.42
    cu.materials.append(m)
    ob = B.place(bpy.data.objects.new(name, cu), col, parent, (0, 0, 0), (0, 0, 0))
    for k in range(1, n):
        B.cyl(f"{name} joint {k}", r * 1.1 * S, 0.025 * S, p.lerp(q, k / n) * S, col, B.mat("#5E4E2A", 0.7), parent, tuple(math.degrees(a) for a in (q - p).to_track_quat("Z", "Y").to_euler()), n=12)
    return ob


def lantern(name, loc, col, parent=None, r=0.5, h=1.3, glow=1.6):
    """A paper lantern: ribbed paper over hoops, black rims, a warm light inside."""
    root = B.empty(name, col, parent, [x * S for x in loc])
    prof, n = [], 22
    for i in range(n + 1):
        u = i / n
        prof.append((r * (0.62 + 0.38 * math.sin(math.pi * u) ** 0.6) * (1.0 if i % 2 else 0.965), h * (u - 0.5)))
    bm = bmesh.new()
    vs = [bm.verts.new((x * S, 0, z * S)) for x, z in prof]
    bmesh.ops.spin(bm, geom=vs + [bm.edges.new(p) for p in zip(vs, vs[1:])], axis=(0, 0, 1), cent=(0, 0, 0), steps=32, angle=2 * math.pi)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    B.mesh_obj(f"{name} paper", bm, col, paper(glow), root, (0, 0, 0), (0, 0, 0), 0, 0)
    for z in (-h / 2, h / 2):
        B.cyl(f"{name} rim {z}", r * 0.66 * S, 0.13 * S, (0, 0, z * S), col, B.mat("#1E1713", 0.5), root, n=24)
    rope(f"{name} cord", [(0, 0, h / 2), (0, 0, h / 2 + 0.6)], 0.03, col, root, "#2A211A")
    return root


def bale(name, loc, col, parent=None, rot=(0, 0, 0)):
    """A straw rice bale, tied with rope."""
    root = B.empty(name, col, parent, [x * S for x in loc], rot)
    r = random.Random(seed_of(name))
    straw = [B.mat(c, 0.95) for c in ("#C6A662", "#B8954F", "#D3B679")]
    for k in range(26):
        a = 2 * math.pi * k / 26
        rr = 0.62 + r.uniform(-0.015, 0.015)
        B.tube(f"{name} straw {k}", [(x * S, rr * t * math.cos(a) * S, rr * t * math.sin(a) * S) for x, t in ((-1.25, 0.72), (-0.8, 1.0), (0, 1.04), (0.8, 1.0), (1.25, 0.72))], 0.085 * S, col, straw[k % 3], root).data.resolution_u = 3
    B.cyl(f"{name} core", 0.6 * S, 2.3 * S, (0, 0, 0), col, straw[1], root, rot=(0, 90, 0), n=20)
    for x in (-0.75, 0, 0.75):
        B.tube(f"{name} tie {x}", [(x * S, 0.74 * math.cos(a * math.pi / 6) * S, 0.74 * math.sin(a * math.pi / 6) * S) for a in range(12)], 0.05 * S, col, B.mat("#8E6E38", 0.95), root, cyclic=True)
    return root


# ---------- buildings ----------

def shingles(bd, w, run, rise, z0, y0, sag=0.0, m=None, step=0.85):
    """A board roof seen from the street: overlapping short boards from the eave (y0, z0) up to the ridge."""
    r, length, pitch = bd.r, math.hypot(run, rise), math.atan2(rise, run)
    n = round(length / step)
    for i in range(n):
        u = (i + 0.5) * length / n
        x = -w / 2 + r.uniform(-0.3, 0)
        while x < w / 2:
            wide = r.uniform(0.42, 0.78)
            lift = r.uniform(0, 0.035)
            bd.add("grey", (wide - 0.07, step * 2.05, 0.07), (x + wide / 2, y0 + u * math.cos(pitch), z0 + u * math.sin(pitch) + 0.06 + lift - sag * math.sin(math.pi * u / length)),
                   (math.degrees(pitch) - 2.6, 0, r.uniform(-1.2, 1.2)), 0.34, m)
            x += wide


def roof(name, w, depth, z, col, parent, seed, over=1.8, pitch=0.35):
    """Gable roof with its ridge along the street, boards held down by poles and stones."""
    bd, r = Boards(seed), random.Random(seed)
    run, rise = depth / 2 + over, (depth / 2 + over) * pitch
    a = math.degrees(math.atan(pitch))
    shingles(bd, w + 0.9, run, rise, z, -over)
    L_ = math.hypot(run, rise)
    for s in (-1, 1):   # the solid roof under the boards, front and back
        bd.add("dark", (w + 0.7, L_, 0.16), (0, depth / 2 + s * run / 2, z + rise / 2 - 0.1), (-s * a, 0, 0))
        for x in (-w / 2 - 0.42, w / 2 + 0.42):   # barge boards
            bd.add("dark", (0.14, L_ + 0.1, 0.55), (x, depth / 2 + s * run / 2, z + rise / 2 - 0.02), (-s * a, 0, 0))
    bd.add("dark", (w + 1.1, 0.9, 0.2), (0, depth / 2, z + rise + 0.2))
    bd.add("grey", (w + 1.2, 0.34, 0.22), (0, depth / 2, z + rise + 0.4))
    for k in range(int(w / 1.5) + 1):   # rafter ends under the eave
        bd.add("dark", (0.22, 1.9, 0.26), (-w / 2 + 0.2 + k * (w - 0.4) / int(w / 1.5), -over + 1.0, z + pitch * 1.0 - 0.32), (a, 0, 0))
    for k in range(4):
        u = 0.1 + 0.26 * k
        y, zz = -over + run * u, z + rise * u
        bamboo(f"{name} pole {k}", (-w / 2 - 0.3, y + r.uniform(-0.1, 0.1), zz + 0.28), (w / 2 + 0.3, y + r.uniform(-0.1, 0.1), zz + 0.28), 0.11, col, parent, "#9C9070")
        x = -w / 2 + r.uniform(0.2, 1.2)
        while x < w / 2:
            put(r.choice(stones()), (x, y + 0.3, zz + 0.5), col, parent, r.uniform(0.85, 1.35), (r.uniform(0, 360), r.uniform(0, 40), r.uniform(0, 360)))
            x += r.uniform(1.1, 2.2)
    bd.finish(f"{name} roof", col, parent, 0)
    return z + rise


def eave(bd, w, z, drop=0.95, deep=2.6, parent=None, col=None):
    """The roof over the shop front: 3 shaku deep, on brackets, no posts."""
    shingles(bd, w + 0.2, deep, drop, z - drop, -deep, step=0.8)
    bd.add("dark", (w, math.hypot(deep, drop), 0.12), (0, -deep / 2, z - drop / 2 - 0.06), (math.degrees(math.atan2(drop, deep)), 0, 0))
    for y, zz in ((-deep + 0.15, z - drop - 0.12), (-0.15, z - 0.25)):
        bd.add("dark", (w + 0.1, 0.24, 0.26), (0, y, zz))
    n = max(2, round(w / 4.2))
    for k in range(n + 1):
        x = -w / 2 + 0.3 + k * (w - 0.6) / n
        bd.add("dark", (0.22, deep, 0.26), (x, -deep / 2, z - drop - 0.22))
        bd.add("dark", (0.2, 1.5, 0.2), (x, -0.62, z - drop - 0.75), (-42, 0, 0))


def shop(name, w, x, side, col, front="open", upper="mushiko", seed=0, cloths=("#24466B",), mark="wave", goods="pots", glow=True, ends=(False, False)):
    """One townhouse. side: +1 for Kuma's side (front faces -Y), -1 for the other. Returns its root, local front at y = 0."""
    root = B.empty(name, col, None, (x * S, side * HALF * S, 0), (0, 0, 0 if side > 0 else 180))
    bd, r, deep = Boards(seed), random.Random(seed), 15.0
    two = upper is not None
    lint, top = 7.7, 11.6 if two else 9.3
    n = max(2, round(w / 5.4))
    xs = [-w / 2 + 0.28 + k * (w - 0.56) / n for k in range(n + 1)]
    for px in xs:
        bd.add("dark", (0.5, 0.5, top), (px, 0.25, top / 2))
        put(r.choice(stones()), (px, 0.2, 0.0), col, root, (2.4, 2.4, 1.2), (0, 0, r.uniform(0, 360)))
    bd.add("dark", (w, 0.42, 0.5), (0, 0.22, 0.42))
    bd.add("dark", (w, 0.46, 0.62), (0, 0.22, lint))
    bd.add("dark", (w, 0.5, 0.4), (0, 0.22, top - 0.1))
    k = 0
    xx = -w / 2   # raised shop floor
    while xx < w / 2 - 0.1:
        bd.add("pale", (0.9, 7.2, 0.14), (min(xx + 0.45, w / 2 - 0.4), 4.0, 1.2))
        xx += 0.92
    bd.add("dark", (w, 0.16, 0.9), (0, 0.5, 0.75))
    for s, shown in zip((-1, 1), ends):   # side walls; only boarded where an alley shows them
        panel(f"{name} side {s}", (0.3, deep, top), (s * (w / 2 - 0.16), deep / 2, top / 2), col, plaster("clay"), root)
        if shown:
            y = 0.5
            while y < deep:
                bd.add("dark", (0.1, 0.94, top - 0.4), (s * (w / 2 + 0.02), y + 0.5, top / 2), vary=0.25)
                bd.add("dark", (0.14, 0.18, top - 0.4), (s * (w / 2 + 0.09), y, top / 2))
                y += 1.0
            slope = (deep / 2) * 0.35
            me = B.slab(f"{name} gable {s}", [((yy) * S, zz * S) for yy, zz in ((0, 0), (deep, 0), (deep / 2, slope))], 0.2 * S, col, plaster("clay"), root, (s * (w / 2 - 0.16) * S, 0, top * S), (0, 0, 90))
            me.data.color_attributes.new("Tint", "FLOAT_COLOR", "CORNER").data.foreach_set("color", [1.0] * 4 * len(me.data.loops))
    panel(f"{name} back", (w - 0.5, 0.2, lint), (0, 7.8, lint / 2), col, plaster("clay"), root)
    bd.add("dark", (w - 0.5, 7.6, 0.2), (0, 4.0, lint + 0.3))
    if front == "open":
        for z in (2.6, 4.2, 5.7):   # shelves of stock at the back
            bd.add("pale", (w - 2, 1.0, 0.12), (0, 7.1, z))
            q = -w / 2 + 1.6
            while q < w / 2 - 1.6:
                c = r.choice({"pots": ("#6E4A36", "#8B6B4A", "#4F5B57", "#A58A64"), "cloth": ("#7B2F2A", "#2F4B6B", "#C9A552", "#5E6B45", "#B9A88C"), "tubs": ("#A9814F", "#94703F", "#B8925E")}[goods])
                s = r.uniform(0.3, 0.5)
                if goods == "cloth":
                    B.cyl(f"{name} bolt", 0.2 * S, 0.9 * S, (q * S, 7.0 * S, (z + 0.27) * S), col, B.mat(c, 0.85), root, rot=(90, 0, 0), n=16)
                    q += 0.46
                else:
                    B.cyl(f"{name} jar", s * 0.8 * S, s * 1.9 * S, (q * S, 7.0 * S, (z + 0.06 + s * 0.95) * S), col, B.mat(c, 0.5), root, r2=s * S, bevel=0.03, n=20)
                    q += r.uniform(1.0, 1.5)
        bamboo(f"{name} noren pole", (-w / 2 + 0.5, -0.4, lint - 0.42), (w / 2 - 0.5, -0.4, lint - 0.4), 0.08, col, root)
        for i, c in enumerate(cloths):
            cw = (w - 1.6) / len(cloths)
            cloth(f"{name} noren {i}", cw - 0.2, 2.5, (-w / 2 + 0.8 + cw * (i + 0.5), -0.42, lint - 0.42), col, c, root, slits=max(2, round(cw / 1.9)), mark=mark, phase=seed + i * 3)
    else:   # bays of fine lattice over paper, or of boards
        for a, b in zip(xs, xs[1:]):
            mid, bw = (a + b) / 2, b - a - 0.5
            shut = front == "shut" or (front == "mixed" and r.random() < 0.5)
            if shut:
                q = a + 0.25
                while q < b - 0.3:
                    bd.add("dark", (0.74, 0.1, lint - 1.0), (q + 0.37, 0.2, 0.7 + (lint - 1.0) / 2), vary=0.3)
                    q += 0.76
                for z in (2.0, 4.4, 6.6):
                    bd.add("dark", (bw, 0.14, 0.22), (mid, 0.1, z))
            else:
                panel(f"{name} paper {mid:.1f}", (bw, 0.06, lint - 2.4), (mid, 0.42, 2.0 + (lint - 2.4) / 2), col, paper(0.35 if glow else 0.0), root)
                bd.add("dark", (bw, 0.12, 1.4), (mid, 0.3, 1.3))
                q = a + 0.42
                while q < b - 0.3:
                    bd.add("dark", (0.1, 0.16, lint - 2.3), (q, 0.14, 2.0 + (lint - 2.4) / 2))
                    q += 0.3
                for z in (2.05, 3.9, 5.8):
                    bd.add("dark", (bw, 0.2, 0.14), (mid, 0.14, z))
    eave(bd, w, 8.9)
    if two:
        panel(f"{name} upper", (w - 0.4, 0.3, 3.0), (0, 0.4, 10.1), col, plaster("clay"), root)
        for a, b in zip(xs, xs[1:]):
            mid, bw = (a + b) / 2, (b - a) * 0.62
            panel(f"{name} dark {mid:.1f}", (bw, 0.1, 1.3), (mid, 0.24, 10.3), col, B.mat("#17110C", 1.0), root)
            if upper == "mushiko":   # thick plastered bars
                for k in range(7):
                    panel(f"{name} bar {mid:.1f} {k}", (bw / 7 * 0.5, 0.3, 1.36), (mid - bw / 2 + bw / 7 * (k + 0.5), 0.2, 10.3), col, plaster("clay"), root, bevel=0.02)
            else:
                for k in range(int(bw / 0.26)):
                    bd.add("dark", (0.1, 0.14, 1.4), (mid - bw / 2 + 0.13 + k * 0.26, 0.12, 10.3))
            bd.add("dark", (bw + 0.3, 0.34, 0.16), (mid, 0.12, 9.6))
            bd.add("dark", (bw + 0.3, 0.3, 0.14), (mid, 0.12, 11.0))
    bd.finish(name, col, root)
    roof(name, w, deep, top + 0.1, col, root, seed + 50)
    return root


def storehouse(name, x, side, col, w=13.0, deep=15.0):
    """A plastered storehouse, the one building allowed a tile roof: thick white walls, iron-hooked shutters, round tile rows."""
    root = B.empty(name, col, None, (x * S, side * (HALF + 0.6) * S, 0), (0, 0, 0 if side > 0 else 180))
    white, bd = plaster("white"), Boards(77)
    panel(f"{name} walls", (w, deep, 14), (0, deep / 2, 7), col, white, root, bevel=0.05)
    panel(f"{name} base", (w + 0.3, deep + 0.3, 1.2), (0, deep / 2, 0.6), col, B.mat("#6B655B", 0.9), root, bevel=0.03)
    for z in (12.4, 13.3):
        panel(f"{name} cornice {z}", (w + (z - 12) * 1.1, deep + (z - 12) * 1.1, 0.7), (0, deep / 2, z), col, white, root, bevel=0.06)
    panel(f"{name} window", (2.4, 0.3, 2.4), (0, -0.1, 9.2), col, B.mat("#1C1713", 0.9), root)
    for s in (-1, 1):
        panel(f"{name} shutter {s}", (2.0, 0.5, 2.8), (s * 2.5, -0.45, 9.2), col, white, root, (0, 0, s * 14), bevel=0.05)
    for s in (-1, 1):
        bd.add("dark", (1.6, 0.2, 5.6), (s * 0.85, -0.1, 3.4))
    bd.finish(name, col, root)
    tile, run, p = B.mat("#4B5058", 0.42), deep / 2 + 1.6, 0.5
    L_ = math.hypot(run, run * p)
    for s in (-1, 1):
        B.box(f"{name} tiles {s}", ((w + 2) * S, L_ * S, 0.2 * S), (0, (deep / 2 + s * run / 2) * S, (14.1 + run * p / 2) * S), col, tile, root, (-s * math.degrees(math.atan(p)), 0, 0))
    k = -w / 2 - 0.9
    while k <= w / 2 + 0.9:
        B.cyl(f"{name} tile row {k:.1f}", 0.19 * S, L_ * S, (k * S, (deep / 2 - run / 2) * S, (14.28 + run * p / 2) * S), col, tile, root, (90 + math.degrees(math.atan(p)), 0, 0), n=12)
        k += 0.72
    B.cyl(f"{name} ridge", 0.5 * S, (w + 2.4) * S, (0, deep / 2 * S, (14.4 + run * p) * S), col, tile, root, (0, 90, 0), n=20)
    return root


def gate(x, col):
    """The gate that closed the block at night: two doors folded back, a small door at the side."""
    bd, root = Boards(31), B.empty("Gate", col, None, (x * S, 0, 0), (0, 0, 90))
    for y in (-6.2, 6.2):
        bd.add("dark", (0.9, 0.9, 11), (y, 0, 5.5))
        bd.add("dark", (0.5, 2.6, 0.5), (y, 1.2, 3.2), (38, 0, 0))
    bd.add("dark", (16, 0.8, 1.0), (0, 0, 10.2))
    bd.add("dark", (14, 0.5, 0.6), (0, 0, 8.6))
    for s in (-1, 1):
        shingles(bd, 17, 2.2, 0.9, 11.2, -2.2, m=Matrix.Rotation(math.pi * (s > 0), 4, "Z"))
        for k in range(6):   # the open door, seen edge on
            bd.add("dark", (0.14, 0.86, 7.4), (s * 5.7, -1.0 - k * 0.9, 4.2), vary=0.25)
        for z in (1.4, 4.2, 7.0):
            bd.add("dark", (0.24, 5.4, 0.36), (s * 5.58, -3.2, z))
        for k in range(8):   # board fence out to the shops
            bd.add("dark", (0.9, 0.14, 6.4), (s * (7.1 + k * 0.92), 0, 3.2), vary=0.25)
    bd.add("grey", (17.2, 0.5, 0.3), (0, 0, 12.3))
    bd.finish("Gate", col, root)
    return root


def notice_board(x, y, col, text="BE KIND|TO ANIMALS", kana="生類憐み", turn=0.0):
    """The official notice stand: stone base, low fence, its own little roof."""
    root = B.empty("Notice board", col, None, (x * S, y * S, 0), (0, 0, turn))
    bd, r = Boards(12), random.Random(12)
    panel("Notice base", (9, 3.4, 0.9), (0, 0, 0.45), col, real("clay_plaster", (1.5, 1.5, 1.5), uv=False, sat=0.3, scale=0.8, weather=0.9), root, bevel=0.05)
    for k in range(22):
        a = k / 22 * 2 * (9 + 3.4)
        px, py = (a - 4.5, -1.8) if a < 9 else (4.5, a - 9 - 1.7) if a < 12.4 else (4.5 - (a - 12.4), 1.8) if a < 21.4 else (-4.5, 1.7 - (a - 21.4))
        put(r.choice(stones()), (px, py, 0.3), col, root, r.uniform(1.9, 2.8), (0, 0, r.uniform(0, 360)))
    for s in (-1, 1):
        bd.add("dark", (0.42, 0.42, 8.4), (s * 3.7, 0.3, 5.0))
        for yy in (-1.4,):
            bd.add("pale", (0.24, 0.24, 1.7), (s * 4.1, yy, 1.7))
    for z in (1.6, 2.3):
        bd.add("pale", (8.4, 0.16, 0.2), (0, -1.4, z))
    for k in range(9):
        bd.add("pale", (0.16, 0.16, 1.5), (-3.6 + k * 0.9, -1.4, 1.65))
    bd.add("dark", (7.8, 0.3, 0.34), (0, 0.3, 8.6))
    bd.add("dark", (7.8, 0.3, 0.34), (0, 0.3, 3.2))
    for s in (0, 1):
        shingles(bd, 9.4, 1.7, 0.8, 8.9, -1.7, m=Matrix.Translation((0, 0.3, 0)) @ Matrix.Rotation(math.pi * s, 4, "Z"))
    for k in range(5):   # the notice itself: five pale boards and two battens
        bd.add("pale", (6.4, 0.12, 0.86), (0, 0.0, 4.2 + k * 0.87), vary=0.06)
    for s in (-1, 1):
        bd.add("pale", (0.2, 0.2, 4.5), (s * 3.0, -0.1, 5.95))
    bd.finish("Notice", col, root)
    sign("Notice text", lettering(text, kana, aspect=1.4), (5.7, 4.0), (0, -0.115, 5.95), col, root)
    return root


# ---------- trees ----------

def _cluster(name, n, r, petal, m, leaves=0, leaf_m=None, flat=1.0, seed=1, plain=False):
    """A ball of five-petal flowers (or single leaves) used again and again on the tree. plain: leaves of two triangles, for far trees."""
    rnd, v, f, mi = random.Random(seed), [], [], []
    for k in range(n + leaves):
        d = V((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1) * flat)).normalized()
        q = d.to_track_quat("Z", "Y") @ Euler((rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), rnd.uniform(0, 6.3))).to_quaternion()
        c = V((d.x, d.y, d.z * flat)) * r * rnd.uniform(0.45, 1.0)
        leaf = k >= n
        for j in range(1 if leaf else 5):
            a = q @ Matrix.Rotation(j * 2 * math.pi / 5, 3, "Z").to_quaternion()
            w, l, up = (petal * 0.42, petal * 1.7, 0.1) if leaf else (petal * 0.46, petal, 0.35)
            b = len(v)
            if plain:
                v += [tuple(c + a @ V((x * w, y * l, 0))) for x, y in ((0, 0), (-1, 0.55), (0, 1.12), (1, 0.55))]
                f.append((b, b + 3, b + 2, b + 1))
                mi.append(1)
                continue
            edge = ((0, 0), (-0.5, 0.3), (-1, 0.68), (-0.55, 1.0), (0, 1.12 if leaf else 0.9), (0.55, 1.0), (1, 0.68), (0.5, 0.3))   # a petal has a notch, a leaf has a point
            v += [tuple(c + a @ V((x * w, y * l, l * up * (y ** 2 + 0.35 * abs(x))))) for x, y in edge]
            f += [(b, b + 4, b + 3, b + 2, b + 1), (b, b + 7, b + 6, b + 5, b + 4)]
            mi += [1 if leaf else 0] * 2
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.materials.append(m)
    if leaf_m:
        me.materials.append(leaf_m)
        me.polygons.foreach_set("material_index", mi)
    return me


def thin(name, color, through=0.55, color2=None):
    """Petals and leaves: light from behind shines through them."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    p = B.principled(m)
    info, rnd = nt.nodes.new("ShaderNodeObjectInfo"), None
    c = _mix(nt, B.lin(color), B.lin(color2 or color), info.outputs["Random"], "MIX")
    tr, mx = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(c, p.inputs["Base Color"])
    nt.links.new(c, tr.inputs["Color"])
    p.inputs["Roughness"].default_value = 0.6
    mx.inputs[0].default_value = through
    for a, b in ((p.outputs[0], mx.inputs[1]), (tr.outputs[0], mx.inputs[2]), (mx.outputs[0], out.inputs["Surface"])):
        nt.links.new(a, b)
    return m


def tree(name, loc, col, height=13.0, seed=3, kind="cherry", lean=(0, 0), spread=1.0):
    """A cherry in flower or a pine, grown branch by branch. Returns the points where flowers sit (studs)."""
    r = random.Random(seed)
    bark = real("sakura_bark", (1.0, 0.94, 0.88) if kind == "cherry" else (0.8, 0.62, 0.5), uv=False, scale=1.6, weather=0.4, tinted=False, bump=1.5)
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", S, 4, True
    tips = []

    def grow(p, d, length, rad, level):
        pts, n = [(p.copy(), rad)], 7
        for i in range(n):
            d = (d + V((r.gauss(0, 0.16), r.gauss(0, 0.16), r.gauss(0, 0.1) + (0.05 if level else 0.03)))).normalized()
            p = p + d * length / n
            rr = rad * (1 - 0.62 * (i + 1) / n)
            pts.append((p.copy(), rr))
            if level < 3 and i >= (2 if level == 0 else 1) and r.random() < (0.95 if level < 2 else 0.8):
                side = d.cross(V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)))).normalized()
                q = (d * 0.45 + side * 1.0 * spread + V((0, 0, 0.12 if kind == "cherry" else -0.05))).normalized()
                grow(p, q, length * r.uniform(0.5, 0.72), rr * 0.62, level + 1)
            if level >= 2 or (level == 1 and i > 3):
                tips.append(p.copy())
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for a, (q, w) in zip(sp.points, pts):
            a.co, a.radius = (*(q * S), 1), max(w, 0.025)
    grow(V((0, 0, -0.3)), V((lean[0], lean[1], 1)).normalized(), height * 0.62, height * 0.055, 0)
    cu.materials.append(bark)
    B.place(bpy.data.objects.new(name, cu), col, None, [x * S for x in loc], (0, 0, 0))
    if kind == "cherry":
        ms = [bpy.data.meshes.get(f"Blossom {k}") or _cluster(f"Blossom {k}", 30, 0.2, 0.034, thin("Petal", "#FBE9EA", 0.5, "#F6D3DA"), 5, thin("Bronze leaf", "#9A4B2C", 0.5, "#B5703A"), seed=k) for k in range(4)]
        big = (0.9, 1.7)
    else:
        ms = [bpy.data.meshes.get(f"Needles {k}") or _cluster(f"Needles {k}", 0, 0.3, 0.085, thin("Needle", "#3F5A32", 0.25, "#5B6E38"), 110, thin("Needle", "#3F5A32"), flat=0.45, seed=k, plain=True) for k in range(4)]
        big = (1.9, 3.0)
    for p in tips if kind == "cherry" else tips[::3]:   # pines only stand far off: fewer, bigger tufts look the same
        put(r.choice(ms), V(loc) + p + V((r.gauss(0, 0.25), r.gauss(0, 0.25), r.gauss(0, 0.2))), col, None, r.uniform(*big), (r.uniform(-20, 20), r.uniform(-20, 20), r.uniform(0, 360)), f"{name} tuft")
    return [V(loc) + p for p in tips]


# ---------- ground ----------

GX, GY = (-78, 92), (-15, 15)


def _tracks(w=4096, h=720):
    """Footprints, paw prints and cart ruts pressed into the street: one height picture (R) and one of wet earth (G)."""
    if "Tracks" in bpy.data.images:
        return bpy.data.images["Tracks"]
    r = np.random.default_rng(6)
    sx, sy = w / (GX[1] - GX[0]), h / (GY[1] - GY[0])
    hgt, wet = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    X = np.arange(w) / sx + GX[0]

    def dab(cx, cy, a, rx, ry, depth, rim=0.35, p=2):   # a dent with a pushed-up rim: oval, or for a high p a block with round corners
        R = max(rx, ry) * 1.6
        i0, i1, j0, j1 = (max(0, int((cy - R - GY[0]) * sy)), min(h, int((cy + R - GY[0]) * sy) + 1), max(0, int((cx - R - GX[0]) * sx)), min(w, int((cx + R - GX[0]) * sx) + 1))
        if i0 >= i1 or j0 >= j1:
            return
        yy, xx = np.mgrid[i0:i1, j0:j1]
        u, v = xx / sx + GX[0] - cx, yy / sy + GY[0] - cy
        d = (np.abs((u * math.cos(a) + v * math.sin(a)) / rx) ** p + np.abs((-u * math.sin(a) + v * math.cos(a)) / ry) ** p) ** (1 / p)
        hgt[i0:i1, j0:j1] += -depth * np.clip(1.15 - d, 0, 0.35) / 0.35 + depth * rim * np.exp(-((d - 1.25) / 0.16) ** 2)
    for y0, deep in ((-2.3, 1.0), (1.7, 1.0), (-4.1, 0.6), (-0.1, 0.5)):   # wheels, in pairs 4 studs apart
        path = y0 + 0.5 * np.sin(X * 0.07 + y0) + 0.16 * np.sin(X * 0.4)
        yy = (np.arange(h) / sy + GY[0])[:, None]
        d = np.abs(yy - path[None, :])
        fade = 0.65 + 0.35 * np.sin(X * 0.9 + y0 * 3) * np.sin(X * 0.23)
        hgt += (-0.8 * deep * np.clip(1 - d / 0.17, 0, 1) ** 0.6 + 0.35 * deep * np.exp(-((d - 0.27) / 0.08) ** 2)) * fade[None, :]
    for k in range(62):   # people walking up and down
        x, y, a = r.uniform(*GX), r.uniform(-10.5, 10.5), r.choice([0, math.pi]) + r.normal(0, 0.15)
        geta, deep = r.random() < 0.35, r.uniform(0.35, 0.9)
        for s in range(r.integers(8, 22)):
            a += r.normal(0, 0.05)
            x, y = x + 1.75 * math.cos(a), y + 1.75 * math.sin(a)
            px, py = x - math.sin(a) * 0.5 * (-1) ** s, y + math.cos(a) * 0.5 * (-1) ** s
            if geta:   # two bars of a wooden clog
                for q in (-0.2, 0.22):
                    dab(px + q * math.cos(a), py + q * math.sin(a), a, 0.07, 0.36, deep * 0.8, p=5)
            else:
                dab(px, py, a, 0.42, 0.36, deep * 0.5, p=5)   # people here have square feet
    for k in range(16):   # dogs
        x, y, a = r.uniform(*GX), r.uniform(-9, 9), r.uniform(0, 6.28)
        for s in range(r.integers(14, 34)):
            a += r.normal(0, 0.09)
            x, y = x + 0.75 * math.cos(a), y + 0.75 * math.sin(a)
            px, py = x - math.sin(a) * 0.2 * (-1) ** s, y + math.cos(a) * 0.2 * (-1) ** s
            dab(px, py, a, 0.1, 0.12, 0.8, 0.15)
            for t in (-0.5, -0.17, 0.17, 0.5):
                dab(px + 0.19 * math.cos(a + t * 1.4), py + 0.19 * math.sin(a + t * 1.4), a, 0.05, 0.04, 0.7, 0)
    for cx, cy, R in ((4.5, 7.6, 2.2), (8.5, 8.4, 1.6), (1.0, 5.6, 1.0), (-20, -8, 2.0), (-33, 6, 2.4), (22, -7, 1.8), (-9, 7.8, 1.2)):   # water thrown out by the fish stall and others
        yy, xx = np.mgrid[0:h, 0:w]
        u, v = xx / sx + GX[0] - cx, yy / sy + GY[0] - cy
        th = np.arctan2(v, u)
        rad = R * (1 + 0.22 * np.sin(3 * th + cx) + 0.12 * np.sin(7 * th + cy) + 0.06 * np.sin(13 * th))
        wet = np.maximum(wet, np.clip(1.5 - np.hypot(u, v) / rad, 0, 1))
    im = bpy.data.images.new("Tracks", w, h, float_buffer=True, is_data=True)
    px = np.ones((h, w, 4), np.float32)
    px[..., 0], px[..., 1], px[..., 2] = 0.5 + hgt * 0.25, wet, 0
    im.pixels.foreach_set(px.ravel())
    im.pack()
    return im


def ground(col):
    nx, ny = 520, 130
    xs, ys = np.linspace(*GX, nx), np.linspace(*GY, ny)
    X, Y = np.meshgrid(xs, ys)
    edge = np.clip((np.abs(Y) - 9.5) / 4, 0, 1)
    Z = 0.02 * np.sin(X * 0.5) * np.sin(Y * 0.6 + 1) + 0.012 * np.sin(X * 1.7 + Y) + 0.16 * edge ** 2 - 0.02   # flat where people walk, rising to the shops
    me = bpy.data.meshes.new("Street")
    me.from_pydata((np.stack([X, Y, Z], -1).reshape(-1, 3) * S).tolist(), [], [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)])
    uv = me.uv_layers.new(name="UV")
    li = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", li)
    uv.data.foreach_set("uv", np.stack([(X.ravel()[li] - GX[0]) / (GX[1] - GX[0]), (Y.ravel()[li] - GY[0]) / (GY[1] - GY[0])], -1).ravel())
    me.shade_smooth()
    m = real("dirt_floor", (0.74, 0.76, 0.74), uv=False, scale=0.42, sat=0.62, weather=0.0, tinted=False, bump=1.0)
    m.name = "Street earth"
    nt, p = m.node_tree, B.principled(m)
    t, tc = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeTexCoord")
    t.image, t.interpolation = _tracks(), "Cubic"
    nt.links.new(tc.outputs["UV"], t.inputs["Vector"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(t.outputs["Color"], sep.inputs[0])
    n, big = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    for k, sc in ((n, 7.0), (big, 0.5)):
        k.inputs["Scale"].default_value, k.inputs["Detail"].default_value = sc, 6.0
        nt.links.new(tc.outputs["Object"], k.inputs["Vector"])
    c = p.inputs["Base Color"].links[0].from_socket
    c = _mix(nt, c, B.lin("#B8A48C"), _range(nt, big.outputs["Fac"], 0.35, 0.7, 0.0, 0.55), "MULTIPLY")   # darker, damper patches
    c = _mix(nt, c, (0.42, 0.36, 0.31, 1), _range(nt, sep.outputs[0], 0.48, 0.2, 0.0, 0.4))                # pressed earth is darker
    damp = _math(nt, "ADD", sep.outputs[1], _range(nt, n.outputs["Fac"], 0.3, 0.7, -0.14, 0.14))
    c = _mix(nt, c, (0.36, 0.3, 0.26, 1), _range(nt, damp, 0.1, 0.5, 0.0, 1.0))
    nt.links.new(c, p.inputs["Base Color"])
    rough = p.inputs["Roughness"].links[0].from_socket
    pool = _range(nt, damp, 0.72, 0.86, 0.0, 1.0)
    mr = nt.nodes.new("ShaderNodeMix")
    nt.links.new(pool, mr.inputs[0])
    nt.links.new(rough, mr.inputs[2])
    mr.inputs[3].default_value = 0.03
    nt.links.new(mr.outputs[0], p.inputs["Roughness"])
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Distance"].default_value = 0.055
    nt.links.new(_math(nt, "SUBTRACT", 0.95, pool), b.inputs["Strength"])   # still water is flat
    nt.links.new(sep.outputs[0], b.inputs["Height"])
    nm = next(x for x in nt.nodes if x.type == "NORMAL_MAP")
    nt.links.new(_math(nt, "SUBTRACT", 1.0, pool), nm.inputs["Strength"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    me.materials.append(m)
    B.place(bpy.data.objects.new("Street", me), col, None, (0, 0, 0), (0, 0, 0))
    panel("Earth beyond", (700, 700, 0.2), (-100, 0, -0.16), col, real("dirt_floor", (0.6, 0.56, 0.5), uv=False, scale=0.42, sat=0.6, weather=0.0, tinted=False), bevel=0)
    r = random.Random(9)
    for k in range(170):   # pebbles gather along the rain line under the eaves
        y = r.choice((-1, 1)) * r.gauss(11.4, 0.5) if k < 120 else r.uniform(-9, 9)
        put(r.choice(stones()), (r.uniform(-60, 44), y, 0.03), col, None, r.uniform(0.15, 0.5) if k < 120 else r.uniform(0.08, 0.2), (0, 0, r.uniform(0, 360)), "Pebble")
    for k in range(110):
        put(r.choice(grasses()), (r.uniform(-60, 44), r.choice((-1, 1)) * r.uniform(13.3, 13.95), 0.08), col, None, r.uniform(1.6, 3.4), (0, 0, r.uniform(0, 360)), "Weed")


# ---------- air ----------

def mist(col, density=0.0075):
    """Fine haze that shows the sun's shafts. It thins out with height and stops far outside the street, so no edge of it is ever seen."""
    ob = L.haze(col, (170, 110, 30), (0, 0, 14.8), density, "#FFE9CC")
    nt = ob.active_material.node_tree
    vs = next(n for n in nt.nodes if n.type == "VOLUME_SCATTER")
    vs.inputs["Anisotropy"].default_value = 0.62
    geo, sep = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    nt.links.new(_math(nt, "MULTIPLY", density, _math(nt, "EXPONENT", _math(nt, "MULTIPLY", sep.outputs["Z"], -0.3))), vs.inputs["Density"])
    return ob


def steam(name, loc, col, size=(2.2, 2.2, 6.0), density=2.2):
    """Steam off a pot: a soft rising column of thin cloud, moved by the frame number."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    ob = B.mesh_obj(name, bm, col, bpy.data.materials.new(name), None, [x * S for x in (V(loc) + V((0, 0, size[2] / 2)))], (0, 0, 0), 0, 0)
    ob.scale = [x * S for x in size]
    nt = ob.active_material.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = next(iter(nt.nodes))
    tc, sep, mp, no = (nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "Mapping", "TexNoise"))
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (1.1, 1.1, 1.6)
    mp.inputs["Location"].driver_add("default_value", 2).driver.expression = "-frame * 0.016"
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = 2.6, 4.0, 0.6
    nt.links.new(mp.outputs["Vector"], no.inputs["Vector"])
    x, y, z = sep.outputs
    h = _math(nt, "ADD", z, 0.5)                                                                       # 0 at the pot, 1 at the top
    lean = _math(nt, "SUBTRACT", x, _math(nt, "MULTIPLY", _math(nt, "POWER", h, 1.6), 0.26))           # the wind takes it down the street
    rad = _math(nt, "SQRT", _math(nt, "ADD", _math(nt, "MULTIPLY", lean, lean), _math(nt, "MULTIPLY", y, y)))
    body = _math(nt, "SUBTRACT", 1.0, _math(nt, "DIVIDE", rad, _math(nt, "ADD", 0.1, _math(nt, "MULTIPLY", h, 0.2))))
    d = _math(nt, "MULTIPLY", _math(nt, "MAXIMUM", body, 0.0), _range(nt, no.outputs["Fac"], 0.42, 0.68, 0.0, density))
    d = _math(nt, "MULTIPLY", d, _math(nt, "MULTIPLY", _range(nt, h, 0.0, 0.08, 0.0, 1.0), _range(nt, h, 0.35, 1.0, 1.0, 0.0)))
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Color"].default_value, vs.inputs["Anisotropy"].default_value = (1, 0.98, 0.95, 1), 0.5
    nt.links.new(d, vs.inputs["Density"])
    nt.links.new(vs.outputs["Volume"], out.inputs["Volume"])
    ob.display_type = "WIRE"
    return ob


def petals(col, frames, fps, movers=(), n=230, box=((-34, 30), (-11, 12), 11.0), seed=5, near=None, keep_clear=None):
    """Falling petals that the wind carries and that people stir up.

    movers: functions t -> position (studs) of a body; petals within 2.2 studs are pushed along and up.
    near: (position, count) puts some petals just in front of a camera. keep_clear: function (frame, position) -> True
    where a petal must not be seen (a face, the captions); a petal that would cross such a place is left out.
    Returns how many were left out."""
    rng, dt = np.random.default_rng(seed), 1 / fps
    me = [_cluster(f"Loose petal {k}", 0, 0.001, 0.028, thin("Petal", "#FBE9EA", 0.5, "#F6D3DA"), 1, thin("Loose", "#FFE4E8", 0.55, "#F7C6D2"), seed=40 + k) for k in range(3)]
    lo, hi = np.array([box[0][0], box[1][0], 0.0]), np.array([box[0][1], box[1][1], box[2]])
    p = rng.uniform(lo, hi, (n, 3))
    if near:
        c, k = near
        p[:k] = np.array(c) + rng.uniform((-5, -2.2, -2.5), (-2, 2.2, 3.0), (k, 3))
    ph, spin, v = rng.uniform(0, 6.28, (n, 3)), rng.uniform(2, 6, (n, 3)), np.zeros((n, 3))
    last = [np.array(m((frames[0] - 1) / fps)) for m in movers]
    pos, rot = [], []
    for f in frames:
        t = (f - 1) * dt
        gust = 1.0 + 0.6 * math.sin(t * 0.9) + 0.3 * math.sin(t * 2.3 + 1)
        want = np.stack([1.5 * gust + 0.7 * np.sin(t * 2 + ph[:, 0]), 0.35 * np.sin(t * 1.3 + ph[:, 1]) + 0.25, -1.15 + 0.7 * np.sin(t * spin[:, 0] * 0.6 + ph[:, 2])], -1)
        v += (want - v) * 2.5 * dt
        for i, m in enumerate(movers):
            q = np.array(m(t))
            u = (q - last[i]) / dt
            last[i] = q
            d = p - q
            near_ = np.exp(-(np.linalg.norm(d * (1, 1, 0.8), axis=1) / 2.0) ** 2)[:, None]
            speed = np.linalg.norm(u)
            v += near_ * (u * 0.12 + np.array([0, 0, 0.22 * speed]) + d * 0.05 * speed) * dt * 14
        p = p + v * dt
        down = p[:, 2] < 0.04   # on the ground it lies still until somebody runs by
        p[down, 2] = 0.04
        v[down] *= 0.0 if not len(movers) else 0.6
        pos.append(p.copy())
        rot.append(np.where(down[:, None], rot[-1] if rot else ph, ph + spin * t))
    out = 0
    for k in range(n):
        path = [V(q[k]) for q in pos]
        if keep_clear and any(keep_clear(f, q) for f, q in zip(frames, path)):
            out += 1
            continue
        ob = put(me[k % 3], path[0], col, None, float(rng.uniform(0.9, 1.5)), name="Petal")
        ob.rotation_mode = "XYZ"
        from act import _curves
        _curves(ob, "location", [q * S for q in path], frames)
        _curves(ob, "rotation_euler", [tuple(q[k]) for q in rot], frames)
    r = random.Random(seed)
    for k in range(420):   # petals already fallen, thickest under the tree
        x, y = (r.gauss(-12, 8), r.gauss(-7, 3.5)) if k < 260 else (r.uniform(-40, 34), r.uniform(-11.5, 11.5))
        put(me[k % 3], (x, max(-12, min(12, y)), 0.05), col, None, r.uniform(0.8, 1.3), (r.uniform(-12, 12) - 8, r.uniform(-12, 12), r.uniform(0, 360)), "Fallen petal")
    return out


def motes(col, n=260, seed=2, x_range=(-24, 6)):
    """Dust that only shows inside the sunlit half of the street. x_range ends behind the actors, so no speck crosses a face."""
    r = random.Random(seed)
    me = bpy.data.meshes.new("Mote")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0036)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(L.emissive("Mote", "#FFE2B0", 2.6))
    for k in range(n):
        ob = put(me, (0, 0, 0), col, None, r.uniform(0.5, 1.5), name="Mote")
        ob.visible_shadow = False
        x, y, z, a, b = r.uniform(*x_range), r.uniform(-4, 11), r.uniform(0.5, 8), r.uniform(0, 6.3), r.uniform(0.5, 1.4)
        for i, (c, amp) in enumerate(((x, 0.7), (y, 0.5), (z, 0.4))):
            ob.driver_add("location", i).driver.expression = f"{S}*({c:.3f}+{amp}*sin(frame*{0.02 * b:.4f}+{a + i * 2:.2f}){'+frame*0.012' if i == 0 else ''})"


def shafts(col, eye=(22.9, 5.0, 2.6)):
    """Sunlight falling through the cherry branches: soft ribbons along the sun's direction, turned to the camera at eye."""
    m = bpy.data.materials.new("Sun shaft")
    m.surface_render_method = "BLENDED"
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    nt.nodes.remove(B.principled(m))
    tc, sep, info = (nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "ObjectInfo"))
    nt.links.new(tc.outputs["UV"], sep.inputs[0])
    across, along = (_math(nt, "SINE", _math(nt, "MULTIPLY", sep.outputs[k], math.pi)) for k in (0, 1))
    em, clear, add = (nt.nodes.new("ShaderNode" + k) for k in ("Emission", "BsdfTransparent", "AddShader"))
    em.inputs["Color"].default_value = B.lin("#FFD29A")
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "POWER", across, 2.0), _math(nt, "MULTIPLY", along, _range(nt, info.outputs["Random"], 0, 1, 0.3, 0.55))), em.inputs["Strength"])
    for a, b in ((em.outputs[0], add.inputs[0]), (clear.outputs[0], add.inputs[1]), (add.outputs[0], out.inputs["Surface"])):
        nt.links.new(a, b)
    for i, (x, y, w) in enumerate(((15.5, -6.5, 0.9), (13, -3.4, 0.5), (10.5, -5.6, 1.3), (6.5, -1.6, 0.6), (4, -4.4, 1.0), (0, -0.6, 0.7), (-3, -3.6, 1.5))):
        g = V((x, y, -0.4))
        side = TO_SUN.cross(V(eye) - g).normalized() * w
        top = g + TO_SUN * 36
        me = bpy.data.meshes.new(f"Shaft {i}")
        me.from_pydata([tuple(q * S) for q in (g - side, g + side, top + side * 0.8, top - side * 0.8)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name="UV")
        for k, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[k].uv = c
        me.materials.append(m)
        ob = bpy.data.objects.new(f"Shaft {i}", me)
        ob.visible_shadow = False
        col.objects.link(ob)


# ---------- the whole street ----------

def light(col):
    """Low gold sun down the street, a cloudy gold sky, cool shade."""
    sun = L.sun(col, SUN_EL, -(90 - SUN_AZ), 13.0)
    sun.data.color, sun.data.angle = B.lin("#FFC274")[:3], math.radians(0.9)
    w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out, bg, env, mp, tc, seen, gam, lp, mix = (nt.nodes.new("ShaderNode" + k) for k in ("OutputWorld", "Background", "TexEnvironment", "Mapping", "TexCoord", "Background", "Gamma", "LightPath", "MixShader"))
    env.image = L._img(os.path.join(PH, "hdri", "kloppenheim_06_puresky_4k.hdr"), "Linear Rec.709")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(139.75 - (180 + SUN_AZ)))   # the photo's sun stands at 139.75 degrees
    gam.inputs["Gamma"].default_value = 1.35   # the sky the camera sees has deeper blue and crisper clouds than the sky that lights the street
    for a, b in ((tc.outputs["Generated"], mp.inputs["Vector"]), (mp.outputs["Vector"], env.inputs["Vector"]), (env.outputs["Color"], bg.inputs["Color"]), (env.outputs["Color"], gam.inputs["Color"]),
                 (gam.outputs["Color"], seen.inputs["Color"]), (lp.outputs["Is Camera Ray"], mix.inputs[0]), (bg.outputs[0], mix.inputs[1]), (seen.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs["Surface"])):
        nt.links.new(a, b)
    bg.inputs["Strength"].default_value, seen.inputs["Strength"].default_value = 0.75, 0.95
    bpy.context.scene.world = w
    return sun


def fish_stall(col):
    """Kuma's pitch in front of the middle shop on the +Y side. Returns the sign's root, so its words can change."""
    bd, r = Boards(5), random.Random(5)
    x0, y0 = 5.0, 9.2
    for k in range(4):   # trestle table
        bd.add("pale", (7.6, 0.74, 0.16), (x0, y0 - 1.15 + k * 0.76, 2.35))
    for s in (-1, 1):
        for t in (-1, 1):
            bd.add("dark", (0.26, 0.26, 2.3), (x0 + s * 3.2, y0 + t * 1.0, 1.15), (t * 5, 0, 0))
        bd.add("dark", (0.2, 2.2, 0.2), (x0 + s * 3.2, y0, 0.8))
    bd.add("dark", (6.4, 0.2, 0.22), (x0, y0, 0.8))
    for s in (-1, 1):   # two bamboo-thin posts and a pole for the reed shade
        bamboo(f"Stall post {s}", (x0 + s * 4.0, y0 - 1.9, 0), (x0 + s * 4.0, y0 - 1.9, 7.1), 0.16, col)
    bamboo("Stall pole", (x0 - 4.6, y0 - 1.85, 7.0), (x0 + 4.6, y0 - 1.85, 7.05), 0.13, col)
    for y in (y0 - 0.7, y0 + 0.5):
        bamboo(f"Shade pole {y}", (x0 - 4.4, y, 7.16 + (y - y0 + 1.9) * 0.19), (x0 + 4.4, y, 7.18 + (y - y0 + 1.9) * 0.19), 0.08, col)
    for k in range(64):   # reed shade from the pole back to the eave
        bd.add("tan", (0.1, 2.9, 0.05), (x0 - 4.3 + k * 0.137, y0 - 0.5, 7.3 + r.uniform(0, 0.03)), (11, 0, r.uniform(-0.6, 0.6)), 0.3)
    bd.finish("Stall", col, None)
    for i, (x, y, rr, z) in enumerate(((x0 - 2.5, y0, 1.15, 2.43), (x0 + 0.1, y0 + 0.1, 1.1, 2.43), (x0 - 4.9, y0 - 1.2, 1.5, 0.05), (x0 + 6.2, y0 - 0.6, 1.3, 0.05))):
        tub(f"Fish tub {i}", rr, 0.8 if i < 2 else 1.5, (x, y, z), col, None, "water")
    basket("Stall basket", 0.85, 1.0, (x0 + 2.5, y0 + 0.1, 2.43), col)
    root = B.empty("Stall sign", col, None, (x0 * S, (y0 - 2.1) * S, 5.85 * S))
    sb = Boards(8)
    for k in range(3):
        sb.add("pale", (5.4, 0.14, 0.64), (0, 0, -0.65 + k * 0.65), vary=0.05)
    for s in (-1, 1):
        sb.add("dark", (0.2, 0.22, 2.1), (s * 2.6, -0.02, 0))
        rope(f"Sign cord {s}", [(s * 2.1, 0, 0.9), (s * 2.1, 0.1, 1.25)], 0.04, col, root)
    sb.finish("Stall sign", col, root)
    sign("Stall sign words", lettering("LIVE FISH", "活魚", aspect=2.6), (4.9, 1.88), (0, -0.115, 0), col, root)
    return root


def street(col):
    """Everything that stands still. Returns the anchors a shot needs."""
    ground(col)
    # Kuma's side, from the gate to behind the camera
    shop("Cooper", 16, -45, 1, col, "open", "lattice", 1, ("#6B3A2A", "#6B3A2A"), "ring", "tubs", ends=(True, False))
    shop("Lattice house", 14, -30, 1, col, "lattice", "mushiko", 2)
    shop("Cloth shop", 18, -14, 1, col, "open", None, 3, ("#233F63", "#233F63", "#233F63"), "bars", "cloth", ends=(False, True))
    shop("Fish shop", 17, 5, 1, col, "open", "mushiko", 4, ("#2C5A63", "#2C5A63"), "fish", "pots", ends=(True, True))
    shop("Potter", 16, 24.7, 1, col, "open", "lattice", 5, ("#8A5A2C",), "drop", "pots", ends=(True, False))
    shop("Shuttered house", 15, 40.3, 1, col, "shut", None, 6)
    # the other side; its gap lets the sun through
    shop("Noodle shop", 16, -46, -1, col, "open", None, 11, ("#7A2E22",), "wave", "pots")
    storehouse("Storehouse", -31, -1, col)
    shop("Paper shop", 14, -2, -1, col, "lattice", "mushiko", 12, ends=(False, True))
    shop("Dyer", 17, 13.6, -1, col, "open", "lattice", 13, ("#2B4A78", "#C9A552", "#7B2F2A"), "ring", "cloth")
    shop("Last shop", 16, 30.2, -1, col, "mixed", None, 14)
    gate(-57, col)
    for i, (x, side, w) in enumerate(((-68, 1, 16), (-68, -1, 16), (-85, 1, 17), (-85, -1, 17))):   # the next block, past the gate
        shop(f"Far {i}", w, x, side, col, "shut" if i % 2 else "lattice", "lattice" if i != 1 else None, 60 + i, glow=False)
    for i, (x, side, w, kind, up) in enumerate(((56, 1, 16, "lattice", "lattice"), (72.5, 1, 16, "shut", None), (47, -1, 16, "open", "mushiko"), (63.5, -1, 16, "lattice", None), (80, -1, 16, "shut", "lattice"))):   # the other way
        shop(f"East {i}", w, x, side, col, kind, up, 80 + i, ("#3B5A44", "#3B5A44"), "drop")
    end = shop("Street end", 22, 0, 1, col, "open", "mushiko", 90, ("#7A2E22", "#7A2E22", "#7A2E22"), "ring", "cloth")   # a cross street closes the view
    end.location, end.rotation_euler = (100 * S, 0, 0), (0, 0, math.radians(-90))
    for i, (x, y, h) in enumerate(((112, 14, 24), (108, -16, 20), (93, 30, 22), (90, -33, 23), (118, -2, 26))):
        tree(f"East pine {i}", (x, y, 0), col, h, 30 + i, "pine")
    fish_stall(col)
    notice_board(-19, -9.6, col, turn=180 - 24)
    yard = Boards(98)
    blossom = tree("Cherry", (-12.5, -13.5, 0), col, 17, 8, lean=(0.06, 0.3), spread=1.05)
    blossom += tree("Alley cherry", (15.1, 15.2, 0), col, 16, 17, lean=(-0.02, -0.5), spread=0.9)
    tree("Pine 1", (-62, 16, 0), col, 19, 21, "pine")
    tree("Pine 2", (-74, -17, 0), col, 23, 22, "pine")
    tree("Pine 3", (-7, 33, 0), col, 21, 23, "pine")
    for k in range(17):   # a fence closes the gap behind the tree
        yard.add("dark", (0.94, 0.14, 6.2), (-24.2 + k * 0.95, -19.5, 3.1), vary=0.3)
    for z in (1.5, 5.0):
        yard.add("dark", (16, 0.2, 0.3), (-16.6, -19.35, z))
    yard.finish("Fence", col, None)
    # daily life
    r, bd = random.Random(3), Boards(99)
    for i, (x, y, z) in enumerate(((-22.6, 11.9, 0), (-21.4, 11.9, 0), (-20.2, 11.9, 0), (-22, 11.9, 1.0), (-20.8, 11.9, 1.0), (-21.4, 11.9, 2.0))):   # fire buckets
        tub(f"Fire bucket {i}", 0.5, 0.95, (x, y, z), col, staves=12)
    tub("Rain barrel", 1.25, 2.7, (-24.6, 11.6, 0.05), col, None, "water", staves=20, flare=1.06)
    for k, (x, head) in enumerate(((-26.6, "rake"), (-27.1, "hook"))):   # rake and fire hook leaning on the wall
        bamboo(f"Long {head}", (x, 12.0, 0.05), (x, 13.2, 8.1), 0.085, col)
        if head == "rake":
            for j in range(5):
                bd.add("tan", (0.08, 0.6, 0.08), (x - 0.4 + j * 0.2, 13.0, 8.0), (30, 0, 0))
        else:
            B.tube("Hook", [(x * S, 13.2 * S, 8.0 * S), (x * S, 13.2 * S, 8.5 * S), (x * S, 12.6 * S, 8.4 * S)], 0.05 * S, col, B.mat("#2B2A2A", 0.45, 0.8))
    for i, (x, y, z, a) in enumerate(((18.6, 11.4, 0.7, 4), (18.5, 9.8, 0.7, -3), (18.6, 10.6, 1.85, 2), (27.5, -11.6, 0.7, 3), (27.4, -10.1, 0.7, -5))):
        bale(f"Bale {i}", (x, y, z), col, rot=(0, 0, a))
    for i, (x, y, rr, h, z) in enumerate(((10.6, 11.6, 0.8, 1.2, 0.05), (10.7, 11.5, 0.75, 1.1, 1.0), (26.2, 11.7, 1.0, 1.0, 0.05), (-3.2, 11.8, 0.9, 1.3, 0.05), (6.3, -11.6, 1.0, 1.3, 0.05), (7.9, -11.9, 0.7, 1.0, 0.05))):
        basket(f"Basket {i}", rr, h, (x, y, z), col, color=r.choice(("#B98A4C", "#A87B40", "#C69C60")))
    for i, (x, y) in enumerate(((20.4, 11.9), (21.5, 11.6), (22.9, 12.0), (21.1, 10.7), (23.9, 11.3))):   # the potter's jars
        h = r.uniform(1.0, 1.9)
        B.cyl(f"Jar {i}", h * 0.34 * S, h * S, (x * S, y * S, h / 2 * S + 0.02), col, B.mat(r.choice(("#6A4632", "#7F5A3E", "#4B4A44")), 0.35), r2=h * 0.46 * S, bevel=0.05)
    # noodle pot and its steam, far enough down the street to glow against the sun
    tub("Stove", 1.2, 2.0, (-40, -10.8, 0.05), col, staves=16, flare=1.0)
    B.cyl("Pot", 1.05 * S, 0.9 * S, (-40 * S, -10.8 * S, 2.4 * S), col, B.mat("#23211F", 0.4, 0.6), bevel=0.04)
    steam("Steam far", (-40, -10.8, 2.8), col, (3.4, 3.0, 8.5), 2.4)
    tub("Stove 2", 0.9, 1.7, (12.2, 8.8, 0.05), col, staves=14, flare=1.0)
    B.cyl("Pot 2", 0.8 * S, 0.7 * S, (12.2 * S, 8.8 * S, 1.95 * S), col, B.mat("#23211F", 0.4, 0.6), bevel=0.04)
    steam("Steam near", (12.2, 8.8, 2.25), col, (2.4, 2.4, 6.0), 2.6)
    # handcart by the notice board
    for k in range(5):
        bd.add("pale", (6.5, 0.6, 0.14), (-5.5, -10.6 + k * 0.62, 2.0), vary=0.2)
    for s in (-1, 1):
        bd.add("dark", (10.5, 0.24, 0.26), (-4.0, -9.35 + s * 1.5, 1.85), (0, 5.0, 0))
        c = V((-5.8, -9.35 + s * 2.0, 1.5))
        B.tube(f"Wheel {s}", [(c + V((1.5 * math.cos(a * math.pi / 8), 0, 1.5 * math.sin(a * math.pi / 8)))) * S for a in range(16)], 0.16 * S, col, B.mat("#5A3E28", 0.8), cyclic=True)
        for k in range(6):
            bd.add("dark", (0.16, 0.14, 2.9), tuple(c), (0, 30 * k, 0))
        B.cyl(f"Hub {s}", 0.3 * S, 0.5 * S, c * S, col, B.mat("#4A3220", 0.8), rot=(90, 0, 0), n=20)
    for i in range(2):
        bale(f"Cart bale {i}", (-6.6 + i * 2.6, -9.4, 2.75), col, rot=(0, 0, 90 + 4 * i))
    # washing on a pole across the gap, and lanterns
    bamboo("Washing pole", (-6.4, 12.2, 8.5), (-1.6, 12.2, 8.45), 0.08, col)
    for i, (x, c, w, h) in enumerate(((-4.1, "#E9DFC8", 1.6, 3.4),)):
        cloth(f"Washing {i}", w, h, (x, 12.2, 8.4), col, c, sway=0.2, phase=i * 2.0)
    bd.finish("Yard", col, None)
    for i, (x, y, z, g) in enumerate(((-6.0, 11.0, 6.9, 1.8), (12.6, 11.0, 6.9, 1.8), (31.5, 11.0, 6.9, 1.6), (-37.4, 11.0, 6.9, 1.8), (5.2, -11.0, 6.9, 1.8), (-39, -11.0, 6.9, 2.0))):
        lantern(f"Lantern {i}", (x, y, z), col, glow=g * 0.28)
    for i, (x, y) in enumerate(((5, 17.5), (21.6, 17.5), (-14, 17.5), (13.6, -17.5))):   # a lamp deep inside each open shop
        L.practical(col, (x * S, y * S, 5.2 * S), "#FF9D4A", 26, 0.2).data.use_shadow = False   # a shadow nobody sees costs a second a frame
    motes(col)
    shafts(col)
    mist(col)
    light(col)
    return {"blossom": blossom}
