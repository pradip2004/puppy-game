"""Animated pup loops for the win / lose screens (rendered as PNG frame sequences).

  win : the trumpet pup swaying to its tune - body sway + bounce, wagging tail, flopping ears
  sad : a teary pup hugging a golden bone - sobbing shoulders, tears running down, droopy ears

  blender -b -P tools/blender/dog5.py -- win|sad [cycles] [frames=32] [res=640] [preview]
Frames go to assets/anim/<name>/f_00.png ... (preview: one frame to art/_anim_<name>.png)
"""
import bpy
import math
import os
import sys

from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dog2 as d2  # noqa: E402
import dog4 as d4  # noqa: E402

lin = d2.lin
ANIM = os.path.join(d2.GAME, "assets", "anim")
ART = os.path.join(d2.GAME, "art")
TAIL_BASE = Vector((-0.05, 0.42, -0.02))
FEET = Vector((0, -0.05, -0.72))


# --------------------------------------------------------------------------- shared pieces
def body_no_tail():
    return [e for e in d4.body_elements() if e[0][1] < 0.3]


def tail_obj(mat):
    pts = [(-0.05, 0.42, -0.02), (-0.2, 0.55, 0.05), (-0.4, 0.62, 0.15), (-0.58, 0.62, 0.32), (-0.68, 0.58, 0.52), (-0.7, 0.52, 0.7)]
    rs = [0.12, 0.115, 0.11, 0.105, 0.1, 0.1]
    els = []
    for i in range(len(pts) - 1):
        els += d4.chain(pts[i], pts[i + 1], rs[i], rs[i + 1], 0.025)
    t = d4.metaball_obj("tail", els)
    t.data.transform(Matrix.Translation(-TAIL_BASE))
    t.location = TAIL_BASE
    t.data.materials.append(mat)
    return t


def legs_and_toes(mat):
    legs, toes = [], []
    for s in (-1, 1):
        lg = d4.metaball_obj("leg%d" % s, d4.leg_elements(s))
        lg.data.materials.append(mat)
        legs.append(lg)
        for i, te in enumerate(d4.toe_elements(s)):
            tz = d4.metaball_obj("toe%d_%d" % (s, i), [te])
            tz.data.materials.append(mat)
            toes.append(tz)
    return legs, toes


def arm(name, sh, el, hd, mat, finger_dir, finger_off):
    wrist = el.lerp(hd, 0.8)
    els = (d4.chain(sh, el, 0.16, 0.13) + [(tuple(el), 0.135, None)]
           + d4.chain(el, wrist, 0.13, 0.085) + d4.chain(wrist, hd, 0.085, 0.11)
           + [(tuple(hd), 0.12, (1.0, 1.0, 0.85))])
    a = d4.metaball_obj(name, els)
    a.data.materials.append(mat)
    fingers = []
    for i, k in enumerate((-1.5, -0.5, 0.5, 1.5)):
        f = d4.metaball_obj("%s_f%d" % (name, i), [(tuple(hd + finger_dir * (k * 0.062) + finger_off), 0.056, (1.0, 1.0, 1.2))])
        f.data.materials.append(mat)
        fingers.append(f)
    return a, fingers


def root_parent(objs):
    root = d2.link(bpy.data.objects.new("root", None))
    root.location = FEET
    bpy.context.view_layer.update()
    inv = root.matrix_world.inverted()
    for o in objs:
        if o.parent is None:
            o.parent = root
            o.matrix_parent_inverse = inv
    return root


def tear_material():
    m = bpy.data.materials.new("tear")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin("#BFE2FF"), 1)
    b.inputs["Roughness"].default_value = 0.03
    b.inputs["Transmission Weight"].default_value = 0.85
    b.inputs["IOR"].default_value = 1.33
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Emission Color"].default_value = (*lin("#BFE3FF"), 1)
    b.inputs["Emission Strength"].default_value = 0.6
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    return m


# --------------------------------------------------------------------------- blinking eyes
BLINK_START = 20          # frame where the blink begins (32-frame loop): half, closed, closed, half


