# Small repeatable grain, woven twill and worn leather. No external assets.
materials=[]
def make_material(name,rough,metal,scale,strength):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    nt=mat.node_tree
    bs=nt.nodes.get('Principled BSDF')
    bs.inputs["Roughness"].default_value=rough
    bs.inputs["Metallic"].default_value=metal
    col=nt.nodes.new("ShaderNodeVertexColor")
    col.layer_name='Paint'
    col.location=(-560,430)
    if strength:
        rng=np.random.default_rng(400+len(materials))
        w=256
        y,x=np.mgrid[:w,:w]
        noise=rng.normal(size=(w,w))
        if name=='01 Twill':
            noise+=0.93*np.sin((x+y*2)*pi/5.12)+.65*np.cos(y*pi/2)*np.sin(x*pi/2)
            noise+=.38*np.sin(tau*(3*x+y)/w)*np.cos(tau*(x-4*y)/w)+.3*np.sin(tau*(12*x+5*y)/w)
            noise+=np.sin(tau*(x-y*2)/w*31)*.33
        if name=='02 Hide':
            noise+=.41*(np.roll(noise,1,0)+np.roll(noise,1,1))
            noise+=.31*np.sin((x+y)*pi/32)*np.cos((x-y)*pi/16)
        if name=='06 Stubble':
            seeds=(rng.random((w,w))>.977).astype(float)
            noise+=5.3*seeds+3*np.roll(seeds,1,0)+1.4*np.roll(seeds,-1,1)
        if name=='00 Warm':
            noise+=3*(rng.random((w,w))>.986)
        rgba=np.ones((w,w,4),np.float32)
        rgba[:,:,:3]=np.clip(1-strength*(1+noise[:,:,None]),.5,1)
        im=bpy.data.images.new(name+' grain',width=w,height=w,alpha=False)
        im.pixels.foreach_set(rgba.ravel());im.update()
        im.filepath_raw=str(ROOT/(name.replace(' ','_')+'.png'));im.file_format='PNG'
        im.save();im.pack()
        tex=nt.nodes.new('ShaderNodeTexImage');tex.location=(-600,100);tex.image=im
        mul=nt.nodes.new('ShaderNodeMixRGB');mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1;mul.location=(-240,310)
        nt.links.new(col.outputs[0],mul.inputs[1]);nt.links.new(tex.outputs[0],mul.inputs[2]);nt.links.new(mul.outputs[0],bs.inputs[0])
    else:nt.links.new(col.outputs[0],bs.inputs[0])
    materials.append(mat)
    return scale
scales=[make_material(*spec) for spec in [('00 Warm',.59,0,.23,.037),('01 Twill',.76,0,.34,.098),('02 Hide',.47,.035,.35,.082),('03 Brushed',.384,.74,.195,.039),('04 Enamel',.26,0,.17,0),('05 Chestnut',.56,0,.18,.046),('06 Stubble',.67,0,.18,.068)]]
execute('tension.py')
obs=[]
for name,(v,f,colors,weights,mats) in parts.items():
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f)
    ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);obs.append(ob)
    used=sorted(set(mats))
    for i in used:me.materials.append(materials[i])
    for poly,idx in zip(me.polygons,mats):poly.material_index=used.index(idx);poly.use_smooth=True
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(me);bm.free()
    me.update()
    color=me.color_attributes.new(name="Paint",type="BYTE_COLOR",domain="POINT")
    color.data.foreach_set("color",np.array([(*c,1) for c in colors],np.float32).ravel())
    uv=me.uv_layers.new(name="Weave")
    for poly in me.polygons:
        axis=max(range(3),key=lambda i:abs(poly.normal[i]))
        size=scales[used[poly.material_index]]*1000
        for j in poly.loop_indices:
            p=v[me.loops[j].vertex_index]
            uv.data[j].uv=(p[(axis+1)%3]*1000/size,p[(axis+2)%3]*1000/size)
    rig.bind(ob,arm,weights)
    if name in garment_zones:fold_garment(me,name)
    print(name,len(me.vertices),len(me.loops)-2*len(me.polygons))
execute('finish.py')
print("TRIS",sum(len(o.data.loops)-2*len(o.data.polygons) for o in obs),flush=True)
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=4 if 'draft' in ARGS else 7
scene.cycles.max_bounces=3;scene.cycles.diffuse_bounces=1;scene.cycles.glossy_bounces=1
scene.cycles.use_denoising=True
scene.cycles.denoiser='OPENIMAGEDENOISE'
scene.cycles.denoising_use_gpu=False
scene.render.threads_mode='FIXED';scene.render.threads=3
scene.render.image_settings.file_format='PNG'
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Slate')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.092,.112,.158,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.65
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
def lamp(name,loc,power,size,color):
    l=bpy.data.lights.new(name,'AREA');l.energy=power;l.shape='DISK';l.color=color;l.size=size
    ob=bpy.data.objects.new(name,l);scene.collection.objects.link(ob);ob.location=loc
    ob.rotation_euler=(V((0,0,1.31))-V(loc)).to_track_quat('-Z','Y').to_euler()
lamp('Sunset',(-3,-4,4.8),510,3.3,(1,.78,.63))
lamp('Sky',(3,-3.2,2.85),239,3.1,(.66,.79,1))
lamp('Rim',(1,1.5,3.5),345,1.9,(1,.48,.29))
lamp('Edge',(-3,2,2.2),267,2.5,(.6,.7,1))
cam=bpy.data.cameras.new('Orthographic');cam.type='ORTHO'
camera=bpy.data.objects.new('Camera',cam);scene.collection.objects.link(camera);scene.camera=camera
def shot(name,focus,az,el,span,w,h,render=True):
    a=math.radians(az);e=math.radians(el)
    d=V((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))
    camera.location=V(focus)+d*7;camera.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();cam.ortho_scale=span
    scene.render.resolution_x=w;scene.render.resolution_y=h
    scene.render.filepath=str(ROOT/(name+'.png'))
    if render:bpy.ops.render.render(write_still=True)
def shadow_floor():
    me=bpy.data.meshes.new('Studio ground')
    me.from_pydata([(-70,-70,-.0005),(70,-70,-.0005),(70,70,-.0005),(-70,70,-.0005)],[],[(0,1,2,3)])
    ground=bpy.data.objects.new('Studio ground',me)
    scene.collection.objects.link(ground)
    ground.is_shadow_catcher=True
if 'pose' in ARGS or 'export' in ARGS:execute('game.py')
if 'portrait' in ARGS or 'face' in ARGS:
    for k,a in [('face',-36),('profile',-85),('smile',0)]:
        shot(k,(0,-.074,1.946),a,1,.665,560 if 'draft' in ARGS else 960,560 if 'draft' in ARGS else 960)

if 'spot' in ARGS:
    shot('test3',(0,-.07,1.11),-27,2,2.76,820,734)
    shot('testface',(0,-.085,1.95),-49,2,.66,530,530)
if 'body' in ARGS:
    res=820 if 'draft' in ARGS else 1140
    for label,a in [('front',0),('side',-90),('back',180),('three',-34)]:
        shot(label,(.075,-.07,1.12),a,2,2.76 if label!='side' else 2.51,res if label!='side' else round(res*.69),round(res*.91))
if 'hands' in ARGS:
    for label,s in [('spring',1),('mitt',-1)]:
        pos=A['glove'+side(s)]*.001
        shot(label,pos+V((-.095*s,0,.073)) if s>0 else pos,-13*s,13,.81 if s>0 else .54,700,700)

