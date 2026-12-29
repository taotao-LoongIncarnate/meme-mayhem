"""True glove/hand plane through the worst thumb vertex, nearest shell and right wrist."""
from strike5414_touch import *
def closest(x,f):
    a,b,c=f.transpose(1,0,2)
    n=normals(f)
    h=((x-a)*n).sum(1)
    p=x-h[:,None]*n
    valid=np.ones(len(f),bool)
    candidates=[]
    for lo,hi in ((a,b),(b,c),(c,a)):
        e=hi-lo
        v=np.cross(n,e)
        valid&=((p-lo)*v).sum(1)>=-1e-10
        s=np.clip(((x-lo)*e).sum(1)/np.maximum(1e-15,(e*e).sum(1)),0,1)
        candidates.append(lo+s[:,None]*e)
    candidates.append(p[valid])
    z=np.concatenate(candidates)
    return z[np.argmin(np.linalg.norm(z-x,axis=1))]

def section(t,x,basis):
    q=(t-x)@basis
    d=q[:,:,2]
    mask=(d.min(1)<0)&(d.max(1)>=0)
    a,b=seg(q[mask],d[mask])
    return np.stack([a[:,:2],b[:,:2]],axis=1)
def panel():
    data=json.loads((HERE/"strike5414_touch.json").read_bytes())["steps"]
    src=Source()
    w,h=389,348
    mag=2
    fig=Image.new("RGB",(3*w*mag,(h+62)*mag),"white")
    pen=ImageDraw.Draw(fig)
    ft=ImageFont.load_default(size=30)
    sm=ImageFont.load_default(size=26)
    marker="#7a3410"
    def label(x,y,text,color="#19354b",font0=ft):pen.text((x*mag,y*mag),text,fill=color,font=font0)
    label(12,5,"5414d48c     /     wall_0_0     /     Oath main glove (red) and Echo right hand (teal)")
    label(12,26,"Plane through thumb sample 10956, nearest point on the glove and wrist centre. Each frame uses its own plane.",font0=sm)
    result={}
    for i,num in enumerate((30,31,32)):
        q=read("wall_0_0",num)
        vr=src.pose(q)
        key=("oath",6);f=src.parts[key][2]
        f=f[(f.min(1)>=7378)&(f.max(1)<=9840)]
        glove=vr[key][f]
        key=("echo",0);f=src.parts[key][2]
        hand=vr[key][f[(f.min(1)>=8680)&(f.max(1)<=11022)]]
        old=data[str(num)]["bones"]["thumb.R"]
        x=vr[key][old["vertex"]]
        assert dist(x,old["position"])<1e-6
        y=closest(x,glove)
        d=dist(x,y)
        assert abs(d-old["mm_median_p95_max"][-1])<1e-6
        u=(y-x)/d
        wrist=np.array(q["echo"]["j"]["hand.R"][:3])*1000
        z=np.cross(u,wrist-x);z/=np.linalg.norm(z)
        v=np.cross(z,u)
        axes=np.stack([u,v,z],axis=1)
        a,b=[section(f,x,axes)for f in (glove,hand)]
        result[num]={"mouth_mm":d,"tip":x.tolist(),"nearest_glove":y.tolist(),"axis_columns":axes.tolist()}
        print(num,d,y,flush=True)
        center=np.array([i*w+251,224])
        scale=.64
        def screen(path):
            return (path*scale+center)*mag
        label(i*w+9,59,"Frame %d     /     %.2f mm inside"%(num,d))
        l,t=i*w+4,83
        bbox=(l*mag,t*mag,(l+w-8)*mag,(h+46)*mag)
        pen.rectangle(bbox,fill="#f4f7f9")
        for s0 in [a,b]:
            xy=screen(s0)
            if s0 is a:
                # even-odd scanline fill on the closed glove section only
                for row in range(bbox[1]+1,bbox[3]):
                    a0,b0=xy[:,0],xy[:,1]
                    use=((a0[:,1]>row+.5)!=(b0[:,1]>row+.5))
                    p0,p1=a0[use],b0[use]
                    xs=np.sort(p0[:,0]+(p1[:,0]-p0[:,0])*(row+.5-p0[:,1])/(p1[:,1]-p0[:,1]))
                    if len(xs)%2:continue
                    for left,right in zip(xs[::2],xs[1::2]):
                        pen.line((max(left,bbox[0]),row,min(right,bbox[2]),row),fill="#f6d7d5")
            for p0,p1 in xy:
                if np.any(np.minimum(p0,p1)<np.array(bbox[:2])-1)or np.any(np.maximum(p0,p1)>np.array(bbox[2:])+1):continue
                pen.line((*p0,*p1),fill="#b54343"if s0 is a else"#087777",width=4 if s0 is a else 5)
        a0,b0=screen(np.array([[0.,0.],[d,0.]]))
        pen.line((*a0,*b0),fill=marker,width=4)
        for px,py in [a0,b0]:pen.ellipse((px-7,py-7,px+7,py+7),fill=marker)
        pen.line(((l+6)*mag,(h+29)*mag,(l+6+scale*100)*mag,(h+29)*mag),fill="#314355",width=4)
        label(l+76,h+21,"100 mm",font0=sm)
    fig.resize((3*w,h+62),Image.Resampling.LANCZOS).save(HERE/"strike5414_section.png")
    out("strike5414_section.json",result)
if __name__=="__main__":panel()
