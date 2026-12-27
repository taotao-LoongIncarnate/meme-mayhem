"""Generate bare rest rigs. Temporary test geometry stays out of the production blend files."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector,Matrix
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
sys.dont_write_bytecode=True
import fighter_rig as r
probe=base/'checks'
probe.mkdir(exist_ok=True)
for role in ['oath','echo']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.threads_mode='FIXED'
    bpy.context.scene.render.threads=2
    bpy.context.scene.cycles.device='CPU'
    bpy.context.scene.render.fps=60
    bpy.context.preferences.filepaths.save_version=0
    arm=r.create_armature(role)
    B=r.bones(role)
    P=r.anchors(role)
    data={}
    worst=0
    for name,(a,b,parent) in B.items():
        bone=arm.data.bones[name]
        assert (bone.parent.name if bone.parent else None)==parent
        ax=r.axes(a,b)
        m=bone.matrix_local
        err=max([(m.to_3x3().col[i]-Vector(ax[i])).length for i in range(3)]+[(bone.head_local-Vector(a)).length,(bone.tail_local-Vector(b)).length])
        worst=max(worst,err)
        assert err<1e-5,(name,err)
        data[name]=dict(head=a,tail=b,parent=parent,axes=ax,rest=[list(row) for row in m])
    assert len(data)==45
    bpy.ops.wm.save_as_mainfile(filepath=str(base/(role+'_rest.blend')),check_existing=False)
    (base/(role+'.json')).write_text(json.dumps(dict(role=role,anchors=P,bones=data),indent=2),encoding='utf8')
    # One rectangular test coupon, weighted along the spring, used only to force a real GLB skin.
    a,b=Vector(P['wrist.L']),Vector(P['glove.L'])
    pts=[];faces=[]
    for i in range(5):
        for off in [-.01,.01]:pts.append(a.lerp(b,i/4)+Vector((0,off,0)).cross(b-a).normalized()*.005)
        if i:faces.append((2*i-2,2*i-1,2*i+1,2*i))
    mesh=bpy.data.meshes.new("Coupon")
    mesh.from_pydata(pts,[],faces)
    obj=bpy.data.objects.new("Coupon",mesh)
    bpy.context.collection.objects.link(obj)
    r.bind(obj,arm,lambda p:r.spring_weights(p,P))
    bpy.context.view_layer.update()
    def points():
        bpy.context.view_layer.update()
        ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return [ev.matrix_world@v.co for v in ev.data.vertices]
    rest=points()
    pb=arm.pose.bones['glove.L']
    pb.location.y=.24
    pos=points()
    distal=[]
    for i in range(5):
        moved=(pos[2*i]+pos[2*i+1]-rest[2*i]-rest[2*i+1])*.5
        assert (moved-(b-a).normalized()*.06*i).length<1e-5,(i,moved)
        distal.append(round(moved.length,6))
    pb.location.zero()
    assert max((v-w).length for v,w in zip(rest,points()))<1e-6
    bends={}
    for side in ('.L','.R'):
        for n,angle,tip in [('forearm',90,'hand'),('upper_arm',55,'forearm'),('shin',-65,'foot'),('thigh',45,'shin')]:
            pose=arm.pose.bones[n+side]; end=arm.pose.bones[tip+side]
            home=end.head.copy()
            pose.rotation_quaternion=Matrix.Rotation(math.radians(angle),3,'X').to_quaternion()
            bpy.context.view_layer.update()
            bends[n+side]=(end.head-home).length
            assert (pose.tail-end.head).length<1e-5 and bends[n+side]>.15
            pose.matrix_basis=Matrix.Identity(4)
            bpy.context.view_layer.update()
            assert (end.head-home).length<1e-6
    bpy.ops.export_scene.gltf(filepath=str(probe/(role+'.glb')),export_format='GLB',export_yup=True,export_animations=False,export_skins=True,export_def_bones=False)
    summary={'bones':len(B),'anchors':len(P),'worst_rest_error':worst,'coupon_shift_m':distal,'joint_displacements':bends}
    (probe/(role+'-blender.json')).write_text(json.dumps(summary,indent=2))
    print('PASS',role,summary)