def blink_setup(body, dark):
    """Open eyes come from d2.face; add happy closed-lid arcs (hidden until the blink)."""
    eyes = [o for o in bpy.context.scene.objects if o.name.split(".")[0] in ("eye", "hl_big", "hl_small")]
    lids = []
    for s in (-1, 1):
        pts = []
        for dx, dz in [(-0.17, 0.0), (-0.09, -0.045), (0.0, -0.06), (0.09, -0.045), (0.17, 0.0)]:
            h, n = d2.surface_hit(body, 0.37 * s + dx * s, 1.66 + dz)
            pts.append(h + n * 0.05)
        lids.append(d2.tube("blink", pts, 0.024, dark, taper=True))
        outer = pts[-1]
        for lx, lz in [(0.06, -0.01), (0.07, 0.03)]:
            lids.append(d2.tube("blash", [outer, outer + Vector((lx * s, -0.01, lz))], 0.009, dark))
    for o in lids:
        o.hide_render = True
    return {"eyes": eyes, "eye_scale": {o.name: tuple(o.scale) for o in eyes}, "lids": lids}


def blink(rig, t, frames=32):
    if "eyes" not in rig:
        return
    k = int(round(t * frames)) - BLINK_START
    state = "half" if k in (0, 3) else "closed" if k in (1, 2) else "open"
    for o in rig["eyes"]:
        sx, sy, sz = rig["eye_scale"][o.name]
        is_eye = o.name.split(".")[0] == "eye"
        o.hide_render = state == "closed" or (not is_eye and state == "half")
        o.scale = (sx, sy, sz * (0.42 if (state == "half" and is_eye) else 1.0))
    for o in rig["lids"]:
        o.hide_render = state != "closed"


def drop_mouth():
    """Remove d2.face's smile/tongue (the trumpet pup's mouth is on the mouthpiece)."""
    for o in list(bpy.context.scene.objects):
        if o.name.split(".")[0] in ("philtrum", "smile_l", "smile_r", "mouth", "tongue"):
            bpy.data.objects.remove(o, do_unlink=True)


# --------------------------------------------------------------------------- win: trumpet pup
def build_win():
    pal = d2.PALETTES["golden"]
    mats = d4.mats_for(pal)
    skin = mats["skin"]
    gold = d4.gold_material("gold", "#F5C04A", 0.16)
    dgold = d4.gold_material("gold_dark", "#C8902A", 0.25)
    before = set(bpy.context.scene.objects)
    body = d4.metaball_obj("body", d4.head_elements(blowing=True) + body_no_tail())
    body.data.materials.append(skin)
    feats = d2.face(body, pal, False, mats)          # open sparkly eyes (+ nose); mouth removed below
    drop_mouth()
    happy_brows(body, mats["dark"])
    eye_rig = blink_setup(body, mats["dark"])
    mh, _ = d2.surface_hit(body, 0.0, 1.22)
    P = d4.trumpet(mh + Vector((0, -0.005, 0)), (0.86, -0.26, 0.44), gold, dgold, scale=1.55)
    feats.append((tuple(mh), 0.12))
    hand_r, hand_l = P(0.62, 0.07, -0.07), P(0.3, -0.13, 0.0)
    sh_r, sh_l = Vector((0.36, -0.04, 0.7)), Vector((-0.36, -0.04, 0.7))
    d = (P(1.0) - P(0.0)).normalized()
    ar, fr = arm("arm_r", sh_r, (sh_r + hand_r) * 0.5 + Vector((0.3, 0.05, -0.16)), hand_r, skin, d, Vector((0, -0.13, -0.05)))
    al, fl = arm("arm_l", sh_l, (sh_l + hand_l) * 0.5 + Vector((-0.24, 0.02, -0.18)), hand_l, skin, d, Vector((0, -0.13, 0.06)))
    legs, toes = legs_and_toes(skin)
    tail = tail_obj(skin)
    ears = [d2.ear_mesh("ear", pal["ears"], s, skin) for s in (-1, 1)]
    hands = (tuple(hand_r), tuple(hand_l))
    d4.paint4(body, pal, feats, hands)
    for o in [ar, al] + legs:
        d4.paint4(o, pal, [], hands)
    for o in fr + fl + toes:
        d4.paint4(o, pal, [], hands, part="toe")
    d4.paint4(tail, pal, [], hands)
    for e in ears:
        d4.paint4(e, pal, [], part="ear")
    d4.add_fur([body, ar, al, tail] + legs + fr + fl + toes + ears)
    parts = [o for o in set(bpy.context.scene.objects) - before if not o.name.endswith("_fur") and o.parent is None]
    root = root_parent(parts)
    rig = {"root": root, "tail": tail, "ears": ears, "ear_rot": [tuple(e.rotation_euler) for e in ears], "drops": []}
    rig.update(eye_rig)
    return rig


