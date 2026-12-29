"""Reviewed function bodies only, MIT, Scenario Inc. See LICENSE-scenario.txt and SOURCES.json."""
from mathutils import Vector
import numpy as np

def joint_stations(start, joint, end, n_before=1, n_after=1, spacing=None):
    """Stations for a limb segment start > joint > end with Kaspar's three loops over the
    joint (centre plus one each side, Live #4 [00:08:01], Live #5 [01:37:48]).
    spacing defaults to 12% of the shorter segment. Returns a list of Vectors."""
    a, j, b = Vector(start), Vector(joint), Vector(end)
    sp = spacing or 0.12 * min((j - a).length, (b - j).length)
    da, db = (j - a).normalized(), (b - j).normalized()
    out = [a]
    for k in range(1, n_before + 1):
        out.append(a.lerp(j - da * sp, k / (n_before + 1)))
    out += [j - da * sp, j, j + db * sp]
    for k in range(1, n_after + 1):
        out.append((j + db * sp).lerp(b, k / (n_after + 1)))
    out.append(b)
    return out

def write_shape_key(obj, name, co, value=1.0):
    """Store sculpted coordinates (e.g. Sculptor.co after an expression pass) in a shape key
    and leave the basis untouched: the neutral basis stays symmetric and the expression is
    the whole read of the key (Kaspar f-mx-Jfx9lA 00:09:44: expressions are shape keys on
    the base level; Thelen gC3FG8-4lsU 00:38:27: asymmetry last, on purpose). Voxel remesh
    drops shape keys, so this is the last step. Creates 'Basis' when missing."""
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis", from_mix=False)
    kb = obj.data.shape_keys.key_blocks
    key = kb.get(name) or obj.shape_key_add(name=name, from_mix=False)
    key.data.foreach_set("co", np.asarray(co, dtype=np.float32).ravel())
    key.value = value
    obj.data.update()
    return key
