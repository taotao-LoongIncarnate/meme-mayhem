"""Build Relay's rigid FK skeleton and test both serialized assets in Blender 4.5."""
import hashlib
import json
import math
import struct
import runpy
import shutil
import tempfile
from collections import Counter
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

OUT = Path(__file__).resolve().parent
MODEL = OUT.parent / "model"
SOURCE = MODEL / "Relay.blend"
JOINTS = MODEL / "joints.json"
TOL = 2e-5  # metres
FWD = Vector((0, -1, 0))


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_definition():
    doc = json.loads(JOINTS.read_text(encoding="utf-8"))
    require([doc[k] for k in ("units", "up", "front", "left")] ==
            ["m", "+Z", "-Y", "+X"], "Unexpected coordinates")
    spec = doc["joints"]
    parents = dict(Root=None, Pelvis="Root", Spine="Pelvis", Chest="Spine",
                   Neck="Chest", Head="Neck")
    for s in (".L", ".R"):
        for base, a, b, c in [("Chest", "UpperArm", "Forearm", "Hand"),
                              ("Pelvis", "Thigh", "Shin", "Foot")]:
            parents.update({a+s: base, b+s: a+s, c+s: b+s})
    require(set(spec) == set(parents) - {"Root"}, "Wrong component list")
    for name, joint in spec.items():
        require((joint["parent"] or "Root") == parents[name], name + " parent")
        require((Vector(joint["tail"]) - Vector(joint["head"])).length > 1e-4,
                name + " zero length")
    return spec, parents


def meshes():
    return {o.name: o for o in bpy.context.scene.objects if o.type == "MESH"}


def bind(spec, parents):
    parts = meshes()
    require(set(parts) == set(spec), "Model does not match joints.json")
    for n, o in parts.items():
        require(not (o.parent or o.modifiers or o.vertex_groups or o.animation_data),
                n + " must be a clean static part")
        require((o.matrix_world.translation - Vector(spec[n]["head"])).length < TOL,
                n + " origin does not match joint head")
    bpy.ops.object.select_all(action="DESELECT")
    data = bpy.data.armatures.new("RelaySkeleton")
    rig = bpy.data.objects.new("RelayRig", data)
    bpy.context.scene.collection.objects.link(rig)
    rig.show_in_front = True
    data.display_type = "OCTAHEDRAL"
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    root = data.edit_bones.new("Root")
    root.head, root.tail = (0, 0, 0), (0, .2, 0)
    for name, j in spec.items():
        bone = data.edit_bones.new(name)
        bone.head, bone.tail = j["head"], j["tail"]
        # +Y follows the limb. +Z points toward the projected front.
        bone.align_roll(FWD)
    for n in spec:
        bone = data.edit_bones[n]
        bone.parent = data.edit_bones[parents[n]]
        bone.use_connect = (bone.head - bone.parent.tail).length < 1e-6
    bpy.ops.object.mode_set(mode="OBJECT")
    for p in rig.pose.bones:
        p.rotation_mode = "XYZ"
    for n, o in parts.items():
        o.parent = rig   # rig is at identity; keep each object's joint origin
        group = o.vertex_groups.new(name=n)
        group.add(list(range(len(o.data.vertices))), 1., "REPLACE")
        mod = o.modifiers.new("Rigid skin", "ARMATURE")
        mod.object = rig
        mod.use_bone_envelopes = False
        mod.use_vertex_groups = True
    bpy.context.view_layer.update()
    return rig


def points():
    """World vertices after all modifiers, including armature deformation."""
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    result = {}
    for n, o in meshes().items():
        obj = o.evaluated_get(graph)
        verts = obj.data.vertices
        xyz = np.empty((len(verts), 3), dtype=np.float32)
        verts.foreach_get("co", xyz.ravel())
        m = np.array(obj.matrix_world)
        result[n] = xyz @ m[:3, :3].T + m[:3, 3]
    return result


def error(actual, expected):
    return max(float(np.linalg.norm(actual[n] - v, axis=1).max())
               for n, v in expected.items())


def bounds(v):
    return np.array([v.min(axis=0), v.max(axis=0)])


