"""Strict triangle crossings with the boot. Never load the trial Blender file."""
from holdout import *
def inspect(k):
    s=get(k)
    record={'step':k,'pack':PACK_SHA}
    for key,(x,n) in [('D',deform(s.m)),('keys',posed(s,d))]:
        a,p=intersect(x,trouser,shoe)
        side=np.ptp(X[T[a[:,1]],1],axis=1)>.01
        wall=p[side]
        views={v:int((visibility(x,wall,s,v)==0.).sum()) for v in ('game','side','rear')}
        cords=sample(s,x,n)['all_gold_cord']
        info=dict(all_pairs=len(a),wall_pairs=int(side.sum()),exposed_samples=views,cords=cords)
        record[key]=info
        print(k,key,info,flush=True)
    Path('boot-'+str(k)+'.json').write_text(json.dumps(record,indent=1),'utf8')
if __name__=='__main__':
    for k in sys.argv[1:]:inspect(int(k))