def pose_win(rig, t):
    w = 2 * math.pi * t
    root = rig["root"]
    root.rotation_euler = (0, math.radians(4.5) * math.sin(w), math.radians(3) * math.sin(w))
    root.location = FEET + Vector((0, 0, 0.035 * (1 - math.cos(2 * w)) / 2))
    sq = 0.014 * math.sin(2 * w)
    root.scale = (1 - sq * 0.5, 1 - sq * 0.5, 1 + sq)
    rig["tail"].rotation_euler = (0, math.radians(8) * math.sin(2 * w), math.radians(28) * math.sin(2 * w))
    for e, r0, s in zip(rig["ears"], rig["ear_rot"], (-1, 1)):
        e.rotation_euler = (r0[0] + math.radians(7) * math.sin(2 * w + 1.2), r0[1] + s * math.radians(5) * math.sin(2 * w + 0.6), r0[2])
    blink(rig, t)


# --------------------------------------------------------------------------- sad: teary pup hugging a bone
def sad_face(skin, pal, mats):
    feats = []
    dark, shine = mats["dark"], mats["shine"]
    tear = tear_material()
    tears = []
    for s in (-1, 1):
        x, z = 0.37 * s, 1.64
        hit, nrm = d2.surface_hit(skin, x, z)
        nrm = (nrm + Vector((0, -1, 0))).normalized()
        r = 0.2
        center = hit - nrm * r * 0.42
        d2.ellipsoid("eye", center, (r, r * 0.95, r * 1.14), mats["eye"], d2.look_rot(nrm))
        front = center + nrm * r * 0.97
        d2.ellipsoid("hl_big", front + Vector((-0.06, 0, 0.07)), (0.06, 0.02, 0.07), shine, d2.look_rot(nrm), 24)
        d2.ellipsoid("hl_small", front + Vector((0.07, 0, -0.06)), (0.026, 0.01, 0.026), shine, d2.look_rot(nrm), 16)
        # welling tears: a glossy water lens along the lower lid
        d2.ellipsoid("tear_well", front + Vector((0, 0.03, -0.13)), (0.17, 0.05, 0.06), tear, d2.look_rot(nrm), 32)
        feats.append((tuple(hit), r * 1.05))
        # worried brows: inner ends raised
        bp = []
        for bx, bz in [(0.2, 2.06), (0.33, 2.01), (0.46, 1.94)]:
            h, n = d2.surface_hit(skin, bx * s, bz)
            bp.append(h + n * 0.035)
        d2.tube("brow", bp, 0.018, dark, taper=True)
        # tear track down the cheek (sampled on the surface)
        path = []
        for k in range(9):
            u = k / 8
            px, pz = (0.4 + 0.1 * u) * s, 1.48 - 0.42 * u
            h, n = d2.surface_hit(skin, px, pz)
            path.append((h + n * 0.04, n))
        d2.tube("streak", [p for p, _ in path], 0.011, tear)
        tears.append(path)
    feats += d4.nose(skin, mats)
    # wobbly frown
    pts = []
    for x, z in [(-0.19, 1.22), (-0.11, 1.285), (-0.04, 1.3), (0.04, 1.3), (0.11, 1.285), (0.19, 1.22)]:
        h, n = d2.surface_hit(skin, x, z)
        pts.append(h + n * 0.012)
    d2.tube("frown", pts, 0.016, dark)
    m0, _ = d2.surface_hit(skin, 0, 1.3)
    feats.append((tuple(m0), 0.14))
    drops = []
    for path in tears:
        drop = d2.ellipsoid("drop", path[0][0], (0.045, 0.04, 0.06), tear, None, 24)
        drops.append((drop, path))
    return feats, drops


