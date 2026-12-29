"""Pack source images, annotate project and verify the scene after reopening."""
import hashlib
def textures():
    records={}
    for img in D.images:
        if img.type!='IMAGE' or img.source!='FILE':continue
        if not img.packed_file:img.pack()
        assert img.packed_file and img.size[0]>0 and img.size[1]>0
        records[img.name]=dict(size=list(img.size),sha256=hashlib.sha256(img.packed_file.data).hexdigest(),packed=bool(img.packed_file))
    expected={sha for role in ['oath','echo'] for sha in manifest[role]['embedded'].values()}
    assert expected=={row['sha256'] for row in records.values()},records
    return records
report['images']=textures()
print('PACKED_IMAGES',len(report['images']),flush=True)
for i in D.images:
    if i.packed_file:i.filepath_raw='//textures/'+i.name+'.png'
for i in D.objects:
    if i.type=='ARMATURE':
        for pb in i.pose.bones:pb.rotation_mode='QUATERNION'
scene.name='Rooftop | Offline key art'
for screen in D.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.region_3d.view_perspective='CAMERA'
            sp.region_3d.view_camera_zoom=9.0
            sp.shading.type='SOLID';sp.shading.color_type='VERTEX';sp.overlay.show_overlays=False
            sp.clip_start=.005
for n,x,y in [(rl,0,140),(hs,350,140),(glare,650,140),(comp,960,140)]:n.location=x,y
bpy.ops.object.select_all(action='DESELECT')
ctx.view_layer.objects.active=camera
text=D.texts.new('READ ME · 屋顶交锋')
text.write('原创双人离线美术镜头 | Blender Cycles CPU | 非 Godot 截图\n'
           '两套游戏 GLB，原网格、原材质、原权重。角色选 00 集合中的 Armature，Pose Mode 编辑姿态。\n'
           '视图初始为实体模式。相机机位与渲染路径已设置。背景、道具、护盾均为三维物件。\n'
           '所有纹理已内嵌。使用项目共享串行队列和后台 CPU 渲染。\n\n'+json.dumps(manifest,indent=2,ensure_ascii=False))
if final:
    scene.render.filepath='//Rooftop-Blender-CPU.png'
    scene.render.use_file_extension=True
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/'Rooftop.blend'),check_existing=False,compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(dest/'Rooftop.blend'),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    assert scene.render.engine=='CYCLES' and scene.cycles.device=='CPU' and scene.render.threads==3
    assert sum(len(o.data.bones) for o in scene.objects if o.type=='ARMATURE')==90
    assert not D.libraries and textures()==report['images']
    assert sum(len(m.data.polygons) for m in scene.objects if m.type=='MESH' and any(mod.type=='ARMATURE' for mod in m.modifiers))==232578
    report['save_reopen']=True
    print('REOPENED 232578 TRIS / 90 BONES / 7 PACKED PNG',flush=True)
(dest/'review.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
