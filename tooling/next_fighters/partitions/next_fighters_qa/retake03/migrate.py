"""Recheck ONLY the two originally affected topology tests. Retain all initial evidence."""
import sys,os,shutil,json
from pathlib import Path
import cache,probes,run
from cache import need,digest,listing,scan,FINAL_LIST,ENGINE
from hashlib import sha256
def main():
    repo,out=map(lambda x:Path(x).resolve(strict=True),sys.argv[1:3])
    need(out.is_relative_to(cache.QA.parent/'.runs/nextqa'),'private output')
    before=json.loads((out/'failures.json').read_bytes())
    need({'hero','clip'}<={x[0] for x in before},'missing first failures')
    stage=out/'stage'
    need(sha256(listing(scan(stage))).hexdigest()==FINAL_LIST,'sealed game')
    exe=out/'engine'/'Godot_v4.8-stable_win64.exe'
    need(digest(exe)==ENGINE,'engine')
    root=out/'topology'
    root.mkdir(exist_ok=False)
    probes.generate(root,stage)
    need((root/'clip.gd').read_bytes()==(out/'clip.gd').read_bytes().replace(b'count!=86238',b'count!=87333'),'not an index-only migration')
    need((root/'hero.gd').read_bytes()==(out/'hero.gd').read_bytes(),'hero inputs')
    for file in ['vows.tsv','steps.tsv','plume.tsv','upper.tsv']:
        shutil.copyfile(out/file,root/file)
    run.work=root
    run.env=dict(os.environ,OMP_NUM_THREADS='1',PYTHONUTF8='1')
    for k in ('APPDATA','LOCALAPPDATA','TEMP','TMP','TMPDIR','XDG_CONFIG_HOME','XDG_DATA_HOME','XDG_CACHE_HOME'):
        d=root/k
        d.mkdir()
        run.env[k]=str(d)
    for name,arg,marker in [('clip',root/'clip.tsv','CLIP samples=22 capture_errors=0'),('hero','guard,echo','BATCH_OK guard,echo')]:
        log=root/(name+'.log')
        run.execute(name,[sys.executable,'-B','-X','utf8',repo/'.runs/next_fighters/tools/run_serial.py','--',exe,'--headless','--audio-driver','Dummy','--max-fps','60','--single-threaded-scene','--path',stage,'--log-file',log,'--quit-after','1200','--script',root/(name+'.gd'),'--',arg])
        text=log.read_text(encoding='utf8')
        need(marker in text and not any(s in text for s in ('ERROR:','WARNING:','FAIL ')),name)
    probes.hero_gate(root)
    probes.compare_vertices(root)
    for name in ['clip.tsv','hero.json']:need(digest(out/name)==digest(root/name),'capture drift '+name)
    run.execute('gate',[sys.executable,'-B','-X','utf8',probes.E/'gate.py',root],['VIOLATIONS 0'])
    need(sha256(listing(scan(stage))).hexdigest()==FINAL_LIST,'drift')
    print('TOPOLOGY source=86238/72560 imported=87333/74916 triangles=104474/122000 outputs byte-identical')
if __name__=='__main__':main()
