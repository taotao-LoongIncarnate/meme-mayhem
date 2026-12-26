"""Run with Blender 4.5 in a fresh process. Does not modify either model."""
import bpy
import hashlib
import json
import struct
import sys
import numpy as np
from mathutils import Vector
from pathlib import Path

root = Path(__file__).resolve().parent
blend = root/'Bolt.blend'
glb = root/'Bolt.glb'

def check_scene(native):
    scene = bpy.context.scene
    assert not bpy.data.actions and not bpy.data.armatures
    assert not bpy.data.libraries
    assert not any(o.animation_data or o.type == 'ARMATURE' for o in scene.objects)
    if native:
        assert scene.camera and len([o for o in scene.objects if o.type == 'LIGHT']) == 4
        assert all(im.source != 'FILE' or im.packed_file for im in bpy.data.images)
    else:
        assert all(o.type == 'MESH' for o in scene.objects)
    deps = bpy.context.evaluated_depsgraph_get()
    bounds, triangles, materials, names = [], 0, set(), {}
    for o in scene.objects:
        if o.type != 'MESH' or (native and o.name == 'Seamless'):
            continue
        ev = o.evaluated_get(deps)
        mesh = ev.data
        assert mesh.vertices and mesh.polygons and mesh.materials, o.name
        coords = np.empty(len(mesh.vertices)*3, dtype=np.float32)
        mesh.vertices.foreach_get('co', coords)
        assert np.isfinite(coords).all(), o.name
        assert not mesh.shape_keys, o.name
        names[o.name] = (len(mesh.loop_triangles), sorted(m.name for m in mesh.materials),
                         np.array([tuple(ev.matrix_world @ Vector(c)) for c in ev.bound_box]))
        materials.update(m.name for m in mesh.materials)
        bounds.extend(names[o.name][2])
        triangles += len(mesh.loop_triangles)
    assert len(names) >= 32 and triangles > 300000
    bbox = np.array(bounds)
    lo, hi = bbox.min(axis=0), bbox.max(axis=0)
    assert abs(lo[2]) < .001 and 1.82 < hi[2] < 1.89
    def shoe(side):
        z = [box[:,2].min() for key,(_,_,box) in names.items()
             if int(key[:2]) in range(24,29) and key.split()[-1] == str(side)]
        assert len(z)==5
        return round(float(min(z)),6)
    assert abs(shoe(1)) < .00001 and shoe(-1) > .12
    assert all(box[:,2].min()>.1 for key,(_,_,box) in names.items() if int(key[:2])<24)
    return dict(trailing_shoe_min_z_m=shoe(1), leading_shoe_min_z_m=shoe(-1), meshes=len(names), triangles=triangles, materials=len(materials),
                bounds_m=[lo.round(6).tolist(), hi.round(6).tolist()]), names

buf = glb.read_bytes()
magic, version, size, n, tag = struct.unpack('<4sIII4s', buf[:20])
assert magic == b'glTF' and version == 2 and size == len(buf) and tag == b'JSON'
doc = json.loads(buf[20:20+n])
assert not any(doc.get(k) for k in ('animations','skins','cameras','images'))
assert len(doc['buffers']) == 1 and 'uri' not in doc['buffers'][0]
assert not any(p.get('targets') for m in doc['meshes'] for p in m['primitives'])
assert not any('skin' in node for node in doc['nodes'])
bpy.ops.wm.open_mainfile(filepath=str(blend), load_ui=False)
a, names_a = check_scene(True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(glb))
b, names_b = check_scene(False)
assert a['meshes'] == b['meshes'] and a['triangles'] == b['triangles'], (a,b)
assert names_a.keys() == names_b.keys(), names_a.keys() ^ names_b.keys()
for name, (tris, mats, bounds) in names_a.items():
    imported_tris, imported_mats, imported_bounds = names_b[name]
    assert tris == imported_tris and mats == imported_mats, name
    assert np.allclose(bounds, imported_bounds, atol=1e-5), name
assert np.allclose(a['bounds_m'], b['bounds_m'], atol=1e-5)
assert a==b
assert len(doc['meshes'])==b['meshes'] and len(doc['materials'])==b['materials']
assert sorted(n['mesh'] for n in doc['nodes'])==list(range(b['meshes']))
assert sum(doc['accessors'][p['indices']]['count'] for m in doc['meshes']
           for p in m['primitives'])==b['triangles']*3
source='尤塞恩·博尔特_回头一笑_三维卡通人物设定手板_主姿势与三视图.png'
baseline='03ab8ac5e1d830c0878139a1fc81054815e81cc6bdd5b460784dd977c8054237'
path=root.parent.parent/'concepts'/source
if path.exists():
    assert hashlib.sha256(path.read_bytes()).hexdigest()==baseline
report = dict(concept_sha256={source:baseline},blender=bpy.app.version_string, native=a, imported_glb=b, static=True,
              per_object_geometry_and_material_counts_match=True,
              sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in (blend, glb, root/'sculpt.py')})
if '--images' in sys.argv:
    dims = {}
    for key, expected in [('Studio',(1224,1530)),('Views',(1728,1000)),('Detail',(1160,1088))]:
        path = root/('Bolt_'+key+'.png')
        img = bpy.data.images.load(str(path),check_existing=False)
        assert tuple(img.size)==expected
        rgba=np.empty(img.size[0]*img.size[1]*4, dtype=np.float32)
        img.pixels.foreach_get(rgba)
        rgb=rgba.reshape((img.size[1],img.size[0],4))[:,:,:3]
        assert np.isfinite(rgb).all() and rgb.std() > .08
        if key=='Studio':
            studio_corner=rgb[-20:,:20].mean(axis=(0,1))
        if key=='Views':
            assert np.allclose(studio_corner, rgb[-20:,:20].mean(axis=(0,1)), atol=.03)
            for frame in np.split(rgb,[466,1262],axis=1):
                assert frame.std() > .09
        dims[path.name]=list(img.size)
        report['sha256'][path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
    report['images_px']=dims
    (root/'validation.json').write_bytes((json.dumps(report,indent=2,ensure_ascii=False)+'\n').encode('utf8'))
print(json.dumps(report,indent=2))
