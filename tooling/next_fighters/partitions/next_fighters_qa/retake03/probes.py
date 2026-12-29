"""Make only external scripts. No write to any game, engine or previous test."""
from cache import QA,HERE,digest,need
from run import replace
from pathlib import Path
import csv,json,math,struct
E=QA/'evidence/retake02'
H=QA/'hero_frames'
def pinned(folder,name):
    path=folder/name
    listing=folder/('evidence.sha256' if folder==E else 'sha256.txt')
    expected={s[66:]:s[:64] for s in listing.read_text(encoding='utf8').splitlines()}
    need(digest(path)==expected[name],"old test changed "+name)
    return path

def topology(game):
    expected={'oath':(86238,104474),'echo':(72560,122000)}
    for role,(vertices,triangles) in expected.items():
        with (game/'fighters'/(role+'.glb')).open('rb') as f:
            length=struct.unpack_from('<I',f.read(20),12)[0]
            glb=json.loads(f.read(length))
        groups=glb['meshes'][0]['primitives']
        need(len(groups)==7 and all(p.get('mode',4)==4 for p in groups),'source primitives')
        a=glb['accessors']
        need(sum(a[p['attributes']['POSITION']]['count'] for p in groups)==vertices,'source position count '+role)
        need(sum(a[p['indices']]['count'] for p in groups)==3*triangles,'source triangle count '+role)

def generate(out,game,fixture=False):
    if not fixture:topology(game)
    for f in ['check_external.py','gate.py','elbow.py','steps.gd','face.gd','vows.gd','plume.gd','clip.gd']:pinned(E,f)
    clip=(E/'clip.gd').read_text(encoding='utf8')
    # Model topology changed. Still scan every imported vertex on every sample.
    clip=replace(clip,'count!=88512','count!=87333')
    (out/'clip.gd').write_bytes(clip.encode())
    body=(game/'tests/fighter_replay.gd').read_text(encoding='utf8')
    body=replace(body,'extends RefCounted','extends SceneTree')
    body=replace(body,'\t\t\tgame.fx._process(1./60)','\t\t\tgame.fx._process(1./60)\n\t\t\tobserve_arm(side,i)')
    (out/'counter.gd').write_bytes((body+'\n'+(HERE/'counter.inc').read_text(encoding='utf8')).encode())
    hero=pinned(H,'frames.gd').read_text(encoding='utf8')
    hero=replace(hero,'func go():','func go():\n\tif DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy":quit(2);return')
    hero=replace(hero,'\tprint("RECORD "', '\taudit(label)\n\tprint("RECORD "')
    measure=pinned(H,'measure.inc').read_text(encoding='utf8')
    measure=replace(measure,'\t\tm.bounds[body.role]=groups','''		var vertices=0
		var triangles=0
		for part in body.meshes:
			for surface in part.mesh.get_surface_count():
				vertices+=part.mesh.surface_get_array_len(surface)
				triangles+=part.mesh.surface_get_array_index_len(surface)
		m[body.role+"_topology"]=[vertices,triangles]
		m.bounds[body.role]=groups''')
    (out/'hero.gd').write_bytes((hero+'\n'+measure).encode())
    pinned(H,'steps.json')

def rows(folder,stem):
    with (folder/(stem+'.tsv')).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f,delimiter='\t'))

def hull_gap(a,b):
    # Signed support separation on all normals of both closed convex polygons.
    best=-math.inf
    for hull in [a,b]:
        for p,q in zip(hull,hull[1:]+hull[:1]):
            dx,dy=q[1]-p[1],p[0]-q[0]
            length=math.hypot(dx,dy)
            if length<1e-8:continue
            u=[(x*dx+y*dy)/length for x,y in a]
            v=[(x*dx+y*dy)/length for x,y in b]
            best=max(best,min(u)-max(v),min(v)-max(u))
    need(math.isfinite(best),'degenerate hull')
    return best

