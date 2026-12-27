import bpy as b, sys, math, struct
from pathlib import Path
from mathutils import Matrix,Vector as V
D=Path(__file__).resolve().parent
U=.0022
sin,cos=math.sin,math.cos
def rot(axis,a):return Matrix.Rotation(a,3,axis)
mode=sys.argv[sys.argv.index('--')+1]
old=mode.startswith('old')
src=Path(sys.argv[-1]) if old else D
b.ops.wm.open_mainfile(filepath=str(src/'YuTao.blend'),load_ui=False)
sc=b.context.scene
sc.render.use_stamp=False
sc.render.threads_mode='FIXED';sc.render.threads=2;sc.cycles.device='CPU'
cam=sc.camera
studio=next(c for c in sc.collection.children if c.name.startswith('90'))
def aim(o,target):
    o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
def clear_png(path):
    # No descriptive metadata. The pixel data, colour tags and checksums are unchanged.
    src=path.read_bytes()
    out=bytearray(src[:8]);k=8
    while k<len(src):
        size=struct.unpack_from('>I',src,k)[0]+12
        if src[k+4:k+8] not in (b'tEXt',b'zTXt',b'iTXt',b'eXIf',b'tIME'):
            out.extend(src[k:k+size])
        k+=size
    path.write_bytes(out)
def view(name,deg,high,center,scale,w,h,save=False):
    a=math.radians(deg);tar=V(center)*U
    cam.location=tar+V((8*sin(a),-8*cos(a),high));aim(cam,tar)
    cam.data.ortho_scale=scale*U
    sc.render.resolution_x=w;sc.render.resolution_y=h
    for o in studio.objects:
        if o.type=='LIGHT':
            if 'origin' not in o:o['origin']=tuple(o.location)
            o.location=rot('Z',a)@V(o['origin']);aim(o,(0,0,1.06))
    sc.render.image_settings.color_mode="RGB"
    sc.render.filepath=str(D/(name+'.png'))
    b.ops.render.render(write_still=True)
    clear_png(Path(sc.render.filepath))
shots={
 'Head':[(0,.42,(0,-28,700),222,440,454),(-41,.42,(-12,-27,700),224,440,454),(90,.42,(0,-22,700),235,466,454)],
 'Fit':[(0,.55,(0,-64,444),435,483,514),(-41,.55,(-28,-86,444),470,510,514),(90,.55,(0,-118,444),541,597,514)],
 'Tray':[(0,.66,(0,-246,435),332,860,354),(30,-2,(-97,-243,427),141,439,354)],
 'Portrait':[(0,.42,(0,-28,700),222,600,628),(-41,.42,(-12,-27,700),224,600,628),(90,.42,(0,-22,700),235,645,628)],
 'Studio':[(2.5,.62,(0,-54,398),882,1080,1728)],
 'Detail':[(-12,.95,(0,-130,575),511,1160,1160)],
 'Views':[(a,.58,(cx,cy,398),897,558,1000) for a,cy,cx in [(0,-54,0),(-42,-71,-23),(90,-105,0),(180,0,0)]],
 'Hands':[(0,.72,(0,-252,441),315,1192,464),(-5,-11.86,(0,-252,435),315,1192,464)],
}
def render(mode,prefix,idx=None):
    sc.cycles.samples={'Portrait':7,'Hands':7,'Studio':11,'Detail':10,'Views':7}.get(mode,3)
    for i,spec in enumerate(shots[mode]):
        if idx is not None and i!=idx:continue
        b.data.objects['Seamless'].visible_camera=spec[1]>=0
        view('.runs/'+prefix+mode+str(i),*spec)

if mode=='newClose':
    render('Portrait','new')
    render('Hands','new')
else:render(mode[3:].rstrip('0123'),mode[:3],int(mode[-1]) if mode[-1].isdigit() else None)
