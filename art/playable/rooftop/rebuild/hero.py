"""Offline rooftop key art, built directly from the production skinned GLBs."""
import sys, json, random, math
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector as V, Matrix as M
from math import sin,cos,pi,sqrt,tau
dest=Path(sys.argv[-1]);here=dest.parent/'assets';sys.path.insert(0,str(dest.parent/'rebuild'));sys.dont_write_bytecode=True
manifest=json.loads((dest/'inputs.json').read_bytes())
final=manifest['mode']=='final'
import pose
bpy.ops.wm.read_factory_settings(use_empty=True)
ctx=bpy.context;scene=ctx.scene;D=bpy.data
scene.render.engine='CYCLES';scene.render.threads_mode='FIXED';scene.render.threads=3
cy=scene.cycles;cy.device='CPU';cy.samples=7;cy.use_denoising=True;cy.denoising_use_gpu=False;cy.denoiser='OPENIMAGEDENOISE';cy.max_bounces=4;cy.transparent_max_bounces=8;cy.sample_clamp_indirect=4
cy.samples=32 if final else 7
cy.use_adaptive_sampling=True;cy.adaptive_threshold=.032 if final else .07;cy.adaptive_min_samples=6 if final else 3;cy.seed=20261227
scene.render.resolution_x=2560 if final else 1280;scene.render.resolution_y=scene.render.resolution_x//2;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_depth='16' if final else '8';scene.render.image_settings.color_mode='RGB';scene.render.image_settings.compression=26
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=-.42
scene.render.filepath=str(dest/'Rooftop-Blender-CPU.png')
scene.render.use_stamp=False
scene['provenance']='Rooftop | Offline Cycles CPU key art from OATH-v1.0.0 and Echo d887dacd. Original pose, not a Godot screenshot.'
rng=random.Random(9217);rnd=rng.uniform;pick=rng.choice
report={'source':scene['provenance'],'blender':bpy.app.version_string,'samples':cy.samples}
for role in ['oath','echo']:
    R,P=pose.solve(here,role)
    stats=pose.measure(here,role,R,P)
    old=set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(here/(role+'.glb')),bone_heuristic='BLENDER',merge_vertices=False)
    new=set(scene.objects)-old
    for obj in new:obj.animation_data_clear()
    arm,=[o for o in new if o.type=='ARMATURE']
    meshes=[o for o in new if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==arm for m in o.modifiers)]
    assert len(meshes)>=1
    assert sum(len(m.data.polygons) for m in meshes)==manifest[role]['triangles']
    arm['asset_sha256']=manifest[role]['sha256']
    arm.show_in_front=False
    ar=D.collections.new('00 | '+role+' · GLB');scene.collection.children.link(ar)
    for item in [arm,*meshes]:
        for old_c in list(item.users_collection):old_c.objects.unlink(item)
        ar.objects.link(item)
    ctx.view_layer.update()
    A=arm.matrix_world.copy()
    B={b.name:b.matrix_local.copy() for b in arm.data.bones}
    assert set(B)==set(P)
    T={k:A.inverted()@M(P[k])@M(R[k]).inverted()@A@B[k] for k in P}
    for pb in arm.pose.bones:
        k=pb.name
        par=pb.parent.name if pb.parent else None
        pb.matrix_basis=B[k].inverted()@B[par]@T[par].inverted()@T[k] if par else B[k].inverted()@T[k]
    ctx.view_layer.update()
    err=max(abs(np.array(A@arm.pose.bones[k].matrix@B[k].inverted()@A.inverted()@M(R[k]))-P[k]).max() for k in P)
    dg=ctx.evaluated_depsgraph_get()
    pts=[]
    for obj in meshes:
        ob=obj.evaluated_get(dg);q=np.empty(len(ob.data.vertices)*3,dtype=np.float32)
        ob.data.vertices.foreach_get('co',q)
        tf=np.array(ob.matrix_world);pts.append(q.reshape(-1,3)@tf[:3,:3].T+tf[:3,3])
    pts=np.concatenate(pts)
    err2=abs(np.array([pts.min(0),pts.max(0)])-stats['body']).max()
    print('CHECK',role,len(B),len(pts),err,err2,flush=True)
    assert err<.0001 and err2<.001
    stats.update(bones=len(B),vertices=len(pts),matrix_max_error=float(err),bbox_max_error_m=float(err2),target_matrices={k:m.tolist() for k,m in P.items()})
    report[role]=stats
