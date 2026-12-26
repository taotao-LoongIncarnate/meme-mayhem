"""Blender 4.5 LTS: run in a fresh background process. All lengths in metres."""
import bpy as b, json, math, sys
from pathlib import Path
from mathutils import Vector as V, Quaternion as Q, Matrix
D=Path(__file__).resolve().parent
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene
sc.unit_settings.system='METRIC'
sc.render.engine='CYCLES'
sc.cycles.samples=12
sc.cycles.use_denoising=True
sc.cycles.max_bounces=4
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.resolution_x, sc.render.resolution_y=1280,1440
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Softbox')
sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.59,.72,.89,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.52
b.context.preferences.filepaths.save_version=0
def mat(name,color,metal=0,rough=.36,glow=0):
    m=b.data.materials.new(name)
    m.use_nodes=True
    p=m.node_tree.nodes['Principled BSDF'].inputs
    m.diffuse_color=p['Base Color'].default_value=(*color,1)
    p['Metallic'].default_value=metal
    p['Roughness'].default_value=rough
    if glow:
        p['Emission Color'].default_value=(*color,1)
        p['Emission Strength'].default_value=glow
    return m
white=mat('Porcelain',(.82,.875,.87),.18,.28)
gray=mat('Alloy',(.28,.37,.43),.68,.28)
dark=mat('Basalt',(.028,.052,.08),.44,.34)
rubber=mat('Flex',(.012,.02,.028),.04,.54)
glass=mat('Obsidian',(.006,.016,.027),.32,.21)
orange=mat('Tangerine',(.97,.15,.012),.14,.29)
lit=mat('Ice',(.03,.82,1),.12,.2,2.6)
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
I=Q()
parts={}
meta={}
def start(name,parent,head,tail):
    global batch,key,pivot,frame
    key=name
    pivot=V(head)
    frame=Z.rotation_difference((V(tail)-pivot).normalized())
    meta[key]=dict(parent=parent,head=list(head),tail=list(tail))
    batch=[]
def finish():
    b.ops.object.select_all(action='DESELECT')
    for o in batch: o.select_set(True)
    ctx=b.context.view_layer
    ctx.objects.active=batch[0]
    b.ops.object.join()
    o=ctx.objects.active
    # Bake all rotations and scaling into local geometry. Leave only the joint translation.
    o.data.transform(Matrix.Translation(-pivot)@o.matrix_world)
    o.matrix_world=Matrix.Translation(pivot)
    o.name=o.data.name=key
    parts[key]=o
    o['rig_parent']=meta[key]['parent'] or ''
    o['joint_end']=meta[key]['tail']
    o.select_set(False)
def piece(loc,m,rot=I,r=0):
    o=b.context.object
    o.location=pivot+frame@V(loc)
    o.rotation_mode='QUATERNION'
    o.rotation_quaternion=frame@rot
    o.data.materials.append(m)
    if r:
        for p in o.data.polygons: p.use_smooth=True
        mod=o.modifiers.new('Fillets','BEVEL')
        mod.width=r
        mod.segments=4
        mod.harden_normals=True
        b.ops.object.modifier_apply(modifier=mod.name)
        mod=o.modifiers.new('Normals','WEIGHTED_NORMAL')
        mod.keep_sharp=True
        b.ops.object.modifier_apply(modifier=mod.name)
    batch.append(o)
    return o
def box(pos,size,m,r=.01,rot=I,taper=1):
    b.ops.mesh.primitive_cube_add(size=1)
    for v in b.context.object.data.vertices:
        v.co.x*=size[0]*(taper if v.co.z>0 else 1)
        v.co.y*=size[1]*(taper if v.co.z>0 else 1)
        v.co.z*=size[2]
    piece(pos,m,rot,r)
def ball(pos,size,m):
    b.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,radius=1)
    o=piece(pos,m)
    o.data.transform(Matrix.Diagonal((*size,1)))
    for p in o.data.polygons: p.use_smooth=True
def disc(pos,r,h,m,axis=Z,edge=.003):
    b.ops.mesh.primitive_cylinder_add(vertices=40,radius=r,depth=h)
    for p in b.context.object.data.polygons: p.use_smooth=abs(p.normal.z)<.1
    piece(pos,m,Z.rotation_difference(axis),min(edge,h*.35,r*.3))
def stripe(z,w,d,h,m,r=.01):
    box((0,0,z),(w,d,h),m,r)
