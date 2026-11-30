"""Builds a cute chibi puppy from primitives and renders every sprite the game needs.

Run (from the game folder):
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b -P tools/blender/make_dog.py

Outputs PNGs (transparent background) into assets/dogs/ and saves tools/blender/dog.blend.
"""
import bpy
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(GAME, "assets", "dogs")
os.makedirs(OUT, exist_ok=True)


def hex_lin(h, a=1.0):
    h = h.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, a)


PALETTES = {
    "golden": dict(fur="#E9A55E", ear="#B9693A", white="#FFF4E6", blaze=False, ears="floppy", patch=None),
    "corgi": dict(fur="#F28B3E", ear="#F28B3E", white="#FFF6EE", blaze=True, ears="pointy", patch=None),
    "husky": dict(fur="#7F8A99", ear="#5E6878", white="#F7F9FC", blaze=True, ears="pointy", patch=None),
    "choco": dict(fur="#80502F", ear="#5A341E", white="#D9AE82", blaze=False, ears="floppy", patch=None),
    "tuxedo": dict(fur="#2F2B30", ear="#211E22", white="#FFFFFF", blaze=True, ears="floppy", patch=None),
    "spotty": dict(fur="#FBF8F3", ear="#3B3232", white="#FFFFFF", blaze=False, ears="floppy", patch="#3B3232"),
}

DARK = "#21181A"
TONGUE = "#F2788C"
BLUSH = "#F6A0A8"

_mats = {}


def mat(name, hexcol, rough=0.55, emission=0.0, spec=0.35):
    key = (name, hexcol, rough, emission)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = hex_lin(hexcol)
    b.inputs["Roughness"].default_value = rough
    for k in ("Specular IOR Level", "Specular"):
        if k in b.inputs:
            b.inputs[k].default_value = spec
            break
    if emission > 0:
        b.inputs["Emission Color"].default_value = hex_lin(hexcol)
        b.inputs["Emission Strength"].default_value = emission
    _mats[key] = m
    return m