def collection(name):
    global layer
    layer=D.collections.new(name);scene.collection.children.link(layer)
def obj(name,data,at,mat=None):
    o=D.objects.new(name,data);layer.objects.link(o);o.location=at
    if mat:data.materials.append(mat)
    return o
def mesh(name,verts,faces,mat=None,at=(0,0,0)):
    m=D.meshes.new(name);m.from_pydata(verts,[],faces);m.update()
    return obj(name,m,at,mat)
def material(name,rgb,rough=.45,metal=0,lum=0,alpha=1):
    m=D.materials.new(name);m.use_nodes=True
    nt=m.node_tree;n=nt.nodes;n.clear();link=nt.links.new;out=n.new('ShaderNodeOutputMaterial')
    if lum:
        node=n.new('ShaderNodeEmission');node.inputs[0].default_value=(*rgb,1);node.inputs[1].default_value=lum
        m.cycles.emission_sampling='NONE'
    else:
        node=n.new('ShaderNodeBsdfPrincipled');node.inputs[0].default_value=(*rgb,1)
        node.inputs['Roughness'].default_value=rough;node.inputs['Metallic'].default_value=metal
    if alpha<1:
        mix=n.new('ShaderNodeMixShader');mix.inputs[0].default_value=alpha
        link(n.new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[1]);link(node.outputs[0],mix.inputs[2]);node=mix
    link(node.outputs[0],out.inputs[0])
    return m
def box(pos,size,mat,b=0,name='Block',rot=None):
    x,y,z=(d/2 for d in size)
    o=mesh(name,[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat,pos)
    if b:
        md=o.modifiers.new('Chamfer','BEVEL');md.width=b;md.segments=2
    if rot:o.rotation_euler=rot
    return o
def line(points,width,mat,name='Pipe',loop=False):
    data=D.curves.new(name,'CURVE');data.dimensions='3D';data.bevel_depth=width;data.bevel_resolution=2
    sp=data.splines.new('POLY');sp.points.add(len(points)-1);sp.use_cyclic_u=loop
    for p,c in zip(sp.points,points):p.co=(*c,1)
    return obj(name,data,(0,0,0),mat)
def light(name,kind,at,aim,power,color,size):
    l=D.lights.new(name,kind);l.energy=power;l.color=color
    if kind=='AREA':l.shape='DISK';l.size=size
    elif kind=='SUN':l.angle=size
    else:l.shadow_soft_size=size
    o=obj(name,l,at)
    if aim:o.rotation_euler=(V(aim)-V(at)).to_track_quat('-Z','Y').to_euler()
    return o
collection('01 | Camera & lighting')
camera=obj('Key art 60mm',D.cameras.new('Rooftop'),(0,-8.2,1.27))
camera.rotation_euler=(V((0,0,.927))-camera.location).to_track_quat('-Z','Y').to_euler()
scene.camera=camera;cam=camera.data;cam.lens=60;cam.sensor_width=36
cam.dof.use_dof=True;cam.dof.aperture_fstop=1.68;cam.dof.focus_distance=7.99;cam.dof.aperture_blades=8
scene.world=D.worlds.new('Lilac skylight');scene.world.use_nodes=True
bg=scene.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.32,.32,.72,1);bg.inputs[1].default_value=.31
light('Sunset','SUN',(-3.3,5,3.4),(0,0,0),11.3,(1,.51,.225),.041)
light('Honey rim','AREA',(-2.3,1.76,2.6),(-.54,0,1),605,(1,.51,.195),1.22)
light('Horizon reflection','AREA',(-2.18,3.7,.95),(-1.28,0,.085),90,(1,.47,.24),1.45)
light('Key','AREA',(-1.35,-3.45,3.35),(0,0,1.1),338,(1,.943,.912),2.95)
light('Lilac edge','AREA',(3.45,.75,2.55),(1.6,-.1,1),265,(.62,.60,1),1.6)
light('Bounce','AREA',(2,-3,1.85),(0,0,.92),122,(.73,.82,1),2.6)
light('Mint hair rim','AREA',(1.32,.82,2.27),(1.65,-.1,1.41),57,(1,.905,.65),.72)
collection('02 | Sunset, aerial perspective')
# A radiance field on a distant cyclorama. Screen-plane coordinates in metres.
def back(x,z,y):
    k=(y+8.2)/8.2
    return (x*k,y,1.27+(z-1.27)*k)
