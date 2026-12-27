def setup():
 world=sc.world=bpy.data.worlds.new("Nightshift")
 world.use_nodes=True
 bg=world.node_tree.nodes.get('Background')
 bg.inputs['Color'].default_value=(.28,.34,.54,1)
 bg.inputs['Strength'].default_value=.61
 nodes=world.node_tree.nodes
 mixsh=nodes.new("ShaderNodeMixShader")
 rays=nodes.new("ShaderNodeLightPath")
 flat=nodes.new("ShaderNodeBackground")
 flat.inputs['Color'].default_value=(.045,.048,.086,1)
 links=world.node_tree.links
 links.new(rays.outputs[0],mixsh.inputs[0])
 links.new(bg.outputs[0],mixsh.inputs[1])
 links.new(flat.outputs[0],mixsh.inputs[2])
 links.new(mixsh.outputs[0],nodes.get('World Output').inputs[0])
 for name,loc,color,pow,size in [('Key',(-2,-3,3.8),(1,.78,.63),260,2.4),('Sky',(2.2,-2.4,2.6),(.62,.78,1),155,2.5),('Halo',(1,1,3.2),(.56,.86,1),280,1.55),('Sunset',(-2,1,2.4),(1,.45,.18),335,1.4),('Bounce',(0,-1,.35),(1,.56,.4),21,1.6)]:
  a=bpy.data.lights.new(name,'AREA');a.energy=pow;a.color=color;a.shape='DISK';a.size=size
  o=bpy.data.objects.new(name,a);sc.collection.objects.link(o);o.location=loc
  o.rotation_euler=(V((0,0,1.25))-o.location).to_track_quat('-Z','Y').to_euler()
 cam=bpy.data.cameras.new('Plate')
 o=sc.camera=bpy.data.objects.new('Plate',cam);sc.collection.objects.link(o)
 cam.type='ORTHO'
 sc.view_settings.view_transform='AgX'
 sc.view_settings.look='AgX - Medium High Contrast'
 sc.view_settings.exposure=-.13
 sc.cycles.use_denoising=True
 sc.cycles.max_bounces=3
 sc.cycles.samples=6
 sc.render.resolution_percentage=100
 sc.render.image_settings.file_format='PNG'
def shot(name,target,off,span,w,h,samples=6):
 cam=sc.camera
 cam.data.ortho_scale=span
 cam.location=V(target)+V(off)
 cam.rotation_euler=(-V(off)).to_track_quat('-Z','Y').to_euler()
 sc.render.resolution_x=w;sc.render.resolution_y=h
 sc.cycles.samples=samples
 sc.render.filepath=str(D/(name+'.png'))
 bpy.ops.render.render(write_still=True)
setup()
face();hair()
if 'skull' in args:
 shot('skull',(0,-.08,1.684),(1,-3,.28),.83,760,570)
 shot('profile',(0,0,1.735),(3,-1,.26),.70,560,500)
else:
 build()


