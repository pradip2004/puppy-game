"""Pixar-inspired chibi pup: smooth rounded sculpt, soft glossy (subsurface + clear coat) skin,
expressive eyes with upper lids and brows, paw beans, cinematic rim lighting. No fur strands.
Reuses the metaball sculpt / markings / eyes from dog2.py.

  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b -P tools/blender/dog3.py -- [names...]

names: face wink full avatars mask hero blend look   (default: face wink full avatars mask blend)
"""
import bpy
import bmesh
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dog2 as d2  # noqa: E402

HERE = d2.HERE
OUT = d2.OUT
ART = os.path.join(d2.GAME, "art")
os.makedirs(ART, exist_ok=True)
lin = d2.lin
VIEW = {"transform": "Standard", "look": "None", "exposure": 0.0}


def glossy_skin():
    m = bpy.data.materials.new("glossy_skin")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "col"
    nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.4
    b.inputs["Specular IOR Level"].default_value = 0.45
    b.inputs["Subsurface Weight"].default_value = 0.18
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.3)
    b.inputs["Subsurface Scale"].default_value = 0.06
    b.inputs["Coat Weight"].default_value = 0.22
    b.inputs["Coat Roughness"].default_value = 0.22
    b.inputs["Sheen Weight"].default_value = 0.35
    b.inputs["Sheen Roughness"].default_value = 0.45
    return m


def solid(name, hexcol, rough=0.4, coat=0.3, sss=0.15):
    m = d2.principled(name, hexcol, rough, coat=coat)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = sss
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.3)
    b.inputs["Subsurface Scale"].default_value = 0.05
    b.inputs["Sheen Weight"].default_value = 0.3
    return m


def subdivide(o, lv=1):
    mod = o.modifiers.new("subd", "SUBSURF")
    mod.levels = lv
    mod.render_levels = lv


def lid(name, center, scale, rot, material, cut=0.38, tilt=0.0):
    """Upper eyelid: the top cap of a slightly bigger ellipsoid, thickened."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=1.0)
    kill = [v for v in bm.verts if v.co.z < cut + tilt * v.co.x]
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = d2.link(bpy.data.objects.new(name, me))
    o.location = center
    o.scale = scale
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = rot
    sol = o.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.35
    sol.offset = 1.0
    subdivide(o)
    me.materials.append(material)
    return o


def extras(skin, pal, wink, body, wave):
    fur_dark = solid("lid", pal["fur"], 0.45)
    brow = solid("brow", pal["dark"], 0.45)
    dark = d2.principled("line", "#3A2422", 0.35)
    pad = solid("pad", "#F39AA6", 0.32, coat=0.5, sss=0.2)
    for s in (-1, 1):
        x, z = 0.37 * s, 1.66
        hit, nrm = d2.surface_hit(skin, x, z)
        nrm = (nrm + Vector((0, -1, 0))).normalized()
        r = 0.2
        # brows: raised inner end -> sweet / curious expression
        pts = []
        for bx, bz in [(0.22, 2.0), (0.33, 2.06), (0.45, 2.03)]:
            h, n = d2.surface_hit(skin, bx * s, bz)
            pts.append(h + n * 0.012)
        d2.tube("brow", pts, 0.019, brow, taper=True)
    if not body:
        return
    if wave:
        # pink paw pad + beans facing the camera on the waving paw
        c, n = d2.surface_hit(skin, 1.02, 1.2)
        rot = d2.look_rot(n)
        d2.ellipsoid("pad", c + n * 0.0, (0.085, 0.035, 0.07), pad, rot, 32)
        for bx, bz in [(-0.075, 0.09), (0.0, 0.12), (0.075, 0.09)]:
            h, n3 = d2.surface_hit(skin, 1.02 + bx, 1.2 + bz)
            d2.ellipsoid("bean", h, (0.034, 0.02, 0.032), pad, d2.look_rot(n3), 24)


def relax(o, iterations=12):
    """Volume-preserving Laplacian smoothing: melts metaball lumps into clean sculpted forms."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for _ in range(iterations):
        bmesh.ops.smooth_laplacian_vert(bm, verts=bm.verts, lambda_factor=0.6, lambda_border=0.0,
                                        use_x=True, use_y=True, use_z=True, preserve_volume=True)
    bm.to_mesh(o.data)
    bm.free()


