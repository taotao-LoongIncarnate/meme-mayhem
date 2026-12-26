"""Background-only preview of the saved action. No scene changes are saved."""
import bpy
from pathlib import Path
from mathutils import Vector
import sys
import math

out = Path(__file__).resolve().parent
frames = out / '.frames' / 'final'
frames.mkdir(parents=True,exist_ok=True)
assert bpy.app.background
bpy.ops.wm.open_mainfile(filepath=str(out/'Relay_Straight_R.blend'),use_scripts=False)
sc = bpy.context.scene
def surface(name,color):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    node=mat.node_tree.nodes['Principled BSDF']
    node.inputs['Base Color'].default_value=(*color,1)
    node.inputs['Roughness'].default_value=.73
    return mat

bpy.ops.mesh.primitive_plane_add(size=200)
bpy.context.object.data.materials.append(surface('Slate',(.022,.050,.091)))
line=surface('Floor paint',(.076,.158,.215))
accent=surface('Accent',(.84,.20,.043))
def arc(r,w,start,end,mat):
    verts=[]
    steps=math.ceil((end-start)/2)
    for j in range(steps+1):
        t=math.radians(start+(end-start)*j/steps)
        for radius in [r,r+w]:
            verts.append((radius*math.cos(t),radius*math.sin(t),.0003))
    mesh=bpy.data.meshes.new('Arc')
    mesh.from_pydata(verts,[],[(n,n+1,n+3,n+2) for n in range(0,len(verts)-2,2)])
    o=bpy.data.objects.new('Arc',mesh)
    sc.collection.objects.link(o)
    mesh.materials.append(mat)
for i in range(4):
    arc(.69,.008,90*i+3,90*i+87,line)
    arc(.71,.022,90*i-2,90*i+2,accent)
    arc(1.36,.005,90*i+3,90*i+87,line)

aim=Vector((0,-.235,.84))
for pos,energy,size,color in [((-3,-4,5),480,3.8,(1,.91,.83)),((-3,2,3),245,3,(.56,.78,1)),
                              ((2,1,3.2),580,2.3,(.7,.88,1)),((1,-3,2),150,2,(1,.78,.63))]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    l=bpy.context.object
    l.rotation_euler=(aim-l.location).to_track_quat('-Z','Y').to_euler()
    l.data.energy,l.data.size,l.data.color=energy,size,color
bpy.ops.object.camera_add(location=aim+Vector((-5,-2.72,1.2)))
cam=sc.camera=bpy.context.object
cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type,cam.data.ortho_scale='ORTHO',2.52
sc.render.resolution_x,sc.render.resolution_y=720,600
sc.render.use_persistent_data=True
sc.cycles.samples=3
sc.cycles.max_bounces=2
sc.cycles.use_denoising=True
sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.compression=18
sc.render.film_transparent=False
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for f in (list(map(int,args)) or [26,1,16,23,37,8,10,12,14,17,18,19,20,21,22,24,25,30,31,32,33,34,35,36,38,39,40,42,44,46,48,50,52,54,56,58]):
    sc.frame_set(f)
    sc.render.filepath=str(frames/f'{f:03}.png')
    bpy.ops.render.render(write_still=True)
