# All preview poses are rig-only FK. No mesh edits after the game export.
scene.render.fps=60
shot('home',(0,-.06,1.12),-28,3,2.88,1280,1100,False)
if 'export' in ARGS:
    arm.show_in_front=False;arm.hide_render=True
    bpy.ops.object.select_all(action='DESELECT')
    for ob in obs:ob.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'oath.blend'),compress=True)
    bpy.ops.object.join()
    hero=bpy.context.object;hero.name='Oath'
    hero.data.name='Express courier'
    arm.select_set(True);arm.hide_render=False
    # Export the active color once and explicitly connect each PBR base texture.
    # The visible blend retains the vertex multiply for Cycles.
    for m in materials:
        nt=m.node_tree
        tex=next((n for n in nt.nodes if n.type=='TEX_IMAGE'),None)
        bs=nt.nodes.get('Principled BSDF')
        if tex:nt.links.new(tex.outputs[0],bs.inputs[0])
        else:
            for link in list(bs.inputs[0].links):nt.links.remove(link)
            bs.inputs[0].default_value=(1,1,1,1)
    bpy.ops.export_scene.gltf(filepath=str(ROOT/'oath.glb'),export_format='GLB',use_selection=True,export_yup=True,export_skins=True,export_def_bones=False,export_animations=False,export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_image_format='AUTO',export_texcoords=True,export_normals=True,export_cameras=False,export_lights=False)
    for m in materials:
        nt=m.node_tree
        col=next(n for n in nt.nodes if n.type in ('MIX_RGB','VERTEX_COLOR') and (n.type=='MIX_RGB' or not any(q.type=='TEX_IMAGE' for q in nt.nodes)))
        nt.links.new(col.outputs[0],nt.nodes.get('Principled BSDF').inputs[0])
    print('EXPORTED',len(hero.data.vertices),'verts',len(hero.data.materials),'materials',len(arm.pose.bones),'bones',flush=True)
def update():bpy.context.view_layer.update()
def target(name,goal,roll=0):
    b=arm.pose.bones[name]
    v=V(goal).normalized()
    spin=Quaternion(v,roll)@b.vector.normalized().rotation_difference(v)
    b.matrix=Matrix.Translation(b.head)@spin.to_matrix().to_4x4()@b.matrix.to_3x3().to_4x4()
    update()
def orient(name,m):
    b=arm.pose.bones[name]
    b.matrix=Matrix.Translation(b.head)@(m@b.bone.matrix_local.to_3x3()).to_4x4()
    update()
def zero():
    for b in arm.pose.bones:b.matrix_basis=Matrix.Identity(4)
    update()
if 'pose' in ARGS:
    shadow_floor()
    zero()
    pb=arm.pose.bones
    orient('pelvis',rot(.03,.055,.08))
    orient('spine',rot(.10,.19,.01))
    orient('chest',rot(.14,.285,-.10))
    orient('neck',rot(.08,.2,.36))
    orient('head',rot(.15,.18,.71))
    target('upper_arm.L',(1,-.33,.09))
    target('forearm.L',(1,-.31,-.028))
    target('hand.L',(1,-.31,-.028))
    pb['glove.L'].location.y=.214
    target('upper_arm.R',(-.87,.08,-.83))
    target('forearm.R',(.28,-.95,-.12))
    target('hand.R',(.39,-.93,.09))
    target('thigh.R',(-.75,.07,-.685))
    target('shin.R',(-.675,.10,-.73))
    target('thigh.L',(.89,-.48,-.51))
    target('shin.L',(.16,.29,-.93))
    for s in [-1,1]:orient('foot'+side(s),rot(z=.72 if s>0 else -.195))
    a=pb['shin.L'].head
    h=pb['foot.R'].head.z
    drop=a.z-h
    if drop<pb['shin.L'].length:target('shin.L',(.50*sqrt(pb['shin.L'].length**2-drop**2),.8660254*sqrt(pb['shin.L'].length**2-drop**2),-drop))
    orient('foot.L',rot(z=.72))
    pb['root'].location.y=.135-h
    update()
    print("Feet",pb['foot.R'].head,pb['foot.L'].head,"Fist",pb['fist_socket.L'].head,flush=True)
    shot('impact',(.48,-.17,.99),-15,3,3.52,980 if 'draft' in ARGS else 1440,600 if 'draft' in ARGS else 900)
    if 'detail' in ARGS:shot('punch_34',(.48,-.17,.985),-37,5,3.5,1160,780)
    zero()
    if (ROOT/'hero_pose.json').exists():
        ts={k:Matrix(m) for k,m in json.loads((ROOT/'hero_pose.json').read_bytes()).items()}
        for b in arm.pose.bones:
            local=b.bone.matrix_local.inverted()
            if b.parent:local=local@b.parent.bone.matrix_local@ts[b.parent.name].inverted()
            b.matrix_basis=local@ts[b.name]
        update()
        shot('hero',(-.78,0,.91),0,2.5,3.32,1010 if 'draft' in ARGS else 1400,640 if 'draft' in ARGS else 890)
        zero()
    if 'quick' not in ARGS and (ROOT/'replay.py').exists():execute('replay.py')
    for s in ('.L','.R'):
        pb['lid'+s].location.y=-.032
        pb['brow'+s].location.y=.01
    pb['jaw'].rotation_quaternion=Quaternion(X,-.105)
    update()
    shot('expression',(0,-.074,1.929),-22,0,.674,550,550)
    zero()
