def build():
 upper();trousers()
 for s in [-1,1]:
  rows,edge=jacket(s)
  if 'details' in globals():details(s,rows,edge)
 if 'finish' in globals():finish()
 else:
  shot('fit',(0,0,1.02),(0,-3,0),2.2,760,820,4)
  shot('fitangle',(0,0,1.28),(1.3,-2,.39),1.72,760,720,5)

def consolidate():
 # Combine draw calls and weld the tailored seams in rest space.
 bpy.ops.object.select_all(action='DESELECT')
 for o in list(sc.objects):
  if o.type=='MESH':o.select_set(True)
 bpy.context.view_layer.objects.active=next(o for o in sc.objects if o.type=='MESH')
 bpy.ops.object.join()
 obj=bpy.context.object;obj.name='Echo'
 data=obj.data;data.name='Echo • skin'
 bm=bmesh.new();bm.from_mesh(data)
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
 bmesh.ops.remove_doubles(bm,verts=[v for v in bm.verts if .73<v.co.z<1.47 and v.is_boundary],dist=.000008)
 bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
 bm.to_mesh(data);bm.free();data.update()
 data.calc_loop_triangles()
 print('STATISTICS',len(data.vertices),len(data.loop_triangles),len(data.materials),flush=True)
 return obj
def finish():
 obj=consolidate()
 sc.render.fps=60
 arm.show_in_front=False
 arm.select_set(True)
 if 'first' in args:
  bpy.ops.export_scene.gltf(filepath=str(D/'echo.glb'),export_format='GLB',use_selection=True,export_animations=False,export_yup=True,export_def_bones=False,export_leaf_bone=False,export_vertex_color='MATERIAL')
  shot('full',(0,0,1),(0,-3,0),2.22,750,820,4)
  shot('grip',(.78,-.08,1),(.1,-3,.2),.47,488,456,4)
  shot('open',(-.795,-.025,.922),(-.5,-3,-.24),.334,468,468,4)
 else:plates(obj)

def cloth(obj):
 import numpy as np
 n=256
 y,x=np.mgrid[:n,:n]
 noise=np.random.default_rng(50).standard_normal((n,n))
 weave=np.sin((x+y)*pi*.5)*.072+np.cos((x-y)*pi*.25)*.039
 grain=np.clip(.79+noise*.115+weave,.40,1.)
 im=bpy.data.images.new('Twill',n,n,alpha=False,float_buffer=False)
 im.pixels.foreach_set(np.stack([grain,grain,grain,np.ones_like(grain)],axis=2).astype('f').ravel())
 im.update()
 im.filepath_raw=str(D/'twill.png')
 im.file_format='PNG';im.save();im.pack()
 mat=M['Canvas'];nodes=mat.node_tree.nodes;link=mat.node_tree.links.new
 tex=nodes.new('ShaderNodeTexImage');tex.image=im;tex.location=(-650,-50)
 rgb=nodes.new('ShaderNodeMixRGB');rgb.blend_type='MULTIPLY';rgb.inputs[0].default_value=1;rgb.location=(-240,100)
 colnode=next(v for v in nodes if v.type=='VERTEX_COLOR')
 colnode.location=(-660,230)
 link(tex.outputs[0],rgb.inputs[1]);link(colnode.outputs[0],rgb.inputs[2]);link(rgb.outputs[0],nodes.get('Principled BSDF').inputs['Base Color'])
 data=obj.data
 uv=data.uv_layers.new(name='Loom',do_init=False)
 for f in data.polygons:
  if data.materials[f.material_index]!=mat:continue
  a=max(range(3),key=lambda i:abs(f.normal[i]))
  for j in f.loop_indices:
   v=data.vertices[data.loops[j].vertex_index].co
   if .19<v.z<.875 and .025<abs(v.x)<.39:
    # A continuous diagonal weave through the front and side of each trouser leg.
    uv.data[j].uv=((v.x+.57*v.y*(1 if v.x>0 else -1))*4,v.z*4)
   else:uv.data[j].uv=(v[(a+1)%3]*4,v[(a+2)%3]*4)
 data.color_attributes.active_color_index=0
def pose(key):
 import json
 data=json.loads((D/'motion.json').read_text())[key] if key not in ('282','894') else json.loads((D/'contact.json').read_text())[key]['skin']
 C=Matrix.Rotation(pi/2,4,'X')
 for bone in arm.pose.bones:
  r=data[bone.name]
  mat=Matrix([v+[int(i==3)] for i,v in enumerate(r)]).transposed()
  bone.matrix=C@mat@C.inverted()@bone.bone.matrix_local
  bpy.context.view_layer.update()
