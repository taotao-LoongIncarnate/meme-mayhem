"""Independent gate. Exit 1 for real pose/framing regressions, 2 for missing evidence."""
from pathlib import Path
import csv,sys,collections
folder=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
def rows(name):
    with (folder/(name+".tsv")).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f,delimiter="\t"))
def need(b,text):
    if not b:
        print("INCOMPLETE",text)
        sys.exit(2)
a,b,c,d=map(rows,["vows","clip","plume","steps"])
need({(int(r['seat']),int(r['vow']),int(r['frame'])) for r in a}=={(i,j,k) for i in (1,2) for j in range(4) for k in range(11)} and len(a)==88,"vows")
need({(int(r['seat']),int(r['frame'])) for r in b}=={(i,k) for i in (1,2) for k in range(11)} and len(b)==22,"clip")
need(collections.Counter(r['kind'] for r in c)==dict(guard=102,hit=108,whiff=4),"plume")
need(all(int(r['draws'])>0 and float(r['end_gap'])<.01 and (int(r['frame'])!=10 or float(r['start_gap'])<.01) for r in c if r['kind']!='whiff'),"plume endpoints")
need(len([r for r in d if r["leg"]])==136,"sole samples")
print("CAPTURE 88 vow poses | 22 full projections | 210 steam draws + 4 whiffs | 136 sole pairs")
bad=0
for r in a:
    if float(r['elbow_step_m'])>.4:
        print("FAIL elbow discontinuity",r['seat'],r['vow'],r['frame'],r['elbow_step_m'])
        bad+=1
for r in b:
    if int(r['outside'])>0 or float(r['margin_px'])<0:
        print("FAIL clipped",r['seat'],r['frame'],r['margin_px'])
        bad+=1
for role in ('echo','oath'):
    for direction in (1,-1):
        delta=[1000*float(r["dx_forward"]) for r in d if r['leg'] and int(r['dir'])==direction and r["role"]==role]
        print("REVIEW grounded vertex",role,direction,len(delta),min(delta),max(delta),"mm")
print("VIOLATIONS",bad)
sys.exit(int(bad>0))
