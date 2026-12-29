"""Stream the two actors together. World distances are metres, not pixels."""
from pathlib import Path
import collections, csv, hashlib, itertools, json, math, sys

out=Path(sys.argv[1])
mode=sys.argv[2]
rig=mode!='baseline'
skin=mode in ('preview','final')
EXPECTED_LOGIC='c1d3dbe13542f2ccf93c1d4fcc743cdf32085deb82cc763098199bdbaad8c996'
EXPECTED_CONTACTS='38cc8bc886a624cf22672da33222e320908fb99e48418b9f0c9337408a77e95e'
EXPECTED_CASES='476de2afc10e92d930c66590fdc6d1195512aafc9d743f212460ef44b729d0cb'
required={
'oath':'light heavy throw air sweep break rush evade counter parry vow pledge super',
'echo':'light upper throw air sweep seal slide recall bank release ninth rise super'}
starts=dict(light=5,heavy=11,sweep=9,throw=5,slide=7,recall=5,evade=14,parry=1,counter=3,
            pledge=5,bank=3,upper=10,rush=9,rise=7,vow=5,seal=12,**{'break':12},release=16,ninth=20,super=11,air=6)
seen=set()
variants=set()
book=set()
pairs={}
peak={}
issues=collections.Counter()
observed=[]
shapes={}
seq={}
swings={}
near=[]
ending=collections.Counter()
super_hits=collections.Counter()
support=[]
slots=[]
mirror_count=0
contact_count=0
freeze_count=0
cases=set()
signature=hashlib.sha256()
columns=['case','role','seat','tick','state','move','frame','face','combo','hp']
def base(r):
    return [r['id'],r['role'],r['slot']+1,r['tick'],r['state'],r['move'],r['frame'],r['face'],r['combo'],r['hp']]
def issue(kind,r,metric,level='review'):
    key=(level,kind,r['role'],r['move'] or r['state'])
    issues[key]+=1
    if issues[key]==1:observed.append([level,kind,*base(r),metric])
def largest(name,r,v,aux=''):
    k=(name,r['role'],r['move'] or r['state'])
    if k not in peak or peak[k][0]<v:peak[k]=(v,base(r),aux)
def relative(r):
    return tuple(((v[0]-r['x'])*r['face'],v[1]-r['y'],v[2]) for v in r['pts'].values())
def contrast(u,v):
    delta=[math.dist(x,y) for x,y in zip(u,v,strict=True)]
    return max(delta),math.sqrt(sum(x*x for x in delta)/len(delta))
def writefile(name,cols,rows):
    with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(cols)
        w.writerows(rows)

def contact(r,t,e):
    global contact_count
    contact_count+=1
    move=e.get('attack',r['move'])
    fx=e.get('fx_move','')
    kind='remote' if move in ('slide','recall','ninth','release','rise') else 'melee'
    row=[*base(r),e['kind'],e.get('text',''),move,fx,kind,round(abs(t['x']-r['x']),6)]
    if not rig:return row+['']*10
    p=r['weapon']
    if move in ('slide','recall') and r['plate'] is not None:p=[r['plate'],.28,.31]
    target=t['pts']['pelvis' if move=='throw' else 'chest']
    if move=='sweep':target=min((t['pts']['foot.L'],t['pts']['foot.R']),key=lambda a:math.dist(p,a))
    reach=r['face']*(p[0]-r['x'])
    gap=r['face']*(target[0]-p[0])
    anchor=e.get('anchor')
    offset=math.dist(anchor,p) if anchor else None
    surface_gap=None
    if kind=='melee' and move and e['kind']=='hit':
        largest('socket_to_target_x',r,gap,move)
        if reach<=0:issue('backward_contact',r,reach,'error')
        if skin:
            hand=r['surface'].get('arm')
            trunk=t['surface'].get('torso')
            if move=='sweep':
                ends=[r['surface'][s] for s in 'LR']
                hand=[min(b[0] for b in ends),max(b[1] for b in ends)]
            if not hand or not trunk:issue('skin_group_missing',r,move,'error')
            else:
                surface_gap=(trunk[0]-hand[1] if r['face']==1 else hand[0]-trunk[1])
                largest('sample_gap_x',r,surface_gap,move)
                if surface_gap>0:issue('inspect_separation',r,surface_gap)
        if offset is not None:largest('impact_anchor_to_weapon_3d',r,offset,move)
    # The attack uses its own swing. The generic impact carries the target's
    # move and is usually empty. Never use that field as the special effect.
    swing=swings.get((r['id'],r['actor'],r['slot'],move))
    special=''
    if e['kind']=='hit' and move in ('release','ninth','rise'):
        if not swing or not 0<=r['tick']-swing[0]<=starts[move]:
            issue('missing_swing',r,move,'error')
        else:
            special=swing[1]
            if special!=move:issue('wrong_swing',r,special,'error')
    offset_x=abs(p[0]-anchor[0]) if anchor else None
    if move=='sweep' and anchor and e['kind']=='hit':
        for side in 'LR':
            leg=[a*.32+b*.68 for a,b in zip(t['pts']['shin.'+side],t['pts']['foot.'+side])]
            near.append([*base(r),side,math.dist(anchor,leg),math.dist(p,leg),abs(p[0]-leg[0]),abs(p[1]-leg[1]),abs(p[2]-leg[2])])
        best=min(near[-2:],key=lambda v:v[-4])
        if best[-4]+1e-5<offset:
            issue('sweep_far_leg',r,'nearer '+best[-6]+' delta '+str(offset-best[-4]))
    return row+[*p,reach,gap,p[1]-target[1],surface_gap,offset,offset_x,special]