def plates(obj):
 cloth(obj)
 bpy.ops.wm.save_as_mainfile(filepath=str(D/'echo.blend'),compress=True)
 bpy.ops.export_scene.gltf(filepath=str(D/'echo.glb'),export_format='GLB',use_selection=True,export_animations=False,export_yup=True,export_def_bones=False,export_leaf_bone=False,export_vertex_color='MATERIAL')
 if 'asset' in args:return
 if 'sculpt' in args:
  shot('study_grasp',(.84,-.079,1),(.3,-3,.25),.54,540,500,5)
  shot('study_crown',(0,0,1.732),(1,-3,.28),.89,790,610,5)
  showcase()
  shot('study_34',(0,-.17,.84),(2.35,-2.5,.23),1.98,850,785,5)
  contact(480,4)
 elif 'check' in args:
  shot('standing',(0,0,1),(0,-3,0),2.25,810,810,5)
  pose('seal')
  shot('battle',(0,-.32,.82),(-3,-.53,.18),2.11,720,609,5)
  showcase()
  shot('trial',(0,-.17,.87),(2.35,-2.5,.27),2.04,790,736,5)
  contact(505,4)
 elif 'pose' in args:
  for k in ['release','idle','light','seal']:
   pose(k)
   shot(k,(0,-.1,.88),(2,-2.3,.2),2.03,590,590,4)
  shot('detail',(0,-.1,1.465),(1,-3,.1),.86,630,510,4)
 else:finalviews()


def showcase():
 # Alternate key art pose on the same skin, with the tablet presented to the lens.
 pose('seal')
 # Plant the display pose with a two-link solve. Both shoe soles use the rest Z plane.
 for s,target in [(-1,(-.287,-.542,.108)),(1,(.343,.302,.108))]:
  tag=tags(s)
  foot,shin,thigh=[arm.pose.bones[k+tag] for k in ['foot','shin','thigh']]
  h=thigh.head.copy();end=V(target)
  d=end-h;l=d.length;d.normalize()
  pole=V((s*.59,-1,.06))
  pole=(pole-d*d.dot(pole)).normalized()
  a,b=thigh.bone.length,shin.bone.length
  t=(a*a-b*b+l*l)/(2*l)
  mid=h+d*t+pole*sqrt(a*a-t*t)
  for bone,src,dst in [(thigh,h,mid),(shin,mid,end),(foot,end,None)]:
   if dst is None: rot=Matrix.Rotation(.95 if s==1 else -.32,4,'Z')
   else: rot=bone.bone.matrix_local.to_3x3().col[1].rotation_difference((dst-src).normalized()).to_matrix().to_4x4()
   bone.matrix=Matrix.Translation(src)@rot@bone.bone.matrix_local.to_3x3().to_4x4()
   bpy.context.view_layer.update()
  assert abs(foot.head.z-.108)<.00005
 def turn(name,rotation):
  p=arm.pose.bones[name];t=Matrix.Translation(p.head)
  p.matrix=t@rotation@t.inverted()@p.matrix
  bpy.context.view_layer.update()
 rot=lambda a,u:Matrix.Rotation(a,4,u)
 turn('head',rot(.33,'Z')@rot(-.17,'Y')@rot(.108,'X'))
 turn('upper_arm.L',rot(-.16,'Z'))
 turn('hand.L',rot(1.69,arm.pose.bones['hand.L'].y_axis))
 turn('hand.R',rot(.51,'Z'))
 arm.pose.bones['jaw'].rotation_quaternion=Quaternion(X,-.026)
 bpy.context.view_layer.update()


def contact(w,samples):
 import json
 C=Matrix.Rotation(pi/2,4,'X')
 for key in ['282','894']:
  pose(key)
  r=json.loads((D/'contact.json').read_text())[key]['world']
  mat=Matrix([v+[int(i==3)] for i,v in enumerate(r)]).transposed()
  arm.matrix_world=C@mat@C.inverted()
  bpy.context.view_layer.update()
  shot('frame'+key,(0,0,.895),(-.1,-3,.43),2.1,w,w,samples)
  arm.matrix_world=Matrix.Identity(4)
  bpy.context.view_layer.update()

def finalviews():
 # All plates use the export mesh. No holdout planes, material overrides or image overlays.
 shot('front',(0,0,1.015),(0,-3,0),2.26,1000,1000,8)
 shot('side',(0,-.02,1.015),(3,0,0),2.26,580,1000,8)
 shot('back',(0,0,1.015),(0,3,0),2.26,1000,1000,8)
 shot('portrait',(0,-.01,1.70),(1,-3,.19),.855,996,800,12)
 shot('grip',(.839,-.079,1.0),(.3,-3,.25),.545,650,600,9)
 shot('open',(-.795,-.025,.922),(-.5,-3,-.24),.334,600,600,9)
 showcase()
 shot('echo_34',(0,-.17,.84),(2.35,-2.5,.23),1.98,1060,980,9)
 contact(540,5)