def golden_bone(center, tilt_deg, length=1.0):
    m = d2.principled("bone_gold", "#F6B63E", 0.25, coat=0.8)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = 0.1
    ax = Vector((math.sin(math.radians(tilt_deg)), 0, math.cos(math.radians(tilt_deg))))
    c = Vector(center)
    a0, a1 = c - ax * length * 0.5, c + ax * length * 0.5
    d2.tube("bone_shaft", [a0, a1], 0.11, m)
    side = ax.cross(Vector((0, 1, 0))).normalized()
    for end in (a0, a1):
        for s in (-1, 1):
            d2.ellipsoid("bone_knob", end + side * s * 0.1 + (end - c).normalized() * 0.03, (0.15, 0.13, 0.15), m, None, 40)
    return ax


def build_sad():
    pal = d2.PALETTES["golden"]
    mats = d4.mats_for(pal)
    skin = mats["skin"]
    before = set(bpy.context.scene.objects)
    body = d4.metaball_obj("body", d4.head_elements() + body_no_tail())
    body.data.materials.append(skin)
    feats, drops = sad_face(body, pal, mats)
    bone_c = Vector((0.0, -0.74, 0.42))
    ax = golden_bone(bone_c, 12)
    hand_l = bone_c + ax * 0.14 + Vector((-0.1, -0.1, 0))
    hand_r = bone_c - ax * 0.12 + Vector((0.11, -0.1, 0))
    sh_r, sh_l = Vector((0.36, -0.04, 0.7)), Vector((-0.36, -0.04, 0.7))
    ar, fr = arm("arm_r", sh_r, Vector((0.52, -0.34, 0.36)), hand_r, skin, ax, Vector((-0.05, -0.08, 0)))
    al, fl = arm("arm_l", sh_l, Vector((-0.52, -0.36, 0.52)), hand_l, skin, ax, Vector((0.05, -0.08, 0)))
    legs, toes = legs_and_toes(skin)
    tail = tail_obj(skin)
    ears = [d2.ear_mesh("ear", pal["ears"], s, skin) for s in (-1, 1)]
    for e, s in zip(ears, (-1, 1)):       # droopy ears
        e.rotation_euler.y += math.radians(10) * s
        e.location.z -= 0.06
    hands = (tuple(hand_r), tuple(hand_l))
    d4.paint4(body, pal, feats, hands)
    for o in [ar, al] + legs:
        d4.paint4(o, pal, [], hands)
    for o in fr + fl + toes:
        d4.paint4(o, pal, [], hands, part="toe")
    d4.paint4(tail, pal, [], hands)
    for e in ears:
        d4.paint4(e, pal, [], part="ear")
    d4.add_fur([body, ar, al, tail] + legs + fr + fl + toes + ears)
    parts = [o for o in set(bpy.context.scene.objects) - before
             if not o.name.endswith("_fur") and o.parent is None and not o.name.startswith("drop")]
    root = root_parent(parts + [dr for dr, _ in drops])
    return {"root": root, "tail": tail, "ears": ears, "ear_rot": [tuple(e.rotation_euler) for e in ears], "drops": drops}


