"""The building kit: photo materials, boards, cloth, signs, small objects, roofs, trees, air and light. No place in it: places.py builds those.

Studs, like act.py. Every board is its own block of wood and shows one real board from the photo texture, so seams, nails and knots are real.
Every part can be seen in use in examples/dog-shogun/edo.py of the skill.
"""
import bpy, bmesh, math, os, random, zlib
import numpy as np
from mathutils import Euler, Matrix, Vector
import blocky as B, decals, look as L

S, V = B.STUD, Vector
PH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "polyhaven")
PLAIN = dict(weather=0.3, tinted=True)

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
        out.append(f'<text x="{main / 2 + 8:.0f}" y="{y:.0f}" data-fit="{main - 16:.0f}" text-anchor="middle" font-family="Marker Felt, Segoe Print, Comic Sans MS, cursive" font-size="{size:.0f}">{t}</text>')
    h = 440 / max(3, len(small) or 1)
    for i, t in enumerate(small):
        out.append(f'<text x="{W - 84:.0f}" y="{256 + (i - (len(small) - 1) / 2) * h * 1.04 + h * 0.36:.0f}" text-anchor="middle" font-family="YuKyokasho, Yu Mincho, Yu Gothic, Noto Serif CJK JP, Noto Sans CJK JP, serif" font-size="{h:.0f}">{t}</text>')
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

# ---------- roofs and trees ----------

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


def roof(name, w, depth, z, col, parent, seed, over=1.8, pitch=0.35, weights=True):
    """Gable roof with its ridge along the street. weights: the boards are held down by poles and stones, as in old Japan."""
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
    for k in range(4 if weights else 0):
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


# ---------- placing and melting ----------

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
        ob = put(me, loc, col, None, scale, (0, 0, turn))
        ob.visible_shadow = shadow


def make_fish(name, color, col):
    root = B.empty(name, col)
    m, belly = B.mat(color, 0.25, extra={"Coat Weight": 0.6}), B.mat("#EFE9DC", 0.3)
    B.ball(f"{name} body", (1.0 * S, 0.24 * S, 0.42 * S), (0, 0, 0), col, m, root)
    B.ball(f"{name} belly", (0.84 * S, 0.25 * S, 0.28 * S), (0.02 * S, 0, -0.07 * S), col, belly, root)
    B.slab(f"{name} tail", [(-0.4 * S, 0), (-0.72 * S, 0.24 * S), (-0.64 * S, 0), (-0.72 * S, -0.24 * S)], 0.06 * S, col, m, root)
    B.slab(f"{name} fin", [(0.18 * S, 0.17 * S), (-0.05 * S, 0.36 * S), (-0.25 * S, 0.14 * S)], 0.05 * S, col, m, root)
    for sy in (-1, 1):
        B.ball(f"{name} eye {sy}", (0.11 * S, 0.04 * S, 0.11 * S), (0.33 * S, sy * 0.085 * S, 0.05 * S), col, B.mat("#FFFFFF", 0.2), root)
        B.ball(f"{name} pupil {sy}", (0.06 * S, 0.03 * S, 0.06 * S), (0.335 * S, sy * 0.1 * S, 0.05 * S), col, B.mat("#111111", 0.2), root)
    return root

# ---------- light ----------

def sun(col, el, az, power, color):
    """The one light that makes hard shadows. el: degrees above the horizon. az: 0 shines towards +Y, -90 towards +X."""
    s = L.sun(col, el, az, power, "Key sun")
    s.data.color, s.data.angle = B.lin(color)[:3], math.radians(0.9)
    return s


def sky(turn=40, light=0.75, seen=0.95, tint="#FFFFFF", gamma=1.35, photo="kloppenheim_06_puresky_4k.hdr"):
    """A photographed sky. light: how strongly it lights the place. seen: how bright the camera sees it. tint: "#7C9BE0" makes dusk."""
    w = bpy.data.worlds.new("Sky")
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out, bg, env, mp, tc, see, gam, lp, mix = (nt.nodes.new("ShaderNode" + k) for k in ("OutputWorld", "Background", "TexEnvironment", "Mapping", "TexCoord", "Background", "Gamma", "LightPath", "MixShader"))
    env.image = L._img(os.path.join(PH, "hdri", photo), "Linear Rec.709")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(turn))
    gam.inputs["Gamma"].default_value = gamma   # the sky the camera sees has deeper blue and crisper clouds than the sky that lights the place
    for a, b in ((tc.outputs["Generated"], mp.inputs["Vector"]), (mp.outputs["Vector"], env.inputs["Vector"]), (env.outputs["Color"], gam.inputs["Color"]),
                 (_mix(nt, env.outputs["Color"], B.lin(tint)), bg.inputs["Color"]), (_mix(nt, gam.outputs["Color"], B.lin(tint)), see.inputs["Color"]),
                 (lp.outputs["Is Camera Ray"], mix.inputs[0]), (bg.outputs[0], mix.inputs[1]), (see.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs["Surface"])):
        nt.links.new(a, b)
    bg.inputs["Strength"].default_value, see.inputs["Strength"].default_value = light, seen
    bpy.context.scene.world = w