def actor(r,t):
    global mirror_count,freeze_count
    role=r['role']
    key=(r['id'],r['tick'],role,r['actor']==r['slot'])
    action=r['move'] or r['state']
    main=r['slot']==r['actor']
    if main:
        cases.add((r['id'],role,r['actor']))
        if r['ex'] and r['move']:variants.add((role,action+'+',r['face']))
        if action=='vow':variants.add((role,'vow'+str(r['oath']),r['face']))
        if r['id'].startswith('cross:') and action=='light' and r['face']==(-1 if not r['actor'] else 1):
            variants.add((role,'cross_light',r['face']))
        if r['id'] in ('echo.super','oath.super') and any(e['kind']=='hit' and e['i']!=r['slot'] for e in r['events']):
            variants.add((role,'super_hit'+str(r['combo']),r['face']))
            if r['id']=='echo.super' and r['combo']==8 and (r['stock'],r['timer'])!=(9,300):
                issue('no_reserve',r,r['stock'],'error')
        if '.' in r['id'] and ':' not in r['id']:book.add(r['id'])
    seen.add((role,action,r['face']))
    if r['held']:freeze_count+=1
    if not rig:return
    pts=r['pts']
    pos=relative(r)
    state=(r['face'],r['x'],r['y'],r['state'],r['move'],r['frame'],r['hp'],r['stock'],r['combo'],r['freeze'])
    if not r['actor']:pairs[key]=(state,pos)
    else:
        mirror_count+=1
        counterpart=pairs.pop(key,None)
        if not counterpart:issue('missing_mirror',r,'','error')
        else:
            a,b=counterpart
            if (a[0]!=-state[0] or abs(a[1]+state[1])>1e-5 or a[2:]!=state[2:]):
                issue('mirror_logic',r,str(a),'error')
            delta=contrast(b,pos)[0]
            largest('mirror_max',r,delta)
            if delta>1e-4:issue('mirror_pose',r,delta,'error')
    if r['held']:
        drift=r.get('drift',0)
        largest('frozen_max',r,drift)
        if drift>1e-5:issue('hitstop_drift',r,drift,'error')
    if skin and not all(j in r['surface'] for j in 'LR'):
        issue('missing_sole',r,'','error')
    previous=seq.get(role)
    seq[role]=r
    same=previous and previous['id']==r['id'] and previous['actor']==r['actor'] and previous['tick']+1==r['tick']
    for j in 'LR':
        p=pts['foot.'+j]
        sole=r.get('surface',{}).get(j)
        y=sole[2] if sole else pts['toe.'+j][1]
        largest('sole_depth' if sole else 'toe_depth',r,-y,j)
        if y<0:issue('below_floor',r,y)
        if same and r['state']==previous['state']=='walk' and not r['held'] and not r['y']:
            old=previous.get('surface',{}).get(j)
            old_y=old[2] if old else previous['pts']['toe.'+j][1]
            if max(y,old_y)<=(.01 if sole else .07):
                slip=math.dist(p,previous['pts']['foot.'+j])
                largest('support_step',r,slip,j)
                if slip>.01:issue('grounded_walk_delta',r,slip)
                if sole and old and max(abs(y),abs(old_y))<=.001:
                    largest('support_1mm',r,slip,j)
                    support.append([*base(r),j,old_y,y,r['x']-previous['x'],p[0]-previous['pts']['foot.'+j][0],slip])
    if not main and r['state']!='ko':return
    label=action
    if action=='vow':label+=str(r['oath'])
    if action=='light':label+=str(r['lights'])
    if action=='super':
        # Count blows within this super. Combo also counts hits before a cancel.
        s=(role,r['id'],r['actor'])
        super_hits[s]+=sum(e['kind']=='hit' and e['i']!=r['slot'] and e.get('attack','super')=='super' for e in r['events'])
        label+='-'+str(super_hits[s])
    if r['ex']:label+='+'
    if r['state'] in ('ko','win'):
        ending[role,r['face'],r['state'],r['frame']]+=1
        if r['frame']<=5 or r['frame']==52:
            slots.append([*base(r),*r['weapon'],*pts['head'],*pts['pelvis']])
        if r['frame']==52:shapes.setdefault((role,action),(pos,r))
        if same and r['state']=='win' and r['frame']==0:
            largest('ko_entry_delta',r,contrast(relative(previous),pos)[0])
        if same and r['state']=='win' and 1<=r['frame']<=4:
            if previous['state']!='win' or previous['frame']!=r['frame']-1:
                issue('ko_sequence',r,previous['state'],'error')
            delta=contrast(relative(previous),pos)[0]
            largest('ko_hold',r,delta)
            if delta>1e-5:issue('ko_contact_drift',r,delta,'error')
    elif r['move'] and not r['held'] and (r['frame']==starts[action] or (action=='super' and any(e['kind']=='hit' for e in r['events']))):
        shapes.setdefault((role,label),(pos,r))

