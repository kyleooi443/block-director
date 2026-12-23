"""Shared Blender helpers: materials, shapes, lights and
classic Roblox-style (R6) characters. Import it from a script that Blender runs.

R6 sizes used (studs): torso 2 x 2 x 1, each arm and leg 1 x 2 x 1, head part 2 x 1 x 1
with the round head mesh at about 1.25 studs. Checked on 2026-12-16 against the
default rig; only the numbers were read.

character() is the stiff R6 body. jointed() is the same body cut at the waist, elbows, wrists, knees and
ankles like R15; act.py moves it. Films use jointed().

Faces and shirt fronts are flat decals (see decals.py) projected onto the head and torso, the way
Roblox paints faces and clothing. Hair, beards and fur are smooth metaball shapes, like accessories.
"""
import bpy, bmesh, math, os
from mathutils import Vector, Quaternion
import decals

STUD = 0.35  # metres per stud, so an R6 character is about 1.78 m tall


def lin(hexstr):
    h = hexstr.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


# ---------- materials ----------

def principled(m):
    if m.node_tree is None:
        m.use_nodes = True
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


_cache = {}


def mat(color, rough=0.45, metal=0.0, extra=None, name=None):
    """Plain plastic-like material, cached so equal colours share one material."""
    key = (color, rough, metal, tuple(sorted((extra or {}).items())))
    if key in _cache:
        return _cache[key]
    m = bpy.data.materials.new(name or color)
    p = principled(m)
    p.inputs["Base Color"].default_value = lin(color)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    for k, v in (extra or {}).items():
        p.inputs[k].default_value = v
    m.diffuse_color = lin(color)
    _cache[key] = m
    return m


def pattern_mat(name, kind, c1, c2, scale, rough=0.7, mortar="#6E655C", direction="Z"):
    """Procedural pattern in object space: 'bands' (logs, stripes), 'brick' or 'cobble'."""
    m = bpy.data.materials.new(name)
    nt, p = m.node_tree, principled(m)
    p.inputs["Roughness"].default_value = rough
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if kind == "noise":
        t = nt.nodes.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = scale, 3.0
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = lin(c1), lin(c2)
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.35, 0.65
        nt.links.new(tc.outputs["Object"], t.inputs["Vector"])
        nt.links.new(t.outputs["Fac"], r.inputs["Fac"])
        nt.links.new(r.outputs["Color"], p.inputs["Base Color"])
    elif kind == "bands":
        t = nt.nodes.new("ShaderNodeTexWave")
        t.wave_type, t.bands_direction = "BANDS", direction
        t.inputs["Scale"].default_value = scale
        t.inputs["Distortion"].default_value = 0.0
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.interpolation = "CONSTANT"
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = lin(c1), lin(c2)
        r.color_ramp.elements[1].position = 0.5
        nt.links.new(tc.outputs["Object"], t.inputs["Vector"])
        nt.links.new(t.outputs["Fac"], r.inputs["Fac"])
        nt.links.new(r.outputs["Color"], p.inputs["Base Color"])
    else:
        t = nt.nodes.new("ShaderNodeTexBrick")
        t.inputs["Color1"].default_value, t.inputs["Color2"].default_value = lin(c1), lin(c2)
        t.inputs["Mortar"].default_value = lin(mortar)
        t.inputs["Scale"].default_value = scale
        t.inputs["Mortar Size"].default_value = 0.03 if kind == "brick" else 0.05
        if kind == "cobble":
            t.inputs["Brick Width"].default_value, t.inputs["Row Height"].default_value = 0.6, 0.45
        nt.links.new(tc.outputs["Object"], t.inputs["Vector"])
        nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
        b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 0.4
        nt.links.new(t.outputs["Fac"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    m.diffuse_color = lin(c1)
    return m


# ---------- shapes ----------

def _node(nt, kind, op=None, *inputs):
    n = nt.nodes.new(kind)
    if op:
        n.operation = op
    for i, v in enumerate(inputs):
        if v is not None:
            n.inputs[i].default_value = v
    return n


def band_mat(base, band, below, rough=0.55):
    """Colour that changes below an object-space height: boots on legs, cuffs on sleeves."""
    key = ("band", base, band, below, rough)
    if key not in _cache:
        m = bpy.data.materials.new(f"{base} {band}")
        nt, p = m.node_tree, principled(m)
        p.inputs["Roughness"].default_value = rough
        tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
        lt = _node(nt, "ShaderNodeMath", "LESS_THAN", None, below)
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
        mx.inputs["A"].default_value, mx.inputs["B"].default_value = lin(base), lin(band)
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], lt.inputs[0])
        nt.links.new(lt.outputs[0], mx.inputs["Factor"])
        nt.links.new(mx.outputs["Result"], p.inputs["Base Color"])
        m.diffuse_color = lin(base)
        _cache[key] = m
    return _cache[key]


