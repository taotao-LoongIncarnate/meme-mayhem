"""Echo impact experiment, inactive adapter for a reviewed working copy.
Importing this module makes no edits. No loader, drivers, export or save.
After review, call add_to_work_copy() in the approved Blender background job
with the independent Echo-work.blend copy already open and autoexec off.
"""
from pathlib import Path
import hashlib
import json
import math
import os
import sys

ROOT = Path(__file__).resolve().parent
BLEND = "05d7ba724dd41881712a97309bbd2c02ed3ee314c8e38a9ef175e1493e4034ed"
GLB = "30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d"
DELTA = "4af83ee0a675684e723b332aeb6f99845bb52d393a6064406e01f73135b78e05"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def add_to_work_copy():
    """Only stage an unanimated relative shape in memory at value zero."""
    import bpy
    from mathutils import Vector
    from mathutils.kdtree import KDTree
    require(bpy.app.background and os.environ.get("NEXT_FIGHTERS_SERIAL_ACTIVE") == "1",
            "Approved offline queue job required")
    args = sys.argv[:sys.argv.index("--")] if "--" in sys.argv else sys.argv
    require({"--factory-startup", "--disable-autoexec", "--offline-mode"} <= set(args)
            and not {"-y","--enable-autoexec"}.intersection(args), "Use the isolated project profile")
    source = Path(bpy.data.filepath).resolve()
    require(source == ROOT / "Echo-work.blend" and source.stat().st_nlink == 1,
            "Use only an independent Echo-work.blend copy in the adapter folder")
    require(not bpy.data.is_dirty and source.stat().st_size < 4000000
            and hashlib.sha256(source.read_bytes()).hexdigest() == BLEND, "Unexpected or edited copy")
    path = ROOT.parent / "impact" / "key.json"
    require(path.stat().st_size == 312863, "Unexpected input length")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == DELTA, "Delta checksum mismatch")
    payload = json.loads(raw)
    require((payload["source_glb"], payload["source_blend"]) == (GLB, BLEND)
            and len(payload["rows"]) == 3885, "Asset mismatch")
    obj = bpy.data.objects["Echo"]
    mesh = obj.data
    require(obj.type == "MESH" and obj.mode == "OBJECT" and not obj.library
            and not mesh.library and mesh.users == 1 and not mesh.shape_keys, "Unkeyed local mesh required")
    require(len(obj.find_armature().data.bones) == 45 and len(mesh.materials) == 7, "Wrong rig")
    kd = KDTree(len(mesh.vertices))
    for vertex in mesh.vertices:
        kd.insert(vertex.co, vertex.index)
    kd.balance()
    offsets = {}
    error = 0.
    # Match by reference positions. Reject non-unique or missing points before modifying anything.
    for row in payload["rows"]:
        require(len(row) == 6 and all(map(math.isfinite, row)), "Invalid row")
        x, y, z, dx, dy, dz = row
        ref = Vector((x, -z, y))
        shift = Vector((dx, -dz, dy))
        require(abs(x) < .142 and .045 < z < .25 and 1.518 < y < 1.665
                and 0 < shift.length < .055, "Unexpected region")
        matches = kd.find_range(ref, 3e-7)
        require(len(matches) == 1, "Missing or ambiguous point: " + repr(ref))
        _, i, distance = matches[0]
        groups = {obj.vertex_groups[g.group].name for g in mesh.vertices[i].groups if g.weight > 0}
        require(i not in offsets and groups and groups <= {"head", "jaw"}, "Unexpected binding")
        offsets[i] = shift
        error = max(error, distance)
    basis_data = [v.co.copy() for v in mesh.vertices]
    zero = Vector((0., 0., 0.))
    basis = None
    try:
        basis = obj.shape_key_add(name="Basis", from_mix=False)
        key = obj.shape_key_add(name="Echo_Hit_Compress_TEST", from_mix=False)
        key.relative_key = basis
        key.slider_min, key.slider_max, key.value = 0., 1., 0.
        for i, delta in offsets.items():
            key.data[i].co = basis_data[i] + delta
        worst = 0.
        for i, pos in enumerate(basis_data):
            require((basis.data[i].co-pos).length == 0. and (mesh.vertices[i].co-pos).length == 0.,
                    "Neutral drift")
            worst = max(worst, (key.data[i].co-pos-offsets.get(i, zero)).length)
        require(worst < 2e-7 and key.value == 0., "Corrective drift")
        obj.active_shape_key_index = 0
        bpy.context.view_layer.update()
    except Exception:
        if basis is not None:
            obj.shape_key_clear()
        raise
    return dict(key=key.name, matched=len(offsets), location_error_m=error,
                delta_error_m=worst, neutral=key.value)
