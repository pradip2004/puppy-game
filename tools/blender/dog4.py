"""Premium furry pup in the style of the reference celebration art:
fine dense short fur with colour variation, standing anatomy (legs, feet, arms, tail),
celebration pose blowing a golden trumpet with happy closed eyes, soft cinematic lighting.
Reuses head sculpt / eyes / helpers from dog2.py.

  blender -b -P tools/blender/dog4.py -- [face wink avatars full hero mask blend cycles]
"""
import bpy
import bmesh
import math
import os
import sys

import numpy as np
from mathutils import Vector, Quaternion

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dog2 as d2  # noqa: E402

lin = d2.lin
OUT = d2.OUT
ART = os.path.join(d2.GAME, "art")
os.makedirs(ART, exist_ok=True)
smooth01 = d2.smooth01
blob_mask = d2.blob_mask
ENGINE = {"name": "EEVEE"}
FUR = dict(density=42000, length=0.038, radius=0.0026)


# --------------------------------------------------------------------------- sculpt
def metaball_obj(name, elements):
    """elements: list of (co, surface_radius, size or None). Separate name = separate blend family."""
    mb = bpy.data.metaballs.new(name)
    mb.threshold = 0.6
    mb.resolution = 0.03
    mb.render_resolution = 0.014
    obj = d2.link(bpy.data.objects.new(name, mb))
    for co, r, size in elements:
        e = mb.elements.new(type="ELLIPSOID" if size else "BALL")
        e.co = co
        e.radius = r * d2.MB_FACTOR
        e.stiffness = 4.0
        if size:
            e.size_x, e.size_y, e.size_z = size
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    bpy.data.objects.remove(obj, do_unlink=True)
    for p in me.polygons:
        p.use_smooth = True
    o = d2.link(bpy.data.objects.new(name + "_mesh", me))
    relax(o, 6)
    return o


def relax(o, iterations=8):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for _ in range(iterations):
        bmesh.ops.smooth_laplacian_vert(bm, verts=bm.verts, lambda_factor=0.5, lambda_border=0.0,
                                        use_x=True, use_y=True, use_z=True, preserve_volume=True)
    bm.to_mesh(o.data)
    bm.free()


def chain(a, b, r0, r1, step=0.05):
    a, b = Vector(a), Vector(b)
    n = max(2, int((b - a).length / step) + 1)
    return [(tuple(a.lerp(b, i / (n - 1))), r0 + (r1 - r0) * i / (n - 1), None) for i in range(n)]


def head_elements(blowing=False):
    cheek_r = 0.46 if blowing else 0.4
    cheek_x = 0.45 if blowing else 0.42
    els = [((0, 0.05, 1.64), 0.95, (0.95, 0.9, 0.9))]
    for s in (-1, 1):
        els.append(((cheek_x * s, -0.32, 1.34), cheek_r, None))
        els.append(((0.34 * s, -0.5, 1.82), 0.26, None))
    els += [((0, -0.68, 1.33), 0.4, (1.0, 0.82, 0.74)), ((0, -0.55, 1.5), 0.26, None), ((0, -0.48, 1.14), 0.26, None)]
    return els


def body_elements():
    els = [((0, 0.03, 0.92), 0.34, None),                 # neck
           ((0, -0.02, 0.62), 0.44, (1.0, 0.9, 1.05)),    # chest
           ((0, 0.03, 0.24), 0.52, (1.0, 0.92, 1.0)),     # belly
           ((0, 0.08, -0.02), 0.41, None)]                # hips
    for s in (-1, 1):
        els.append(((0.28 * s, 0.0, -0.2), 0.29, None))                     # thighs
    # tail sweeping up to the left
    pts = [(-0.05, 0.42, -0.02), (-0.2, 0.55, 0.05), (-0.4, 0.62, 0.15), (-0.58, 0.62, 0.32), (-0.68, 0.58, 0.52), (-0.7, 0.52, 0.7)]
    rs = [0.12, 0.115, 0.11, 0.105, 0.1, 0.1]
    for i in range(len(pts) - 1):
        els += chain(pts[i], pts[i + 1], rs[i], rs[i + 1], 0.025)
    return els