def decal_mat(base, png, half, front, rough=0.45):
    """Base colour with a transparent PNG laid flat on the object's front (-Y side).

    The picture covers x and z from -half to +half in object space; front: only where y < front."""
    key = ("decal", base, png, half, front, rough)
    if key not in _cache:
        m = bpy.data.materials.new(f"{os.path.basename(png)[:6]} {base}")
        nt, p = m.node_tree, principled(m)
        p.inputs["Roughness"].default_value = rough
        tc, sep, cmb = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ"))
        u = _node(nt, "ShaderNodeMath", "MULTIPLY_ADD", None, 0.5 / half, 0.5)
        v = _node(nt, "ShaderNodeMath", "MULTIPLY_ADD", None, 0.5 / half, 0.5)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(png, check_existing=True)
        tex.image.alpha_mode = "STRAIGHT"
        tex.extension, tex.interpolation = "CLIP", "Linear"
        front_n = _node(nt, "ShaderNodeMath", "LESS_THAN", None, front)
        fac = _node(nt, "ShaderNodeMath", "MULTIPLY")
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
        mx.inputs["A"].default_value = lin(base)
        L = nt.links.new
        L(tc.outputs["Object"], sep.inputs["Vector"])
        L(sep.outputs["X"], u.inputs[0]); L(sep.outputs["Z"], v.inputs[0]); L(sep.outputs["Y"], front_n.inputs[0])
        L(u.outputs[0], cmb.inputs["X"]); L(v.outputs[0], cmb.inputs["Y"])
        L(cmb.outputs["Vector"], tex.inputs["Vector"])
        L(tex.outputs["Alpha"], fac.inputs[0]); L(front_n.outputs[0], fac.inputs[1])
        L(fac.outputs[0], mx.inputs["Factor"]); L(tex.outputs["Color"], mx.inputs["B"])
        L(mx.outputs["Result"], p.inputs["Base Color"])
        m.diffuse_color = lin(base)
        _cache[key] = m
    return _cache[key]


def place(ob, col, parent, loc, rot):
    col.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    ob.rotation_euler = [math.radians(a) for a in rot]
    return ob


def empty(name, col, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    return place(bpy.data.objects.new(name, None), col, parent, loc, rot)


def mesh_obj(name, bm, col, m, parent, loc, rot, bevel, segs):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.materials.append(m)
    ob = place(bpy.data.objects.new(name, me), col, parent, loc, rot)
    if bevel:
        b = ob.modifiers.new("Bevel", "BEVEL")
        b.width, b.segments, b.limit_method, b.harden_normals = bevel, segs, "NONE", True
    me.shade_smooth()
    return ob


def box(name, size, loc, col, m, parent=None, rot=(0, 0, 0), bevel=0.012, segs=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    return mesh_obj(name, bm, col, m, parent, loc, rot, bevel, segs)


def cyl(name, r, h, loc, col, m, parent=None, rot=(0, 0, 0), r2=None, bevel=0.0, segs=3, n=64):
    """Cylinder or cone with rounded rims, turned from a profile so it shades smoothly all round."""
    r2 = r if r2 is None else r2
    b = min(bevel or min(r, h) * 0.04, r * 0.9, max(r2, 1e-4) * 0.9, h * 0.45)
    segs = segs if bevel else 1
    prof = [(0.0, -h / 2)]
    for i in range(segs + 1):   # bottom rim
        a = -math.pi / 2 + math.pi / 2 * i / segs
        prof.append((r - b + b * math.cos(a), -h / 2 + b + b * math.sin(a)))
    for i in range(segs + 1):   # top rim
        a = math.pi / 2 * i / segs
        prof.append((max(r2 - b, 0.0) + b * math.cos(a), h / 2 - b + b * math.sin(a)))
    prof.append((0.0, h / 2))
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0, z)) for x, z in prof]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, axis=(0, 0, 1), cent=(0, 0, 0), steps=n, angle=2 * math.pi)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return mesh_obj(name, bm, col, m, parent, loc, rot, 0, 0)


def ball(name, size, loc, col, m, parent=None, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.5)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    return mesh_obj(name, bm, col, m, parent, loc, rot, 0, 0)