def cover_review(out):
    records=[json.loads(s) for s in (out/'cover.jsonl').read_text(encoding='utf8').splitlines()]
    index={(seat,step,tag):(n,z,hull) for seat,step,tag,n,z,hull in records}
    need(len(records)==len(index)==40,'glove hull coverage')
    old={}
    if (out/'e550/cover.tsv').exists():
        old={(r['seat'],r['step'],r['region']):r['gap_px'] for r in rows(out/'e550','cover')}
    with (out/'cover.tsv').open('x',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('seat step region glove_vertices region_vertices gap_px e550_px delta_px glove_near_m glove_far_m region_near_m region_far_m'.split())
        for seat in (1,2):
            for step in range(1086,1091):
                n,z,glove=index[seat,step,'glove']
                need(n>2 and len(glove)>2,'no glove geometry')
                for tag in ['eyes','jaw','head']:
                    count,depth,hull=index[seat,step,tag]
                    if count<3 or len(hull)<3:
                        need(tag=='jaw','missing '+tag+' geometry')
                        print('REVIEW no separate jaw hull',seat,step)
                        continue
                    gap=hull_gap(glove,hull)
                    prev=old.get((str(seat),str(step),tag),'')
                    w.writerow([seat,step,tag,n,count,gap,prev,gap-float(prev) if prev else '',*z,*depth])
                    if step in [1088,1089]:print('REVIEW glove',seat,step,tag,round(gap,3),'px')

def counter_gate(out,reference=True):
    data=rows(out,'counter')
    fields=['ex','ey','ez','wx','wy','wz','elbow_mm','relative_mm','wrist_mm']
    need(len(data)==9600 and all(math.isfinite(float(r[k])) for r in data for k in fields),"counter trace")
    index={(int(r['oath_seat']),int(r['step']),r['role'],r['arm']):r for r in data}
    need(len(index)==9600,"duplicate")
    def subset(s,lo,hi,role='oath'):
        return [index[s,t,role,arm] for t in range(lo,hi+1) for arm in ('.L','.R')]
    focus=[]
    peaks=[]
    for s in (1,2):
        window=subset(s,1086,1112)
        focus.extend(window+subset(s,1086,1112,'echo'))
        need({'parry','counter'}<={r['move'] for r in window},'missing parry or counter')
        for r in window:
            mirror=index[3-s,int(r['step']),'oath',r['arm']]
            need(mirror['move']==r['move'] and mirror['frame']==r['frame'] and
                 all(abs(float(r[k])*(-1 if k in ['ex','wx'] else 1)-float(mirror[k]))<.0001 for k in fields[:6]),'counter mirror')
        peak=max(subset(s,1090,1090),key=lambda r:float(r["elbow_mm"]))
        peaks.append(peak)
        print("1089->1090",s,peak["arm"],peak["move"],peak["elbow_mm"],"mm, target 390.74")
    with (out/'counter-window.tsv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(focus[0]),delimiter='\t',lineterminator='\n')
        w.writeheader();w.writerows(focus)
    violations=[r for r in focus if r["role"]=="oath" and float(r["elbow_mm"])>400.]
    print("counter violations",violations)
    cover_review(out)
    need(not violations,'counter elbow >400mm')
    if reference:
        need(all(round(float(r['elbow_mm']),2)==390.74 for r in peaks),'e550 reference mismatch, inspect measured values')

def hero_gate(out):
    lines=(out/'hero.log').read_text(encoding='utf8').splitlines()
    records=[json.loads(s[7:]) for s in lines if s.startswith('RECORD ')]
    geo=[json.loads(s[9:]) for s in lines if s.startswith('GEOMETRY ')]
    expected=json.loads((H/'steps.json').read_text(encoding='utf8'))
    need(len(records)==len(geo)==len(expected)==2,'hero coverage')
    (out/'hero.json').write_text(json.dumps(dict(frames=records,geometry=geo),indent=2,ensure_ascii=False),encoding='utf8')
    for rec,old,g in zip(records,expected,geo):
        need(g['name']==old['name'] and all(rec[k]==v for k,v in old.items() if k!='sockets_px'),'hero gameplay or camera drift')
        need(set(g['bounds'])=={'oath','echo'},'hero fighters')
        for role,groups in g['bounds'].items():
            x,y,u,v,n=groups['all']
            need(0<x<u<1280 and 0<y<v<720 and n>0,'hero mesh clipped')
            need(g[role+'_topology']==[n,3*{'oath':104474,'echo':122000}[role]],'hero triangles/vertices '+role)
            need(n==geo[0]['bounds'][role]['all'][4],'inconsistent vertex count')
            need(n=={'oath':87333,'echo':74916}[role],'wrong imported vertex count '+role)
        need(g['face_to_prop']>0,'tablet overlaps face')
    need(geo[0]['face_to_shield']>0 and geo[0]['spring_dx']>29.93 and not geo[1]['labels'],'hero layout')
    need(math.dist(geo[0]['guard_contact'],records[0]['sockets_px']['oath']['fist_socket.L'])<2.,'glint detached')

def compare_vertices(out):
    first=json.loads((out/'hero.json').read_text(encoding='utf8'))['geometry'][0]
    for r in rows(out,'upper'):
        for role in ('echo','oath'):
            need(int(r[role+'_vertices'])==first['bounds'][role]['all'][4],'upper vs hero vertex coverage '+role)

def foot_gate(out):
    a=[r for r in rows(out,'steps') if r['leg']]
    need(len(a)==136,'support count')
    for r in a:
        need(max(abs(float(r[k])) for k in ('y0','y1'))<=.001,'support height')
    for role in ('echo','oath'):
        for d in ('1','-1'):
            values=[abs(float(r['dx_forward']))*1000 for r in a if r['role']==role and r['dir']==d]
            print('sole',role,d,'mm',len(values),max(values))
            need(len(values)==34 and all(math.isfinite(v) for v in values),'support evidence')
            if max(values)>.001: print('REVIEW nonzero grounded horizontal motion, see steps.tsv')
