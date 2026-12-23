"""Realistic set look: procedural materials, sky, sun and practical lights, haze, dust, glow.

Everything is built in code, so there are no downloads.
Blender 5.2, EEVEE.
"""
import bpy, math
from mathutils import Vector


def _rgb(hexstr):
    h = hexstr.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1.0,)


def _lin(hexstr):
    """sRGB hex -> linear RGBA, for node colour inputs."""
    return tuple(((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in _rgb(hexstr)[:3]) + (1.0,)


def _img(path, colorspace):
    im = bpy.data.images.load(path, check_existing=True)
    im.colorspace_settings.name = colorspace
    return im


def _weather(nt, color, amount):
    """Colour blotches in world space, then grime in crevices. Returns the new colour socket."""
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    blot = nt.nodes.new("ShaderNodeTexNoise")
    blot.inputs["Scale"].default_value = 0.35
    blot.inputs["Detail"].default_value = 4.0
    nt.links.new(geo.outputs["Position"], blot.inputs["Vector"])
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value, rng.inputs["From Max"].default_value = 0.3, 0.7
    rng.inputs["To Min"].default_value = 1.0 - 0.28 * amount
    rng.inputs["To Max"].default_value = 1.0 + 0.1 * amount
    nt.links.new(blot.outputs["Fac"], rng.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    a_in, b_in = [i for i in mul.inputs if i.type == "RGBA"][:2]
    nt.links.new(color, a_in)
    nt.links.new(rng.outputs["Result"], b_in)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.6
    fac = nt.nodes.new("ShaderNodeMath")
    fac.operation, fac.use_clamp = "MULTIPLY_ADD", True   # (1 - AO) * k
    fac.inputs[1].default_value, fac.inputs[2].default_value = -0.85 * amount, 0.85 * amount
    nt.links.new(ao.outputs["AO"], fac.inputs[0])
    grime = nt.nodes.new("ShaderNodeMix")
    grime.data_type, grime.blend_type = "RGBA", "MIX"
    g_a, g_b = [i for i in grime.inputs if i.type == "RGBA"][:2]
    nt.links.new(fac.outputs["Value"], grime.inputs[0])
    nt.links.new([o for o in mul.outputs if o.type == "RGBA"][0], g_a)
    g_b.default_value = _lin("#2E261D")
    return [o for o in grime.outputs if o.type == "RGBA"][0]


# ---------- HDRI sky (Poly Haven, sun removed so the one sun light makes the only hard shadow) ----------


def proc_sky(elev_deg, rot_deg, strength=0.25, air=1.0, aerosol=1.5):
    """Blender's physical sky (multiple scattering), for a real sunset. rot 0 puts the sun at -Y (measured)."""
    w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sk = nt.nodes.new("ShaderNodeTexSky")
    sk.sky_type = "MULTIPLE_SCATTERING"
    sk.sun_elevation, sk.sun_rotation = math.radians(elev_deg), math.radians(rot_deg)
    sk.air_density, sk.aerosol_density = air, aerosol
    bg.inputs["Strength"].default_value = strength
    nt.links.new(sk.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return w


def _rad(d):
    return math.radians(d)


# ---------- materials ----------

def _ramp(nt, lo, hi, pos=(0.35, 0.65)):
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = _lin(lo)
    r.color_ramp.elements[0].position = pos[0]
    r.color_ramp.elements[1].color = _lin(hi)
    r.color_ramp.elements[1].position = pos[1]
    return r


def pbr(name, base, rough=0.8, kind="plain", scale=4.0, bump=0.15, metal=0.0, dark=None, spec=0.5):
    """A procedural material. scale: repeats a metre (brick: about 2.2). kind: plain, stone, cobble, plaster, marble, wood, sand, brick, gold, water, paper."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeNewGeometry")
    dark = dark or base
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Specular IOR Level"].default_value = spec
    if kind == "plain":
        bsdf.inputs["Base Color"].default_value = _lin(base)
    elif kind == "gold":
        bsdf.inputs["Base Color"].default_value = _lin(base)
        bsdf.inputs["Metallic"].default_value = 1.0
        bsdf.inputs["Roughness"].default_value = 0.22
        return m
    elif kind == "water":
        bsdf.inputs["Base Color"].default_value = _lin(base)
        bsdf.inputs["Roughness"].default_value = 0.05
        bsdf.inputs["Specular IOR Level"].default_value = 0.9
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 18.0
        n.inputs["Detail"].default_value = 3.0
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = 0.04
        nt.links.new(tc.outputs["Position"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
        return m
    elif kind == "cobble":   # cells of stone with grout between them
        v = nt.nodes.new("ShaderNodeTexVoronoi")
        v.feature = "DISTANCE_TO_EDGE"
        v.inputs["Scale"].default_value = scale
        r = _ramp(nt, dark, base, (0.0, 0.05))
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale * 6
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs["Fac"].default_value = 0.6
        nt.links.new(tc.outputs["Position"], v.inputs["Vector"])
        nt.links.new(v.outputs["Distance"], r.inputs["Fac"])
        nt.links.new(tc.outputs["Position"], n.inputs["Vector"])
        nt.links.new(r.outputs["Color"], mix.inputs["Color1"])
        nt.links.new(n.outputs["Color"], mix.inputs["Color2"])
        nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = bump
        nt.links.new(v.outputs["Distance"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
        return m
    elif kind == "brick":
        br = nt.nodes.new("ShaderNodeTexBrick")
        br.inputs["Color1"].default_value = _lin(base)
        br.inputs["Color2"].default_value = _lin(dark)
        br.inputs["Mortar"].default_value = _lin("#8F877A")
        br.inputs["Scale"].default_value = scale
        br.inputs["Mortar Size"].default_value = 0.02
        xyz, wall, along = (nt.nodes.new("ShaderNode" + x) for x in ("SeparateXYZ", "CombineXYZ", "Math"))   # courses lie flat on walls of any direction
        nt.links.new(tc.outputs["Position"], xyz.inputs[0])
        nt.links.new(xyz.outputs["X"], along.inputs[0])
        nt.links.new(xyz.outputs["Y"], along.inputs[1])
        nt.links.new(along.outputs[0], wall.inputs["X"])
        nt.links.new(xyz.outputs["Z"], wall.inputs["Y"])
        nt.links.new(wall.outputs[0], br.inputs["Vector"])
        nt.links.new(br.outputs["Color"], bsdf.inputs["Base Color"])
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = bump
        nt.links.new(br.outputs["Fac"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
        return m
    elif kind == "wood":
        w = nt.nodes.new("ShaderNodeTexWave")
        w.wave_type = "BANDS"
        w.inputs["Scale"].default_value = scale
        w.inputs["Distortion"].default_value = 1.5
        w.inputs["Detail"].default_value = 3.0
        nt.links.new(tc.outputs["Position"], w.inputs["Vector"])
        r = _ramp(nt, dark, base, (0.3, 0.7))
        nt.links.new(w.outputs["Color"], r.inputs["Fac"])
        nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
        return m
    else:   # stone, plaster, marble, sand: fine noise colour + bump
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 9.0
        n.inputs["Roughness"].default_value = 0.62
        if kind == "marble":
            w = nt.nodes.new("ShaderNodeTexWave")
            w.wave_type = "RINGS" if False else "BANDS"
            w.inputs["Scale"].default_value = scale * 0.8
            w.inputs["Distortion"].default_value = 10.0
            nt.links.new(tc.outputs["Position"], w.inputs["Vector"])
            r = _ramp(nt, dark, base, (0.4, 0.75))
            nt.links.new(w.outputs["Fac"], r.inputs["Fac"])
        else:
            r = _ramp(nt, dark, base, (0.3, 0.75))
            nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
        nt.links.new(tc.outputs["Position"], n.inputs["Vector"])
        nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = bump
        nt.links.new(n.outputs["Fac"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def emissive(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = _lin(color)
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs["Emission"], nt.nodes["Material Output"].inputs["Surface"])
    return m


# ---------- sky, sun, practicals ----------


def sun(col, elev_deg, azim_deg, energy, name="Sun"):
    d = bpy.data.lights.new(name, "SUN")
    d.energy = energy
    d.angle = math.radians(2.5)
    d.color = _lin("#FFE2B8")[:3]
    ob = bpy.data.objects.new(name, d)
    col.objects.link(ob)
    ob.rotation_euler = (math.radians(90 - elev_deg), 0, math.radians(azim_deg))
    return ob


def practical(col, loc, color, watts, radius=0.12, name="Practical"):
    """A point light for a lamp, brazier or candle: warm, small and close."""
    d = bpy.data.lights.new(name, "POINT")
    d.energy = watts
    d.color = _lin(color)[:3]
    d.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, d)
    ob.location = loc
    col.objects.link(ob)
    return ob


def fill(col, loc, target, energy, name="Fill"):
    d = bpy.data.lights.new(name, "AREA")
    d.energy = energy
    d.size = 5.0
    d.color = _lin("#CFE0FF")[:3]
    ob = bpy.data.objects.new(name, d)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(ob)
    return ob


# ---------- atmosphere: haze, dust motes ----------

def haze(col, size=(16, 16, 6), center=(0, 2, 2.5), density=0.012, color="#E8D8BC"):
    """A box of fine haze the light scatters through (EEVEE volumetrics)."""
    me = bpy.data.meshes.new("Haze")
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("Haze", me)
    ob.scale = size
    ob.location = center
    col.objects.link(ob)
    m = bpy.data.materials.new("HazeVolume")
    m.use_nodes = True
    nt = m.node_tree
    out = nt.nodes["Material Output"]
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Color"].default_value = _lin(color)
    vs.inputs["Density"].default_value = density
    vs.inputs["Anisotropy"].default_value = 0.35
    nt.links.new(vs.outputs["Volume"], out.inputs["Volume"])
    ob.data.materials.append(m)
    ob.display_type = "WIRE"
    ob.hide_render = False
    return ob


def dust(col, center=(0, 2, 2.0), size=(8, 8, 4), count=220, scale=0.012, seed=7):
    """Dust motes: many tiny glowing specks in one mesh, scattered in a box in front of the lights.
    (A particle system was tried first; its instances drew huge in the render, so specks are plain geometry.)"""
    import bmesh, random
    rnd = random.Random(seed)
    bm = bmesh.new()
    for _ in range(count):
        p = Vector((rnd.uniform(-0.5, 0.5) * size[0], rnd.uniform(-0.5, 0.5) * size[1], rnd.uniform(-0.5, 0.5) * size[2]))
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=scale * rnd.uniform(0.6, 1.4))
        bmesh.ops.translate(bm, vec=p, verts=ret["verts"])
    me = bpy.data.meshes.new("DustMotes")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(emissive("DustMat", "#FFF1D0", 4.0))
    ob = bpy.data.objects.new("DustMotes", me)
    ob.location = center
    col.objects.link(ob)
    return ob


# ---------- glow (compositor bloom) and film grade ----------

def _grade(ng, img, vignette=0.26):
    """Cinematic finish: cool shadows, warm highlights, a little more contrast, corners darkened toward the middle."""
    cb = ng.nodes.new("CompositorNodeColorBalance")
    cb.inputs["Type"].default_value = "Lift/Gamma/Gain"
    for name, rgb in (("Lift", (0.965, 0.995, 1.04)), ("Gamma", (1.0, 1.0, 1.0)), ("Gain", (1.06, 1.01, 0.94))):
        next(i for i in cb.inputs if i.name == name and i.type == "RGBA").default_value = (*rgb, 1.0)
    ng.links.new(img, cb.inputs["Image"])
    bc = ng.nodes.new("CompositorNodeBrightContrast")
    bc.inputs["Contrast"].default_value = 6.0
    ng.links.new(cb.outputs["Image"], bc.inputs["Image"])
    co = ng.nodes.new("CompositorNodeImageCoordinates")   # Uniform: centred, the long side spans -1..1
    ng.links.new(img, co.inputs["Image"])
    ln = ng.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    ng.links.new(co.outputs["Uniform"], ln.inputs[0])
    mr = ng.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.45, 1.2
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 1.0, 1.0 - vignette
    ng.links.new(ln.outputs["Value"], mr.inputs["Value"])
    mx = ng.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs[0].default_value = 1.0
    ng.links.new(bc.outputs["Image"], mx.inputs[6])
    ng.links.new(mr.outputs["Result"], mx.inputs[7])
    return mx.outputs[2]


# ---------- light for the cast alone ----------

def cast_rig(col, receivers, rim="#FFD9A8", power=1.0):
    """A film set's light on the actors only (light linking keeps it off the set): a soft key from the sun's side
    in front, a hard rim behind on the other side, and a faint kicker. Each is placed per shot by aim_rig."""
    recv = bpy.data.collections.new("Cast receivers")
    for o in receivers:
        if o.type in ("MESH", "CURVE"):
            recv.objects.link(o)
    rig = []
    for name, off, size, watts, color in (("Key", (-0.8, -0.75, 0.55), 2.5, 160, "#FFF1DE"),
                                          ("Rim", (0.75, 0.9, 0.7), 0.6, 950, rim),
                                          ("Kicker", (-0.85, 0.7, 0.3), 0.8, 360, rim)):
        d = bpy.data.lights.new(f"Cast {name}", "AREA")
        d.size, d.energy, d.color = size, watts * power, _lin(color)[:3]
        ob = bpy.data.objects.new(f"Cast {name}", d)
        col.objects.link(ob)
        ob.light_linking.receiver_collection = recv
        ob["off"], ob["watts"] = off, watts * power
        rig.append(ob)
    return rig


def aim_rig(rig, cam_loc, target, frame=None, sun=None):
    """Put the rig around the shot's subject: offsets are (right, away from camera, up), scaled with the
    camera's distance so a wide group shot gets lights far enough back to reach everyone. Key goes on the sun's side."""
    target, cam_loc = Vector(target), Vector(cam_loc)
    f = (target - cam_loc) * Vector((1, 1, 0))
    if f.length < 1e-4:
        f = Vector((0, 1, 0))
    f.normalize()
    r = Vector((f.y, -f.x, 0))
    sun = sun or next((o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN" and not o.hide_render
                       and all(not c.hide_render for c in o.users_collection)), None)
    side = 1.0
    if sun:
        to_sun = sun.matrix_world.to_3x3() @ Vector((0, 0, 1))
        side = 1.0 if to_sun.dot(r) >= 0 else -1.0
    s = min(max((target - cam_loc).length * 0.55, 2.2), 7.0)
    for ob in rig:
        ox, oy, oz = ob["off"]
        ob.location = target + r * (ox * side * s) + f * (oy * s) + Vector((0, 0, oz * s))
        ob.rotation_euler = (target - ob.location).to_track_quat("-Z", "Y").to_euler()
        ob.data.energy = ob["watts"] * (s / 3.0) ** 2   # same light on the actor whatever the distance
        if frame is not None:
            ob.keyframe_insert("location", frame=frame)
            ob.keyframe_insert("rotation_euler", frame=frame)
            ob.data.keyframe_insert("energy", frame=frame)

def glow(threshold=0.9, strength=0.35, size=8):
    """Bloom on the render: a Glare node in the compositor, threshold set so only lights and sun glow."""
    ng = bpy.data.node_groups.new("GlowComp", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers")
    gl = ng.nodes.new("CompositorNodeGlare")
    out = ng.nodes.new("NodeGroupOutput")
    # Blender 5.2: glare settings are input sockets, not properties
    for sock, val in (("Type", "FOG_GLOW"), ("Threshold", threshold), ("Size", size), ("Strength", strength)):
        try:
            gl.inputs[sock].default_value = val
        except (TypeError, KeyError):
            pass
    # the Glare node's Image output is the render plus its glow, then the film grade
    ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
    ng.links.new(_grade(ng, gl.outputs["Image"]), out.inputs[0])
    scene = bpy.context.scene
    scene.compositing_node_group = ng
    return ng