def topology(obj, indices):
    """Oriented triangle multiset with material names. Accept cyclic shifts only."""
    data = obj.data
    data.calc_loop_triangles()
    slots = [m.name for m in data.materials]
    result = Counter()
    for t in data.loop_triangles:
        a, b, c = (indices[i] for i in t.vertices)
        result[slots[t.material_index], min((a,b,c), (b,c,a), (c,a,b))] += 1
    return result


def geometry_reference(source):
    reference = {}
    for name, obj in meshes().items():
        xyz = source[name]
        # Fold only exactly coincident points in the source, never close bevels.
        unique, ids = np.unique(xyz, axis=0, return_inverse=True)
        tree = KDTree(len(unique))
        for i, point in enumerate(unique):
            tree.insert(point, i)
        tree.balance()
        reference[name] = tree, topology(obj, ids.ravel().tolist())
    return reference


def compare_geometry(reference, rest):
    parts = {}
    for name, obj in meshes().items():
        tree, expected = reference[name]
        hits = [tree.find(v) for v in rest[name]]
        distance = max(hit[2] for hit in hits)
        require(distance < TOL, f"{name} vertex mismatch {distance}")
        actual = topology(obj, [hit[1] for hit in hits])
        require(actual == expected, f"{name}: {sum((expected-actual).values())} missing, "
                f"{sum((actual-expected).values())} unexpected triangles")
        parts[name] = dict(triangles=sum(actual.values()), max_vertex_error_m=distance)
    return dict(triangles=sum(p["triangles"] for p in parts.values()), parts=parts,
                oriented_triangles_and_materials_match=True)


def validate(spec, parents, source, reference, glb=False):
    rig, = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    tree = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}
    require(tree == parents, f"Unexpected hierarchy {tree}")
    rest = points()
    require(set(rest) == set(spec), f"Wrong part names {list(rest)}")
    # GLB splits vertices at hard edges and reorders them per material.
    initial = (error({n: bounds(v) for n,v in rest.items()},
                     {n: bounds(v) for n,v in source.items()}) if glb
               else error(rest, source))
    require(initial < TOL, f"Rest pose mismatch {initial}")
    for n, o in meshes().items():
        require(any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers),
                n + " is missing its armature")
        idx = o.vertex_groups[n].index
        for v in o.data.vertices:
            weights = [(g.group, g.weight) for g in v.groups if g.weight > 0]
            require(weights == [(idx, 1.)], f"{n} vertex {v.index} weights {weights}")
        h = rig.matrix_world @ rig.data.bones[n].head_local
        require((h - Vector(spec[n]["head"])).length < TOL, n + " joint offset")
    report = {"rest_bounds_error_m" if glb else "rest_vertex_error_m": initial,
              "geometry": compare_geometry(reference, rest),
              "vertices_checked": sum(len(v) for v in rest.values()), "tests": {}}
    for side in (".R", ".L"):
        for joint, degrees, children in [
                ("UpperArm", 55, ("UpperArm", "Forearm", "Hand")),
                ("Forearm", 90, ("Forearm", "Hand"))]:
            name = joint + side
            pb = rig.pose.bones[name]
            head = Vector(spec[name]["head"])
            direction = (Vector(spec[name]["tail"]) - head).normalized()
            axis = direction.cross(FWD).normalized()
            basis = (rig.matrix_world @ pb.bone.matrix_local).to_3x3()
            local_axis = (basis.inverted() @ axis).normalized()
            if not glb:
                require((local_axis - Vector((1, 0, 0))).length < TOL, name + " roll")
            # Drive a forward bend even after glTF import reconstructs bone rolls.
            angle = math.radians(degrees)
            pb.matrix_basis = Matrix.Rotation(angle, 4, local_axis)
            posed = points()
            rot = np.array(Matrix.Rotation(angle, 3, axis))
            expected = dict(rest)
            for child in children:
                v = rest[child+side]
                expected[child+side] = (v - np.array(head)) @ rot.T + np.array(head)
            delta = error(posed, expected)
            hand = "Hand" + side
            travel = float((rest[hand] - posed[hand]).mean(axis=0)[1])
            pb.matrix_basis = Matrix.Identity(4)
            reset = error(points(), rest)
            require(delta < TOL and reset < TOL and travel > .1,
                    f"{name}: motion {delta}, reset {reset}, forward {travel}")
            report["tests"][name] = dict(degrees=degrees, hand_forward_m=travel,
                                         max_error_m=delta, reset_error_m=reset)
    return report


