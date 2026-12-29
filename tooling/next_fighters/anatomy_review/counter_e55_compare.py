"""Pose data and selected seat-1 camera check using existing held frames."""
from counter_e55_guard import *
import counter_e55_view as vis0
from collections import defaultdict


def old(n,s):
    q=baseline/".new"/(("patch"if n==1098 else"trajectory")+".tsv.%s.%s.json"%(n,s))
    return json.loads(q.read_bytes())


def run():
    pieces=components()
    out={}
    for n in (1098,):
        r=old(n,0)
        rows,axis=sections(r,pieces)
        ray=ranges(rows)
        out["old"+str(n)]={"frame":axis,"rays":ray}
        print(n,ray["glove"],flush=True)
    a,b=row(1099,0),row(1099,1)
    for n in [1096,1097,1098,1099,1100,1109,1110,1111,1112]:
        left,right=row(n,0),row(n,1)
        entry0=out[n]={}
        entry0["mirror_matrix_errors"]={}
        for k in ("oath","echo"):
            err=max(abs(v*sign-w)for m1,m2 in zip(left[k]["m"],right[k]["m"])for i,(v,w) in enumerate(zip(m1,m2))for sign in [-1 if i<4 else 1])
            entry0["mirror_matrix_errors"][k]=err
        if n in (1100,1109):
            entry0["freeze_identity"]={seat:{k:row(n,seat)[k]["m"]==row(1099,seat)[k]["m"]for k in ("oath","echo")}for seat in (0,1)}
    print(out[1099],out[1109])
    (HERE/"counter_e55_compare.json").write_text(json.dumps(out,indent=1),encoding="utf-8")


def film():
    vis0.defaultdict=defaultdict
    models0=vis0.models()
    keys=[(1088,1,False),(1098,0,True),(1099,1,False),(1109,1,False)]
    a,b=494,276
    pic=Image.new("RGB",((a+8)*2,(b+27)*2),"white")
    pen=ImageDraw.Draw(pic)
    for k,(n,s,prev)in enumerate(keys):
        vis0.row=old if prev else row
        tl=vis0.draw(models0,n,s,(a,b))
        x=4+k%2*(a+8)
        y=k//2*(b+27)
        pen.text((x+3,y+4),("0bc7df61"if prev else "e5504d66")+"   |    %d    |   seat %d   |   1280 x 720 crop 1x"%(n,s),font=font,fill="#183247")
        pic.paste(tl,(x,y+24))
        print(n,s,flush=True)
    pic.save(HERE/"counter_e55_pause.png")


if __name__=="__main__":
    run()
    if "film"in sys.argv:film()
