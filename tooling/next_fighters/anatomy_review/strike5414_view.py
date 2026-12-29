"""CPU-only, single-threaded per-primitive depth review at the recorded camera, full scale."""
from strike5414_data import *
palette=np.array([(209,137,91),(227,217,192),(74,45,31),(92,52,38),(179,95,39),(226,164,70),(88,73,95),
                  (230,162,124),(225,218,198),(41,60,96),(98,205,209),(135,157,164),(70,137,164),(29,174,194),
                  (198,58,55)],dtype=float)
font=ImageFont.load_default(size=15)
background=(237,242,246)
def solve(x,y,q):
    # q contains the three projected vertices, each x,y,positive optical distance in mm.
    a,b,c=q.transpose(1,2,0)
    ax,ay,az=a
    bx,by,bz=b
    cx,cy,cz=c
    det=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
    with np.errstate(divide="ignore",invalid="ignore"):
        ub=((x-ax)*(cy-ay)-(y-ay)*(cx-ax))/det
        uc=((y-ay)*(bx-ax)-(x-ax)*(by-ay))/det
        ua=1-ub-uc
        ok=(ua>=-1e-8)&(ub>=-1e-8)&(uc>=-1e-8)
        z=1/(ua/az+ub/bz+uc/cz)
    return ok,z

def hits(pts,faces,rect):
    x,y,w,h=rect
    for offset in range(0,len(faces),3000):
        idx=faces[offset:offset+3000]
        tr=pts[idx]
        low=np.maximum(np.ceil(tr[:,:,:2].min(axis=1)-.5).astype('i'),(x,y))
        high=np.minimum(np.floor(tr[:,:,:2].max(axis=1)-.5).astype('i'),(x+w-1,y+h-1))
        sx,sy=np.maximum(high-low+1,0).T
        count=sx*sy
        if not count.any():continue
        i=np.repeat(np.arange(len(tr)),count)
        assert len(i)<1500000
        j=np.arange(len(i))-(count.cumsum()-count)[i]
        ix=low[i,0]+j%sx[i];iy=low[i,1]+j//sx[i]
        ok,z=solve(ix+.5,iy+.5,tr[i])
        if ok.any():yield (iy[ok]-y)*w+(ix[ok]-x),z[ok],i[ok]+offset

def raster(src,vr,proj,rect):
    width,height=rect[-2:]
    zbuf=np.full(width*height,np.inf)
    colors=np.full((len(zbuf),3),background,dtype="uint8")
    idbuf=np.full(len(zbuf),-1,dtype='i')
    for k,(_,v,f,_,_)in src.parts.items():
        role,pi=k
        mat=pi+(7 if role=="echo"else 0)
        q=proj(vr[k])
        for pixels,z,j in hits(q,f,rect):
            np.minimum.at(zbuf,pixels,z)
            use=z<=zbuf[pixels]
            if not use.any():continue
            px=pixels[use];idx=j[use]
            t=vr[k][f[idx]]
            normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
            normal/=np.maximum(1e-9,np.linalg.norm(normal,axis=1)[:,None])
            normal[normal[:,2]<0]*=-1
            power=np.minimum(1.06,.64+.43*np.maximum(0,normal@np.array([-.35,.55,.76])))
            tag=np.full(len(px),mat)
            if mat==6:tag[(f[idx,0]>=7378)&(f[idx,0]<14550)]=14
            colors[px]=(palette[tag]*power[:,None]).astype("uint8")
            idbuf[px]=mat*1000000+idx
    return Image.fromarray(colors.reshape(height,width,3)),zbuf.reshape(height,width),idbuf.reshape(height,width)

def framing(q,w,h):
    persons=[q[r]["j"]for r in ("oath","echo")]
    x0=sum(j["head"][3] for j in persons)/2
    y0=sum(j["head"][4] for j in persons)/2+23
    return (round(x0-w/2), round(y0-h/2), w,h)

def board(src,files,name,cols=2,wh=(424,262)):
    w,h=wh
    image=Image.new("RGB",(cols*(w+8),((len(files)+cols-1)//cols)*(h+30)),"white")
    pen=ImageDraw.Draw(image)
    record={}
    for i,(lbl,path)in enumerate(files):
        q=json.loads(path.read_bytes())
        vr=src.pose(q)
        proj,err=projector(q)
        rect=framing(q,w,h)
        pic,z,idbuf=raster(src,vr,proj,rect)
        x,y=4+(i%cols)*(w+8),3+(i//cols)*(h+30)
        pen.text((x+2,y),lbl,fill="#223e53",font=font)
        image.paste(pic,(x,y+21))
        record[lbl]={"camera_residual_px":err,"camera_crop":rect,"file":path.name,"sha256":stamp(path)["sha256"]}
        print(name,lbl,round(err,6),flush=True)
        if i%cols==cols-1:image.save(HERE/("strike5414_"+name+".png"))
    out("strike5414_"+name+"_index.json",record)

def group(src,kind):
    files=[]
    def add(tag,lane,n,ver="final"):
        files.append((tag+"  /  "+lane+"  /  f"+str(n),folder/f"{ver}.tsv.{lane}.{n}.json"))
    if kind=="lift":
        for n in [9,10,11,12]:
            add("Prior","wall_0_0",n,"original");add("5414d48c","wall_0_0",n)
        board(src,files,kind)
    if kind=="return":
        for n in [10,30,31,32]:
            for s in range(2):add("5414d48c","wall_%d_0"%s,n)
        board(src,files,kind)
    if kind=="palm":
        for m,n in [(30,2),(30,3),(30,5),(31,3),(31,4),(31,5),(31,6)]:
            for s in range(2):add("5414d48c","light_%d_%d"%(s,m),n)
        board(src,files,kind,2,(436,226))
    if kind=="compare":
        for m,n in ((30,5),(31,4),(31,5)):
            for ver,tag in (("original","Prior"),("final","5414d48c")):add(tag,"light_0_%d"%m,n,ver)
        board(src,files,kind)

if __name__=="__main__":
    src=Source()
    for k in sys.argv[1:]:group(src,k)