def blob(name, loc, scale, material, rot=(0, 0, 0), segs=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=segs // 2, radius=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.rotation_euler = [math.radians(a) for a in rot]
    o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return o


def cone(name, loc, r, depth, material, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=r, radius2=0.02, depth=depth, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = [math.radians(a) for a in rot]
    o.data.materials.append(material)
    mod = o.modifiers.new("sub", "SUBSURF")
    mod.levels = 2
    mod.render_levels = 2
    bpy.ops.object.shade_smooth()
    return o


def curve(name, pts, material, depth=0.018):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = depth
    cu.bevel_resolution = 6
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for p, c in zip(sp.bezier_points, pts):
        p.co = c
        p.handle_left_type = p.handle_right_type = "AUTO"
    sp.use_endpoint_u = True
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(material)
    return o


# Head ellipsoid used to place features on its surface
HC = (0.0, 0.0, 1.55)
HR = (1.0, 0.88, 0.85)


def head_front_y(x, z, inset=0.0):
    t = 1 - (x / HR[0]) ** 2 - ((z - HC[2]) / HR[2]) ** 2
    return -HR[1] * math.sqrt(max(t, 0.0)) + inset


MZ_C = (0.0, -0.6, 1.33)
MZ_R = (0.42, 0.33, 0.27)


def muzzle_front_y(x, z, out=0.0):
    t = 1 - (x / MZ_R[0]) ** 2 - ((z - MZ_C[2]) / MZ_R[2]) ** 2
    return MZ_C[1] - MZ_R[1] * math.sqrt(max(t, 0.0)) - out


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for block in (bpy.data.meshes, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for d in list(block):
            if d.users == 0:
                block.remove(d)


def build_dog(pal, wink=False, body=True, wave=False, tongue=True):
    p = PALETTES[pal]
    fur = mat(pal + "_fur", p["fur"], 0.6)
    ear = mat(pal + "_ear", p["ear"], 0.6)
    white = mat(pal + "_white", p["white"], 0.6)
    dark = mat("dark", DARK, 0.18, spec=0.6)
    shine = mat("shine", "#FFFFFF", 0.3, emission=4.0)
    pink = mat("tongue", TONGUE, 0.35)
    blush = mat("blush", BLUSH, 0.7)

    # --- head ---
    blob("head", HC, HR, fur)
    blob("muzzle", MZ_C, MZ_R, white)
    if p["blaze"]:
        blob("blaze", (0, head_front_y(0, 1.86, 0.10), 1.86), (0.16, 0.12, 0.36), white)
    if p["patch"]:
        x, z = -0.36, 1.63
        blob("patch", (x, head_front_y(x, z, 0.08), z), (0.26, 0.12, 0.24), mat("patch", p["patch"], 0.6), rot=(0, 15, 0))

    # eyes (big & glossy)
    for side in (-1, 1):
        x, z = 0.37 * side, 1.62
        y = head_front_y(x, z, 0.035)
        if wink and side == 1:
            curve("wink", [(x - 0.13, y - 0.02, z - 0.02), (x, y - 0.06, z + 0.07), (x + 0.13, y - 0.02, z - 0.02)], dark, 0.028)
            continue
        e = blob("eye", (x, y, z), (0.16, 0.08, 0.195), dark, rot=(0, 0, side * -22))
        blob("hl1", (x - 0.045 * side * -1 - 0.04, y - 0.06, z + 0.06), (0.055, 0.03, 0.058), shine)
        blob("hl2", (x + 0.04, y - 0.055, z - 0.07), (0.022, 0.015, 0.022), shine)

    # blush
    for side in (-1, 1):
        x, z = 0.6 * side, 1.4
        blob("blush", (x, head_front_y(x, z, 0.075), z), (0.12, 0.1, 0.075), blush, rot=(0, 0, side * -35))

    # nose
    blob("nose", (0, muzzle_front_y(0, 1.47, -0.03), 1.47), (0.13, 0.08, 0.085), dark)
    blob("nose_hl", (-0.04, muzzle_front_y(0, 1.47, 0.03), 1.51), (0.035, 0.015, 0.02), shine)

    # mouth "w"
    pts = []
    for (x, z) in [(-0.17, 1.31), (-0.085, 1.245), (0.0, 1.33), (0.085, 1.245), (0.17, 1.31)]:
        pts.append((x, muzzle_front_y(x, z, 0.005), z))
    curve("mouth", pts, dark, 0.017)
    if tongue:
        blob("tongue", (0.0, muzzle_front_y(0, 1.2, -0.035), 1.18), (0.085, 0.05, 0.1), pink)

    # ears
    for side in (-1, 1):
        if p["ears"] == "floppy":
            blob("ear", (0.93 * side, 0.02, 1.62), (0.22, 0.11, 0.44), ear, rot=(0, -22 * side, 0))
        else:
            cone("ear", (0.6 * side, 0.08, 2.3), 0.34, 0.72, ear, rot=(-8, 24 * side, 0))
            cone("ear_in", (0.6 * side, -0.06, 2.27), 0.2, 0.5, mat("ear_in", "#F6B7B5", 0.7), rot=(-8, 24 * side, 0))

    # tiny tuft on top
    blob("tuft", (0.05, 0.05, 2.38), (0.12, 0.1, 0.14), fur, rot=(0, 25, 0))

    if not body:
        return

    # --- body ---
    blob("body", (0, 0.1, 0.62), (0.64, 0.56, 0.62), fur)
    blob("belly", (0, -0.25, 0.6), (0.38, 0.3, 0.44), white)
    for side in (-1, 1):
        if wave and side == 1:
            blob("leg_wave", (0.74, -0.22, 0.86), (0.16, 0.17, 0.27), fur, rot=(0, 55, 0))
            blob("paw_wave", (0.97, -0.25, 1.02), (0.17, 0.15, 0.15), white)
        else:
            blob("leg", (0.28 * side, -0.3, 0.24), (0.17, 0.18, 0.25), fur)
            blob("paw", (0.28 * side, -0.4, 0.07), (0.17, 0.2, 0.11), white)
        blob("hind", (0.5 * side, 0.1, 0.2), (0.22, 0.3, 0.2), fur)
        blob("hindpaw", (0.5 * side, -0.16, 0.07), (0.17, 0.19, 0.1), white)
    blob("tail", (-0.42, 0.55, 0.95), (0.1, 0.1, 0.3), fur, rot=(-35, -40, 0))
    blob("tail_tip", (-0.6, 0.72, 1.17), (0.09, 0.09, 0.1), white)


def setup_render(res, ortho_scale, target_z, yaw=-10.0, pitch=8.0):
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            continue
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    try:
        sc.view_settings.view_transform = "Standard"
    except TypeError:
        pass
    sc.view_settings.look = "None"
    try:
        sc.eevee.taa_render_samples = 64
    except AttributeError:
        pass

    world = sc.world or bpy.data.worlds.new("World")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = hex_lin("#FFF2E6")
    bg.inputs["Strength"].default_value = 0.45

    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ortho_scale
    cam = bpy.data.objects.new("cam", cam_data)
    sc.collection.objects.link(cam)
    d = 10.0
    yr, pr = math.radians(yaw), math.radians(pitch)
    cam.location = (d * math.sin(yr) * math.cos(pr), -d * math.cos(yr) * math.cos(pr), target_z + d * math.sin(pr))
    cam.rotation_euler = (math.radians(90) - pr, 0, yr)
    sc.camera = cam

    def light(name, loc, energy, size, color="#FFFFFF"):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.size = size
        ld.color = hex_lin(color)[:3]
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        # aim at the dog
        direction = (0 - loc[0], 0 - loc[1], target_z - loc[2])
        import mathutils
        lo.rotation_euler = mathutils.Vector(direction).to_track_quat("-Z", "Y").to_euler()

    light("key", (-3.5, -5, 5), 480, 5, "#FFF4E8")
    light("fill", (4, -4, 2), 200, 6, "#FFE9F0")
    light("rim", (1.5, 5, 4), 380, 4, "#FFFFFF")


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("WROTE", path)


def shot(fname, pal, res, body, ortho, tz, **kw):
    clear_scene()
    build_dog(pal, body=body, **kw)
    setup_render(res, ortho, tz)
    render(os.path.join(OUT, fname))


def silhouette(fname, res):
    clear_scene()
    build_dog("golden", body=False, tongue=False)
    flat = mat("flat_white", "#FFFFFF", 1.0, emission=1.0)
    for o in bpy.context.scene.objects:
        if o.type in ("MESH", "CURVE"):
            o.data.materials.clear()
            o.data.materials.append(flat)
    setup_render(res, 2.75, 1.55)
    sc = bpy.context.scene
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
    for o in list(sc.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o)
    flat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0, 0, 0, 1)
    render(os.path.join(OUT, fname))


if __name__ == "__main__":
    sys.exit("make_dog.py is superseded by dog2.py (kept only as a helper library for make_props.py)")
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    def want(n):
        return not only or n in only

    if want("face"):
        shot("dog_face.png", "golden", 512, False, 2.75, 1.55)
    if want("wink"):
        shot("dog_face_wink.png", "tuxedo", 512, False, 2.75, 1.55, wink=True)
    if want("full"):
        shot("dog_full.png", "golden", 1024, True, 3.3, 1.2, wave=True)
    if want("avatars"):
        for pal in PALETTES:
            shot("avatar_%s.png" % pal, pal, 384, False, 2.75, 1.55)
    if want("mask"):
        silhouette("dog_mask.png", 256)
    if want("blend"):
        clear_scene()
        build_dog("golden", body=True, wave=True)
        setup_render(1024, 3.3, 1.2)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "dog.blend"))