def pin(side,rad,w,depth=0):
    disc((0,0,depth),rad,w,dark,X)
    for d,fac,t,matl in [(0,.86,.009,gray),(.006,.68,.009,orange),(.012,.46,.01,dark),(.018,.22,.004,white)]:
        disc((side*(w/2+d),0,depth),rad*fac,t,matl,X)
def slits(y,z,w,count,space,material):
    for k in range(count):
        box((0,y,z+(k-(count-1)/2)*space),(w,.008,.009),material,.003)
start('Pelvis',None,(0,0,.91),(0,0,1.01))
stripe(.01,.335,.235,.17,dark,.055)
box((0,-.033,.002),(.24,.194,.134),white,.035,taper=1.25)
stripe(.077,.318,.244,.038,orange,.014)
box((0,-.146,.04),(.106,.028,.063),dark,.01)
box((0,-.161,.04),(.062,.006,.009),lit,.002)
finish()
start('Spine','Pelvis',(0,0,1.01),(0,0,1.17))
disc((0,0,.071),.094,.224,gray)
for z in [.013,.068,.123]:
    stripe(z,.244+z*.38,.192,.047,rubber,.021)
    box((0,-.086,z),(.146+z*.5,.055,.04),dark,.015)
finish()
start('Chest','Spine',(0,0,1.17),(0,0,1.455))
box((0,0,.115),(.325,.235,.302),dark,.058,taper=1.32)
box((0,-.01,.135),(.335,.278,.262),white,.055,taper=1.34)
box((0,-.018,.226),(.418,.277,.088),orange,.032,taper=1.05)
box((0,-.019,.194),(.42,.31,.099),white,.032,taper=1.03)
# Three diagonal porcelain inlays on the forward service plate
box((0,-.174,.166),(.192,.024,.088),dark,.011)
for k,m in enumerate([white,white,orange]):
    box(((k-1)*.041,-.188,.166),(.025,.008,.052),m,.003,Q(Y,.36))
box((0,-.156,.071),(.12,.036,.074),dark,.014)
slits(-.175,.071,.088,3,.016,gray)
box((0,.13,.137),(.245,.092,.235),dark,.026)
box((0,.176,.151),(.18,.035,.18),gray,.016)
slits(.195,.155,.125,5,.024,rubber)
for s in [-1,1]:
    box((s*.149,-.175,.194),(.044,.008,.014),orange,.003)
    box((s*.136,.127,.15),(.036,.062,.17),orange,.014)
finish()
start('Neck','Chest',(0,0,1.455),(0,0,1.535))
disc((0,0,.034),.076,.126,dark)
disc((0,0,.008),.105,.038,gray)
disc((0,0,.043),.08,.014,orange)
finish()
start('Head','Neck',(0,0,1.535),(0,0,1.81))
box((0,0,.134),(.368,.311,.303),white,.099)
box((0,-.084,.135),(.361,.199,.223),dark,.085)
box((0,-.115,.135),(.334,.159,.194),glass,.075)
for s in [-1,1]:
    box((s*.068,-.194,.141),(.038,.018,.083),lit,.009)
    disc((s*.179,.01,.13),.087,.042,dark,X,.008)
    disc((s*.203,.01,.13),.071,.021,orange,X,.007)
    disc((s*.214,.01,.13),.046,.011,white,X)
    disc((s*.221,.01,.13),.018,.005,gray,X)
    box((s*.064,.151,.15),(.023,.014,.065),gray,.006)
