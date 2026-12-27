"""Read only. Use Blender 4.5 background via the project's serial queue."""
import bpy, hashlib, json, sys, array
from pathlib import Path

def digest(data):
    return hashlib.sha256(data).hexdigest()

def inspect(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    geo = hashlib.sha256()
    meshes = sorted(bpy.data.meshes, key=lambda m:m.name)
    for m in meshes:
        for seq,attr,fmt,n in [(m.vertices,"co","f",3),(m.loops,"vertex_index","i",1)]:
            buf = array.array(fmt,[0])*(len(seq)*n)
            seq.foreach_get(attr,buf)
            geo.update(buf)
    textures = []
    for i in bpy.data.images:
        if i.source not in ('FILE','TILED'):
            continue
        f = Path(bpy.path.abspath(i.filepath))
        textures.append(dict(name=i.name, relative=i.filepath.startswith('//'),
            packed=digest(i.packed_file.data) if i.packed_file else None,
            adjacent=digest(f.read_bytes()) if f.parent.resolve()==path.parent.resolve() and f.is_file() else None,
            size=list(i.size)))
    return dict(file=digest(path.read_bytes()),version=list(bpy.app.version),
        meshes=len(meshes), geometry=geo.hexdigest(), vertices=sum(len(m.vertices) for m in meshes),
        materials=len(bpy.data.materials), rigs=[[b.name for b in a.bones] for a in bpy.data.armatures],
        bound=sum(m.type=='ARMATURE' and m.object is not None for o in bpy.data.objects for m in o.modifiers),
        libraries=len(bpy.data.libraries), images=textures)

dest,*files = map(Path,sys.argv[sys.argv.index('--')+1:])
report = [inspect(f.resolve()) for f in files]
with dest.open('x',encoding='utf8') as stream:
    json.dump(report,stream,ensure_ascii=False,indent=2)
print("NATIVE_READBACK",len(report))
