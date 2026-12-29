"""Cuts through the actual native triangle mesh. No silhouettes drawn by hand."""
import numpy as np,sys,struct,zlib,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from visual import save,raster
from sculpt import B,start,arrays,b,packed,old
from fingers import Form
colors=np.array([[198,189,174],[73,186,233],[240,156,60],[104,204,152],[216,130,197],[249,107,104]],'u1')
def rgb(path,a):
    h,w,_=a.shape
    def chunk(tag,data):return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))
    stream=zlib.compress(b''.join(b'\x00'+bytes(line) for line in a))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',stream)+chunk(b'IEND',b''))
def section(v,t,tag,dims,value,center,size,scale):
    u,w,axis=dims
    h,wid=size
    p=v[t];sg=p[:,:,axis]>value
    good=sg.any(1)&(~sg).any(1)
    p=p[good];sg=sg[good];tag=tag[good]
    idx,j=np.where(sg!=np.roll(sg,-1,axis=1))
    x=p[idx,j];y=p[idx,(j+1)%3]
    q=x+(value-x[:,axis:axis+1])/(y[:,axis:axis+1]-x[:,axis:axis+1])*(y-x)
    lines=((q[:,[u,w]]-center)*[scale,-scale]+[wid/2,h/2]).reshape(-1,2,2)
    img=np.zeros((h,wid,3),'u1')+[21,29,40]
    lo=np.minimum(lines[:,0,1],lines[:,1,1]);hi=np.maximum(lines[:,0,1],lines[:,1,1])
    for row in range(h):
        r=row+.5
        m=(lo<=r)&(hi>r)
        edge=lines[m];a=edge[:,0];delta=edge[:,1]-a
        x=a[:,0]+delta[:,0]*(r-a[:,1])/delta[:,1]
        order=np.argsort(x);assert not len(x)%2
        for i,j in order.reshape(-1,2):
            c1,c2=colors[tag[m][i]],colors[tag[m][j]]
            l,b,r=np.clip(np.round([x[i],.5*(x[i]+x[j]),x[j]]),0,wid).astype(int)
            img[row,l:b]=c1;img[row,b:r]=c2
    return img.astype('u1')
def evidence(side):
    L=side=='L'
    code='17' if L else '15'
    obj=next(x for x in b.context.scene.objects if x.name.startswith(code+' •'))
    p,n,t,mat,label=arrays(obj)
    keep=(label>=0)|((p[t,2].mean(1)>.00238*570)&(p[t,0].mean(1)>.00238*120) if L else p[t,2].mean(1)<.00238*499)
    tag=label[keep].clip(0,5);t=t[keep]
    m=Form(L)
    v=(p.astype(float)/.00238-m.C)@np.linalg.inv(m.M).T
    transverse=[]
    for z in ([12.25,19.80,22.55,24.35] if L else [11.5,22.75,29.85,37.15]):
        transverse.append(section(v,t,tag,[0,1,2],z,[-6,-6],(414,620),9.05))
    rgb(B/('cross_'+side+'.png'),np.vstack([np.hstack(transverse[:2]),np.hstack(transverse[2:])]))
    # Sagittal sections through each digit, across the MCP and toward the wrist.
    sagittal=[]
    for x in ([-15.7,-5.125,5.3,15.5] if L else [-16,-5.22,5.7,16.41]):
        sagittal.append(section(v,t,tag,[1,2,0],x,[-6,4 if L else 20],(674,430),9 if L else 7.3))
    rgb(B/('long_'+side+'.png'),np.hstack(sagittal))
    def colored(a):
        sn=np.sin(np.radians(a));cs=np.cos(np.radians(a))
        R=np.array([[cs,0,sn],[0,1,0],[-sn,0,cs]])
        central=[155,621,-70] if L else [-155,439,111]
        def screen(vectors):
            return raster([(packed(p)/.00238,vectors,t,'arm')],R,(475,570),central,100 if L else 111)
        lum=screen(packed(n));direction=R@np.array([-.53,.64,.557])
        # Duplicate only the boundary vertices in the diagnostic ID buffer.
        marks=packed(p)[t].reshape(-1,3)/.00238
        shade=np.repeat((tag*28-75)/np.dot(direction,direction)/109,3)[:,None]*direction
        ids=raster([(marks,shade,np.arange(len(marks)).reshape(-1,3),'groups')],R,(475,570),central,100 if L else 111)
        result=colors[np.rint((ids.astype(float)-56)/28).astype(int).clip(0,5)]*(.32+.75*lum[:,:,None]/240)
        result[ids==36]=[21,29,40]
        return result.clip(0,255).astype('u1')
    rgb(B/('digit_'+side+'.png'),np.hstack([colored(a) for a in ([0,82,180] if L else [180,-83,0])]))