sky=material('Coral sunset',(1,1,1),lum=1)
skyN=sky.node_tree
attr=skyN.nodes.new('ShaderNodeVertexColor');attr.layer_name='Sky'
skyN.links.new(attr.outputs[0],skyN.nodes.get('Emission').inputs[0])
verts=[];colors=[];faces=[]
for j in range(71):
    z=.15+j*.038
    for i in range(181):
        x=-3.06+i*.034
        verts.append(back(x,z,55))
        r=math.hypot(x+1.795,z-1.635)
        w=.5+.23*sin(x*9+z*34)+.17*sin(14*x-z*54)+.1*sin(32*x+z*27)
        a=min(1,max(0,(z-1.55+.23*w)/.735))
        c=(1-a)*np.array([4.1,.985,.28])+a*np.array([.27,.154,.59])
        clouds=max(0,w-.4)*(.8+.3*sin(24*x+z*53))
        c+=np.array([1,.408,.137])*(clouds*1.58+7.2*math.exp(-5*r))
        colors.append((*c,1))
        if j and i:
            h=j*181+i;faces.append((h-182,h-181,h,h-1))
cyclo=mesh('Painted light field',verts,faces,sky)
attr=cyclo.data.color_attributes.new(name='Sky',type='FLOAT_COLOR',domain='POINT')
attr.data.foreach_set('color',np.array(colors,dtype=np.float32).ravel())
def distant(o):
    o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False
distant(cyclo)
distant(mesh('Sun',[back(-1.795+.111*cos(t*tau/80),1.635+.111*sin(t*tau/80),52) for t in range(80)],[tuple(range(80))],material('Sun disc',(1,.64,.29),lum=12)))
# Batch all solid facades and emissive windows per material.
batches={}
def distant_quad(mat,vs):
    q=batches.setdefault(mat,([],[]));n=len(q[0]);q[0].extend(vs);q[1].append(tuple(range(n,n+4)))
def rect(x,top,w,h,y,mat):
    distant_quad(mat,[back(a,b,y) for a,b in [(x,top-h),(x+w,top-h),(x+w,top),(x,top)]])
win=[material('Windows',c,lum=1) for c in [(2.6,1.16,.35),(.84,.43,.32),(.76,.53,.62),(1.6,.86,.39)]]
for band,(depth,color,hmin,hmax) in enumerate([(39,(.73,.375,.465),1.49,1.96),(22,(.433,.24,.33),1.29,1.77),(11,(.197,.116,.192),.86,1.37)]):
    flats=[material('City',tuple(a*k for a in color),lum=1) for k in (.84,.96,1.07,1.25,1.58)]
    x=-2.97
    while x<2.85:
        w=rnd(.135,.41);h=rnd(hmin,hmax)
        if x< -1.63 and x+w> -1.95:h=min(h,1.45)
        y=depth+rnd(-2,2);m=pick(flats[:3]);rect(x,h,w,2.5,y,m);rect(x,h,w*.22,2.5,y-.01,flats[3])
        rect(x+w*.11,h+.04,w*.38,.05,y,m)
        if rng.random()<.62:rect(x+w*.35,h+rnd(.08,.17),.007,.2,y-.02,m)
        for row in range(max(0,int((h-.53)/.063))):
            for col in range(1,int(w/.05)):
                if rng.random()<.26:rect(x+.05*col,h-.05-.063*row,.021,.027,y-.06,pick(win))
        if band and w>.19:
            for u in (.26,.48,.69,.9):
                rect(x+u*w,h-.013,.004,1.45,y-.012,flats[1])
            rect(x+.01,h+.003,w-.02,.009,y-.02,flats[4])
            for j in range(4):
                rect(x,h-.08-.25*j,w,.009,y-.02,flats[1])
        if x<-1.25 and x> -2.2:
            rect(x,h,.009,1.1,y-.035,win[3])
        x+=w+rnd(.014,.093)
