"""Physical cover 61.5 mm and saved battle frusta, original poses held fixed."""
from source import *
from PIL import Image,ImageDraw,ImageFont
# Cover chain only. Right hand is a direct world override in hero_review_v12/rebuild/pose.py.
def axis(y,z):
    y=unit(np.array(y));x=unit(np.cross(y,z))
    return np.column_stack([x,y,np.cross(x,y)])
reference=R/'hero_review_v12'
refhand=np.array(json.loads((reference/'assets/oath.json').read_text('utf8'))['bones']['hand.R']['rest'])
axiscover=axis([.72,-.64,-.08],[-1,-.4,.15])@refhand[:3,:3].T@M
cam=np.array([0,-8.2,1.27])
cambasis=axis([0,1,0],[0,0,1])
front=unit(cam-np.array([0,0,.899]))
side=unit(np.cross([0,0,1],front))
cambasis=np.column_stack([side,np.cross(front,side),front])
def cover(q,n):
    p=(q@axiscover.T*.001+[-1.694,-.52,1.025]-cam)@cambasis
    xy=p[:,:2]*1600*61.5/36/(-p[:,2:])
    return np.column_stack((xy+[800-204,368-400],-1/p[:,2])),n@axiscover.T@cambasis,124
trace=here.parent/'fitted/inputs/v11-trace.json'
steps=(65,282,594,894,1099)
poses=screen.poses(trace,'oath',list(map(str,steps)))
rows={r['step']:r for r in json.loads(trace.read_bytes())if not r['mirror']}
gmat=M[[0,2,1]]*np.array([1,1,-1])[:,None]
def live(q,n,step):
    row=rows[step];sk=row['actors'][0]['skeletons'][0]
    B=poses[str(step)]
    mats=np.array([B[name]for name in ('hand.R','fingers.R','thumb.R')])
    mat=np.linalg.inv(screen.affine(row['camera_world']))@screen.affine(sk['skeleton_world'])
    bones=np.einsum('ik,kjl->ijl',k.weights,mat@mats)
    p=q@gmat.T*.001+W[[0,2,1]]*[1,1,-1]
    p=np.einsum('ijk,ik->ij',bones[:,:3,:3],p)+bones[:,:3,3]
    norm=np.einsum('ijk,ik->ij',bones[:,:3,:3],n@gmat.T)
    xy=p[:,:2]*450/np.tan(np.deg2rad(row['fov']*.5))/(-p[:,2:])
    return np.column_stack((xy,-1/p[:,2])),norm,95
def local(q,n,view):
    direction,up=view
    z=unit(np.array(direction))
    x=unit(np.cross(up,z))
    basis=np.column_stack([x,np.cross(z,x),z])
    return (q-[0,-35,66])@basis,n@basis,331
views={'wrap':([.46,-1,.35],[0,0,1]),'web':([1,-.16,.08],[0,0,1]),'back':([-.23,1,.52],[0,0,1]),'knuckles':([.32,-.36,1],[0,1,0])}
def project(v,q,n):
    if v=='cover':return cover(q,n)
    if v in steps:return live(q,n,v)
    return local(q,n,views[v])
def card(x,n,span,size,offset):
    buf=screen.raster(x,k.t,np.arange(len(k.t)),offset,span,0,size)
    return screen.shade(nozzle,x,n,buf,'color')
def sheet(candidate,name='study',size=230,order=('cover','wrap','web','back','knuckles',65,282,594,894,1099)):
    result={}
    board=Image.new('RGB',(size*4+64,(size+43)*(len(order)//2)+23),'#101823')
    pen=ImageDraw.Draw(board);font=ImageFont.truetype('arialbd.ttf',15)
    for j,q in enumerate((original,candidate)):
        n=normals(q)
        for i,v in enumerate(order):
            x,N,span=project(v,q,n)
            if not j:
                center=(x.max(0)+x.min(0))*.5 if v in steps else np.zeros(3)
                result[v]={'ctr':center.tolist(),'span':span}
            center=np.array(result[v]['ctr'])
            im=card(x,N,span,size,center)
            col=12+(size*2+28)*(i%2)+(size+6)*j
            row=13+(size+43)*(i//2)
            tag=str(v) if v not in steps else str(v)+' '+rows[v]['actors'][0]['state']
            pen.text((col+2,row+2),tag.upper()+('    /   D' if j==0 else '    /   STUDY'),font=font,fill='#aec2d8' if j==0 else '#fbbb70')
            board.paste(im,(col,row+26))
    board.save(name+'.png')
    return result
if __name__=='__main__':
    print('cover radial, dorsal and strike',axiscover.T@cambasis)
    q=original;n=normals(q)
    for a in ('cover',*steps):
        x,N,span=project(a,q,n)
        print(a,'span',(x.max(0)-x.min(0)).round(2),'x / y range',x.min(0).round(1),x.max(0).round(1))
        print('thumb base -> tip',x[J[1984+8*16:1984+9*16]].mean(0).round(2),x[J[-16:]].mean(0).round(2))
        print('PIP, MCP',[(x[J[j:j+16]].mean(0)[:2]).round(2).tolist() for d in range(4)for j in [320+416*d+16*12,320+416*d+16]])
    card(*cover(q,n),320,np.zeros(3)).save('baseline.png')
