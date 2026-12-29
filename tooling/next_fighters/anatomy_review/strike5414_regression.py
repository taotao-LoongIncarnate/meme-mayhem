"""Fast reference and malformed-input cases. Reuse prior per-vertex depths, verify both actual poses."""
from strike5414_follow import *
from types import SimpleNamespace

def selftest():
    idx=json.loads((HERE/"strike5414_pose_index.json").read_bytes())
    versions(idx,manifest,stamp(root/"fighter_motion.gd")["sha256"])
    args=SimpleNamespace(poses=folder,ticks=[190,191,193],pattern="final.tsv.wall_{side}_0.*.json")
    data,source=gather(args,idx)
    old=json.loads((HERE/"strike5414_touch.json").read_bytes())["steps"]
    empty=json.loads((HERE/"strike_touch_5414d48c_before.json").read_bytes())["steps"]
    original={190:empty["190"],191:old["30"],193:old["32"]}
    src=Source()
    src.verify(data[0,190])
    results=inspect(src,data,args.ticks,original)
    for t,depth in ((190,0),(191,59.91915939516367),(193,93.98451941074849)):
        for seat in (0,1):
            view=results[t][seat]
            proj=view["projection"]
            if t==190:
                require(view["status"]=="PROJECTION_ONLY"and view["inside"]==0 and
                        proj["hand_in_front_px"]==proj["overlap_px"]==259,"projection control changed")
            else:
                peak=view["deepest"]
                require(view["status"]=="ENTERED"and peak["vertex"]==10956 and abs(peak["depth_mm"]-depth)<1e-5,"depth control changed")
        if t!=190:
            a,b=[np.array(results[t][s]["deepest"]["point_mm"])for s in (0,1)]
            require(np.max(np.abs(a*np.array([-1.,1.,1.])-b))<1e-5,"unmatched mirror point")
    refused={}
    def reject(name,func,*params):
        try:func(*params)
        except (ValueError,AssertionError,KeyError)as exc:
            refused[name]={"status":"INCONCLUSIVE","reason":str(exc)}
            return
        raise ValueError("invalid data accepted: "+name)
    deny=dict(idx,motion="0"*64)
    reject("wrong_motion",versions,deny,manifest,idx["motion"])
    reject("unknown_mesh",versions,dict(idx,echo="f"*64),manifest,idx["motion"])
    row=idx["rows"]["190"]
    reject("wrong_pose_hash",check_pose,data[0,190],0,190,row[0],idx["rows"]["191"][0])
    reject("wrong_pose_step",check_pose,data[0,190],0,191,row[0],row[0])
    reject("wrong_seat",check_pose,data[0,190],1,190,row[0],row[0])
    reject("missing_pair",gather,SimpleNamespace(poses=folder,ticks=[190],pattern="final.tsv.wall_{side}_0.9999.json"),idx)
    reject("unregistered_tick",gather,SimpleNamespace(poses=folder,ticks=[920],pattern=args.pattern),idx)
    tri=assess(src,data[0,190])[3]
    reject("missing_triangle",check_shell,tri[:-1])
    bad=tri.copy();bad[0,0,0]+=.05
    reject("cracked_edge",check_shell,bad)
    flipped=tri.copy();flipped[100]=flipped[100,::-1,:]
    reject("flipped_face",check_shell,flipped)
    report={"status":"SELFTEST_OK","source":source,"history":"Historical depths from strike5414_touch.json and strike_touch_5414d48c_before.json; fresh projected masks, six ray votes, closest witness and side matching.",
        "seats":results,"invalid_inputs":refused}
    print(json.dumps(report,ensure_ascii=False,indent=1))
    return 0

if __name__=="__main__":
    try:sys.exit(selftest())
    except Exception as exc:fail(repr(exc))