contacts=[]
with (out/'frames.jsonl').open(encoding='utf8') as f:
    for line in f:
        rows=[json.loads(line),json.loads(next(f))]
        if rows[0]['slot']!=0 or rows[1]['slot']!=1:raise ValueError('bad pair')
        for i,r in enumerate(rows):
            signature.update((json.dumps([r[k] for k in ('id','slot','role','input','tick','x','y','state','move','frame','face','hp','stock','timer','meter','freeze','combo')])+'\n').encode())
            actor(r,rows[1-i])
        for e in rows[0]['events']:
            if e['kind']=='swing':
                r=rows[e['i']]
                swings[r['id'],r['actor'],r['slot'],e['move']]=(r['tick'],e.get('fx_move',''))
            if e['kind'] in ('guard','hit'):contacts.append(contact(rows[1-e['i']],rows[e['i']],e))

closeness=[]
for (role,left),(who,right) in itertools.combinations(shapes,2):
    if role!=who:continue
    p,r=shapes[role,left]
    q,t=shapes[who,right]
    maximum,rms=contrast(p,q)
    closeness.append([role,left,right,maximum,rms,r['id'],r['frame'],t['id'],t['frame']])
    if maximum<=.001:
        issue('pose_match',r,left+'/'+right+' '+str(maximum),'error' if {left,right}=={'win','ko'} else 'review')
writefile('contacts.tsv',columns+['kind','text','attack','target_fx_move','type','gap','end_x','end_y','end_z','reach','socket_gap_x','delta_y','surface_gap_x','effect_offset','effect_x','swing_fx_move'],contacts)
writefile('sweep.tsv',columns+['leg','dist_to_fx','dist_to_toe','gap_x','gap_y','gap_z'],near)
writefile('support.tsv',columns+['side','sole_before','sole_after','body_dx','ankle_dx','ankle_delta'],support)
writefile('ending.tsv',columns+['weapon_x','weapon_y','weapon_z','head_x','head_y','head_z','hip_x','hip_y','hip_z'],slots)
writefile('poses.tsv',['role','a','b','max_m','rms_m','case_a','frame_a','case_b','frame_b'],sorted(closeness,key=lambda x:x[3]))
writefile('peaks.tsv',['metric',*columns,'value','detail'],[[key[0],*where,v,detail] for key,(v,where,detail) in sorted(peak.items())])
writefile('review.tsv',['severity','reason',*columns,'value'],observed)
writefile('coverage.tsv',['role','action','face'],sorted(seen))
writefile('variants.tsv',['role','variant','face'],sorted(variants))
missing=[(role,m,d) for role,actions in required.items() for m in (actions+' win ko').split() for d in (1,-1) if (role,m,d) not in seen]
for role,moves in [('oath','evade parry rush counter break'),('echo','release ninth recall slide rise seal')]:
    expected=[m+'+' for m in moves.split()]+['cross_light']
    expected+=['super_hit'+str(i) for i in range(1,4 if role=='oath' else 9)]
    if role=='oath':expected+=['vow'+str(i) for i in range(4)]
    missing.extend((role,m,d) for m in expected for d in (1,-1) if (role,m,d) not in variants)
if rig:
    missing.extend((role,state,d,n) for role in required for state in ('win','ko') for d in (1,-1)
                   for n in (0,1,2,3,4,52) if ending[role,d,state,n]!=1)
summary=dict(mode=mode,cases=len(cases),manual=len(book),missing=missing,mirrors=mirror_count,unmatched=len(pairs),freeze_actor_samples=freeze_count,contacts=contact_count,trajectory=signature.hexdigest(),flags={'/'.join(k):v for k,v in issues.items()})
summary['event_order']=hashlib.sha256(json.dumps([[str(item) for item in row[:13]] for row in contacts],separators=(',',':')).encode()).hexdigest()
summary['case_bytes']=hashlib.sha256((out/'cases.tsv').read_bytes()).hexdigest()
summary['matches_f0d3fa29']=(summary['trajectory']==EXPECTED_LOGIC and
                            summary['event_order']==EXPECTED_CONTACTS and summary['case_bytes']==EXPECTED_CASES)
(out/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf8')
print(json.dumps(summary,ensure_ascii=False))
if (missing or len(cases)!=190 or len(book)!=59 or freeze_count!=3616 or contact_count!=270 or pairs
        or (rig and mirror_count!=21470) or not summary['matches_f0d3fa29'] or any(k[0]=='error' for k in issues)):
    raise SystemExit('review hard failures')
print('ANALYSIS COMPLETE')