def pose_sad(rig, t):
    w = 2 * math.pi * t
    root = rig["root"]
    sob = math.sin(3 * w)
    root.rotation_euler = (math.radians(1.2) * sob, math.radians(2.2) * math.sin(w), 0)
    root.location = FEET + Vector((0, 0, 0.012 * max(0.0, sob)))
    root.scale = (1 + 0.008 * sob, 1, 1 - 0.006 * sob)
    rig["tail"].rotation_euler = (0, 0, math.radians(6) * math.sin(w))
    for e, r0, s in zip(rig["ears"], rig["ear_rot"], (-1, 1)):
        e.rotation_euler = (r0[0] + math.radians(3) * math.sin(3 * w + 0.8), r0[1], r0[2])
    for i, (drop, path) in enumerate(rig["drops"]):
        p = (t * 1.0 + i * 0.5) % 1.0
        f = p * (len(path) - 1)
        k = min(int(f), len(path) - 2)
        u = f - k
        pos = path[k][0].lerp(path[k + 1][0], u)
        drop.matrix_parent_inverse = Matrix.Identity(4)
        drop.location = pos - FEET          # root-local (root rests at FEET, unrotated)
        grow = min(1.0, p * 6.0) * (1.0 - max(0.0, (p - 0.85) / 0.15))
        drop.scale = (0.045 * grow + 1e-4, 0.04 * grow + 1e-4, 0.06 * grow * (1 + 0.5 * p) + 1e-4)


# --------------------------------------------------------------------------- perfect: thumbs-up dancing pup
def happy_brows(skin, dark):
    for s in (-1, 1):
        bp = []
        for bx, bz in [(0.22, 1.98), (0.34, 2.03), (0.47, 2.0)]:
            h, n = d2.surface_hit(skin, bx * s, bz)
            bp.append(h + n * 0.035)
        d2.tube("brow", bp, 0.017, dark, taper=True)


def build_thumbs():
    pal = d2.PALETTES["golden"]
    mats = d4.mats_for(pal)
    skin = mats["skin"]
    before = set(bpy.context.scene.objects)
    body = d4.metaball_obj("body", d4.head_elements() + body_no_tail())
    body.data.materials.append(skin)
    feats = d2.face(body, pal, False, mats)          # big sparkly eyes + open smile with tongue
    happy_brows(body, mats["dark"])
    eye_rig = blink_setup(body, mats["dark"])
    # left paw on the hip
    sh_l = Vector((-0.36, -0.04, 0.7))
    hand_l = Vector((-0.5, -0.12, 0.1))
    al, fl = arm("arm_l", sh_l, Vector((-0.74, -0.02, 0.42)), hand_l, skin, Vector((0, 0, 1)), Vector((0.05, -0.08, 0)))
    # right arm raised: thumbs up beside the face (own pivot at the shoulder so it can pump)
    sh_r = Vector((0.36, -0.04, 0.72))
    el_r = Vector((0.92, -0.22, 0.6))
    fist = Vector((1.26, -0.42, 1.08))
    pivot = d2.link(bpy.data.objects.new("arm_pivot", None))
    pivot.location = sh_r
    bpy.context.view_layer.update()
    wrist = el_r.lerp(fist, 0.78)
    els = (d4.chain(sh_r, el_r, 0.16, 0.13) + [(tuple(el_r), 0.135, None)]
           + d4.chain(el_r, wrist, 0.13, 0.09) + d4.chain(wrist, fist, 0.09, 0.12)
           + [(tuple(fist), 0.135, (0.95, 0.9, 1.12))])
    ar = d4.metaball_obj("arm_r", els)
    ar.data.materials.append(skin)
    digits = []
    th = d4.metaball_obj("thumb", d4.chain(fist + Vector((-0.03, -0.04, 0.11)), fist + Vector((-0.06, -0.07, 0.33)), 0.07, 0.062, 0.02))
    th.data.materials.append(skin)
    digits.append(th)
    for k, dz in enumerate((-0.09, -0.03, 0.03, 0.09)):     # curled fingers facing the camera
        f = d4.metaball_obj("curl%d" % k, [(tuple(fist + Vector((-0.04, -0.12, dz))), 0.05, (1.3, 0.9, 0.8))])
        f.data.materials.append(skin)
        digits.append(f)
    inv = pivot.matrix_world.inverted()
    for o in [ar] + digits:
        o.parent = pivot
        o.matrix_parent_inverse = inv
    legs, toes = legs_and_toes(skin)
    tail = tail_obj(skin)
    ears = [d2.ear_mesh("ear", pal["ears"], s, skin) for s in (-1, 1)]
    hands = (tuple(fist), tuple(hand_l))
    d4.paint4(body, pal, feats, hands)
    for o in [al, ar] + legs:
        d4.paint4(o, pal, [], hands)
    for o in fl + digits + toes:
        d4.paint4(o, pal, [], hands, part="toe")
    d4.paint4(tail, pal, [], hands)
    for e in ears:
        d4.paint4(e, pal, [], part="ear")
    d4.add_fur([body, al, ar, tail] + legs + fl + digits + toes + ears)
    parts = [o for o in set(bpy.context.scene.objects) - before if not o.name.endswith("_fur") and o.parent is None]
    root = root_parent(parts)
    rig = {"root": root, "tail": tail, "ears": ears, "ear_rot": [tuple(e.rotation_euler) for e in ears],
           "drops": [], "pivot": pivot}
    rig.update(eye_rig)
    return rig


