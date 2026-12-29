"""Evidence packer for initial full run and explicitly recorded reruns. No Godot."""
import json,csv,collections,sys,shutil,hashlib
from pathlib import Path
import cache,run,probes
from cache import need,digest,fingerprint,listing,scan,FINAL,FINAL_LIST,QA,HERE,ENGINE
def main():
    out=Path(sys.argv[1]).resolve(strict=True)
    ev=QA/'evidence/retake03'
    need(out.is_relative_to(QA.parent/'.runs/nextqa') and ev.is_dir(),'unexpected paths')
    def store(path,name):
        target=ev/name
        target.parent.mkdir(exist_ok=True,parents=True)
        if target.exists():need(digest(target)==digest(path),'immutable '+name)
        else:shutil.copyfile(path,target)
    def read(name):
        return json.loads((out/name).read_bytes())
    def write(name,data):
        dest=ev/name
        if dest.exists():need(dest.read_bytes()==data,'would overwrite '+name)
        else:dest.write_bytes(data)
    src=read('manifest.json')
    need(digest(out/'manifest.json')==FINAL and len(src)==141,'manifest')
    table=scan(out/'stage')
    need(hashlib.sha256(listing(table)).hexdigest()==FINAL_LIST and table==read('sealed.json'),'import')
    need(read('receipts.json')['source']==FINAL,'receipts')
    for k,h in run.GOLD.items():need(digest(out/k)==h,'movebook digest '+k)
    summary=read('summary.json')
    prior=json.loads((QA/'evidence/f0d3fa29.json').read_bytes())
    for k in ('trajectory','event_order','case_bytes','manual','cases','contacts','freeze_actor_samples'):
        need(summary[k]==prior[k],'baseline '+k)
    need(summary['mirrors']==21470 and summary['matches_f0d3fa29'] and not summary['missing'] and not summary['unmatched'],'pose replay')
    need(not any(k.startswith('error/') for k in summary['flags']),'trajectory error')
    failures=read('failures.json')
    need([r[0] for r in failures]==['hero','clip','385+26'],'inspect initial failures '+str(failures))
    need('CLIP samples=22 capture_errors=0' in (out/'topology/clip.log').read_text('utf8'),'clip correction')
    need('VIOLATIONS 0' in (out/'topology/gate.txt').read_text('utf8'),'original gate')
    probes.topology(out/'stage')
    probes.compare_vertices(out/'topology')
    for name in ['hero.json','clip.tsv']:
        need(digest(out/name)==digest(out/'topology'/name),'different results '+name)
    for name in ['e550','']:
        need(digest(out/name/'counter.tsv')==digest(out/'opponent'/name/'counter.tsv'),'rival trace mismatch')
    for tag in ('anchor','counter','vows','steps','plume','guard','face','trajectory','probe','upper','verify','independent','training','controls','throw','cross','ninth','chords','opponent/parent','opponent/candidate','topology/hero','topology/clip'):
        need('[serial] exit=0' in (out/(tag+'.txt')).read_text('utf8',errors='replace'),'queue status '+tag)
    external=out.parent/'v3-external'
    boundary=out.parent/'v3-boundary'
    for folder in [external,boundary]:
        need(digest(folder/'manifest.json')==FINAL and scan(folder/'stage')==table,'separate copy drift')
    ext=(external/'external.txt').read_text('utf8',errors='replace')
    need('REGRESSION 385 PASS' in ext and 'EXTRA_DONE|cases=26 failures=0' in ext,'external')
    need('BOUNDARY samples=6 errors=0 above_400mm=6' in (boundary/'boundary.log').read_text('utf8'),'document actual release issue')
    for name in ['boundary.log','boundary.txt']:store(boundary/name,name)
    store(HERE/'boundary.gd','boundary.gd')
    for f in external.iterdir():
        if f.is_file() and (f.name.startswith('ext-') or f.name=='external.txt'):store(f,f.name)
    contacts=collections.Counter(r['kind'] for r in probes.rows(out,'contacts'))
    info=dict(source=FINAL,imported_listing=FINAL_LIST,tree=fingerprint(table),raw_frames=digest(out/'frames.jsonl'),
              raw_bytes=(out/'frames.jsonl').stat().st_size,baseline=run.OLD,manual=run.GOLD,contacts=contacts,
              engine=ENGINE,first_run_failures=[x[0] for x in failures],retry_identical=['hero.json','clip.tsv'],
              boundary_result='FAIL 6/6 above 400 mm on 3 real-input conditions in both directions')
    write('proof.json',(json.dumps(info,indent=2)+'\n').encode())
    for folder in ['','e550','opponent','opponent/e550','topology','.runs/verification','paced']:
        for f in (out/folder).iterdir():
            if not f.is_file() or f.name=='frames.jsonl' or f.suffix not in {'.tsv','.json','.log','.gd','.txt','.patch','.csv','.jsonl'}:continue
            if folder=='paced' and f.suffix!='.patch':continue
            if folder=='topology' and f.name in ['vows.tsv','plume.tsv','steps.tsv','upper.tsv','counter.gd']:continue
            if folder.startswith('opponent') and f.name=='counter.tsv':continue
            if not folder and (f.name.startswith('ext-') or f.name in ['external.txt','failures.json']):key='initial/external/'+f.name
            elif not folder and f.stem in ['clip','hero']:key='initial/'+f.name
            elif folder=='.runs/verification':key=f.name
            else:key=(Path(folder)/f.name).as_posix()
            store(f,key)
    for name in ['gate.py','elbow.py','vows.gd','steps.gd','plume.gd','face.gd','check_external.py']:
        store(probes.pinned(probes.E,name),name)
    for name in ['upper.gd','analyze.py','probe.gd.inc','run.py','import_guard.py']:store(QA/name,'tools/'+name)
    for f in HERE.iterdir():
        if f.is_file() and f.suffix in ['.py','.inc']:store(f,'tools/retake03/'+f.name)
    print('EVIDENCE',info)
    if (ev/'README.md').is_file():
        hashes={p.relative_to(ev).as_posix():digest(p) for p in ev.rglob('*') if p.is_file() and p.name!='evidence.sha256'}
        write('evidence.sha256',listing(hashes))
        print('SEALED',len(hashes),digest(ev/'evidence.sha256'))
if __name__=='__main__':main()
