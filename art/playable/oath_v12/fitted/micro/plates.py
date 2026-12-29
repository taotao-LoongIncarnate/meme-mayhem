"""Same-camera Oath hand and combat geometry. Single threaded, one model and one clipped Z-buffer at a time."""
from check_mitt import M,W,rig,sys,Path,json,np
from PIL import Image,ImageDraw,ImageFont
import math,gc,hashlib
sys.path.insert(0,str(Path(__import__("os").environ.get("FIGHTER_PROJECT_ROOT", Path(__file__).resolve().parents[4])) / "tooling/skills/fighter-sculpt-review/scripts"))
import review as screen
unit,affine=screen.unit,screen.affine
root=Path('review/plates')
root.mkdir(exist_ok=True,parents=True)
trace=Path('inputs/v11-trace.json')
rows={r['step']:r for r in json.loads(trace.read_bytes()) if not r['mirror']}
poses=screen.poses(trace,'oath')
C=np.array([[1,0,0],[0,0,1],[0,-1,0]])
axes=C@M
paths=[Path('../../../oath_v11/oath.glb'),Path('../oath.glb'),Path('oath.glb')]
def turn(axis,angle):
    d=np.eye(3);a=(axis+1)%3;b=(axis+2)%3
    d[a,a]=d[b,b]=np.cos(angle);d[a,b]=-np.sin(angle);d[b,a]=np.sin(angle)
    return d
def grip(m,g):
    pose={j:np.eye(4)for j in m.bones}
    bones=rig.bones('oath')
    for name,t in [('fingers.R',turn(0,.13*g)),('thumb.R',turn(1,-.05)@turn(0,.08*g)@turn(2,-.19*g))]:
        a,b,_=bones[name]
        R=C@np.array(rig.axes(a,b)).T
        L=R@t@R.T
        pose[name][:3,:3]=L;pose[name][:3,3]=(np.eye(3)-L)@C@a
    return pose
def card(m,x,n,select,size,span,grey=False):
    ids=np.flatnonzero(select)
    buf=screen.raster(x,m.t,ids,np.zeros(3),span,0,size)
    pic=screen.shade(m,x,n,buf,'grey' if grey else 'color')
    return pic
def closeup(m,shot):
    g={'rest':None,'relax':0.,'mid':.5}.get(shot,1.)
    x,n,_=m.apply(grip(m,g) if g is not None else None)
    direction={'ulna':(-.93,-.55,.36),'dorsum':(-.19,1,.56),'radial':(.94,-.24,.06),'crest':(0,-.02,1),'heel':(-.08,-.89,-.47),'nail':(.25,-1,.40)}.get(shot,(.05,-1,.17))
    front=unit(np.array(direction))
    right=unit(np.cross(np.array([0,0,-1] if shot=='radial' else [1,0,0]),front))
    B=axes@np.array([right,np.cross(front,right),front]).T
    focus=(.045,-.089,.108) if shot=='nail' else (.008,-.023,.068)
    local=(x-C@W-axes@focus)@B
    chosen=(np.linalg.norm(x-C@W,axis=1)<.4)[m.t].all(1)
    return card(m,local,n@B,chosen,436,.228 if shot=='nail' else .396,shot in ('crest','heel'))
def actual(m,num,detail=False):
    row=rows[num];cam=np.linalg.inv(affine(row['camera_world']))
    sk=row['actors'][0]['skeletons'][0]
    t=cam@affine(sk['skeleton_world'])
    f=450./np.tan(np.deg2rad(row['fov']*.5))
    def screen_space(x):
        view=x@t[:3,:3].T+t[:3,3]
        z=-view[:,2:]
        assert z.min()>.05
        return np.hstack([view[:,:2]*f/z,1/z])
    # Validate camera with the original joint positions.
    error=0.
    for key,q in sk['projected'].items():
        bone=rig.bones('oath')[key][0]
        pt=(poses[str(num)][key]@np.r_[C@bone,1.])[:3]
        px=screen_space(pt[None,:])[0,:2]*[1,-1]+[800,450]
        error=max(error,float(np.linalg.norm(px-q)))
    assert error<.01,error
    x,n,_=m.apply(poses[str(num)])
    xy=screen_space(x)
    start,stop={65:(0,650),282:(305,1195),894:(205,825),594:(332,1062),1099:(220,1000),1100:(220,1000)}[num]
    if detail:
        target=(poses[str(num)]['hand.R']@np.r_[C@W+axes[:,2]*.012,1])[:3]
        mid=screen_space(target[None,:])[0]
        xy[:,:2]-=mid[:2]
        keep=(abs(xy[:,:2])<135).all(1)[m.t].any(1)
        return card(m,xy,n@t[:3,:3].T,keep,436,216),error
    # Four independent smaller Z-buffers for each 900-pixel square.
    out=Image.new('RGB',(900,900))
    for i in (0,450):
        for j in (0,450):
            a=xy.copy();a[:,0]-=start-800+i+225;a[:,1]-=225-j
            keep=(abs(a[:,:2])<310).all(1)[m.t].any(1)
            tile=card(m,a,n@t[:3,:3].T,keep,450,450)
            out.paste(tile,(i,j))
    return out.crop((0,0,stop-start,900)),error
def run(names):
    info={'inputs':list(map(lambda p:screen.sha(p),paths)),'trace':screen.sha(trace),'tool':screen.sha(Path(screen.__file__)),'angles':{}}
    for i,path in enumerate(paths):
        m=screen.Asset(path)
        for shot in names:
            if shot.isnumeric() or shot.startswith('joint'):
                pic,err=actual(m,int(shot.replace('joint','')),shot.startswith('joint'));info['angles'].setdefault(shot,[]).append(err)
            else:pic=closeup(m,shot)
            pic.save(root/(str(i)+'-'+shot+'.png'))
            del pic
        del m
        gc.collect()
    for shot in names:
        take=[1,2]
        parts=[Image.open(root/(str(k)+'-'+shot+'.png'))for k in take]
        w,h=parts[0].size
        full=Image.new('RGB',(w*len(parts),h+48),'#111926');canvas=ImageDraw.Draw(full)
        for col,(k,pic)in enumerate(zip(take,parts)):
            full.paste(pic,(w*col,48))
            label=['1.1   /   d295dc17','1.2 B   /   c467f9ad','1.2 C   /   91b0634c'][k]
            canvas.text((w*col+18,13),label+'     '+shot.upper(),font=ImageFont.truetype('arialbd.ttf',18),fill='#f5ae5a' if k==2 else '#c9d5e1')
            pic.close()
        full.save(root/(shot+'.png'))
        if shot.isnumeric():
            full.thumbnail((780,440));full.save(root/('small-'+shot+'.png'))
    (root/('plate-'+names[0]+'.json')).write_text(json.dumps(info,indent=2),'utf8')
if __name__=='__main__':run(sys.argv[1:])

