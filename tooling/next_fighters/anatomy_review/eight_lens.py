"""Separate front optical surfaces from other head-weighted metal parts, including the ear-side trim."""
from eight_review import *
def run():
    src=Source()
    result={"motion":codes["eighth"],"front":"rest x absolute <=160 mm, y in [1540,1810] mm, z >128 mm, head dominant",
            "observed":{}}
    for n in range(223,227):
        poses,meta=two("sweepnext",n)
        q=poses[0]
        v=src.pose(q)
        f=src.parts["oath",6][2]
        glove=v["oath",6][f[(f.min(1)>=7378)&(f.max(1)<14550)]]
        core=v["oath",6][f[(f.min(1)>=7378)&(f.max(1)<=9840)]]
        check_shell(core)
        row=result["observed"][n]={"files":meta}
        for pi in (3,4):
            p,b,faces,w,j=src.parts["echo",pi]
            bone=np.array(p.model.joints)[j[np.arange(len(j)),w.argmax(1)]]
            head=bone=="head"
            front=(np.abs(b[:,0])<=.16)&(b[:,1]>=1.54)&(b[:,1]<=1.81)&(b[:,2]>.128)&head
            pts=v["echo",pi]
            cuts=(front[faces].any(1))
            targeted=faces[head[faces].any(1)]
            votes=inside(pts[head],core)
            ids=np.where(head)[0][votes==6]
            data=row[pi]={"head_driven":int(head.sum()),"optical_area_vertices":int(front.sum()),
                     "inside_all":len(ids),"inside_front":int(front[ids].sum()),
                     "inside_front_uncertain":int(np.isin(inside(pts[front],core),[1,2,3,4,5]).sum()),
                     "crossing_head":len(crossing(glove,pts[targeted])),
                     "crossing_front":len(crossing(glove,pts[faces[cuts]]))}
            if len(ids):
                data["inside_rest_bbox_mm"]=[(1000*op(b[ids],axis=0)).tolist()for op in (np.min,np.max)]
            print(n,pi,data,flush=True)
    out("eight_52d97713_optical.json",result)
if __name__=="__main__":run()
