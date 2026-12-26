"""Render two stills together, with no changes to the saved rig or model."""
import math
from pathlib import Path

import bpy as b
from mathutils import Matrix, Vector

if not b.app.background:
    raise RuntimeError("Run in Blender background mode")
folder = globals().get("stage_folder", Path(__file__).resolve().parent)
b.ops.wm.open_mainfile(filepath=str(folder / "Relay_Rig.blend"), use_scripts=False)
scene = b.context.scene
rig = b.data.objects["RelayRig"]
parts = [o for o in scene.objects if o.type == "MESH"]
aim = Vector((0, 0, .925))
eye = Vector((0, -8, 2.45))
front = (eye-aim).normalized()


def material(name, color, metal=0):
    m = b.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = .33
    return m


def snapshot(transform):
    b.context.view_layer.update()
    deps = b.context.evaluated_depsgraph_get()
    for obj in parts:
        data = b.data.meshes.new_from_object(obj.evaluated_get(deps), depsgraph=deps)
        copy = b.data.objects.new("Still_" + obj.name, data)
        scene.collection.objects.link(copy)
        copy.matrix_world = transform @ obj.matrix_world


def marker(location, radius, mat):
    b.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12,
                                       radius=radius, location=location)
    obj = b.context.object
    obj.data.materials.append(mat)
    obj.visible_shadow = False


def line(a, c, radius, mat):
    b.ops.mesh.primitive_cylinder_add(vertices=16, radius=radius,
        depth=(a-c).length, location=(a+c)/2)
    obj = b.context.object
    obj.rotation_euler = (c-a).to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(mat)
    obj.visible_shadow = False


blue = material("Bone", (.005, .28, .62), .25)
navy = material("Pivot", (.005, .03, .08))
cyan = material("Joint", (.05, .92, 1.))
rest = Matrix.Translation((-.79, 0, 0))
snapshot(rest)
# Project actual bone segments toward the orthographic camera to see through shells.
for p in rig.pose.bones:
    if p.name == "Root":
        continue
    a, c = [rest @ v + front*.62 for v in (p.head, p.tail)]
    line(a, c, .015, blue)
    marker(a, .031, navy)
    marker(a + front*.023, .019, cyan)
    if p.parent and p.parent.name in ("Pelvis", "Chest") and not p.bone.use_connect:
        anchor = p.parent.head.lerp(p.parent.tail, .65 if p.parent.name == "Chest" else 0.)
        line(rest @ anchor + front*.62, a, .008, navy)

rig.pose.bones["Forearm.R"].rotation_euler.x = math.radians(90)
rig.pose.bones["UpperArm.L"].rotation_euler.x = math.radians(55)
snapshot(Matrix.Translation((.76, 0, 0)) @ Matrix.Rotation(math.radians(44), 4, "Z"))
for obj in parts:
    obj.hide_render = True

b.ops.mesh.primitive_plane_add(size=200)
b.context.object.data.materials.append(material("Studio", (.53, .63, .75)))
for pos, energy, size in [((-3,-4,5),520,3.3), ((4,-2,3),260,3), ((1,3,4),620,2.4)]:
    b.ops.object.light_add(type="AREA", location=pos)
    light = b.context.object
    light.rotation_euler = (aim-light.location).to_track_quat("-Z", "Y").to_euler()
    light.data.energy, light.data.size = energy, size

b.ops.object.camera_add(location=eye)
cam = scene.camera = b.context.object
cam.rotation_euler = (aim-eye).to_track_quat("-Z", "Y").to_euler()
cam.data.type, cam.data.ortho_scale = "ORTHO", 3.56
scene.render.resolution_x, scene.render.resolution_y = 1280, 800
scene.cycles.samples = 6
scene.cycles.max_bounces = 3
scene.render.filepath = str(folder / "Relay_Rig.png")
b.ops.render.render(write_still=True)
