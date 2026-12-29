import bpy,sys,os,json,math
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from mathutils import Vector as V,Matrix as M
from mathutils.bvhtree import BVHTree
from correct import *
from apply_key import install,KEY,C
from scenario_parts import joint_stations
assert bpy.app.background and not bpy.app.online_access and bpy.app.version==(5,3,1)
out=Path(sys.argv[-1]);bpy.ops.wm.read_factory_settings(use_empty=True)
ctx=bpy.context;scene=ctx.scene
scene.render.engine='CYCLES';scene.render.threads_mode='FIXED';scene.render.threads=2
cy=scene.cycles;cy.device='CPU';cy.denoising_use_gpu=False;cy.samples=5;cy.max_bounces=2;cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.seed=124;cy.use_adaptive_sampling=False
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
ctx.preferences.filepaths.file_preview_type='NONE'
stations=joint_stations(H,K,A)
spacing=(stations[3]-stations[2]).length
print('STATIONS',spacing,flush=True)
assert abs(spacing-.12*np.linalg.norm(A-K))<1e-6
p,q,w,f,mat,names,poses,field,rear,region=evaluate(out,out,spacing)
bpy.ops.import_scene.gltf(filepath=str(out/'echo.glb'),bone_heuristic='BLENDER',merge_vertices=False)
ctx.view_layer.update()
arm,=[o for o in scene.objects if o.type=='ARMATURE']
ob,=[o for o in scene.objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers)]
assert len(ob.data.polygons)==len(f)
for o in scene.objects:o.animation_data_clear()
key,fold=install(ob,out/'knee_R.npz')
report={'version':bpy.app.version_string,'build':bpy.app.build_hash.decode(),'python':sys.version,'numpy':np.__version__,'background':bool(bpy.app.background),'cpu':cy.device,'threads':scene.render.threads,'offline':not bpy.app.online_access,'calibration':'recall','key':key.name,'stations':list(map(list,stations)),'interval_m':spacing,'samples':cy.samples,'poses':{},'camera':{}}
B={b.name:b.matrix_local.copy() for b in arm.data.bones};U=arm.matrix_world.copy()
X=M(C.tolist()).to_4x4()
def pose(m):
    T={}
    for k in names:
        D=M(np.vstack([np.array(m[k]).T,[0,0,0,1]]).tolist())
        T[k]=U.inverted()@X@D@X.inverted()@U@B[k]
    for pb in arm.pose.bones:
        k=pb.name;parent=pb.parent.name if pb.parent else None
        pb.matrix_basis=B[k].inverted()@B[parent]@T[parent].inverted()@T[k] if parent else B[k].inverted()@T[k]
def coords(value,rear_value=0):
    key.value=value;fold.value=rear_value
    ctx.view_layer.update()
    obj=ob.evaluated_get(ctx.evaluated_depsgraph_get())
    vs=np.empty((len(p),3),np.float32)
    obj.data.vertices.foreach_get('co',vs.ravel());tf=np.array(obj.matrix_world)
    return (vs@tf[:3,:3].T+tf[:3,3])@C
def overlap(points):
    # Only actual cloth shell, exclude the detached stitched welts via major connected island.
    tree=BVHTree.FromPolygons(points[idx].tolist(),small.tolist(),all_triangles=True,epsilon=0)
    return {(i,j) for i,j in tree.overlap(tree) if i<j and not set(small[i]).intersection(small[j])}
def panel_indices():
    tri=f[region[f].all(1)]
    weld,dup=np.unique(np.round(p,6),axis=0,return_inverse=True);dup=dup.ravel()
    link={}
    for a,b,c in dup[tri]:
        for i,j in [(a,b),(b,c),(c,a)]:link.setdefault(i,set()).add(j);link.setdefault(j,set()).add(i)
    groups=[]
    while link:
        group=set();todo={next(iter(link))}
        while todo:
            i=todo.pop()
            if i in group:continue
            group.add(i);todo.update(link.pop(i,set())-group)
        groups.append(group)
    shell=max(groups,key=len)
    tri=tri[np.isin(dup[tri[:,0]],list(shell))]
    # Weld duplicate seam endpoints for adjacency.
    unique,order,remap=np.unique(dup[tri.ravel()],return_index=True,return_inverse=True)
    return tri.ravel()[order],remap.reshape(-1,3)