def leg_elements(s):
    """Lower leg with knee, calf bulge, slimmer ankle and a long foot."""
    return (chain((0.28 * s, 0.0, -0.26), (0.29 * s, -0.02, -0.36), 0.2, 0.19)
            + [((0.29 * s, 0.01, -0.42), 0.19, None)]                        # calf
            + chain((0.29 * s, -0.02, -0.46), (0.3 * s, -0.05, -0.58), 0.15, 0.115)  # ankle
            + [((0.31 * s, -0.16, -0.67), 0.17, (1.0, 1.5, 0.6))])          # foot


def toe_elements(s):
    """Four separate toe beans at the front of a foot."""
    return [((0.31 * s + dx, -0.47 - 0.035 * (1 - abs(dx) / 0.11), -0.695), 0.07, (1.0, 1.1, 0.85))
            for dx in (-0.11, -0.037, 0.037, 0.11)]


# --------------------------------------------------------------------------- trumpet
def lathe(name, origin, axis, profile, material, segs=64, thick=0.0):
    axis = Vector(axis).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u).normalized()
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for t, r in profile:
        ring = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            ring.append(bm.verts.new(Vector(origin) + axis * t + (u * math.cos(a) + v * math.sin(a)) * r))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(segs):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % segs], rings[i + 1][(k + 1) % segs], rings[i + 1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = d2.link(bpy.data.objects.new(name, me))
    me.materials.append(material)
    if thick:
        sol = o.modifiers.new("thick", "SOLIDIFY")
        sol.thickness = thick
    return o


def cylinder(name, a, b, r, material, segs=48):
    return lathe(name, a, Vector(b) - Vector(a), [(0, 0.0), (0.0, r), ((Vector(b) - Vector(a)).length, r),
                                                   ((Vector(b) - Vector(a)).length, 0.0)], material, segs)


def trumpet(mouth, direction, gold, dark_gold, scale=1.8):
    before = set(bpy.context.scene.objects)
    P = _trumpet(mouth, direction, gold, dark_gold)
    piv = d2.link(bpy.data.objects.new("trumpet", None))
    piv.location = mouth
    bpy.context.view_layer.update()
    for o in set(bpy.context.scene.objects) - before - {piv}:
        o.parent = piv
        o.matrix_parent_inverse = piv.matrix_world.inverted()
    piv.scale = (scale, scale, scale)
    M = Vector(mouth)
    return lambda t, h=0.0, s=0.0: M + (P(t, h, s) - M) * scale


def _trumpet(mouth, direction, gold, dark_gold):
    d = Vector(direction).normalized()
    up = d.cross(Vector((0, 0, 1)).cross(d)).normalized()
    side = d.cross(up).normalized()
    M = Vector(mouth)
    P = lambda t, h=0.0, s=0.0: M + d * t + up * h + side * s
    # mouthpiece + lead pipe
    lathe("mouthpiece", M, d, [(0, 0.0), (0.0, 0.05), (0.03, 0.052), (0.06, 0.03), (0.1, 0.02), (0.1, 0.0)], gold)
    d2.tube("leadpipe", [P(0.1), P(0.42)], 0.02, gold)
    # tuning loop under the lead pipe
    d2.tube("loop", [P(0.62, -0.03), P(0.66, -0.12), P(0.5, -0.17), P(0.22, -0.16), P(0.16, -0.1), P(0.2, -0.05), P(0.42, -0.04)], 0.019, gold)
    # valves
    for i, t in enumerate((0.44, 0.52, 0.6)):
        cylinder("valve%d" % i, P(t, -0.13), P(t, 0.07), 0.034, gold)
        cylinder("vring%d" % i, P(t, 0.065), P(t, 0.085), 0.04, dark_gold)
        cylinder("stem%d" % i, P(t, 0.085), P(t, 0.13), 0.011, gold)
        cylinder("button%d" % i, P(t, 0.13), P(t, 0.145), 0.03, gold)
    # main tube + bell
    d2.tube("main", [P(0.42), P(0.7), P(0.95)], 0.024, gold)
    prof = [(0.0, 0.024)]
    for i in range(1, 25):
        t = i / 24
        prof.append((0.5 * t, 0.024 + 0.27 * t ** 3.4))
    prof.append((0.5, 0.31))
    lathe("bell", P(0.95), d, prof, gold, segs=96, thick=0.006)
    bell_rim = P(1.45)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.305, minor_radius=0.012, location=bell_rim,
                                     rotation=Vector((0, 0, 1)).rotation_difference(d).to_euler())
    rim = bpy.context.active_object
    rim.data.materials.append(gold)
    bpy.ops.object.shade_smooth()
    return P


