"""Recompute bind transforms and screen projections, independently of Godot. No renderer."""
from pathlib import Path
import csv,sys,json,math,collections
from cache import digest,need,FINAL,FINAL_MOTION,STABLE
def row(m):
    return [m[4*i:4*i+4] for i in range(3)]+[[0,0,0,1]]
def mul(a,b):
    return [sum(a[i][k]*b[k][j] for k in range(4)) for i in range(3) for j in range(4)]
def main():
    root=Path(sys.argv[1])
    hero=Path(sys.argv[2])
    target={x['step']:x for x in json.loads(hero.read_bytes())['frames']}
    need(digest(hero)=='584eb5f1424b7411402dc84a18b589b3664271a18c742bc528beF7d1d805c0d9'.lower(),'wrong hero')
    buf=[]
    metrics=collections.defaultdict(float)
    docs={}
    roles=['oath','echo']
    def close(k,a,b,t):
        need(len(a)==len(b),'shape '+k)
        delta=max(abs(x-y) for x,y in zip(a,b))
        metrics[k]=max(metrics[k],delta)
        need(delta<=t,k+' delta '+str(delta))
    steps=[*range(155,160),*range(234,239)]
    for s in steps:
        for seat in [0,1]:
            path=root/f'trajectory.tsv.{s}.{seat}.json'
            d=json.loads(path.read_bytes());docs[s,seat]=d
            need(d['step']==s and d['oath_seat']==seat and d['clock']==s-64 and d['mode']=='fight' and d['fov']==36,'wrong camera time')
            view=row(d['world_to_camera'])
            close('inverse',mul(view,row(d['camera'])),[1,0,0,0,0,1,0,0,0,0,1,0],.00001)
            if s in target:
                orig=target[s]
                need(d['freeze']==orig['freeze'],'freeze')
                if seat==0:
                    need(d['combo_inputs']==orig['combo_inputs'] and d['events']==orig['events'],'inputs or events')
                    close('original_camera',d['camera_global'][3::4],orig['camera'],.00001)
                if s==157:need(abs(d['gap']-2.577)<.0001,'wrong guard')
            for index,k in enumerate(roles):
                a=d[k]
                keys=set(a['pose'])
                need(len(keys)==len(a['names'])==len(a['bind'])==len(a['m'])==len(a['source_bones'])==45,'45 bindings')
                need(keys==set(a['names'])==set(a['world'])==set(a['j'])==set(a['local_pose'])==set(a['rest'])==set(a['parent']),'bone set')
                need(a['face']==(1 if index==seat else -1),'wrong facing')
                if s in target:
                    player=orig['players'][index]
                    need(all(a[name]==player[name] for name in ['state','hp','frame']) and a['move']==player['attack'],'action')
                    if seat==0:
                        for name,xy in orig['sockets_px'][k].items():
                            close('original_px',a['j'][name][3:],xy,.01)
                for i,b in enumerate(a['names']):
                    world=row(a['world'][b]);p=world[0][3],world[1][3],world[2][3]
                    parent=a['parent'][b]
                    if parent:close('chain',mul(row(a['pose'][parent]),row(a['local_pose'][b])),a['pose'][b],.00001)
                    close('skeleton',mul(row(a['skeleton_to_world']),row(a['pose'][b])),a['world'][b],.00001)
                    close('skin',mul(world,row(a['bind'][i])),a['m'][i],.00001)
                    close('joint',p,a['j'][b][:3],.00001)
                    local=[sum(x*y for x,y in zip(axis,[*p,1])) for axis in view[:3]]
                    fac=360/(-local[2]*math.tan(math.radians(d['fov']/2)))
                    xy=[640+fac*local[0],360-fac*local[1]]
                    close('px',xy,a['j'][b][3:],.002)
                    if seat:
                        close('mirror_m',[-p[0],p[1],p[2]],docs[s,0][k]['j'][b][:3],.0001)
                buf.append([s,seat,d['clock'],d['freeze'],d['gap'],k,a['move'],a['state'],a['frame'],a['face'],*a['pelvis'],d['combo_inputs'],digest(path)])
    with (root/'index.tsv').open('x',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('step oath_seat clock freeze gap actor move state frame face pelvis_x pelvis_y pelvis_z pelvis_u pelvis_v combo_inputs sha256'.split());w.writerows(buf)
    result=dict(source=FINAL,motion=FINAL_MOTION,models=[STABLE['fighters/'+k+'.glb'] for k in roles],files=len(docs),actors=len(buf),bones=45*len(buf),max_error=metrics,hero=digest(hero),capture=digest(root/'capture.gd'))
    (root/'verified.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print('VERIFIED',result)
if __name__=='__main__':main()