box((0,.01,.285),(.066,.114,.01),orange,.004)
slits(.156,.142,.066,3,.018,dark)
finish()
# Build limbs along local +Z. Use a stable transverse axis so details stay on the front.
for s,side in [(1,'.L'),(-1,'.R')]:
    sh=(s*.27,0,1.357)
    el=(s*.48,-.009,1.12)
    wr=(s*.664,-.06,.917)
    tip=(s*.78,-.089,.783)
    hip=(s*.117,0,.905)
    knee=(s*.153,-.033,.505)
    ankle=(s*.18,0,.13)
    def limb(n,parent,a,t):
        global frame
        start(n+side,parent+side if parent not in ('Chest','Pelvis') else parent,a,t)
        z=(V(t)-V(a)).normalized()
        x=z.cross(Y).normalized()
        frame=Matrix((x,z.cross(x),z)).transposed().to_quaternion()
    limb('UpperArm','Chest',sh,el)
    ball((0,0,0),(.103,.103,.103),dark)
    disc((0,0,.157),.057,.268,gray)
    box((0,0,.056),(.223,.217,.177),orange,.055,taper=.91)
    box((0,0,.168),(.156,.159,.14),white,.032,taper=.84)
    disc((0,0,.25),.065,.025,dark)
    box((0,.108,.044),(.074,.008,.019),white,.003)
    finish()
    limb('Forearm','UpperArm',el,wr)
    pin(s,.075,.147)
    disc((0,0,.148),.055,.221,gray)
    box((0,0,.15),(.183,.174,.178),white,.038,taper=.77)
    box((0,.084,.13),(.063,.013,.051),dark,.006)
    slits(.091,.13,.043,2,.017,lit)
    disc((0,0,.238),.073,.032,orange)
    disc((0,0,.261),.062,.022,dark)
    finish()
    limb('Hand','Forearm',wr,tip)
    ball((0,0,0),(.053,.053,.053),gray)
    box((0,0,.085),(.142,.135,.127),rubber,.034)
    box((s*.045,0,.076),(.07,.139,.101),dark,.023)
    for k in [-1,0,1]:
        box((k*.044,.018,.141),(.041,.108,.064),dark,.013)
    box((-s*.063,.043,.072),(.059,.073,.093),orange,.024,Q(Y,-s*.34))
    finish()
    limb('Thigh','Pelvis',hip,knee)
    ball((0,0,0),(.09,.092,.09),rubber)
    disc((0,0,.201),.071,.34,gray)
    box((0,0,.204),(.196,.204,.257),white,.044,taper=.8)
    box((s*.088,0,.204),(.023,.083,.166),dark,.011,Q(Y,-s*.066))
    box((s*.099,0,.17),(.012,.05,.043),orange,.005)
    disc((0,0,.329),.083,.03,dark)
    finish()
    limb('Shin','Thigh',knee,ankle)
    pin(s,.085,.162)
    box((0,.069,.008),(.137,.069,.128),orange,.028,taper=.86)
    disc((0,0,.186),.062,.315,gray)
    box((0,0,.196),(.199,.211,.251),white,.043,taper=.73)
    box((0,.092,.162),(.076,.041,.128),dark,.017,Q(X,.124))
    slits(.112,.146,.048,3,.02,gray)
    disc((0,0,.323),.08,.025,orange)
    disc((0,0,.349),.071,.031,dark)
    finish()
    start('Foot'+side,'Shin'+side,ankle,(s*.18,-.196,.063))
    frame=I
    ball((0,0,0),(.08,.08,.08),gray)
    box((0,-.066,-.101),(.205,.344,.058),rubber,.021)
    box((0,-.066,-.068),(.204,.338,.033),orange,.012)
    box((0,-.071,-.03),(.2,.324,.094),white,.034,taper=.94)
    box((0,-.038,.004),(.182,.212,.105),dark,.034,Q(X,.25))
    box((0,-.119,.017),(.159,.081,.059),white,.017,Q(X,.25))
    box((0,-.232,-.035),(.09,.008,.013),gray,.003)
    finish()
for o in parts.values(): o.select_set(True)
b.context.view_layer.objects.active=parts['Pelvis']
(D/'joints.json').write_text(json.dumps(dict(units='m',up='+Z',front='-Y',left='+X',joints=meta),indent=2),encoding='utf8')
b.ops.export_scene.gltf(filepath=str(D/'Relay.glb'),export_format='GLB',use_selection=True,export_extras=True,export_yup=True,export_texcoords=False,export_cameras=False,export_lights=False)
b.ops.object.select_all(action='DESELECT')
b.ops.wm.save_as_mainfile(filepath=str(D/'Relay.blend'))
# Studio is built only after saving. No ground, lights or cameras in the deliverables.
b.ops.mesh.primitive_plane_add(size=200)
b.context.object.data.materials.append(mat('Paper',(.48,.56,.63),0,.83))
target=V((0,0,.935))
def aim(o):
    o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
def light(loc,power,size,col):
    b.ops.object.light_add(type='AREA',location=loc)
    o=b.context.object
    o.data.energy=power
    o.data.shape='DISK'
    o.data.size=size
    o.data.color=col
    aim(o)
light((-3,-4,5),490,3.3,(1,.92,.8))
light((4,-2,3),240,3.1,(.74,.88,1))
light((1.3,3,4.3),620,2.4,(1,.94,.86))
b.ops.object.camera_add(location=(2.55,-7,2.59))
cam=sc.camera=b.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=2.23
aim(cam)
sc.render.filepath=str(D/'Relay.png')
b.ops.render.render(write_still=True)