def gold_material(name, hexcol, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(hexcol), 1)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = rough
    return m


# --------------------------------------------------------------------------- markings
def paint4(obj, pal, feats, hands=(), part="body"):
    me = obj.data
    n = len(me.vertices)
    P = np.empty(n * 3)
    me.vertices.foreach_get("co", P)
    P = P.reshape(n, 3)
    M = np.array(obj.matrix_world)
    P = (np.c_[P, np.ones(n)] @ M.T)[:, :3]
    fur = np.array(lin(pal["fur"]))
    dark = np.array(lin(pal["dark"]))
    white = np.array(lin(pal["white"]))
    col = np.tile(fur, (n, 1))
    back = smooth01((P[:, 1] + 0.1) / 0.8) * 0.5 + smooth01((P[:, 2] - 2.05) / 0.35) * 0.3
    col = col * (1 - back[:, None]) + dark * back[:, None]
    w = np.zeros(n)
    marks = pal["marks"]
    if "muzzle" in marks:
        w = np.maximum(w, blob_mask(P, (0, -0.82, 1.27), (0.48, 0.45, 0.34), 0.35))
        w = np.maximum(w, blob_mask(P, (0, -0.62, 1.08), (0.32, 0.4, 0.22), 0.4))
    if "cheeks" in marks:
        for s in (-1, 1):
            w = np.maximum(w, blob_mask(P, (0.5 * s, -0.55, 1.3), (0.36, 0.4, 0.3), 0.4))
    if "brows" in marks:
        for s in (-1, 1):
            w = np.maximum(w, blob_mask(P, (0.33 * s, -0.68, 1.88), (0.1, 0.2, 0.08), 0.5))
    if "blaze" in marks:
        w = np.maximum(w, blob_mask(P, (0, -0.8, 1.75), (0.1, 0.5, 0.42), 0.35))
    if "chest" in marks:
        w = np.maximum(w, blob_mask(P, (0, -0.42, 0.45), (0.38, 0.45, 0.62), 0.35))
    if "paws" in marks:
        w = np.maximum(w, smooth01((-0.55 - P[:, 2]) / 0.08))
        for h in hands:
            w = np.maximum(w, blob_mask(P, h, (0.21, 0.21, 0.21), 0.35))
    if "tail_tip" in marks:
        w = np.maximum(w, blob_mask(P, (-0.7, 0.52, 0.72), (0.15, 0.15, 0.15), 0.5))
    col = col * (1 - w[:, None]) + white * w[:, None]
    blush = np.array(lin("#F59C9C"))
    for s in (-1, 1):
        bw = 0.4 * blob_mask(P, (0.5 * s, -0.62, 1.42), (0.17, 0.3, 0.12), 0.6)
        col = col * (1 - bw[:, None]) + blush * bw[:, None]
    if "patch" in marks:
        pw = blob_mask(P, (-0.36, -0.75, 1.66), (0.3, 0.4, 0.27), 0.3)
        col = col * (1 - pw[:, None]) + np.array(lin(pal["ear"])) * pw[:, None]
    if part == "ear":
        col = np.tile(np.array(lin(pal["ear"])), (n, 1))
    # natural per-strand colour variation
    wave = (np.sin(7.1 * P[:, 0] + 1.3) + np.sin(8.3 * P[:, 1] + 0.7) + np.sin(6.7 * P[:, 2] + 2.1)) / 3
    col *= (1 + 0.035 * wave)[:, None]
    col = np.clip(col, 0, 1)
    a = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.c_[col, np.ones(n)].ravel())
    furm = np.ones(n)
    flen = np.ones(n)
    for (c, r) in feats:
        dd = np.linalg.norm(P - np.array(c), axis=1) / r
        furm = np.minimum(furm, smooth01((dd - 0.92) / 0.35))
        flen = np.minimum(flen, 0.35 + 0.65 * smooth01((dd - 1.0) / 1.2))
    flen *= 1 - 0.45 * blob_mask(P, (0, -0.85, 1.3), (0.4, 0.4, 0.3), 0.4)
    flen *= 1 + 0.6 * blob_mask(P, (0, -0.4, 0.55), (0.45, 0.4, 0.5), 0.5)       # chest ruff
    flen *= 1 + 0.5 * blob_mask(P, (-0.6, 0.6, 0.45), (0.3, 0.3, 0.4), 0.5)       # fluffy tail
    flen *= 1 - 0.35 * smooth01((-0.58 - P[:, 2]) / 0.06)                          # short on feet
    if part == "toe":
        flen *= 0.3
    for nm, vals in (("fur", furm), ("flen", flen)):
        fa = me.attributes.new(nm, "FLOAT", "POINT")
        fa.data.foreach_set("value", vals)