idx,small=panel_indices()
report['tested_shell_triangles']=len(small)
print('SHELL',len(small),flush=True)
g=np.array(names)[q[np.arange(len(q)),w.argmax(1)]]
skin=np.isin(g,['hand.R','fingers.R','thumb.R']) & (mat=='echo.Skin')
ids,inds=np.unique(f[skin[f].all(1)],return_inverse=True)
def against_hand(points):
    leg=BVHTree.FromPolygons(points[idx].tolist(),small.tolist(),all_triangles=True)
    hand=BVHTree.FromPolygons(points[ids].tolist(),inds.reshape(-1,3).tolist(),all_triangles=True)
    return len(leg.overlap(hand))
for name,m in poses.items():
    angle,center,n,t=geometry(m);val=response(angle)
    pose(m);b=coords(0);c=coords(val,flexion(angle))
    errs=[float(abs(x-lbs(p+r*field+s*rear,q,w,names,m)).max()) for x,r,s in [(b,0,0),(c,val,flexion(angle))]]
    ca,cb=overlap(b),overlap(c)
    report['poses'][name]=dict(angle=float(angle),weight=val,bounds_error_m=errs,max_outside_m=float(abs(b[~region]-c[~region]).max()),intersections=[len(ca),len(cb)],new_pairs=len(cb-ca))
    report['poses'][name].update(hand_pairs=[against_hand(b),against_hand(c)],rear_weight=flexion(angle),front_only_pairs=len(overlap(coords(val))))
    print('CHECK',name,errs,len(ca),len(cb),len(cb-ca),report['poses'][name]['hand_pairs'],flush=True)
    assert max(errs)<1e-5 and abs(c[~region]-b[~region]).max()<1.e-6
    assert abs(coords(0)-b).max()<1e-6
report['key_reset_all']=True
(out/'readback.json').write_text(json.dumps(report,indent=2),encoding='utf8')
gray=bpy.data.materials.new('Diffuse clay');gray.use_nodes=True
nt=gray.node_tree
bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
bs.inputs['Base Color'].default_value=(.43,.463,.49,1);bs.inputs['Roughness'].default_value=.61
for slot in ob.material_slots:slot.material=gray
scene.world=bpy.data.worlds.new('Studio');scene.world.use_nodes=True
bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs[0].default_value=(.245,.268,.31,1);bg.inputs[1].default_value=.39
def place(name,data):
    obj=bpy.data.objects.new(name,data);scene.collection.objects.link(obj);return obj
def light(name,at,focus,energy,size):
    o=place(name,bpy.data.lights.new(name,'AREA'));o.data.energy=energy;o.data.size=size
    o.location=at;o.rotation_euler=(V(focus)-V(at)).to_track_quat('-Z','Y').to_euler()