for mat,(vs,fs) in batches.items():distant(mesh('High rises',vs,fs,mat))

collection('03 | Freight rooftop')
iron=material('Weathered blue steel',(.086,.058,.103),.35,.48)
alum=material('Brushed pewter',(.34,.25,.265),.34,.65)
paint=material('Coated steel',(.24,.16,.185),.52,.22)
concrete=material('Concrete',(.276,.183,.23),.73)
rubber=material('Rubber',(.026,.019,.042),.58)
brass=material('Brass',(.64,.297,.078),.4,.55)
paper=material('Cream stock',(.92,.805,.65),.6)
ink=material('Thermal print',(.25,.135,.093),.72)
neon=material('Amber tubes',(1,.32,.08),lum=5)
turq=material('Rack LEDs',(.03,.71,1),lum=3)
box((0,0,-.094),(16,11,.095),iron)
tiles=[]
for tone in (.86,.96,1,1.055):
    tile=material('Salted granite',(.135*tone,.096*tone,.157*tone),.375,.215)
    nt=tile.node_tree;noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=65
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.45;bump.inputs['Distance'].default_value=.012
    coord=nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(coord.outputs['Object'],noise.inputs['Vector'])
    grain=nt.nodes.new('ShaderNodeValToRGB')
    grain.color_ramp.elements[0].position=.19;grain.color_ramp.elements[1].position=.76
    grain.color_ramp.elements[0].color=(.067*tone,.045*tone,.102*tone,1)
    grain.color_ramp.elements[1].color=(.191*tone,.142*tone,.211*tone,1)
    nt.links.new(noise.outputs['Fac'],grain.inputs[0])
    nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],nt.nodes.get('Principled BSDF').inputs['Normal'])
    ao=nt.nodes.new('ShaderNodeAmbientOcclusion');ao.inputs['Distance'].default_value=.26;ao.samples=2
    nt.links.new(grain.outputs['Color'],ao.inputs['Color'])
    nt.links.new(ao.outputs['Color'],nt.nodes.get('Principled BSDF').inputs['Base Color'])
    tiles.append(tile)
for i in range(-6,7):
    for j in range(-4,8):
        box((i*.72+.063,j*.68-.1,-.027),(.716,.676,.054),pick(tiles),.003,'Granite paver')
box((0,4.3,.182),(12,.185,.364),concrete,.02)
box((0,4.28,.38),(12,.24,.051),iron,.008)
for i in range(-4,5):
    x=1.15*i+.2
    box((x,4.21,.61),(.038,.044,.485),iron,.004)
    box((x,4.21,.4),(.095,.11,.093),paint,.005)
for z in [.625,.856]:line([(-6,4.21,z),(6,4.21,z)],.019,alum)
for x,y,w,h in [(-3.19,2.47,.93,.715),(-3.75,2.75,.355,1.13),(.95,3.4,.57,.44),(3.15,1.81,.57,.78),(3.56,2.23,.33,.95)]:
    box((x,y,h*.5),(w,.56,h),paint,.014,'Roof unit')
    box((x,y-.28,h*.55),(w*.87,.024,h*.74),rubber,.008)
    for i in range(12):
        box((x,y-.318,h*(.22+.055*i)),(w*.89,.045,.018),alum,.004,'Slats',(.38,0,0))
    box((x,y,h),(w+.038,.6,.046),alum,.009)
for i in range(3):
    x=-3.35+i*.135;z=1.25-.24*i
    path=[(x,1.72,.04)]+[(x-.12+.12*cos(t*pi/20),1.72,z-.12+.12*sin(t*pi/20)) for t in range(11)]+[(-4.7,1.72,z)]
    line(path,.042,iron)