def slab(name, pts, depth, col, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.004):
    """Flat shape from an outline of (x, z) points, given thickness along Y. May be concave."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((x, -depth / 2, z)) for x, z in pts])
    out = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, depth, 0), verts=[v for v in out["geom"] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    return mesh_obj(name, bm, col, m, parent, loc, rot, bevel, 2)


def taper(n, start=0.85, tip=0.06):
    """Radii along a hair lock: full near the root, narrowing to tip (a fraction of full) at the end."""
    return [start if i == 0 else 1.0 - (1 - tip) * (i / (n - 1)) ** 1.7 for i in range(n)]


_mb = [0]


def blob(name, balls, col, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), res=0.014):
    """Smooth lumpy shape (hair, beards, fur, clouds, tree tops) made from metaballs, kept as a mesh.

    balls: ((x, y, z), visible radius) or ((x, y, z), radius, (sx, sy, sz)) for a stretched ball."""
    _mb[0] += 1
    mb = bpy.data.metaballs.new(f"mb{_mb[0]}")
    mb.resolution = mb.render_resolution = res
    mb.threshold = 0.6
    for b in balls:
        el = mb.elements.new(type="ELLIPSOID" if len(b) > 2 else "BALL")
        el.co, el.radius = b[0], b[1] / 0.67   # with threshold 0.6 a lone ball shows about 0.67 of its radius
        if len(b) > 2:
            el.size_x, el.size_y, el.size_z = b[2]
    tmp = bpy.data.objects.new(f"mbtmp{_mb[0]}", mb)   # a unique base name keeps it out of other metaball families
    bpy.context.scene.collection.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    bpy.data.metaballs.remove(mb)
    me.name = name
    me.materials.clear()
    me.materials.append(m)
    me.shade_smooth()
    return place(bpy.data.objects.new(name, me), col, parent, loc, rot)


def hull(name, pts, loc, col, m, parent=None, rot=(0, 0, 0), bevel=0.01):
    """Convex shape through the given points (roofs, wedges, blades)."""
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    return mesh_obj(name, bm, col, m, parent, loc, rot, bevel, 2)


def tube(name, pts, r, col, m, parent=None, radii=None, cyclic=False, loc=(0, 0, 0), rot=(0, 0, 0)):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", r, 4
    cu.use_fill_caps, cu.resolution_u = True, 16
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        bp = sp.bezier_points[i]
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        if radii:
            bp.radius = radii[i]
    sp.use_cyclic_u = cyclic
    cu.materials.append(m)
    return place(bpy.data.objects.new(name, cu), col, parent, loc, rot)


def _spline(pts, sub):
    """Smooth Catmull-Rom path through pts, 'sub' steps per segment."""
    P = [Vector(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(sub):
            t = k / sub
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2])
    return out


def band(name, pts, width, thick, col, m, parent=None, side=(0, 0, 1), widths=None, folds=2, fold=0.2, sub=6,
         loc=(0, 0, 0), rot=(0, 0, 0)):
    """Flat cloth band (scarf, sash) swept through pts: 'width' across, along 'side' (one vector, or one per point).

    The front gets soft lengthwise folds ('folds' of them, 'fold' deep as a share of thick) and the edges are
    rounded. widths: optional width factor per point."""
    path = _spline(pts, sub)
    per_point = not isinstance(side[0], (int, float))
    sides = [Vector(v) for v in side] if per_point else None

    def at(vals, j):   # a per-point value, blended along the smoothed path
        f = j / sub
        i = min(int(f), len(pts) - 2)
        u = f - i
        return vals[i] * (1 - u) + vals[i + 1] * u

    us = [-1 + 2 * k / 9 for k in range(10)]
    bm = bmesh.new()
    rings = []
    for j, p in enumerate(path):
        t = (path[min(j + 1, len(path) - 1)] - path[max(j - 1, 0)]).normalized()
        sv = at(sides, j) if per_point else Vector(side)
        sv = (sv - t * sv.dot(t)).normalized()
        nv = t.cross(sv)
        w = width * (at(widths, j) if widths else 1.0) / 2
        ring = []
        for u in us:   # front, with folds
            e = math.sqrt(max(0.0, 1 - u * u))
            ring.append(p + sv * (u * w) + nv * (thick / 2 * (0.3 + 0.7 * e) + thick * fold * e * math.cos(folds * math.pi * u)))
        for u in reversed(us):   # back, plain
            e = math.sqrt(max(0.0, 1 - u * u))
            ring.append(p + sv * (u * w) - nv * (thick / 2 * (0.3 + 0.7 * e)))
        rings.append([bm.verts.new(v) for v in ring])
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, col, m, parent, loc, rot, 0, 0)


def area(name, col, loc, target, power, size, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, "AREA")
    d.energy, d.size, d.color = power, size, color
    ob = place(bpy.data.objects.new(name, d), col, None, loc, (0, 0, 0))
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def aim(cam, loc, target, roll=0.0):
    cam.location = loc
    q = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y")
    cam.rotation_euler = (q @ Quaternion(Vector((0, 0, 1)), math.radians(roll))).to_euler()


# ---------- classic R6 character ----------

HEAD_R, HEAD_H = 0.22, 0.40   # round head mesh, about 1.25 studs wide; its bottom sits on the neck
HEAD_ROUND = 0.10             # radius of the rounded top and bottom rims (the approved head shape)


def face_xz(x_px, y_px):
    """Head-space (x, z) of a point on the 512 px face canvas."""
    return (x_px / 512 - 0.5) * 2 * HEAD_R, HEAD_H / 2 + (0.5 - y_px / 512) * 2 * HEAD_R


EYE_X, EYE_Z = face_xz(256 + decals.EYE_DX, decals.EYE_Y)
MOUTH_Z = face_xz(256, decals.MOUTH_Y)[1]


def _face_y(x):
    """Front of the round head at x, nudged out so things put there sit on it."""
    return -math.sqrt(max(HEAD_R ** 2 - x ** 2, 0.0)) - 0.004


def shade(hexstr, k):
    """The colour made darker (k < 1) or lighter (k > 1)."""
    h = hexstr.lstrip("#")
    return "#" + "".join(f"{min(255, int(int(h[i:i + 2], 16) * k)):02X}" for i in (0, 2, 4))


def _beard(name, size, color, col, parent):
    """Beard and handlebar mustache: a smooth jaw band with tapered hair locks hanging from it.
    size: small, big, huge."""
    ms = [mat(color, 0.55, extra={"Sheen Weight": 0.4}), mat(shade(color, 0.82), 0.55, extra={"Sheen Weight": 0.4})]
    band = [((0, -0.228, 0.0), 0.066)]
    for a in range(-80, 81, 10):   # along the jaw, rising to thin sideburns
        t, k = math.radians(a), abs(a) / 80
        band.append(((0.21 * math.sin(t), -0.21 * math.cos(t) - 0.012, 0.02 + 0.13 * k ** 1.4), 0.05 - 0.012 * k))
    blob(name + " beard", band, col, ms[0], parent)
    # (number of locks, half width, length of the middle lock, lock radius)
    n, w, length, r = {"small": (5, 0.11, 0.12, 0.042), "big": (6, 0.13, 0.3, 0.052), "huge": (7, 0.17, 0.6, 0.068)}[size]
    for i in range(n):   # back layer, full length
        f = -1 + 2 * i / (n - 1)
        x, ln = f * w, length * (1 - 0.35 * f * f) * (0.86 if i % 2 else 1.0)
        pts = [(x * 0.9, -0.21, 0.085), (x * 1.18, -0.262, 0.05 - ln * 0.3), (x * 1.08, -0.27, 0.05 - ln * 0.62),
               (x * 0.75, -0.266, 0.05 - ln * 0.88), (x * 0.55, -0.258, 0.05 - ln)]
        tube(f"{name} lock {i}", pts, r, col, ms[i % 2], parent, radii=[0.9, 1.0, 0.85, 0.5, 0.06])
    mz = MOUTH_Z + 0.042
    for sx in (-1, 1):
        tube(f"{name} mustache {sx}", [(sx * 0.008, -0.236, mz), (sx * 0.06, -0.24, mz + 0.004), (sx * 0.11, -0.222, mz - 0.018),
                                        (sx * 0.14, -0.2, mz - 0.002)], 0.027, col, ms[0], parent, radii=[0.8, 1.0, 0.7, 0.2])


def _hair(name, style, color, col, parent, hat=False):
    """Hair made of tapered locks over a smooth cap, like Roblox hair accessories.
    style: short (cropped), bowl (to the ears), curly (long curls to the shoulders).
    hat: only the hair below the hat's rim is made."""
    assert style in ("short", "bowl", "curly", "topknot"), f"no hair called {style!r}"
    ms = [mat(color, 0.45, extra={"Sheen Weight": 0.3}), mat(shade(color, 0.8), 0.45, extra={"Sheen Weight": 0.3})]
    top, R = HEAD_H, HEAD_R + 0.016
    if not hat:
        blob(name + " hair cap", [((0, 0.03, top - 0.04), 0.2, (1.12, 1.16, 0.5))], col, ms[0], parent)
    fringe_tip = top - (0.05 if style == "short" else 0.075)
    for i in (range(-2, 3) if not hat else ()):   # fringe over the forehead: a few broad clumps
        x = i * 0.075
        pts = [(x * 0.5, -0.02, top + 0.06), (x * 0.85, -0.16, top + 0.035), (x, -0.212, top - 0.025),
               (x * 1.05 + 0.01 * (1 if i >= 0 else -1), -0.228, fringe_tip)]
        tube(f"{name} fringe {i}", pts, 0.058, col, ms[i % 2], parent, radii=taper(4, 0.9, 0.12))
    for j, a in enumerate(range(50, 311, 20)):   # sides and back, from the crown down
        t = math.radians(a)
        d = Vector((math.sin(t), -math.cos(t), 0))
        side = a < 100 or a > 260
        if style == "short":
            end = top - 0.16
        elif style == "bowl":
            end = 0.24 if side else 0.16
        else:
            end = -0.02 + 0.03 * (j % 2)
        if hat:
            pts = [d * (R - 0.012) + Vector((0, 0, top - 0.03)), d * R + Vector((0, 0, top - 0.1))]
        else:
            pts = [d * R * 0.35 + Vector((0, 0, top + 0.06)), d * R * 0.86 + Vector((0, 0, top + 0.005)),
                   d * R + Vector((0, 0, top - 0.09))]
        if style == "curly":   # wavy curls hanging to the shoulders
            p = Vector((-d.y, d.x, 0))
            for k, z in enumerate((0.2, 0.12, 0.05)):
                pts.append(d * (R + 0.03) + p * (0.03 if (k + j) % 2 else -0.03) + Vector((0, 0, z)))
        pts += [d * (R + 0.006) + Vector((0, 0, end + 0.06)), d * (R - 0.004) + Vector((0, 0, end))]
        tube(f"{name} lock {j}", [tuple(v) for v in pts], 0.055 if style == "curly" else 0.052, col, ms[j % 2], parent,
             radii=taper(len(pts), 0.9, 0.12))