light('Key',(-1.3,-1.8,2.85),(0,0,.67),151,1.35)
light('Edge',(-.6,1.32,1.58),(0,0,.68),112,1.1)
light('Fill',(1.55,-1.26,.91),(0,0,.71),48,1.7)
cam=place('Proof',bpy.data.cameras.new('Proof'));scene.camera=cam
cam.data.type='ORTHO'
def shade_control(label):
    # Independent variable: normals only. Temporarily swap in the exact evaluated mesh,
    # shading across positional duplicates on the trouser shell. Keep all other loops.
    dg=ctx.evaluated_depsgraph_get();view=ob.evaluated_get(dg)
    ev=bpy.data.meshes.new_from_object(view,depsgraph=dg,preserve_all_data_layers=True)
    x=np.empty((len(p),3),np.float32);ev.vertices.foreach_get('co',x.ravel())
    vi=np.empty(len(ev.loops),np.int32);ev.loops.foreach_get('vertex_index',vi)
    cn=np.empty((len(vi),3),np.float32);ev.corner_normals.foreach_get('vector',cn.ravel())
    tri=idx[small];face=cross(x[tri].astype(float));sums=np.zeros((len(p),3))
    for j in range(3):np.add.at(sums,tri[:,j],face)
    shell={tuple(v):i for i,v in zip(idx,np.round(p[idx],6))}
    group=np.full(len(p),-1,int)
    for j in np.flatnonzero(region):group[j]=shell.get(tuple(np.round(p[j],6)),-1)
    loop=group[vi]
    mask=(loop>=0)&(abs(p[vi,1]-.484)<.18)&(p[vi,2]>.052)
    outward=unit(sums[loop[mask]])
    before=cn[mask].copy()
    dot=lambda a,b:np.degrees(np.arccos(np.clip((a*b).sum(1),-1,1)))
    jump=dot(before,outward)
    def disagreement(norms):
        acc=np.zeros_like(sums);np.add.at(acc,loop[mask],norms)
        return dot(norms,unit(acc[loop[mask]]))
    err=disagreement(before)
    cn[mask]=outward;ev.normals_split_custom_set(cn.tolist());ev.update()
    post=np.empty_like(cn);ev.corner_normals.foreach_get('vector',post.ravel())
    change=disagreement(post[mask])
    report.setdefault('normal_control',{})[label]=dict(loops=int(mask.sum()),original_has_custom=bool(view.data.has_custom_normals),
        old_to_area_weighted_deg=np.percentile(jump,[50,95,100]).tolist(),old_max_offset_deg=float(err.max()),new_max_offset_deg=float(change.max()))
    old=ob.data
    mods=[mod for mod in ob.modifiers if mod.type=='ARMATURE']
    for mod in mods:mod.show_render=False;mod.show_viewport=False
    ob.data=ev;ctx.view_layer.update()
    after=np.empty_like(x);ob.evaluated_get(ctx.evaluated_depsgraph_get()).data.vertices.foreach_get('co',after.ravel())
    assert np.array_equal(x,after)
    scene.render.filepath=str(out/(label+'-C.png'));bpy.ops.render.render(write_still=True)
    ob.data=old
    for mod in mods:mod.show_render=True;mod.show_viewport=True
    ctx.view_layer.update();bpy.data.meshes.remove(ev)
def image_pair(name,label,eye,scale,full=False):
    m=poses[name];pose(m)
    val,ctr,_,_=geometry(m)
    point=V(C@ctr)
    if full:
        world=coords(0)@C.T
        point=V((world.min(0)+world.max(0))*.5)
    cam.location=point+V(eye).normalized()*3.5
    cam.rotation_euler=(point-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=scale
    scene.render.resolution_x=scene.render.resolution_y=640 if full else 456
    report['camera'][label]=dict(at=list(cam.location),target=list(point),ortho_scale=scale,pose=name)
    for k,v in [('A',0),('B',response(val))]:
        key.value=v;fold.value=flexion(val) if k=='B' else 0;ctx.view_layer.update()
        scene.render.filepath=str(out/(label+'-'+k+'.png'))
        bpy.ops.render.render(write_still=True)
    if label in ['three_quarter','front','profile']:shade_control(label)
for label,eye in [('profile',(-1,-.05,.04)),('three_quarter',(-.88,-.87,.14)),('front',(-.12,-1,.11))]:
    image_pair('recall',label,eye,.54)
image_pair('recall','body',(-.94,-.57,.14),2.08,True)
image_pair('air','air',(-1,-.03,.11),.55)
image_pair('recall','rear',(-.875,.42,-.08),.54)
(out/'readback.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print('FORM_LAB_COMPLETE',flush=True)