def add_fur(objs):
    hm = d2.hair_material()
    b = hm.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.5
    b.inputs["Sheen Weight"].default_value = 0.4
    for o in objs:
        hc = bpy.data.hair_curves.new(o.name + "_fur")
        hc.materials.append(hm)
        fo = d2.link(bpy.data.objects.new(o.name + "_fur", hc))
        mod = fo.modifiers.new("fur", "NODES")
        mod.node_group = d2.fur_group(o, hm, **FUR)


# --------------------------------------------------------------------------- faces
def closed_eyes(skin, dark):
    feats = []
    for s in (-1, 1):
        pts = []
        for dx, dz in [(-0.16, 0.05), (-0.08, -0.0), (0.0, -0.02), (0.08, 0.0), (0.16, 0.05)]:
            h, nrm = d2.surface_hit(skin, 0.37 * s + dx * s, 1.66 + dz)
            pts.append(h + nrm * 0.03)
        d2.tube("lid", pts, 0.022, dark, taper=True)
        outer = pts[-1]
        for k, (lx, lz) in enumerate([(0.06, -0.01), (0.07, 0.03)]):
            d2.tube("lash", [outer, outer + Vector((lx * s, -0.01, lz))], 0.009, dark)
        feats.append((tuple(pts[2]), 0.12))
        # brow lifted in joy
        bp = []
        for bx, bz in [(0.22, 1.98), (0.34, 2.02), (0.46, 1.99)]:
            h, nrm = d2.surface_hit(skin, bx * s, bz)
            bp.append(h + nrm * 0.035)
        d2.tube("brow", bp, 0.016, dark, taper=True)
    return feats


def nose(skin, mats):
    nh, nn = d2.surface_hit(skin, 0, 1.48)
    c = nh + nn * 0.02
    d2.ellipsoid("nose", c, (0.15, 0.1, 0.095), mats["nose"], None, 48)
    d2.ellipsoid("nose_hl", c + Vector((-0.04, -0.085, 0.045)), (0.045, 0.012, 0.022), mats["shine"], None, 16)
    for s in (-1, 1):
        d2.ellipsoid("nostril", c + Vector((0.05 * s, -0.08, -0.03)), (0.026, 0.02, 0.014), mats["nostril"], None, 16)
    return [(tuple(nh), 0.17)]


