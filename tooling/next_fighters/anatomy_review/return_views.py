"""Local derivative of the same authenticated replay check, all material layers at 1x or 2x."""
from return_review import *
def cuts(src,tag,steps):
    index=archive(tag)
    data={"motion":index["motion"],"samples":{}}
    for t in steps:
        q,r=load2(tag,t,index)
        check=data["samples"][t]=examine(src,q)
        print(tag,t,{k:v for k,v in check["counts"].items()if v},
              {k:[round(w,2)for w in v["front_span_px"]]for k,v in check["visibility"].items()},flush=True)
    out("return_"+index["motion"][:8]+"_layers.json",data)

def chart(src,spec,name,mag):
    w,h=(442,242)if mag==1 else(454,234)
    b=Image.new("RGB",((w+8)*2,(h+30)*(len(spec)//2)),"white")
    pen=ImageDraw.Draw(b)
    cache={k:archive(k)for k in set(tag for tag,t,s in spec)}
    info=[]
    for row,(tag,t,s)in enumerate(spec):
        idx=cache[tag]
        q=load2(tag,t,idx)[s]
        state=q["oath"]
        v=src.pose(q)
        pr,res=projector(q)
        if mag==1:rect=framing(q,w,h)
        else:
            center=np.array([state["j"][k][3:]for k in ("upper_arm.L","forearm.L","glove.L")]+[q["echo"]["j"]["hand.R"][3:]]).mean(0)
            rect=(round(center[0]*mag-w/2),round(center[1]*mag-h/2),w,h)
        def cam(v):
            p=pr(v);p[:,:2]*=mag
            return p
        img,z,i=raster(src,v,cam,rect)
        x,y=4+(row%2)*(w+8),2+row//2*(h+30)
        label=idx["motion"][:8]+"   /   "+str(t)+"    "+state["state"]+" "+str(state["frame"])+"   /   seat "+str(s)+"   /   "+str(mag)+"x"
        pen.text((x+2,y+1),label,font=font,fill="#1d3751")
        b.paste(img,(x,y+23))
        info.append({"label":label,"hash":idx["rows"][str(t)][s],"camera_error_px":res,"rectangle":rect})
        print(label,flush=True)
        if row%2:b.save(HERE/("return_"+name+".png"))
    out("return_"+name+"_projection.json",info)

if __name__=="__main__":
    src=Source()
    for name in sys.argv[1:]:
        if name=="early":cuts(src,"parent",(194,195,226))
        if name=="trial":cuts(src,"first",(190,191,193,194,195,210,226))
        if name=="pair":chart(src,[(tag,t,0)for t in (191,194,195,226)for tag in ("parent","first")],"a2b44f01_compare",1)
        if name=="close":chart(src,[(tag,t,s)for tag,t in (("parent",195),("first",193),("first",195),("first",226))for s in (0,1)],"a2b44f01_close",2)
