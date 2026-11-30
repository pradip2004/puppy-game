"""Premium puppy: one seamless metaball-sculpted body, soft fur markings, real fur strands
(geometry-nodes hair), glossy layered eyes, shaped nose and open smiling mouth.

  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b -P tools/blender/dog2.py -- [names...]

names: face wink full avatars mask blend clay   (default: everything except clay)
"""
import bpy
import bmesh
import math
import os
import sys

import numpy as np
from mathutils import Vector, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(GAME, "assets", "dogs")
os.makedirs(OUT, exist_ok=True)

MB_FACTOR = 1.0 / 0.684   # stiffness 4, threshold 0.6 -> surface radius = 0.684 * element radius


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


# --------------------------------------------------------------------------- palettes
PALETTES = {
    "golden": dict(fur="#E8A458", dark="#B86B30", white="#FFF2DE", ear="#C07436", ears="floppy",
                   iris=("#3A2012", "#8A5428"), marks=["muzzle", "chest", "paws", "tail_tip"]),
    "corgi": dict(fur="#F08C3C", dark="#C9662A", white="#FFF7EE", ear="#E57F35", ears="pointy",
                  iris=("#3A2012", "#8A5428"), marks=["muzzle", "blaze", "chest", "paws", "cheeks"]),
    "husky": dict(fur="#6E7A8C", dark="#3E4757", white="#F6F8FB", ear="#4C5566", ears="pointy",
                  iris=("#123A6A", "#5FB4F0"), marks=["muzzle", "cheeks", "brows", "blaze", "chest", "paws"]),
    "choco": dict(fur="#7C4B2C", dark="#55301B", white="#B98258", ear="#5A341F", ears="floppy",
                  iris=("#2A170D", "#7A4A24"), marks=["muzzle", "chest"]),
    "tuxedo": dict(fur="#2E2B31", dark="#19171B", white="#FFFFFF", ear="#211E23", ears="floppy",
                   iris=("#2A170D", "#7A4A24"), marks=["muzzle", "blaze", "chest", "paws"]),
    "spotty": dict(fur="#FBF7F1", dark="#E9E0D3", white="#FFFFFF", ear="#3A3131", ears="floppy",
                   iris=("#2A170D", "#7A4A24"), marks=["patch"]),
}


# --------------------------------------------------------------------------- helpers
def clear_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.metaballs, bpy.data.curves, bpy.data.materials,
                 bpy.data.lights, bpy.data.cameras, bpy.data.node_groups):
        for d in list(coll):
            coll.remove(d)


