"""Archive new evidence only. No engine, editor, prior archive writes or network."""
from pathlib import Path
import csv,sys,hashlib,collections,shutil,json,gzip
from cache import QA,HERE,digest,scan,need,listing,FINAL,FINAL_LIST,FINAL_ID,FINAL_MOTION,ENGINE,PIN,OLD3,verify_delta
import run,probes
def load(p):
    return json.loads(p.read_bytes())
def main():
    work,supp,folder,parent,retest=map(lambda x:Path(x).resolve(strict=True),sys.argv[1:6])
    ev=QA/'evidence/retake03-2b866e6d'
    prior=QA/'evidence/retake03'
    need(not (ev/'evidence.sha256').exists(),'archive sealed')
    src,files,receipts,old=verify_delta(folder,parent)
    need(digest(work/'manifest.json')==FINAL,'manifest')
    for d in [work,supp,retest]:
        need(scan(d/'stage')==files and read_receipts(d,receipts),'post-check '+str(d))
        failures=load(d/'failures.json')
        if d==supp:
            need(len(failures)==1 and failures[0][0]=='ranges' and failures[0][1].startswith('ranges exit 1,'),'unexpected supplemental failure')
            lines=(d/'ranges.log').read_text('utf8').splitlines()
            need([s for s in lines if s.startswith('FAIL ')]==['FAIL chain-6-settings-6 echo chain','FAIL chain-6-menu-16 echo chain','FAIL palm-6-focus-6 palm chain']*2,'unexpected initial timing failure')
            need('RANGE trials=104 paused=842 errors=6' in lines,'initial coverage')
            need('failures=0' in (d/'navigation.log').read_text('utf8') and len(list(d.glob('pause-*.log')))==11,'pause suite incomplete')
        else:need(not failures,'inspect failures '+str(d))
        need(digest(d/'engine/Godot_v4.8-stable_win64.exe')==ENGINE,'exe')
    need(scan(work/'e550/stage')==old,'control copy')
    for k,v in run.GOLD.items():need(digest(work/k)==v,'book '+k)
    summary=load(work/'summary.json')
    old_summary=load(QA/'evidence/f0d3fa29.json')
    for k in ['event_order','trajectory','case_bytes','cases','manual','contacts','freeze_actor_samples']:
        need(old_summary[k]==summary[k],'prior logic '+k)
    need(summary['matches_f0d3fa29'] and summary['mirrors']==21470 and not summary['unmatched'] and not summary['missing'],'coverage')
    need(not any(k.startswith('error/') for k in summary['flags']),'pose errors')
    need('VIOLATIONS 0' in (work/'gate.txt').read_text('utf8'),'original gate')
    need('BOUNDARY samples=6 errors=0 above_400mm=0' in (work/'boundary.log').read_text('utf8'),'old cases')
    ext=(work/'external.txt').read_text('utf8')
    need('REGRESSION 385 PASS' in ext and 'EXTRA_DONE|cases=26 failures=0' in ext,'external')
    compare={}
    for file in ['vows.tsv','clip.tsv','steps.tsv','plume.tsv','hero.json','counter-window.tsv','opponent/cover.tsv','cases.tsv','inputs.tsv','conditions.tsv','upper.tsv']:
        compare[file]=digest(work/file)==digest(prior/file)
    for part in ['','e550']:
        need(digest(work/part/'counter.tsv')==digest(work/'opponent'/part/'counter.tsv'),'opponent arm match')
    probes.topology(work/'stage')
    probes.compare_vertices(work)
    peer=load(work/'paired.json')
    detail=load(retest/'ranges.json')
    need(detail['cases']==104 and detail['interruptions']==14 and not detail['pause_differences'] and not detail['over400'] and detail['max_paused_m']<.0001,'retest not clean')
    original=probes.rows(supp,'ranges')
    repeat=probes.rows(retest,'ranges')
    need(len(original)==len(repeat)==detail['rows'],'paired test coverage')
    changed=set()
    for a,b in zip(original,repeat):
        for field in ['label','seat','kind','n','style','at','gap','chosen','t','target']:
            need(a[field]==b[field],'test identity '+field)
        if a['cmd']!=b['cmd']:
            need(a['n']=='6' and a['kind'] in ['palm','chain'] and {a['cmd'],b['cmd']}=={'0','16'} and a['t'] in (['7','8','17','18'] if a['kind']=='chain' else ['7','8']),'test input drift')
        if a['move']!=b['move'] or a['frame']!=b['frame'] or a['hp']!=b['hp']:changed.add((a['seat'],a['label']))
    need(changed=={(s,l) for s in ['1','2'] for l in ['chain-6-settings-6','chain-6-menu-16','palm-6-focus-6']},'change beyond six cases')
    need(digest(work/'frames.jsonl')==peer['current'],'raw digest')
    def store(f,path):
        dst=ev/path
        dst.parent.mkdir(parents=True,exist_ok=True)
        if dst.exists():need(digest(f)==digest(dst),'retained '+path)
        else:shutil.copyfile(f,dst)
    def write(name,data):
        file=ev/name
        if file.exists():need(file.read_bytes()==data,'existing '+name)
        else:file.write_bytes(data)
    for name in ['identity.json','from-3e938444.tsv','source/game.sha256','imported/imported.sha256']:
        store(folder/name,Path(name).name)
    totals={}
    for label,root,groups in [('base',work,['','paced','e550','opponent','opponent/e550','.runs/verification']),('additional',supp,['','pause-probes']),('retimed',retest,[''])]:
        prefix='' if root==work else label+'/'
        commands=[]
        for group in groups:
            path=root/group
            for f in path.iterdir():
                if not f.is_file() or f.name=='frames.jsonl' or f.suffix not in {'.txt','.jsonl','.json','.tsv','.csv','.log','.gd','.patch'}:continue
                if group=='paced' and f.suffix!='.patch':continue
                if group.startswith('opponent') and f.name=='counter.tsv':continue
                if group=='.runs/verification':key=f.name
                else:key=(Path(group)/f.name).as_posix()
                if f.suffix=='.txt' and f.name!='external.txt':
                    text=f.read_text('utf8',errors='replace')
                    if '[serial] start pid=' in text and f.stem!='rival':
                        expected='1' if (root==supp and key=='ranges.txt') else '0'
                        need('[serial] exit='+expected+' ' in text,'queue exit '+str(f))
                        commands.append(key)
                store(f,prefix+key)
        totals[label]=sorted(commands)
    archive=ev/'frames.jsonl.gz'
    if not archive.exists():
        with (work/'frames.jsonl').open('rb') as source,gzip.GzipFile(str(archive),'xb',compresslevel=2,mtime=0) as target:shutil.copyfileobj(source,target,262144)
    check=hashlib.sha256()
    with gzip.open(archive,'rb') as f:
        for piece in iter(lambda:f.read(262144),b''):check.update(piece)
    need(check.hexdigest()==peer['current'],'compressed mismatch')
    for f in HERE.iterdir():
        if f.is_file() and f.suffix in ['.gd','.py','.inc']:store(f,'tools/'+f.name)
    for key in ['gate.py','elbow.py','vows.gd','clip.gd','steps.gd','face.gd','plume.gd','check_external.py']:
        store(probes.pinned(probes.E,key),'legacy-tests/'+key)
    for name in ['upper.gd','analyze.py','probe.gd.inc','run.py','import_guard.py']:store(QA/name,'shared/'+name)
    kinds=dict(collections.Counter(r['kind'] for r in probes.rows(work,'contacts')))
    info=dict(source=FINAL,motion=FINAL_MOTION,identity=FINAL_ID,listing=FINAL_LIST,imported_tree=run.fingerprint(files),parent=PIN,previous=OLD3,
              baseline=run.OLD,manual=run.GOLD,contacts=kinds,frames=peer['current'],engine=ENGINE,previous_matches=compare,
              queues=totals,over_400mm_in_replays=peer['counts'].get('new_advance',0),additional_over_400mm=len(detail['over400']))
    write('proof.json',json.dumps(info,sort_keys=True,indent=2).encode())
    print('EVIDENCE',compare,kinds,'executions',{k:len(v) for k,v in totals.items()})
    if (ev/'README.md').is_file():
        files=scan(ev)
        write('evidence.sha256',listing(files))
        print('SEALED',len(files),digest(ev/'evidence.sha256'))
def read_receipts(d,receipts):
    r=load(d/'receipts.json')
    return r['source']==FINAL and r['hashes']==receipts and r['import_source']==PIN
if __name__=='__main__':main()