# Rooftop repair booth along the right frame edge.
box((3.93,3.19,1.48),(2.48,1.72,2.96),paint,.025)
box((3.8,2.26,2.28),(2.57,.36,.183),iron,.016)
box((3.86,2.16,2.17),(2.05,.068,.042),neon,.012)
for x in [2.782,3.3,3.818]:
    box((x,2.198,1.3),(.47,.21,1.51),iron,.017)
    for i in range(13):
        z=.64+i*.11
        box((x,2.068,z),(.395,.077,.09),rubber,.006)
        for j in range(4):
            box((x-.152+j*.068,2.022,z),(.046,.011,.012),pick([neon,turq,turq,alum,rubber]),.003)
for i in range(4):
    line([(3+.3*i+.16*sin(t*.12),2.02,2.48-(.45+.06*i)*sin(t*pi/26)) for t in range(27)],.016,pick([rubber,iron,brass]))
for i in range(3):
    line([(2.58+.195*i+.082*sin(t*.11),2.1,2.6-(.48+.13*i)*sin(t*pi/26)) for t in range(27)],.021,[rubber,brass,iron][i])
for i in range(3):
    line([(-3.75-i*.112,3.32,.5),(-3.75-i*.112,3.32,1.83-i*.19),(-4.6,3.32,1.83-i*.19)],.04,iron)
for x,y,z,w in [(1.13,3,.15,.49),(1.38,3.22,.45,.35),(-2.62,2.81,.15,.54)]:
    box((x,y,z),(w,.35,.3),material('Kraft',(.48,.212,.068)),.008)
    box((x,y,z),(.073,.353,.302),brass)
    box((x+w*.27,y-.178,z+.03),(.09,.002,.072),paper)
exec(compile((dest.parent/'rebuild'/'set.py').read_bytes(),'set.py','exec'))
# Curled, physically separate printed delivery slips.
collection('04 | Loose receipts')
for ctr,angle,roll,w,h in [((-.14,-.16,.595),-.43,-.51,.126,.215),((.17,-.28,.32),.85,.32,.106,.265),((.275,.54,.795),.76,.13,.124,.24),((.417,-.02,.241),1.23,-.41,.094,.19)]:
    basis=M.Rotation(angle,3,'Y')@M.Rotation(roll,3,'Z')
    def slip(u,t,dy=0):
        return V(ctr)+basis@V((u*w,h*.23*sin(t*5+.5)+dy,h*t))
    mesh('Airborne receipt',[slip(s,j/16-.5) for j in range(17) for s in (-.5,.5)],[(2*j,2*j+1,2*j+3,2*j+2) for j in range(16)],paper)
    for j in range(7):
        t=.35-j*.083
        line([slip(-.33,t,-.0015),slip(rnd(.03,.35),t,-.0015)],.0019 if j==0 else .001,ink)
    for j in range(15):
        u=(j-7)*.046
        line([slip(u,-.38,-.002),slip(u,-.26,-.002)],rnd(.0004,.0017),ink)
collection('05 | Echo intercept')
# The shield passes through the glove support point normal to the oblique plane.
normal=V((1,-.52,-.247)).normalized()
U=V((.52,1,0)).normalized();W=normal.cross(U).normalized()
hit=V(report['oath']['front'])
hand=min((V(report['echo']['near'+k])-hit).dot(normal) for k in ['hand.R','fingers.R'])
report['shield']={'hit_m':list(hit),'normal':list(normal),'hand_gap_m':hand}
print('HAND CLEARANCE',hand,flush=True)
mid=hit+W*.092+U*.49
assert (.092/.563)**2+(.49/.515)**2<1 and hand>0
def fx(x,z,d=0):return mid+U*x+W*z+normal*d
def circle(t,r=1,d=0):return fx(.515*r*cos(t),.563*r*sin(t),d)
glow=material('Ion ribbon',(.0,1,1),lum=5.2)
pale=material('Ion core',(.33,1,1),lum=8)
blue=material('Envelope',(.02,.78,1),lum=2,alpha=.48)
field=material('Glass field',(.001,.37,.48),lum=1.01,alpha=.38)
glass=mesh('Reflector membrane',[circle(i*tau/128) for i in range(128)],[tuple(range(128))],field)
glass.visible_shadow=False
for r,b,m in [(1,.006,glow),(.845,.003,blue),(.973,.002,blue),(1.027,.0016,blue)]:
    line([circle(i*tau/144,r) for i in range(144)],b,m,'Barrier rim',True)