def pose_thumbs(rig, t):
    w = 2 * math.pi * t
    root = rig["root"]
    # hip-sway dance: lean side to side, bounce on every beat
    root.rotation_euler = (0, math.radians(5.5) * math.sin(w), math.radians(6) * math.sin(w))
    root.location = FEET + Vector((0, 0, 0.04 * abs(math.sin(2 * w))))
    sq = 0.016 * math.cos(4 * w)
    root.scale = (1 + sq * 0.5, 1 + sq * 0.5, 1 - sq)
    # thumbs-up pumps on the beat
    rig["pivot"].rotation_euler = (math.radians(4) * math.sin(2 * w), math.radians(-7) * max(0.0, math.sin(2 * w)), 0)
    rig["tail"].rotation_euler = (0, math.radians(8) * math.sin(3 * w), math.radians(30) * math.sin(3 * w))
    for e, r0, s in zip(rig["ears"], rig["ear_rot"], (-1, 1)):
        e.rotation_euler = (r0[0] + math.radians(6) * math.sin(2 * w + 1.0), r0[1] + s * math.radians(6) * math.sin(w + 0.4), r0[2])
    blink(rig, t)


# --------------------------------------------------------------------------- render loop
CONFIG = {
    "thumbs": dict(build=build_thumbs, pose=pose_thumbs, ortho=4.2, tz=0.85, cx=0.3),
    "win": dict(build=build_win, pose=pose_win, ortho=4.8, tz=0.95, cx=0.42),
    "sad": dict(build=build_sad, pose=pose_sad, ortho=3.5, tz=0.8, cx=0.0),
}


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    name = next(a for a in args if a in CONFIG)
    if "cycles" in args:
        d4.ENGINE["name"] = "CYCLES"
    opts = dict(a.split("=") for a in args if "=" in a)
    frames = int(opts.get("frames", 32))
    res = int(opts.get("res", 640))
    cfg = CONFIG[name]
    d2.clear_scene()
    rig = cfg["build"]()
    d4.setup(res, cfg["ortho"], cfg["tz"], samples=int(opts.get("samples", 64)), cx=cfg["cx"])
    if "preview" in args:
        for t in [float(a.split("=")[1]) for a in args if a.startswith("t=")] or (0.0, 0.25):
            cfg["pose"](rig, t)
            d4.render(os.path.join(ART, "_anim_%s_%d.png" % (name, int(round(t * 100)))))
    else:
        out = os.path.join(ANIM, name)
        os.makedirs(out, exist_ok=True)
        for i in range(frames):
            cfg["pose"](rig, i / frames)
            d4.render(os.path.join(out, "f_%02d.png" % i))
