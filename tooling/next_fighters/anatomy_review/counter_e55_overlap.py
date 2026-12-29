"""Check the far-side sleeve and face near the stopped guard, including the preceding pose."""
from counter_e55_contact import *
from counter_e55_view import row
from collections import Counter


def extra():
    meshes=components()
    b=meshes["arm"][0]
    c=meshes["jacket"][0]
    meshes["head"]=(b,"echo",0,8680)
    meshes["sleeve_L"]=(c,"echo",19312,24881)
    meshes["Oath_Twill"]=(Model("Game").mesh(0,4),"oath",0,22188)
    del meshes["sleeve"],meshes["arm"]
    results={}
    for n in (1089,1096,1097,1098,1099):
        q=row(n,0)
        rows,frame=sections(q,meshes)
        crosses={}
        check=["head","sleeve_L","Oath_Twill"]
        if n==1089:check+=["jacket"]
        for obj in ("glove","metal"):
            for target in check:
                if obj=="metal"and target=="Oath_Twill"and n!=1089:continue
                x=grid_intersections(rows[obj],rows[target])
                crosses[obj+"_"+target]=x
        results[n]={"cross":crosses}
        print(n,{k:v["count"]for k,v in crosses.items()},flush=True)
        if n in (1089,1096,1099):
            rays={key:line_profile(rows[key],6)for key in ("glove","sleeve_L","head")}
            for key in ("sleeve_L","head"):
                data=[]
                for uv,red in rays["glove"].items():
                    target=rays[key].get(uv,[])
                    if len(target)<2:continue
                    overlap=min(max(target),max(red))-max(min(target),min(red))
                    if overlap>0:data.append((overlap,uv,[min(red),max(red)],[min(target),max(target)]))
                results[n][key]={"n":len(data),"maximum_envelope":max(data,default=None)}
                print(key,results[n][key],flush=True)
        del rows
    (HERE/"counter_e55_overlap.json").write_text(json.dumps(results,indent=1),encoding="utf-8")


if __name__=="__main__":extra()