for i in range(-9,10):
    a=i*.1;b=sqrt(1-a*a)
    for s in [-1,1]:
        line([fx(.515*a,.563*b*s),fx(.515*a,.563*b*-s)],.00068,blue,'Lattice') if s==1 else line([fx(.515*b,.563*a),fx(-.515*b,.563*a)],.00068,blue,'Lattice')
for shift in (0,pi):
    # Clockwise paired arrows with tapered tails.
    end=shift+.73
    ts=np.linspace(shift+2.97,end,40)
    vs=[circle(t,.63+sign*(.016+.092*i/39),-.012) for i,t in enumerate(ts) for sign in [-1,1]]
    mesh('Reversal arc',vs,[(i*2,i*2+1,i*2+3,i*2+2) for i in range(39)],glow)
    mesh('Reversal tip',[circle(end,.38,-.012),circle(end,.90,-.012),circle(end-.64,.715,-.012)],[(0,1,2)],glow)
for i in range(60):
    t=i*tau/60
    if i%10<6:line([circle(t,.882),circle(t,.939 if i%5==0 else .909)],.00175,blue,'Dial')
light('Echo glow','POINT',mid+V((.16,-.18,.05)),None,8,(.02,.9,1),.28)
gold=material('Sparks',(1,.32,.015),lum=8.5)
hot=material('Contact',(1,.77,.22),lum=19)
light('Impact','POINT',hit+V((.007,-.066,.045)),None,2.4,(1,.56,.13),.095)
for i in range(29):
    sign=pick([-1,1])
    angle=rnd(-.48,.22)
    direction=V((sin(angle),rnd(-.55,.1),sign*cos(angle))).normalized()
    length=rnd(.095,.54)
    start=hit+direction*(length*rnd(.19,.95) if i>9 else .018)+V((rnd(.005,.027),-.039,rnd(-.019,.019)))
    wd=rnd(.002,.006) if i<10 else rnd(.001,.004)
    midpt=start+direction*wd*3
    side=V((direction.z,0,-direction.x))*wd
    mesh('Impact sliver',[start,midpt+side,start+direction*(length if i<10 else wd*rnd(5,14)),midpt-side],[(0,1,2,3)],pick([gold,gold,hot]))
for dx,dz in ((-.205,-.293),(-.09,-.365),(-.062,.33),(.041,.249)):
    p=hit+V((.018,-.05,0));d=V((dx,-.05,dz))
    side=V((-dz,0,dx)).normalized()*.008
    mesh('Burst',[p,p+d*.41+side,p+d,p+d*.39-side],[(0,1,2,3)],gold)
# CPU compositor, restrained diffraction on the contact and skyline.
if hasattr(scene.render,'compositor_device'):scene.render.compositor_device='CPU'
scene.use_nodes=True;nt=scene.node_tree;nt.nodes.clear()
rl=nt.nodes.new('CompositorNodeRLayers');glare=nt.nodes.new('CompositorNodeGlare');glare.glare_type='FOG_GLOW';glare.quality='HIGH'
for key,value in [('Threshold',1.55),('Strength',.335),('Size',.265)]:
    if key in glare.inputs:glare.inputs[key].default_value=value
comp=nt.nodes.new('CompositorNodeComposite')
hs=nt.nodes.new('CompositorNodeHueSat');hs.inputs['Saturation'].default_value=1.02
nt.links.new(rl.outputs['Image'],hs.inputs['Image']);nt.links.new(hs.outputs[0],glare.inputs[0]);nt.links.new(glare.outputs[0],comp.inputs[0])
report['camera']={'at':list(camera.location),'rotation_xyz':list(camera.rotation_euler),'lens_mm':cam.lens,'fstop':cam.dof.aperture_fstop}
(dest/'review.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
exec(compile((dest.parent/'rebuild'/'pack.py').read_bytes(),'pack.py','exec'))
bpy.ops.render.render(write_still=True)
