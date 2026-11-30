"""Renders UI props (golden bone, hint bulb) with the same lighting as the dog.

  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b -P tools/blender/make_props.py
"""
import bpy
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_dog as md  # noqa: E402


def join_all(name):
    bpy.ops.object.select_all(action="DESELECT")
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    return o


def cyl(loc, r, depth, material, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r, depth=depth, location=loc,
                                        rotation=[math.radians(a) for a in rot])
    o = bpy.context.active_object
    o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return o


def bone():
    md.clear_scene()
    gold = md.mat("gold", "#F6B23C", 0.3, spec=0.7)
    cyl((0, 0, 0), 0.2, 1.3, gold, rot=(0, 90, 0))
    for sx in (-1, 1):
        for sz in (-1, 1):
            md.blob("knob", (0.68 * sx, 0, 0.17 * sz), (0.26, 0.24, 0.26), gold)
    o = join_all("bone")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.rotation_euler = (0, math.radians(-12), 0)
    md.setup_render(256, 2.2, 0.0, yaw=0, pitch=5)
    md.render(os.path.join(md.OUT, "bone.png"))


def bulb():
    md.clear_scene()
    glass = md.mat("glass", "#FFD23F", 0.2, emission=0.35, spec=0.8)
    base = md.mat("base", "#8E6CD8", 0.4)
    md.blob("glass", (0, 0, 0.3), (0.62, 0.62, 0.66), glass)
    cyl((0, 0, -0.35), 0.3, 0.3, glass)
    for i, z in enumerate((-0.52, -0.66)):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.3, minor_radius=0.075, location=(0, 0, z))
        t = bpy.context.active_object
        t.data.materials.append(base)
        bpy.ops.object.shade_smooth()
    cyl((0, 0, -0.6), 0.28, 0.2, base)
    md.blob("tip", (0, 0, -0.78), (0.14, 0.14, 0.1), base)
    md.blob("hl", (-0.25, -0.55, 0.55), (0.1, 0.05, 0.16), md.mat("shine", "#FFFFFF", 0.3, emission=4.0), rot=(0, -30, 0))
    md.setup_render(256, 2.15, 0.08, yaw=0, pitch=5)
    md.render(os.path.join(md.OUT, "bulb.png"))


bone()
bulb()