def _fur_ring(name, col, parent, z, r, color="#6B4A2E"):
    """Soft fur rim: a ring of overlapping tufts."""
    balls = [((r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z + 0.008 * (i % 3 - 1)), 0.054 + 0.008 * (i % 2))
             for i, a in enumerate(range(0, 360, 15))]
    balls += [(((r + 0.02) * math.cos(math.radians(a)), (r + 0.02) * math.sin(math.radians(a)), z + 0.018), 0.03)
              for a in range(7, 360, 30)]
    blob(name, balls, col, mat(color, 0.8, extra={"Sheen Weight": 0.6, "Sheen Tint": lin("#D9B48A")}), parent, res=0.01)


def _hat(name, kind, col, parent, color):
    assert kind in ("fur", "guard", "tiara", "mitre", "cap", "top"), f"no hat called {kind!r}"
    top = HEAD_H
    if kind == "fur":
        cyl(f"{name} cap", HEAD_R - 0.015, 0.2, (0, 0, top + 0.09), col, mat(color, 0.5), parent, bevel=0.085, segs=8)
        ball(f"{name} knob", (0.06, 0.06, 0.05), (0, 0, top + 0.19), col, mat(shade(color, 0.7), 0.4), parent)
        _fur_ring(f"{name} fur", col, parent, top - 0.005, HEAD_R + 0.012)
    elif kind == "guard":
        cyl(f"{name} crown", HEAD_R - 0.03, 0.38, (0, 0, top + 0.18), col, mat(color, 0.5), parent, r2=HEAD_R - 0.07,
            bevel=0.07, segs=8)
        ball(f"{name} knob", (0.07, 0.07, 0.06), (0, 0, top + 0.37), col, mat("#C9A227", 0.3, 0.8), parent)
        _fur_ring(f"{name} fur", col, parent, top + 0.01, HEAD_R + 0.008, "#3B2A1E")
    elif kind == "tiara":   # gold band with three points, for a pope
        gold = mat(color, 0.3, 0.8)
        cyl(f"{name} tiara band", HEAD_R - 0.02, 0.09, (0, 0, top + 0.06), col, gold, parent, bevel=0.02, segs=8)
        for k, a in enumerate((0, 120, 240)):
            t = math.radians(a)
            cyl(f"{name} tiara point {k}", 0.035, 0.2, ((HEAD_R - 0.03) * math.sin(t), -(HEAD_R - 0.03) * math.cos(t),
                top + 0.2), col, gold, parent, r2=0.006, bevel=0.01, segs=4)
        _fur_ring(f"{name} tiara rim", col, parent, top - 0.005, HEAD_R + 0.008, "#5A3A22")
    elif kind == "mitre":   # bishop's mitre: round at the brow, rising to a flat pointed cap, gold bands
        cloth = mat(color, 0.6, extra={"Sheen Weight": 0.3})
        gold = mat("#E2B23A", 0.3, 0.8)
        pts = [((HEAD_R + 0.006) * math.cos(math.radians(a)), (HEAD_R + 0.006) * math.sin(math.radians(a)), top - 0.01)
               for a in range(0, 360, 20)]
        pts += [(0.17 * math.cos(math.radians(a)), 0.06 * math.sin(math.radians(a)), top + 0.26) for a in range(0, 360, 30)]
        pts += [(0, 0, top + 0.44)]
        hull(f"{name} mitre", pts, (0, 0, 0), col, cloth, parent, bevel=0.02)
        cyl(f"{name} mitre band", HEAD_R + 0.014, 0.06, (0, 0, top + 0.02), col, gold, parent, bevel=0.01)
        tube(f"{name} mitre stripe", [(0, -(HEAD_R + 0.012), top + 0.04), (0, -0.115, top + 0.24), (0, -0.03, top + 0.41)],
             0.016, col, gold, parent)
    elif kind == "cap":     # skullcap or coif: a shallow cloth dome on the crown
        ball(f"{name} cap", (0.47, 0.49, 0.2), (0, 0.01, top - 0.005), col, mat(color, 0.6, extra={"Sheen Weight": 0.3}),
             parent)
    elif kind == "top":
        black = mat("#0C0C0E", 0.35, extra={"Coat Weight": 0.3})
        cyl(f"{name} brim", 0.33, 0.03, (0, 0, top - 0.01), col, black, parent, bevel=0.01)
        cyl(f"{name} crown", 0.19, 0.34, (0, 0, top + 0.16), col, black, parent, r2=0.2, bevel=0.01)
        cyl(f"{name} band", 0.195, 0.07, (0, 0, top + 0.03), col, mat("#E23D28", 0.3), parent, bevel=0.004)