def build(stage):
    require(bpy.app.background, "Use a fresh background Blender process")
    BLEND = stage / "Relay_Rig.blend"
    GLB = stage / "Relay_Rig.glb"
    original = {p.name: digest(p) for p in (SOURCE, JOINTS)}
    spec, parents = load_definition()
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False, use_scripts=False)
    bpy.context.preferences.filepaths.save_version = 0
    source = points()
    reference = geometry_reference(source)
    rig = bind(spec, parents)
    require(error(points(), source) < TOL, "Binding changed geometry")
    axes = {b.name: {"local_" + k: list(b.matrix_local.to_3x3().col[i])
                     for i, k in enumerate("xyz")} for b in rig.data.bones}
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    bpy.ops.wm.open_mainfile(filepath=str(BLEND), load_ui=False, use_scripts=False)
    checks = {"blend": validate(spec, parents, source, reference)}
    bpy.ops.object.select_all(action="SELECT")
    status = bpy.ops.export_scene.gltf(
        filepath=str(GLB), export_format="GLB", use_selection=True,
        export_skins=True, export_yup=True, export_animations=False,
        export_def_bones=False, export_texcoords=False, export_apply=False)
    require("FINISHED" in status, "GLB export failed")
    raw = GLB.read_bytes()
    size, kind = struct.unpack_from("<I4s", raw, 12)
    doc = json.loads(raw[20:20+size])
    require(kind == b"JSON" and not doc.get("animations"), "Unexpected GLB")
    nodes = doc["nodes"]
    require(sum("skin" in node for node in nodes) == len(spec), "Skin count")
    for skin in doc["skins"]:
        require({nodes[i]["name"] for i in skin["joints"]} == set(parents),
                "GLB joint names")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # Avoid the importer's helper Icosphere, which isn't a mesh in the GLB.
    bpy.ops.import_scene.gltf(filepath=str(GLB), disable_bone_shape=True)
    checks["glb"] = validate(spec, parents, source, reference, glb=True)
    runpy.run_path(str(OUT / "preview.py"), init_globals={"stage_folder": stage})
    png = stage / "Relay_Rig.png"
    preview = bpy.data.images.load(str(png), check_existing=False)
    require(tuple(preview.size) == (1280, 800), "Preview size")
    bpy.data.images.remove(preview)
    require(original == {p.name: digest(p) for p in (SOURCE, JOINTS)}, "Input changed")
    report = dict(status="PASS", blender=bpy.app.version_string, input_sha256=original,
                  outputs={str(OUT / p.name): digest(p) for p in (BLEND, GLB, png)},
                  armature="RelayRig", parents=parents, blender_rest_axes=axes,
                  tolerance_m=TOL, checks=checks)
    report_path = stage / "validation.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def main():
    with tempfile.TemporaryDirectory(dir=OUT, prefix=".relay-") as work:
        stage = Path(work)
        report = build(stage)
        targets = [Path(k) for k in report["outputs"]] + [OUT / "validation.json"]
        backup = stage / "backup"
        backup.mkdir()
        for p in targets:
            if p.exists():
                shutil.copyfile(p, backup / p.name)
        published = []
        try:
            for p in targets:
                (stage / p.name).replace(p)
                published.append(p)
            for path, sha in report["outputs"].items():
                require(digest(Path(path)) == sha, "Publication mismatch " + path)
            require({p.name: digest(p) for p in (SOURCE, JOINTS)} == report["input_sha256"],
                    "Input changed during publication")
        except BaseException:
            for p in reversed(published):
                if (backup / p.name).exists():
                    (backup / p.name).replace(p)
                else:
                    p.replace(stage / p.name)
            raise
        print("PASS", targets[-1], report["input_sha256"], report["outputs"])


if __name__ == "__main__":
    main()