def mats_for(pal):
    return {
        "dark": d2.principled("dark", "#2A1A1A", 0.3),
        "shine": d2.principled("shine", "#FFFFFF", 0.2, emission=6.0),
        "nose": d2.principled("nose", "#2A1D1E", 0.3, coat=0.8),
        "nostril": d2.principled("nostril", "#0B0707", 0.6),
        "mouth": d2.principled("mouth", "#5B1E24", 0.5),
        "tongue": d2.principled("tongue", "#F0788A", 0.35, coat=0.4),
        "eye": d2.eye_material(pal),
        "skin": d2.principled("skin", "#ffffff", 0.7, attr="col"),
    }


# --------------------------------------------------------------------------- builds
def build_head(pal_name, wink=False):
    pal = d2.PALETTES[pal_name]
    mats = mats_for(pal)
    head = metaball_obj("head", head_elements())
    head.data.materials.append(mats["skin"])
    feats = d2.face(head, pal, wink, mats)
    ears = [d2.ear_mesh("ear", pal["ears"], s, mats["skin"]) for s in (-1, 1)]
    paint4(head, pal, feats)
    for e in ears:
        paint4(e, pal, [], part="ear")
    add_fur([head] + ears)


def build_trumpeter(pal_name="golden"):
    pal = d2.PALETTES[pal_name]
    mats = mats_for(pal)
    gold = gold_material("gold", "#F5C04A", 0.16)
    dgold = gold_material("gold_dark", "#C8902A", 0.25)
    body = metaball_obj("body", head_elements(blowing=True) + body_elements())
    body.data.materials.append(mats["skin"])
    feats = closed_eyes(body, mats["dark"]) + nose(body, mats)
    mh, mn = d2.surface_hit(body, 0.0, 1.22)
    mouth = mh + Vector((0, -0.005, 0))
    P = trumpet(mouth, (0.86, -0.26, 0.44), gold, dgold, scale=1.55)
    feats.append((tuple(mh), 0.12))
    # arms (separate families so they don't melt into the face)
    hand_r = P(0.62, 0.07, -0.07)
    hand_l = P(0.3, -0.13, 0.0)
    sh_r, sh_l = Vector((0.36, -0.04, 0.7)), Vector((-0.36, -0.04, 0.7))
    el_r = (sh_r + hand_r) * 0.5 + Vector((0.3, 0.05, -0.16))
    el_l = (sh_l + hand_l) * 0.5 + Vector((-0.24, 0.02, -0.18))
    d = (P(1.0) - P(0.0)).normalized()
    arms, digits = [], []
    for nm, sh, el, hd, fo in (("arm_r", sh_r, el_r, hand_r, Vector((0, -0.13, -0.05))),
                               ("arm_l", sh_l, el_l, hand_l, Vector((0, -0.13, 0.06)))):
        wrist = el.lerp(hd, 0.8)
        els = (chain(sh, el, 0.16, 0.13) + [(tuple(el), 0.135, None)]          # upper arm + elbow
               + chain(el, wrist, 0.13, 0.085) + chain(wrist, hd, 0.085, 0.11)  # forearm -> wrist
               + [(tuple(hd), 0.12, (1.0, 1.0, 0.85))])                         # paw
        a = metaball_obj(nm, els)
        a.data.materials.append(mats["skin"])
        arms.append(a)
        for i, k in enumerate((-1.5, -0.5, 0.5, 1.5)):
            f = metaball_obj("%s_f%d" % (nm, i), [(tuple(hd + d * (k * 0.062) + fo), 0.056, (1.0, 1.0, 1.2))])
            f.data.materials.append(mats["skin"])
            digits.append(f)
    legs = []
    for s in (-1, 1):
        lg = metaball_obj("leg%d" % s, leg_elements(s))
        lg.data.materials.append(mats["skin"])
        legs.append(lg)
        for i, te in enumerate(toe_elements(s)):
            tz = metaball_obj("toe%d_%d" % (s, i), [te])
            tz.data.materials.append(mats["skin"])
            digits.append(tz)
    ears = [d2.ear_mesh("ear", pal["ears"], s, mats["skin"]) for s in (-1, 1)]
    paint4(body, pal, feats, (tuple(hand_r), tuple(hand_l)))
    for a in arms + legs:
        paint4(a, pal, [], (tuple(hand_r), tuple(hand_l)))
    for t in digits:
        paint4(t, pal, [], (tuple(hand_r), tuple(hand_l)), part="toe")
    for e in ears:
        paint4(e, pal, [], part="ear")
    add_fur([body] + arms + legs + digits + ears)