"""Mirror the fixed GLB review coordinate system on the two actual mesh files."""
def matched():
    from visual import read
    from fingers import unit
    a=unit([23.45,11.2,0]);b=unit([11.2,-23.45,-.74]);d=np.cross(b,a)
    transforms={'web':(np.array([a,b,d]),[335.8,1530.8,-123.0],[5.5,16.5,31.5,46.5],[-32,108,-95,28]),
                'lead':(np.array([b,a,d]),[335.8,1530.8,-123.0],[-1.1,25.4,51.8,77.8],[-40,105,-95,28]),
                'trail':(np.eye(3)[[1,0,2]],[0,0,0],[1000.5,1022.5,1046.5,1060.5],[-465,-280,185,322])}
    for key,(F,c,zlist,box) in transforms.items():
        x0,x1,y0,y1=box
        panes=[]
        for path in (old/'ready'/'Bolt.glb',B/'Bolt.glb'):
            doc,raw=read(path)
            data=[]
            for node in doc['nodes']:
                if node['name'][:2] not in (('15','16') if key=='trail' else ('17','18')):continue
                for pr in doc['meshes'][node['mesh']]['primitives']:
                    name=doc['materials'][pr['material']]['name']
                    if name not in ('Sienna','Nails'):continue
                    v=raw(pr['attributes']['POSITION']).astype(float)*1000
                    u=((v-c)@F.T).astype('f4')
                    t=raw(pr['indices']);z=u[:,0][t]
                    t=t[(z.max(1)>min(zlist))&(z.min(1)<=max(zlist))]
                    data.append((u,t,name))
            blocks=[]
            for level in zlist:
                W=480;H=430
                out=np.full((H,W,3),255,'u1')
                scale=min((W-12)/(x1-x0),(H-12)/(y1-y0))
                def screen(q):
                    return (q-[x0,y1])*[scale,-scale]+[6,6]
                for x in np.arange(20*np.ceil(x0/20),x1,20):
                    out[6:int(6+(y1-y0)*scale),int(screen([x,0])[0])]=[224,233,239]
                for y in np.arange(20*np.ceil(y0/20),y1,20):
                    out[int(screen([0,y])[1]),6:int(6+(x1-x0)*scale)]=[224,233,239]
                for u,t,name in data:
                    z=u[:,0][t];keep=(z.max(1)>level)&(z.min(1)<=level)
                    p=u[t[keep]].astype(float);s=p[:,:,0]>level
                    i,j=np.where(s!=np.roll(s,-1,axis=1))
                    x=p[i,j];y=p[i,(j+1)%3]
                    q=(x+(level-x[:,:1])/(y[:,:1]-x[:,:1])*(y-x))[:,1:]
                    seg=q.reshape(-1,2,2)
                    if not len(seg):continue
                    n=int(np.max(np.linalg.norm(seg[:,0]-seg[:,1],axis=1))*scale*2)+2
                    pts=(seg[:,0,None,:]+np.linspace(0,1,n)[None,:,None]*(seg[:,1,None,:]-seg[:,0,None,:])).reshape(-1,2)
                    valid=(pts[:,0]>=x0)&(pts[:,0]<=x1)&(pts[:,1]>=y0)&(pts[:,1]<=y1)
                    X,Y=screen(pts[valid]).astype(int).T
                    for dx,dy in [(0,0),(0,1),(1,0),(1,1)]:
                        out[Y+dy,X+dx]=[20,51,73] if name=='Sienna' else [187,53,94]
                blocks.append(out)
            panes.append(np.hstack(blocks))
        rgb(B/('same_'+key+'.png'),np.vstack([panes[0],np.full((6,1920,3),50,'u1'),panes[1]]))

if __name__=='__main__':
    matched()
    start(B/'Bolt.blend')
    for side in ('L','R'):evidence(side)
