"""Read existing motion review files. Write only a new private index, never launch an engine."""
from pathlib import Path
import csv,sys,json,hashlib,collections
from prepare import HERE,E
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def main():
    root=Path(sys.argv[1])
    dest=HERE/sys.argv[2]
    require(dest.resolve().parent==HERE and not dest.exists(),'fresh private folder')
    src=root/'.new'
    refs=root/'review_eighth'
    motion=sha(refs/'fighter_motion.gd')
    require(motion=='52d977132a92420d2c80650df52d9c1462657d3e852626d089438217dbc1eac4','eighth')
    lanes=['oath.combo-pledge','oath.combo-rush','lightnext','sweepnext']
    moves=collections.defaultdict(dict)
    with (src/'style8.tsv').open('rb') as f:
        for line in f:
            if not line.startswith(b'["oath.combo-'):continue
            row=json.loads(line)
            if row[0] in lanes[:2] and row[1]=='oath':moves[row[0],row[2]][row[3]]=row[14:16]
    with (src/'eighth.tsv').open('rb') as f:
        for line in f:
            if not line.startswith((b'["lightnext_',b'["sweepnext_')):continue
            row=json.loads(line)
            lane,side,n=row[0].split('_')
            if n!='0' or row[1]!=0:continue
            moves[lane,int(side)][row[2]]=row[13:15][::-1] if side=='1' else row[13:15]
    # Compare combo portion to the independent 2b866e6d capture for both seats.
    import gzip
    verified=collections.Counter()
    with gzip.open(E/'frames.jsonl.gz','rb') as f:
        for line in f:
            if not any(k.encode() in line for k in lanes[:2]):continue
            row=json.loads(line)
            if row['role']!='oath':continue
            key=(row['id'],row['slot'])
            require(row['input']==moves[key][row['tick']],'old mask mismatch')
            verified[key]+=1
    indexed={}
    with (refs/'style8_index.tsv').open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            if any(k in r['name'] for k in lanes[:2]):indexed[r['name']]=(r['sha256'],int(r['oath_seat']))
    for k in lanes[2:]:
        meta=json.loads((refs/(k+'.json')).read_bytes())
        require(meta['motion']==motion,'motion')
        for tick,pair in meta['rows'].items():
            for side,h in enumerate(pair):indexed[f'eighth.tsv.{k}_{side}_0.{tick}.json']=(h,side)
    require(len(indexed)==198,'coverage')
    frames=[]
    for name,(expected,side) in sorted(indexed.items()):
        path=src/name
        require(sha(path)==expected,name)
        row=json.loads(path.read_bytes())
        require(row['oath_seat']==side and all(len(row[role]['m'])==len(row[role]['j'])==45 for role in ['oath','echo']),name)
        frames.append([name,side,row['step'],row['freeze'],row['gap'],*[row[k][v] for k in ['oath','echo'] for v in ['state','frame','hp']],expected])
    recipes=[]
    for lane in lanes:
        for side in range(2):
            combo=lane in lanes[:2]
            track=moves[lane,side]
            last=273 if combo else 226
            require(sorted(track)==list(range(157 if combo else 150,last+1)),'input range')
            if combo:require(verified[lane,side]==117,'coverage')
            forward=1 if side else 2
            # Preparation is from prepare() / returns.gd, before the saved timeline.
            prep={i:[forward,forward] for i in range(1,151)}
            if combo:
                for i in range(151,157):prep[i]=[0,2] if side else [1,0]
            edges=[]
            for tick,masks in sorted({**prep,**track}.items()):
                if not edges or masks!=edges[-1][1:]:edges.append([tick,*masks])
            recipes.append(dict(case=lane,oath_seat=side,last_tick=last,first_saved_tick=min(track),edges=edges))
    dest.mkdir()
    (dest/'inputs.json').write_text(json.dumps(dict(motion=motion,shape=['tick','p1','p2'],bits=['left','right','up','down','light','heavy','skill','guard'],cases=recipes),indent=2),encoding='utf8')
    with (dest/'frames.tsv').open('x',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('source_name oath_seat tick freeze gap oath frame_a hp_a echo frame_b hp_b sha256'.split());w.writerows(frames)
    print('PREVIOUS ONLY',len(frames),'files',len(recipes),'input timelines',sum(verified.values()),'combo ticks crosschecked')
if __name__=='__main__':main()
