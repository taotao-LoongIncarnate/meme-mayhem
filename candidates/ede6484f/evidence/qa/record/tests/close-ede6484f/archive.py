"""Collect the remaining pre-authorized tests. Outputs belong to this closeout only."""
from compare import *
import zipfile, io
def archive(w,p):
    a=read(w/'ranges.json')
    need(a['rows']==4576 and a['cases']==104 and a['interruptions']==14 and not a['over400'] and a['max_mirror_m']==a['max_paused_m']==0 and not a['pause_differences'],'ranges')
    need(read(w/'failures.json')==[] and digest(w/'manifest.json')==FINAL and hashlib.sha256(listing(scan(w/'stage'))).hexdigest()==FINAL_LIST,'postcheck')
    need(read(w/'receipts.json')==read(p/'receipts.json'),'version')
    serial=logs(w,Path('additional'))
    need(len(serial)==13 and (w/'pause-lessons.log').read_text('utf8').count('EVIDENCE ')==24,'pause')
    for name in ['ranges.json','range-summary.tsv','ranges.tsv','pause.tsv','failures.json']:
        keep(w/name,'additional/'+name)
    s=w/'supplement'
    serial.update(logs(s,Path('additional')))
    need(len(serial)==14 and 'SURVEY poses=398 capture_errors=0' in (s/'survey.log').read_text('utf8'),'supplement')
    emit('additional/queues.json',serial)
    keep(s/'survey.gd','tests/survey.gd')
    for file in ['probe.gd','counter.gd','hero.gd','clip.gd','opponent/opponent.gd']:keep(p/file,'tests/'+Path(file).name)
    for file in ['ranges.gd','review_ranges.py','boundary.gd','version.inc','survey.inc','probes.py','launch.py','cache.py','counter.inc','opponent.py','transitions.py']:keep(T/file,'tests/retake04/'+file)
    for file in ['prepare.py','rebound.inc','audit.py']:keep(T.parent/'rebound'/file,'tests/rebound/'+file)
    for file in ['supplement.py','compare.py','geometry.py','archive.py']:keep(HERE/file,'tests/close-ede6484f/'+file)
    keep(s/'interior.tsv','poses/interior.tsv')
    root=s/'poses'
    keep(root/'trace.jsonl','poses/trace.jsonl')
    tracks=[json.loads(l) for l in (root/'trace.jsonl').open('rb')]
    need(len(tracks)==1074,'motion count')
    index=[];low=[];shots=[]
    for r in tracks:
        kind,side,n,t=r[:4]
        if kind=='lightlow' and t==151+n:
            d=r[15][5]
            low.append([side,n,t,r[5],r[8],r[9],*d,d[0]>400])
        if not r[-1]:continue
        f=root/f'{kind}_{n}.{t}.{side}.json'
        d=read(f)
        need(d['oath_seat']==side and d['step']==t and d['battle_step']==t and d['masks']==r[4] and d['freeze']==r[12],'tick '+f.name)
        for role in ['oath','echo']:
            need(all(len(d[role][k])==45 for k in ['m','j','names','pose','world','local_pose','bind','rest']),role)
        index.append([f.name,side,t,r[5],r[6],r[8],r[9],r[10],r[11],r[12],digest(f)])
        shots.append(f)
    need(len(index)==398 and len(low)==42,'matrix cases')
    def table(name,keys,body):
        f=io.StringIO()
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(keys.split());w.writerows(body)
        dst=out/'poses'/name
        if dst.exists():need(dst.read_bytes()==f.getvalue().encode(),name)
        else:dst.write_bytes(f.getvalue().encode())
    table('low.tsv','side retreat tick gap light_frame defence elbow_mm projection_px x y z u v over400',low)
    table('index.tsv','file side tick gap oath f0 echo f1 hp1 freeze sha256',index)
    g=rows(s/'interior.tsv')
    need(len(g)==380 and all(int(r['ambiguous'])==0 for r in g),'interior')
    need(all((x['lane'],x['tick'],x['inside'])==(y['lane'],y['tick'],y['inside']) for x,y in zip(g[:190],g[190:])),'mirror')
    cases={k:dict(samples=len([r for r in g if r['lane']==k]),overlap=sum(int(r['inside'])>0 for r in g if r['lane']==k),peak=max(int(r['inside']) for r in g if r['lane']==k)) for k in sorted(set(r['lane'] for r in g))}
    emit('poses/result.json',dict(lanes=cases,low_above_400=sum(r[-1] for r in low),low_peak_mm=max(r[6] for r in low),limit_mm=400,pose_count=len(index),geometry_samples=len(g),unresolved=True))
    print('GEOMETRY',cases,'over',sum(r[-1] for r in low))
    dest=out/'poses/matrices.zip'
    if not dest.exists():
        with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for f in shots:z.write(f,f.name)
    with zipfile.ZipFile(dest) as z:
        need(len(z.namelist())==398 and all(hashlib.sha256(z.read(r[0])).hexdigest()==r[-1] for r in index),'matrix zip')
    print('READY',len(index))
if __name__=='__main__':archive(*(Path(f).resolve() for f in sys.argv[1:3]))
