import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sculpt import B,old,b,clear_png,start,Vector
B=B/'wrist';D=B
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

for folder,stage in [(old/'ready','rejected'),(B,'candidate')]:
    sc=start(folder/'Bolt.blend')
    if stage=='candidate':plate(sc,'Studio',576,720,5)
    plate(sc,'palm_'+stage,456,520,5,14,(155,70,621),102)
    plate(sc,'dorsal_'+stage,456,520,5,10,(-155,-111,439),111)