def character(name, col, loc=(0, 0, 0), turn=0.0, skin="#F2C48D", shirt="#2E5AAC", pants="#3D3D45", outfit=None,
              trim="#7A1A12", belt=None, cuffs=None, boots="#2B2018", boot_top=0.0, hat=None, hat_color="#B3261E",
              hair=None, hair_color="#3B2416", beard=None, beard_color="#5A3A22", face="smile", mustache=None,
              pose=None, scale=1.0, lean=0.0):
    """One R6 character standing on loc, facing -Y turned by 'turn' degrees.

    outfit: a shirt front from decals.shirt_svg (rubakha, kaftan, coat, apron, suit), painted with trim and belt.
    boots: colour of the leg below boot_top (leg space, -0.35 to 0.35; about -0.29 for plain shoes).
    face: one of decals.FACES. pose: {"arm_px"|"arm_nx"|"leg_px"|"leg_nx": (forward_deg, outward_deg),
    "head": (yaw, pitch)}; px is the limb on the +X side (the character's left when it faces the camera).
    Returns the parts: root, head, and limb pivots, for attaching props.
    """
    pose = pose or {}
    s = STUD
    root = empty(name, col, loc=loc, rot=(lean, 0, turn))
    root.scale = (scale,) * 3
    parts = {"root": root}
    # legs: one 1 x 2 x 1 part each, pivot at the hip, boots painted on
    leg_m = band_mat(pants, boots, boot_top)
    for side, sx in (("px", 1), ("nx", -1)):
        f, o = pose.get("leg_" + side, (0, 0))
        hip = empty(f"{name} hip {side}", col, root, (sx * s / 2, 0, 2 * s), (-f, -sx * o, 0))
        box(f"{name} leg {side}", (s, s, 2 * s), (0, 0, -s), col, leg_m, hip)
        parts["leg_" + side] = hip
    # torso with the shirt front painted on
    torso_m = (decal_mat(shirt, decals.png(decals.shirt_svg(outfit, trim, belt)), s, -s / 2 + 0.03, 0.55)
               if outfit else mat(shirt, 0.55))
    box(f"{name} torso", (2 * s, s, 2 * s), (0, 0, 3 * s), col, torso_m, root)
    # arms: pivot at the shoulder; the bottom of each arm is the bare hand
    sleeve_h = 2 * s - 0.15
    sleeve_m = band_mat(shirt, cuffs, -sleeve_h / 2 + 0.06) if cuffs else mat(shirt, 0.55)
    for side, sx in (("px", 1), ("nx", -1)):
        f, o = pose.get("arm_" + side, (0, 0))
        sh = empty(f"{name} shoulder {side}", col, root, (sx * s, 0, 3.5 * s), (-f, -sx * o, 0))
        box(f"{name} sleeve {side}", (s, s, sleeve_h), (sx * s / 2, 0, -s / 2 + 0.075), col, sleeve_m, sh)
        box(f"{name} hand {side}", (s - 0.004, s - 0.004, 0.15), (sx * s / 2, 0, -1.5 * s + 0.075), col, mat(skin), sh)
        parts["arm_" + side] = sh
        parts["hand_" + side] = Vector((sx * s / 2, 0, -1.5 * s + 0.03))   # in shoulder space
    # head: pivot at the neck, face painted on the front
    yaw, pitch = pose.get("head", (0, 0))
    head = empty(f"{name} head", col, root, (0, 0, 4 * s), (pitch, 0, yaw))
    skull_m = decal_mat(skin, decals.png(decals.face_svg(face, mustache)), HEAD_R, -0.03)
    cyl(f"{name} skull", HEAD_R, HEAD_H, (0, 0, HEAD_H / 2), col, skull_m, head, bevel=HEAD_ROUND, segs=12)
    parts["head"] = head
    if hair:
        _hair(name, hair, hair_color, col, head, bool(hat))
    if beard:
        _beard(name, beard, beard_color, col, head)
    if hat:
        _hat(name, hat, col, head, hat_color)
    return parts


