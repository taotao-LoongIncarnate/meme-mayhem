"""Supplement to launch.py. Same 2400-step proofs, separate actor and rival head projections."""
from pathlib import Path
import sys,os,shutil,csv,json
import cache,run,probes
from cache import need,digest,scan,ENGINE,FINAL,PIN,MOTION,STABLE,LISTING,FINAL_LIST,listing
from run import replace
from hashlib import sha256
def main():
    repo,out=map(lambda x:Path(x).resolve(strict=True),sys.argv[1:3])
    need(out.is_relative_to(cache.QA.parent/'.runs/nextqa'),'private output')
    exe=out/'engine'/('Godot_v4.8-stable_win64.exe')
    need(digest(exe)==ENGINE,'engine')
    cmd=[sys.executable,'-B','-X','utf8',repo/'.runs/next_fighters/tools/run_serial.py','--',exe,'--headless','--audio-driver','Dummy','--max-fps','60','--single-threaded-scene']
    target=out/'opponent'
    target.mkdir(exist_ok=False)
    run.work=target
    run.env=dict(os.environ,OMP_NUM_THREADS='1',PYTHONUTF8='1')
    for k in ('APPDATA','LOCALAPPDATA','TEMP','TMP','TMPDIR','XDG_CONFIG_HOME','XDG_DATA_HOME','XDG_CACHE_HOME'):
        d=target/k
        d.mkdir()
        run.env[k]=str(d)
    script=target/'opponent.gd'
    m=(out/'counter.gd').read_text(encoding='utf8')
    m=replace(m,'if body.role=="oath" and step>=1086','if step>=1086')
    m=replace(m,'for tag in ["glove","eyes","head","jaw"]:','for tag in (["glove"] if body.role=="oath" else ["eyes","head","jaw"]):')
    script.write_bytes(m.encode())
    for name,ref in [('parent',True),('candidate',False)]:
        folder=out/'e550' if ref else out
        project=folder/'stage'
        expected=LISTING if ref else FINAL_LIST
        need(sha256(listing(scan(project))).hexdigest()==expected,'sealed game')
        root=target/'e550' if ref else target
        if ref:root.mkdir()
        log=root/'opponent.log'
        run.execute(name,cmd+['--path',project,'--log-file',log,'--quit-after','1200','--script',script,'--',root/'counter.tsv'])
        lines=log.read_text(encoding='utf8')
        need('REPLAY steps=2400 checks=508 failures=0' in lines and not any(s in lines for s in ('ERROR:','WARNING:','FAIL ')),name)
        need(digest(root/'counter.tsv')==digest(folder/'counter.tsv'),'skeletal drift')
        need(sha256(listing(scan(project))).hexdigest()==expected,'changed project')
        probes.counter_gate(root,reference=ref)
    print('OPPONENT pass')
if __name__=='__main__':main()