def build(pal_name="golden", body=True, wave=False, wink=False):
    pal = d2.PALETTES[pal_name]
    skin_m = glossy_skin()
    mats = {
        "skin": skin_m,
        "dark": d2.principled("dark", "#2A1A1A", 0.3),
        "shine": d2.principled("shine", "#FFFFFF", 0.2, emission=7.0),
        "nose": d2.principled("nose", "#2B1E20", 0.28, coat=1.0),
        "nostril": d2.principled("nostril", "#0B0707", 0.6),
        "mouth": d2.principled("mouth", "#5B1E24", 0.45),
        "tongue": solid("tongue", "#F27489", 0.3, coat=0.6, sss=0.25),
        "eye": d2.eye_material(pal),
    }
    skin = d2.sculpt(body, wave)
    relax(skin)
    skin.data.materials.append(skin_m)
    feats = d2.face(skin, pal, wink, mats)
    extras(skin, pal, wink, body, wave)
    ears = [d2.ear_mesh("ear", pal["ears"], s, skin_m) for s in (-1, 1)]
    d2.paint(skin, pal, feats)
    for e in ears:
        d2.paint(e, pal, [], ear=True)
        subdivide(e)
    subdivide(skin)
    return skin


def setup_render(res, ortho, tz, yaw=-10.0, pitch=7.0, samples=128):
    d2.setup_render(res, ortho, tz, yaw, pitch)
    sc = bpy.context.scene
    sc.eevee.taa_render_samples = samples
    sc.view_settings.view_transform = VIEW["transform"]
    sc.view_settings.look = VIEW["look"]
    sc.view_settings.exposure = VIEW["exposure"]
    # replace dog2's lights with a cinematic rig
    for o in list(sc.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)
    world = sc.world.node_tree.nodes["Background"]
    world.inputs["Color"].default_value = (*lin("#FFE4CF"), 1)
    world.inputs["Strength"].default_value = 0.3

    def light(name, loc, energy, size, color, aim=(0, 0, tz)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.size = size
        ld.color = lin(color)
        lo = d2.link(bpy.data.objects.new(name, ld))
        lo.location = loc
        lo.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    light("key", (-5, -6, 7), 780, 5, "#FFE8D2")        # warm soft key, high left
    light("fill", (6, -5, 1.5), 210, 8, "#FFD9E4")       # pink fill, right
    light("rim_warm", (-5, 5, 5), 1100, 2.5, "#FFC98A")  # golden edge light
    light("rim_cool", (5, 4.5, 4), 950, 2.5, "#BFD8FF") # cool edge light
    light("top", (0, 0.5, 8), 180, 4, "#FFF6EC")         # top sheen
    light("bounce", (0, -4, -3), 160, 7, "#FFD2A8")      # warm floor bounce


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("WROTE", path)


def shot(name, pal="golden", res=768, body=False, ortho=2.9, tz=1.58, folder=OUT, samples=128, **kw):
    d2.clear_scene()
    build(pal, body=body, **kw)
    setup_render(res, ortho, tz, samples=samples)
    render(os.path.join(folder, name))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    default = ["face", "wink", "full", "avatars", "mask", "blend"]
    want = lambda n: n in (args or default)
    if want("look"):
        for t, l, e in [("AgX", "AgX - Punchy", 0.35), ("Standard", "None", 0.0), ("AgX", "AgX - Medium High Contrast", 0.5)]:
            VIEW.update(transform=t, look=l, exposure=e)
            shot("_look_%s.png" % l.replace(" ", "").replace("-", ""), res=384, folder=ART)
        VIEW.update(transform="AgX", look="AgX - Punchy", exposure=0.35)
    if want("face"):
        shot("dog_face.png")
    if want("wink"):
        shot("dog_face_wink.png", wink=True)
    if want("full"):
        shot("dog_full.png", body=True, wave=True, res=1024, ortho=3.5, tz=1.2)
    if want("avatars"):
        for p in d2.PALETTES:
            shot("avatar_%s.png" % p, p, res=512)
    if want("mask"):
        d2.silhouette("dog_mask.png")
    if want("hero"):
        shot("dog_hero_4k.png", body=True, wave=True, res=3840, ortho=3.5, tz=1.2, folder=ART, samples=256)
    if want("blend"):
        d2.clear_scene()
        build("golden", body=True, wave=True)
        setup_render(1024, 3.5, 1.2)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "dog.blend"))