def link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def principled(name, color, rough=0.5, coat=0.0, emission=0.0, sheen=0.0, attr=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    if attr:
        a = nt.nodes.new("ShaderNodeAttribute")
        a.attribute_name = attr
        nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (*lin(color), 1)
    b.inputs["Roughness"].default_value = rough
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.04
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
    if emission:
        b.inputs["Emission Color"].default_value = (*lin(color), 1)
        b.inputs["Emission Strength"].default_value = emission
    return m


def ellipsoid(name, loc, scale, material, rot=None, segs=64):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=segs // 2, radius=1.0)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = link(bpy.data.objects.new(name, me))
    o.location = loc
    o.scale = scale
    if rot is not None:
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = rot
    me.materials.append(material)
    return o


def tube(name, pts, radius, material, taper=False):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 8
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for i, (bp, c) in enumerate(zip(sp.bezier_points, pts)):
        bp.co = c
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        if taper:
            t = i / max(1, len(pts) - 1)
            bp.radius = 0.35 + 0.65 * math.sin(t * math.pi)
    o = link(bpy.data.objects.new(name, cu))
    cu.materials.append(material)
    return o


def look_rot(normal):
    """Quaternion turning local -Y (our 'front') to face along `normal`."""
    return Vector((0, -1, 0)).rotation_difference(Vector(normal).normalized())


# --------------------------------------------------------------------------- sculpt (metaballs)
def sculpt(body=True, wave=False):
    mb = bpy.data.metaballs.new("dog_mb")
    mb.threshold = 0.6
    mb.resolution = 0.03
    mb.render_resolution = 0.016
    obj = link(bpy.data.objects.new("dog_mb", mb))

    def el(co, r, size=(1, 1, 1), kind="ELLIPSOID", rot=None, stiff=4.0):
        e = mb.elements.new(type=kind)
        e.co = co
        e.radius = r * MB_FACTOR
        e.stiffness = stiff
        if kind in ("ELLIPSOID", "CAPSULE"):
            e.size_x, e.size_y, e.size_z = size
        if rot is not None:
            e.rotation = rot
        return e

    # head: round cranium, puffy cheeks, short soft muzzle
    el((0, 0.05, 1.64), 0.95, (0.95, 0.9, 0.9))
    for s in (-1, 1):
        el((0.42 * s, -0.3, 1.36), 0.4)                 # cheeks
        el((0.34 * s, -0.5, 1.82), 0.26)                  # brow pads
    el((0, -0.68, 1.33), 0.4, (1.0, 0.82, 0.74))            # muzzle
    el((0, -0.55, 1.5), 0.26)                             # nose bridge
    el((0, -0.48, 1.14), 0.26)                            # chin
    if body:
        el((0, 0.0, 1.0), 0.48)                           # neck
        el((0, 0.14, 0.66), 0.62, (0.95, 0.95, 1.05))     # torso
        el((0, -0.26, 0.74), 0.42)                        # chest fluff
        down = Quaternion((0, 1, 0), math.radians(90))
        for s in (-1, 1):
            if wave and s == 1:
                arm = Quaternion((0, 1, 0), math.radians(-35))
                el((0.74, -0.26, 0.98), 0.16, (0.28, 1, 1), "CAPSULE", arm)
                el((1.02, -0.32, 1.22), 0.19, (1.0, 0.9, 0.95))
            else:
                el((0.27 * s, -0.3, 0.34), 0.18, (0.2, 1, 1), "CAPSULE", down)
                el((0.28 * s, -0.42, 0.1), 0.19, (1.0, 1.25, 0.62))     # front paws
            el((0.47 * s, 0.14, 0.3), 0.32, (0.85, 1.1, 0.85))          # haunches
            el((0.5 * s, -0.14, 0.09), 0.17, (1.0, 1.35, 0.6))          # hind paws
        for i, (co, r) in enumerate([((-0.18, 0.66, 0.62), 0.14), ((-0.36, 0.84, 0.84), 0.13),
                                     ((-0.48, 0.9, 1.08), 0.12), ((-0.52, 0.86, 1.28), 0.11)]):
            el(co, r)

    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    me.name = "dog_skin"
    bpy.data.objects.remove(obj, do_unlink=True)
    for p in me.polygons:
        p.use_smooth = True
    skin = link(bpy.data.objects.new("dog_skin", me))
    return skin


def ear_mesh(name, kind, side, material):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        t = (z + 1) * 0.5                       # 0 bottom .. 1 top
        if kind == "floppy":
            w = 0.62 + 0.38 * math.sin(min(1.0, (1 - t) * 1.25) * math.pi * 0.5)   # wide rounded bottom
            v.co = Vector((x * 0.3 * w, y * 0.085 * (0.6 + 0.4 * w), z * 0.5))
        else:
            w = (1 - t) ** 0.85
            v.co = Vector((x * 0.3 * w, y * 0.1 * (0.4 + 0.6 * w), z * 0.42))
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = link(bpy.data.objects.new(name, me))
    o.rotation_mode = "XYZ"
    if kind == "floppy":
        o.location = (0.9 * side, 0.08, 1.6)
        o.rotation_euler = (math.radians(-8), math.radians(-24 * side), math.radians(-12 * side))
    else:
        o.location = (0.55 * side, 0.12, 2.3)
        o.rotation_euler = (math.radians(-12), math.radians(26 * side), math.radians(10 * side))
    me.materials.append(material)
    return o


# --------------------------------------------------------------------------- markings / attributes
def smooth01(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def blob_mask(P, c, r, edge=0.3):
    d = np.linalg.norm((P - np.array(c)) / np.array(r), axis=1)
    return smooth01((1 + edge - d) / (2 * edge))


def paint(obj, pal, feats, ear=False):
    me = obj.data
    n = len(me.vertices)
    P = np.empty(n * 3)
    me.vertices.foreach_get("co", P)
    P = P.reshape(n, 3)
    if ear:
        # to world space so masks line up
        M = np.array(obj.matrix_world)
        P = (np.c_[P, np.ones(n)] @ M.T)[:, :3]
    fur = np.array(lin(pal["fur"]))
    dark = np.array(lin(pal["dark"]))
    white = np.array(lin(pal["white"]))
    col = np.tile(fur, (n, 1))
    # darker saddle on top / back
    back = smooth01((P[:, 1] + 0.15) / 0.9) * 0.55 + smooth01((P[:, 2] - 2.05) / 0.35) * 0.3
    col = col * (1 - back[:, None]) + dark * back[:, None]
    w = np.zeros(n)
    marks = pal["marks"]
    if "muzzle" in marks:
        w = np.maximum(w, blob_mask(P, (0, -0.82, 1.27), (0.46, 0.45, 0.33), 0.35))
        w = np.maximum(w, blob_mask(P, (0, -0.62, 1.08), (0.3, 0.4, 0.2), 0.4))
    if "cheeks" in marks:
        for s in (-1, 1):
            w = np.maximum(w, blob_mask(P, (0.5 * s, -0.55, 1.3), (0.36, 0.4, 0.3), 0.4))
    if "brows" in marks:
        for s in (-1, 1):
            w = np.maximum(w, blob_mask(P, (0.33 * s, -0.68, 1.86), (0.1, 0.2, 0.08), 0.5))
    if "blaze" in marks:
        w = np.maximum(w, blob_mask(P, (0, -0.8, 1.75), (0.1, 0.5, 0.42), 0.35))
    if "chest" in marks:
        w = np.maximum(w, blob_mask(P, (0, -0.52, 0.72), (0.4, 0.45, 0.48), 0.35))
    if "paws" in marks:
        w = np.maximum(w, smooth01((0.2 - P[:, 2]) / 0.1) * (P[:, 1] < 0.05))
        w = np.maximum(w, blob_mask(P, (1.02, -0.32, 1.22), (0.24, 0.3, 0.24), 0.3))
    if "tail_tip" in marks:
        w = np.maximum(w, blob_mask(P, (-0.53, 0.86, 1.33), (0.15, 0.15, 0.15), 0.4))
    col = col * (1 - w[:, None]) + white * w[:, None]
    blush = np.array(lin("#F59C9C"))
    for s in (-1, 1):
        bw = 0.45 * blob_mask(P, (0.5 * s, -0.62, 1.42), (0.17, 0.3, 0.12), 0.6)
        col = col * (1 - bw[:, None]) + blush * bw[:, None]
    if "patch" in marks:
        pw = blob_mask(P, (-0.36, -0.75, 1.66), (0.3, 0.4, 0.27), 0.3)
        pc = np.array(lin(pal["ear"]))
        col = col * (1 - pw[:, None]) + pc * pw[:, None]
    if ear:
        ec = np.array(lin(pal["ear"]))
        col = np.tile(ec, (n, 1))
        inner = np.zeros(n)
        if pal["ears"] == "pointy":
            Pl = np.empty(n * 3)
            me.vertices.foreach_get("co", Pl)
            Pl = Pl.reshape(n, 3)
            t = (Pl[:, 2] / 0.42 + 1) * 0.5
            half = 0.3 * np.clip(1 - t, 1e-3, 1) ** 0.85
            ratio = np.abs(Pl[:, 0]) / half
            inner = smooth01(-Pl[:, 1] / 0.03) * smooth01((0.72 - ratio) / 0.25) * smooth01((0.85 - t) / 0.2)
            pink = np.array(lin("#F4A9A6"))
            col = col * (1 - inner[:, None]) + pink * inner[:, None]
    a = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.c_[col, np.ones(n)].ravel())
    furm = np.ones(n)
    flen = np.ones(n)
    for (c, r) in feats:      # bare spots around eyes / nose / mouth
        d = np.linalg.norm(P - np.array(c), axis=1) / r
        furm = np.minimum(furm, smooth01((d - 0.92) / 0.35))
        flen = np.minimum(flen, 0.35 + 0.65 * smooth01((d - 1.0) / 1.2))
    # shorter fur on the muzzle, fluffier cheeks/chest
    flen *= 1 - 0.45 * blob_mask(P, (0, -0.85, 1.3), (0.4, 0.4, 0.3), 0.4)
    flen *= 1 + 0.5 * blob_mask(P, (0, -0.45, 0.85), (0.5, 0.4, 0.4), 0.5)
    if ear:
        furm *= 1 - 0.9 * inner
    for nm, vals in (("fur", furm), ("flen", flen)):
        fa = me.attributes.new(nm, "FLOAT", "POINT")
        fa.data.foreach_set("value", vals)
    me.color_attributes.active_color = a


# --------------------------------------------------------------------------- fur (geometry nodes)
def sock(node, name, out=False):
    socks = node.outputs if out else node.inputs
    for s in socks:
        if s.name == name and getattr(s, "enabled", True):
            return s
    raise KeyError(name)


def fur_group(surf, hair_mat, density, length, radius):
    ng = bpy.data.node_groups.new("Fur", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    N.new("NodeGroupInput")
    go = N.new("NodeGroupOutput")
    oi = N.new("GeometryNodeObjectInfo")
    oi.transform_space = "RELATIVE"
    sock(oi, "Object").default_value = surf
    src = sock(oi, "Geometry", True)

    fur_attr = N.new("GeometryNodeInputNamedAttribute")
    fur_attr.data_type = "FLOAT"
    sock(fur_attr, "Name").default_value = "fur"
    rnd = N.new("FunctionNodeRandomValue")
    rnd.data_type = "BOOLEAN"
    L.new(sock(fur_attr, "Attribute", True), sock(rnd, "Probability"))

    dist = N.new("GeometryNodeDistributePointsOnFaces")
    dist.distribute_method = "RANDOM"
    L.new(src, sock(dist, "Mesh"))
    L.new(sock(rnd, "Value", True), sock(dist, "Selection"))
    sock(dist, "Density").default_value = density

    line = N.new("GeometryNodeCurvePrimitiveLine")
    sock(line, "End").default_value = (0, 0, 1)
    res = N.new("GeometryNodeResampleCurve")
    L.new(sock(line, "Curve", True), sock(res, "Curve"))
    sock(res, "Count").default_value = 5

    align = N.new("FunctionNodeAlignRotationToVector")
    align.axis = "Z"
    L.new(sock(dist, "Normal", True), sock(align, "Vector"))

    flen = N.new("GeometryNodeInputNamedAttribute")
    flen.data_type = "FLOAT"
    sock(flen, "Name").default_value = "flen"
    rlen = N.new("FunctionNodeRandomValue")
    rlen.data_type = "FLOAT"
    sock(rlen, "Min").default_value = 0.7 * length
    sock(rlen, "Max").default_value = 1.25 * length
    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    L.new(sock(flen, "Attribute", True), mul.inputs[0])
    L.new(sock(rlen, "Value", True), mul.inputs[1])

    inst = N.new("GeometryNodeInstanceOnPoints")
    L.new(sock(dist, "Points", True), sock(inst, "Points"))
    L.new(sock(res, "Curve", True), sock(inst, "Instance"))
    L.new(sock(align, "Rotation", True), sock(inst, "Rotation"))
    L.new(mul.outputs[0], sock(inst, "Scale"))

    real = N.new("GeometryNodeRealizeInstances")
    L.new(sock(inst, "Instances", True), sock(real, "Geometry"))

    # droop: tips fall down/back a little, scaled by strand length
    sp = N.new("GeometryNodeSplineParameter")
    sq = N.new("ShaderNodeMath")
    sq.operation = "POWER"
    sq.inputs[1].default_value = 2.0
    L.new(sock(sp, "Factor", True), sq.inputs[0])
    vscale = N.new("ShaderNodeVectorMath")
    vscale.operation = "SCALE"
    vscale.inputs[0].default_value = (0, 0.35 * length, -0.75 * length)
    L.new(sq.outputs[0], sock(vscale, "Scale"))
    setp = N.new("GeometryNodeSetPosition")
    L.new(sock(real, "Geometry", True), sock(setp, "Geometry"))
    L.new(vscale.outputs[0], sock(setp, "Offset"))

    # taper
    tap = N.new("ShaderNodeMapRange")
    L.new(sock(sp, "Factor", True), tap.inputs["Value"])
    tap.inputs["To Min"].default_value = radius
    tap.inputs["To Max"].default_value = radius * 0.15
    rad = N.new("GeometryNodeSetCurveRadius")
    L.new(sock(setp, "Geometry", True), sock(rad, "Curve"))
    L.new(tap.outputs["Result"], sock(rad, "Radius"))

    smat = N.new("GeometryNodeSetMaterial")
    L.new(sock(rad, "Curve", True), sock(smat, "Geometry"))
    sock(smat, "Material").default_value = hair_mat

    L.new(sock(smat, "Geometry", True), go.inputs[0])
    return ng


def hair_material():
    m = bpy.data.materials.new("hair")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "col"
    info = nt.nodes.new("ShaderNodeHairInfo")
    ramp = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(info.outputs["Intercept"], ramp.inputs["Value"])
    ramp.inputs["To Min"].default_value = 0.72
    ramp.inputs["To Max"].default_value = 1.12
    mix = nt.nodes.new("ShaderNodeVectorMath")
    mix.operation = "SCALE"
    nt.links.new(a.outputs["Color"], mix.inputs[0])
    nt.links.new(ramp.outputs["Result"], mix.inputs["Scale"])
    nt.links.new(mix.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6
    b.inputs["Specular IOR Level"].default_value = 0.25
    return m


# --------------------------------------------------------------------------- face features
def surface_hit(skin, x, z, y0=-5.0):
    ok, loc, nrm, _ = skin.ray_cast(Vector((x, y0, z)), Vector((0, 1, 0)))
    if not ok:
        raise RuntimeError("no surface at %s,%s" % (x, z))
    return Vector(loc), Vector(nrm)


def eye_material(pal):
    m = bpy.data.materials.new("eye")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["X"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    nt.links.new(comb.outputs[0], ln.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    dark, light = pal["iris"]
    stops = [(0.0, "#050304"), (0.36, "#070405"), (0.42, dark), (0.72, light), (0.83, dark), (0.9, "#0B0607"), (1.0, "#0B0607")]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, c in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(c), 1)
    nt.links.new(ln.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.25
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02
    return m


def face(skin, pal, wink=False, mats=None):
    feats = []
    dark = mats["dark"]
    shine = mats["shine"]
    # eyes
    for s in (-1, 1):
        x, z = 0.37 * s, 1.66
        hit, nrm = surface_hit(skin, x, z)
        nrm = (nrm + Vector((0, -1, 0))).normalized()
        r = 0.2
        if wink and s == 1:
            c = hit + nrm * 0.045
            tube("wink", [c + Vector((-0.16, 0.03, -0.02)), c + Vector((-0.05, -0.01, 0.06)), c + Vector((0.07, -0.01, 0.05)), c + Vector((0.17, 0.03, -0.03))], 0.032, dark, True)
            for dx in (-0.1, 0.0, 0.1):
                tube("lash", [c + Vector((dx * 0.9, -0.01, 0.055 - abs(dx) * 0.3)), c + Vector((dx * 1.15, -0.02, 0.12 - abs(dx) * 0.35))], 0.012, dark)
            feats.append((tuple(hit), 0.17))
            continue
        center = hit - nrm * r * 0.42
        ellipsoid("eye", center, (r, r * 0.95, r * 1.14), mats["eye"], look_rot(nrm))
        front = center + nrm * r * 0.97
        side = Vector((1, 0, 0))
        ellipsoid("hl_big", front + side * (-0.05) + Vector((0, 0, 0.065)), (0.05, 0.02, 0.06), shine, look_rot(nrm), 24)
        ellipsoid("hl_small", front + side * 0.06 + Vector((0, 0, -0.07)), (0.022, 0.01, 0.022), shine, look_rot(nrm), 16)
        feats.append((tuple(hit), r * 1.05))
    # nose
    nh, nn = surface_hit(skin, 0, 1.48)
    nose_c = nh + nn * 0.02 + Vector((0, 0, 0))
    ellipsoid("nose", nose_c, (0.15, 0.1, 0.095), mats["nose"], None, 48)
    ellipsoid("nose_hl", nose_c + Vector((-0.04, -0.085, 0.045)), (0.045, 0.012, 0.022), shine, None, 16)
    for s in (-1, 1):
        ellipsoid("nostril", nose_c + Vector((0.05 * s, -0.08, -0.03)), (0.026, 0.02, 0.014), mats["nostril"], None, 16)
    feats.append((tuple(nh), 0.17))
    # mouth: philtrum + smile + open mouth with tongue
    m0, _ = surface_hit(skin, 0, 1.33)
    pts = [m0 + Vector((0, -0.01, 0.07)), m0 + Vector((0, -0.01, -0.02))]
    tube("philtrum", pts, 0.014, dark)
    smile = []
    for x, z in [(-0.2, 1.33), (-0.12, 1.27), (-0.04, 1.29), (0.0, 1.31)]:
        h, _ = surface_hit(skin, x, z)
        smile.append(h + Vector((0, -0.006, 0)))
    tube("smile_l", smile, 0.014, dark)
    tube("smile_r", [Vector((-p.x, p.y, p.z)) for p in smile], 0.014, dark)
    mh, mn = surface_hit(skin, 0, 1.2)
    ellipsoid("mouth", mh - mn * 0.02, (0.11, 0.06, 0.07), mats["mouth"], look_rot(mn), 32)
    ellipsoid("tongue", mh + Vector((0, -0.02, -0.035)), (0.08, 0.05, 0.075), mats["tongue"], look_rot(mn), 32)
    feats.append((tuple(m0), 0.12))
    feats.append((tuple(mh), 0.12))
    # blush (soft, emission-free, just tinted skin bumps hidden under fur)
    return feats


# --------------------------------------------------------------------------- build / render
def build(pal_name="golden", body=True, wave=False, wink=False, fur=True, clay=False):
    pal = PALETTES[pal_name]
    mats = {
        "skin": principled("skin", "#ffffff", 0.7, attr="col"),
        "dark": principled("dark", "#2A1A1A", 0.3),
        "shine": principled("shine", "#FFFFFF", 0.2, emission=6.0),
        "nose": principled("nose", "#2A1D1E", 0.35, coat=0.6),
        "nostril": principled("nostril", "#0B0707", 0.6),
        "mouth": principled("mouth", "#5B1E24", 0.5),
        "tongue": principled("tongue", "#F0788A", 0.35, coat=0.4),
        "eye": eye_material(pal),
    }
    if clay:
        mats["skin"] = principled("clay", "#D9C7B8", 0.6)
    skin = sculpt(body, wave)
    skin.data.materials.append(mats["skin"])
    feats = face(skin, pal, wink, mats)
    ears = [ear_mesh("ear", pal["ears"], s, mats["skin"]) for s in (-1, 1)]
    paint(skin, pal, feats)
    for e in ears:
        paint(e, pal, [], ear=True)
    if fur and not clay:
        hm = hair_material()
        for o in [skin] + ears:
            hc = bpy.data.hair_curves.new(o.name + "_fur")
            hc.materials.append(hm)
            fo = link(bpy.data.objects.new(o.name + "_fur", hc))
            mod = fo.modifiers.new("fur", "NODES")
            mod.node_group = fur_group(o, hm, density=16000, length=0.055, radius=0.0042)
    return skin


def setup_render(res, ortho, tz, yaw=-8.0, pitch=7.0, flat=False):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.hair_type = "STRIP"
    sc.render.hair_subdiv = 1
    try:
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
    except TypeError:
        sc.view_settings.view_transform = "Standard"
    if flat:
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
    sc.eevee.taa_render_samples = 96
    for attr, val in (("use_raytracing", True), ("use_gtao", True), ("use_shadows", True)):
        if hasattr(sc.eevee, attr):
            setattr(sc.eevee, attr, val)
    world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*lin("#FFE9D6"), 1)
    bg.inputs["Strength"].default_value = 0.0 if flat else 0.55

    cam_d = bpy.data.cameras.new("cam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = ortho
    cam = link(bpy.data.objects.new("cam", cam_d))
    d = 12.0
    yr, pr = math.radians(yaw), math.radians(pitch)
    cam.location = (d * math.sin(yr) * math.cos(pr), -d * math.cos(yr) * math.cos(pr), tz + d * math.sin(pr))
    cam.rotation_euler = (math.radians(90) - pr, 0, yr)
    sc.camera = cam
    if flat:
        return

    def light(name, loc, energy, size, color):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.size = size
        ld.color = lin(color)
        lo = link(bpy.data.objects.new(name, ld))
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, tz)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    light("key", (-4, -6, 6), 850, 6, "#FFF1E0")
    light("fill", (5, -5, 2), 260, 7, "#FFE6EE")
    light("rim_l", (-4, 5, 4), 900, 3, "#FFF6E8")
    light("rim_r", (4, 5, 3), 700, 3, "#E8F0FF")
    light("bounce", (0, -3, -3), 200, 6, "#FFE0C0")


def render(name):
    path = os.path.join(OUT, name)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("WROTE", path)


def shot(name, pal="golden", res=512, body=False, ortho=2.9, tz=1.58, **kw):
    clear_scene()
    build(pal, body=body, **kw)
    setup_render(res, ortho, tz)
    render(name)


def silhouette(name, res=256):
    clear_scene()
    build("golden", body=False, fur=False)
    white = principled("flat", "#000000", 1.0)
    white.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, 1, 1, 1)
    white.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.0
    for o in bpy.context.scene.objects:
        if o.type in ("MESH", "CURVE"):
            o.data.materials.clear()
            o.data.materials.append(white)
    setup_render(res, 2.9, 1.58, flat=True)
    render(name)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    want = lambda n: (not args and n != "clay") or n in args
    if want("clay"):
        shot("_clay_face.png", clay=True, res=384)
        shot("_clay_full.png", body=True, wave=True, ortho=3.5, tz=1.2, clay=True, res=384)
    if want("face"):
        shot("dog_face.png")
    if want("wink"):
        shot("dog_face_wink.png", "golden", wink=True)
    if want("full"):
        shot("dog_full.png", body=True, wave=True, res=1024, ortho=3.5, tz=1.2)
    if want("avatars"):
        for p in PALETTES:
            shot("avatar_%s.png" % p, p, res=384)
    if want("mask"):
        silhouette("dog_mask.png")
    if want("blend"):
        clear_scene()
        build("golden", body=True, wave=True)
        setup_render(1024, 3.5, 1.2)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "dog.blend"))