# --------------------------------------------------------------------------- render
def setup(res, ortho, tz, yaw=-14.0, pitch=6.0, samples=96, cx=0.0):
    d2.setup_render(res, ortho, tz, yaw, pitch)
    sc = bpy.context.scene
    sc.camera.location.x += cx
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    for o in list(sc.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)
    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*lin("#FFE3C4"), 1)
    bg.inputs["Strength"].default_value = 0.32
    if ENGINE["name"] == "CYCLES":
        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.samples = samples
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
        sc.cycles.denoising_prefilter = "ACCURATE"
        sc.cycles.adaptive_threshold = 0.006
        sc.cycles.use_adaptive_sampling = True
        sc.render.film_transparent = True
    else:
        sc.eevee.taa_render_samples = samples

    def light(name, loc, energy, size, color):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.size = size
        ld.color = lin(color)
        lo = d2.link(bpy.data.objects.new(name, ld))
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, tz)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    light("key", (-4.5, -6, 6), 720, 5, "#FFEBD6")
    light("fill", (6, -5, 1), 170, 8, "#FFE1EA")
    light("rim_l", (-4.5, 5, 5), 1300, 3, "#FFD9A6")
    light("rim_r", (4.5, 5, 4), 1100, 3, "#FFF2DC")
    light("bounce", (0, -4, -4), 200, 8, "#FFD7B0")


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("WROTE", path)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "cycles" in args:
        ENGINE["name"] = "CYCLES"
    default = ["face", "wink", "avatars", "full", "mask", "blend"]
    want = lambda n: n in [a for a in args if a != "cycles"] or (not [a for a in args if a != "cycles"] and n in default)
    if want("face"):
        d2.clear_scene(); build_head("golden"); setup(768, 2.9, 1.58); render(os.path.join(OUT, "dog_face.png"))
    if want("wink"):
        d2.clear_scene(); build_head("golden", wink=True); setup(768, 2.9, 1.58); render(os.path.join(OUT, "dog_face_wink.png"))
    if want("avatars"):
        for p in d2.PALETTES:
            d2.clear_scene(); build_head(p); setup(512, 2.9, 1.58); render(os.path.join(OUT, "avatar_%s.png" % p))
    if want("full"):
        d2.clear_scene(); build_trumpeter(); setup(1024, 4.3, 0.95, cx=0.42, samples=256); render(os.path.join(OUT, "dog_full.png"))
    if want("hero"):
        d2.clear_scene(); build_trumpeter(); setup(3840, 4.3, 0.95, samples=256, cx=0.42); render(os.path.join(ART, "dog_hero_4k.png"))
    if want("mask"):
        d2.silhouette("dog_mask.png")
    if want("blend"):
        d2.clear_scene(); build_trumpeter(); setup(1024, 4.3, 0.95, cx=0.42, samples=256)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(d2.HERE, "dog.blend"))
