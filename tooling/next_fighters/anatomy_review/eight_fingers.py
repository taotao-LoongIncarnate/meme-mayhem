"""Find projected right-hand skin components surrounded by the red glove on the true game-camera projection."""
from eight_review import *
from echo_second import opened
zones=["palm/wrist","little","ring","middle","index","thumb","palm/wrist"]
def classify(src,ids,rect):
    skin=np.zeros(ids.shape,dtype=bool)
    red=skin.copy()
    p,f=src.parts["echo",0][2],src.parts["oath",6][2]
    nails=src.parts["echo",2][2]
    for mat,tri,lo,hi,mask in [(7,p,8680,11023,skin),(9,nails,16995,17240,skin),(6,f,7378,14550,red)]:
        region=ids//1000000==mat
        mesh=tri[ids[region]%1000000]
        mask[region]=(mesh.min(1)>=lo)&(mesh.max(1)<hi)
    # Only count islands entirely surrounded by the glove, rejecting cuts at crop borders.
    out0=[]
    unvisited=set(zip(*np.where(skin)))
    while unvisited:
        seed=unvisited.pop();stack=[seed];data=[seed];neighbors=set()
        while stack:
            y,x=stack.pop()
            for u in (y-1,y,y+1):
                for v in (x-1,x,x+1):
                    k=u,v
                    if k in unvisited:
                        stack.append(k);unvisited.remove(k);data.append(k)
                    elif not (0<=u<ids.shape[0]and 0<=v<ids.shape[1]) or not skin[k]:neighbors.add(k)
        if any(not(0<=u<ids.shape[0]and 0<=v<ids.shape[1])for u,v in neighbors):continue
        ny,nx=np.array(sorted(neighbors)).T
        if not red[ny,nx].all():continue
        y,x=np.array(data).T
        matid=ids[y,x]
        rows=matid[matid//1000000==7]%1000000
        if not len(rows):continue
        vertices=p[rows]
        labels=Counter(zones[k]for k in np.searchsorted(opened,vertices.flatten(),side="right"))
        out0.append({"pixels":len(data),"skin_px":len(rows),"nail_px":len(data)-len(rows),"bbox_xyxy":[int(x.min()+rect[0]),int(y.min()+rect[1]),int(x.max()+rect[0]),int(y.max()+rect[1])],
                     "bone_region_votes":dict(labels),"vertex_min_max":[int(vertices.min()),int(vertices.max())]})
    return {"hand_visible_px":int(skin.sum()),"isolated_px":sum(c["pixels"]for c in out0),"closed_components":out0}

def render(src,q):
    vr=src.pose(q);cam,res=projector(q)
    center=np.array([q["echo"]["j"]["hand.R"][3:],q["oath"]["j"]["glove.L"][3:]]).mean(0)
    rect=(round(center[0])-82,round(center[1])-75,164,150)
    pic,z,ids=raster(src,vr,cam,rect)
    record=classify(src,ids,rect)
    record["camera_error_px"]=res
    record["rect"]=rect
    return pic,record

def run():
    src=Source()
    graphic=Image.new("RGB",(4*339,2*338+50),"white")
    pen=ImageDraw.Draw(graphic)
    ink="#1c354a"
    pen.text((5,3),"52d97713   /   Oath vs Echo   /   seat 0   /   doubled original pixels   /   isolated Echo hand areas fully surrounded by red glove",font=font,fill=ink)
    featured=[("lightnext",n)for n in (200,211,216,217)]+[("sweepnext",n)for n in (204,212,214,216)]
    result={"motion":codes["eighth"],"legend":"pixel bbox inclusive; full 8-neighbour ring is red glove; includes p0 hand and p2 nail meshes 16995..17239; region votes count triangle vertices of visible skin pixels",
       "data":{}}
    for lane,steps in (("lightnext",range(195,218)),("sweepnext",range(204,218))):
        for n in steps:
            poses,files=two(lane,n)
            states=[[z["state"],z["frame"],z["hp"]]for z in [poses[0]["oath"],poses[0]["echo"]]]
            item=result["data"][f"{lane}_{n}"]={"files":files,"states":states,"freeze":poses[0]["freeze"],"seats":[]}
            for s,q in enumerate(poses):
                pic,m=render(src,q)
                item["seats"].append(m)
                if s==0 and (lane,n)in featured:
                    j=featured.index((lane,n));x,y=5+339*(j%4),35+338*(j//4)
                    pen.text((x,y),f"{lane}  {n}    /   {m['isolated_px']} px    /   freeze {q['freeze']}",font=font,fill=ink)
                    graphic.paste(pic.resize((328,300),Image.Resampling.NEAREST),(x,y+22))
                    graphic.save(HERE/"eight_52d97713_digits.png")
            print(lane,n,item["freeze"],[m["isolated_px"]for m in item["seats"]], [list(f["bone_region_votes"])for f in item["seats"][0]["closed_components"]],flush=True)
        out("eight_52d97713_digits.json",result)
if __name__=="__main__":run()