def hold(parts, side, ob, offset=(0, 0, 0), rot=(0, 0, 0)):
    """Put a prop in a character's hand."""
    ob.parent = parts["arm_" + side]
    ob.location = parts["hand_" + side] + Vector(offset)
    ob.rotation_euler = [math.radians(a) for a in rot]
    return ob


WALK = {"arm_px": (30, 4), "arm_nx": (-30, 4), "leg_px": (-25, 0), "leg_nx": (25, 0)}
RUN = {"arm_px": (60, 6), "arm_nx": (-55, 6), "leg_px": (-45, 0), "leg_nx": (40, 0)}
STAND = {"arm_px": (0, 4), "arm_nx": (0, 4)}


# ---------- jointed body (R15 joints, classic blocky proportions) ----------

# Joint heights above the floor in studs, measured from the default R15 rig on 2026-12-16:
# the attachment points of its 15 parts, feet on the floor.
JOINT = {"ankle": 0.252, "knee": 1.178, "hip": 2.0, "waist": 2.4, "wrist": 2.275, "elbow": 3.035, "shoulder": 3.763, "neck": 4.0}
FOOT_H, HAND_H = 0.3, 0.3


def limb(name, w, d, top, bottom, col, m, parent, x=0.0, round_top=False, bevel=0.012, hem=0.0):
    """One block of a limb, hanging from its joint: from 'top' above the joint to 'bottom' below it (studs).

    round_top: the end at the joint is a half cylinder round the joint's axis, so a bent elbow or knee stays closed.
    hem: radius of the rounded front and back edges at the bottom, so a tilted shin does not cut through its foot."""
    r = d / 2
    if round_top:   # 'top' then only limits how far the half cylinder may rise
        prof = [(r * math.cos(math.radians(a)), min(r * math.sin(math.radians(a)), top)) for a in range(0, 181, 12)]
    else:
        prof = [(r, top), (-r, top)]
    arc = [(r - hem + hem * math.cos(a), -bottom + hem - hem * math.sin(a)) for a in (math.radians(v) for v in range(90, -1, -15))] if hem else [(r, -bottom)]
    prof = [(y * STUD, z * STUD) for y, z in prof + [(-y, z) for y, z in arc[::-1]] + arc]
    bm = bmesh.new()
    sides = [[bm.verts.new((sx * w * STUD / 2, y, z)) for y, z in prof] for sx in (-1, 1)]
    bm.faces.new(sides[0]); bm.faces.new(sides[1][::-1])
    n = len(prof)
    for i in range(n):
        bm.faces.new((sides[0][i], sides[1][i], sides[1][(i + 1) % n], sides[0][(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = mesh_obj(name, bm, col, m, parent, (x * STUD, 0, 0), (0, 0, 0), bevel, 3)
    ob.modifiers["Bevel"].limit_method, ob.modifiers["Bevel"].angle_limit = "ANGLE", math.radians(40)
    return ob


def _topknot(name, color, col, parent, band=None):
    """Edo townsman's hair: shaved crown, hair on the sides and back, a topknot folded forward over the crown.
    band: colour of a twisted cloth headband."""
    m = mat(color, 0.4, extra={"Sheen Weight": 0.3})
    R = HEAD_R + 0.012
    for j, a in enumerate(range(62, 299, 13)):   # combed up from the neck to the tie at the back of the crown
        t = math.radians(a)
        d = Vector((math.sin(t), -math.cos(t), 0))
        low = 0.15 if 100 < a < 260 else 0.24
        pts = [d * (R - 0.012) + Vector((0, 0, low)), d * (R + 0.004) + Vector((0, 0, 0.3)), d * (R - 0.028) + Vector((0, 0, HEAD_H - 0.015)),
               d * 0.1 + Vector((0, 0.05, HEAD_H + 0.022))]
        tube(f"{name} side hair {j}", [tuple(v) for v in pts], 0.043, col, m, parent, radii=[0.7, 1.0, 0.95, 0.5])
    tube(f"{name} topknot", [(0, 0.15, HEAD_H + 0.03), (0, 0.12, HEAD_H + 0.085), (0, 0.02, HEAD_H + 0.085), (0, -0.07, HEAD_H + 0.05)],
         0.04, col, m, parent, radii=[0.8, 1.0, 0.95, 0.75])
    cyl(f"{name} topknot tie", 0.045, 0.028, (0, 0.14, HEAD_H + 0.06), col, mat("#F3EAD8", 0.7), parent, rot=(35, 0, 0), bevel=0.008)
    if band:
        cloth = mat(band, 0.8, extra={"Sheen Weight": 0.4})
        ring = []
        for a in range(0, 360, 20):   # close on the brow, then out over the hair
            r = HEAD_R + (0.022 if a < 50 or a > 310 else 0.058)
            ring.append((r * math.sin(math.radians(a)), -r * math.cos(math.radians(a)), 0.348))
        for k in (0, 1):   # two strands twisted round each other
            pts = [(x, y, z + 0.011 * (1 if (i + k) % 2 else -1)) for i, (x, y, z) in enumerate(ring)]
            tube(f"{name} headband {k}", pts, 0.017, col, cloth, parent, cyclic=True)
        for sx in (-1, 1):   # knot ends over the brow
            tube(f"{name} headband end {sx}", [(0.06, -0.235, 0.348), (0.06 + sx * 0.03, -0.262, 0.378), (0.06 + sx * 0.055, -0.266, 0.405)],
                 0.016, col, cloth, parent, radii=[0.8, 1.0, 0.7])


def jointed(name, col, skin="#F2C48D", shirt="#27476E", pants="#1D2B40", outfit=None, trim="#15283F", sash="#B8452E",
            hair=None, hair_color="#17120F", band=None, faces=("neutral",), sandals=True, boots=None, hat=None, hat_color="#B3261E",
            beard=None, beard_color="#5A3A22"):
    """One character with R15 joints at rest, standing at the origin and facing -Y. act.py poses it.

    Same silhouette and sizes as character(). faces: the expressions it will need, each a name from decals.FACES or
    (name, look) with a sideways glance; only the first is visible until act.py keys another.
    outfit: a shirt front from decals.shirt_svg. boots: a colour for closed shoes instead of bare feet in sandals.
    hat, hair, beard: as in character().
    Returns the parts: root, pelvis, chest, head, and arm/fore/palm and leg/shin/foot for px and nx, all empties at the
    joints, plus faces {key: skull object}."""
    J, s = JOINT, STUD
    root = empty(name, col)
    P = {"root": root}
    plain, cloth, trousers = mat(skin), mat(shirt, 0.6), mat(pants, 0.65)
    P["pelvis"] = empty(f"{name} pelvis", col, root, (0, 0, J["hip"] * s))
    box(f"{name} hips", (2.09 * s, 1.11 * s, 0.56 * s), (0, 0, 0.26 * s), col, mat(sash, 0.7), P["pelvis"])   # cloth wound over the torso block
    P["chest"] = empty(f"{name} chest", col, P["pelvis"], (0, 0, (J["waist"] - J["hip"]) * s))
    png = decals.png(decals.shirt_svg(outfit, trim)) if outfit else None
    up = J["neck"] - J["waist"]
    # the shirt picture is centred on the upper torso, so the block gets its own origin there
    torso_m = decal_mat(shirt, png, s, -s / 2 + 0.03, 0.6) if png else cloth
    box(f"{name} torso", (2 * s, s, (up - 0.1) * s), (0, 0, (up + 0.1) / 2 * s), col, torso_m, P["chest"])   # its lower edge stays clear of the sash
    limb(f"{name} waist", 1.86, 0.96, 0.39, 0.02, col, cloth, P["chest"], round_top=True).rotation_euler[0] = math.pi   # round side down
    cyl(f"{name} neck", 0.12, 0.14, (0, 0, up * s), col, plain, P["chest"], bevel=0.02)
    for side, sx in (("px", 1), ("nx", -1)):
        leg = P["leg_" + side] = empty(f"{name} leg {side}", col, P["pelvis"], (sx * s / 2, 0, 0))
        limb(f"{name} thigh {side}", 0.985, 0.985, 0.39, J["hip"] - J["knee"], col, trousers, leg, round_top=True)
        shin = P["shin_" + side] = empty(f"{name} shin {side}", col, leg, (0, 0, (J["knee"] - J["hip"]) * s))
        limb(f"{name} calf {side}", 0.965, 0.965, 0.49, J["knee"] - FOOT_H, col, trousers, shin, round_top=True, hem=0.34)
        foot = P["foot_" + side] = empty(f"{name} foot {side}", col, shin, (0, 0, (J["ankle"] - J["knee"]) * s))
        limb(f"{name} ankle {side}", 0.94, 0.92, 0.46, 0.08, col, trousers, foot, round_top=True)   # fills the shin's rounded hem
        sole = -J["ankle"]
        limb(f"{name} toes {side}", 0.98, 0.98, FOOT_H + sole, -sole - (0.0 if boots else 0.07), col, mat(boots, 0.5) if boots else plain, foot)
        if sandals and not boots:   # straw sandal: a flat sole and two straps
            straw = mat("#C9A45C", 0.85)
            limb(f"{name} sandal {side}", 1.0, 1.0, sole + 0.08, -sole, col, straw, foot, bevel=0.006)
            tube(f"{name} strap {side}", [(-0.36 * s, -0.1 * s, (FOOT_H + sole) * s), (0, -0.3 * s, (FOOT_H + sole + 0.03) * s),
                                          (0.36 * s, -0.1 * s, (FOOT_H + sole) * s)], 0.012, col, straw, foot)
        arm = P["arm_" + side] = empty(f"{name} arm {side}", col, P["chest"], (sx * s, 0, (J["shoulder"] - J["waist"]) * s))
        limb(f"{name} sleeve {side}", 1.0, 1.0, J["neck"] - J["shoulder"], J["shoulder"] - J["elbow"], col, cloth, arm, sx * 0.5)
        limb(f"{name} cuff {side}", 1.03, 1.03, J["elbow"] - J["shoulder"] + 0.16, J["shoulder"] - J["elbow"] + 0.02, col, mat(trim, 0.6), arm,
             sx * 0.5)
        fore = P["fore_" + side] = empty(f"{name} fore {side}", col, arm, (sx * s / 2, 0, (J["elbow"] - J["shoulder"]) * s))
        limb(f"{name} forearm {side}", 0.97, 0.97, 0.49, J["elbow"] - J["wrist"], col, plain, fore, round_top=True)
        palm = P["palm_" + side] = empty(f"{name} palm {side}", col, fore, (0, 0, (J["wrist"] - J["elbow"]) * s))
        limb(f"{name} hand {side}", 0.985, 0.985, 0.025, J["wrist"] - 2.0, col, plain, palm, bevel=0.02)
    head = P["head"] = empty(f"{name} head", col, P["chest"], (0, 0, up * s))
    P["faces"] = {}
    for k, f in enumerate(faces):
        kind, look = (f, 0) if isinstance(f, str) else f
        m = decal_mat(skin, decals.png(decals.face_svg(kind, look=look)), HEAD_R, -0.03)
        P["faces"][f] = sk = cyl(f"{name} face {kind} {look}", HEAD_R, HEAD_H, (0, 0, HEAD_H / 2), col, m, head, bevel=HEAD_ROUND, segs=12)
        sk.hide_render = sk.hide_viewport = k > 0
    if hair == "topknot":
        _topknot(name, hair_color, col, head, band)
    elif hair:
        _hair(name, hair, hair_color, col, head, bool(hat))
    if beard:
        _beard(name, beard, beard_color, col, head)
    if hat:
        _hat(name, hat, col, head, hat_color)
    return P
