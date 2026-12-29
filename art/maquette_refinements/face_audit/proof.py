"""Reopen the actual Bolt studio: untouched lights, materials and camera directions."""
import sys, math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import rebuild as R
from rebuild import A,k,mode,start,b,sha,Vector,Matrix,clear_png
assert k=='04'
src=R.D;D=A/k/('ready' if mode=='handproof' else 'final')
def plate(sc,filename,w,h,samples,angle=None,point=None,scale=None):
    cam=sc.camera
    if angle!=None:
        a=math.radians(angle);target=Vector(point)*.00238
        cam.location=target+Vector((8*math.sin(a),-8*math.cos(a),.47))
        cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=scale*.00238
    assert sc.render.engine=='CYCLES' and sc.cycles.device=='CPU'
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
    sc.cycles.samples=samples
    sc.render.filepath=str(D/(filename+'.png'))
    b.ops.render.render(write_still=True);clear_png(Path(sc.render.filepath))
if mode in ('proof','detail'):
    for folder,stage in [(src,'before'),(D,'after')]:
        sc=R.sc=start(folder/'Bolt.blend');R.strip()
        plate(sc,'expression_'+stage,456,456,6,25,(76,0,716),117)
if mode=='handproof':
    for folder,stage in [(A/k/'final','before'),(D,'after')]:
        sc=R.sc=start(folder/'Bolt.blend');R.strip()
        plate(sc,'seam_'+stage,378,260,6,0,(153,56,631.95),18)
if mode in ('proof','grip','handproof'):
    sc=R.sc=start(D/'Bolt.blend');R.strip()
    for i,angle in enumerate([12,100,197]):
        plate(sc,'grip_'+str(i),312,372,5,angle,(154,71,621),92)
if mode in ('proof','whole','handproof'):
    sc=R.sc=start(D/'Bolt.blend');R.strip()
    plate(sc,'after',576,720,5)
