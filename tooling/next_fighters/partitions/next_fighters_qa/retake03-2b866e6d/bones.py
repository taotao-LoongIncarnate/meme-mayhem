"""A single headless queue ticket. Reproduce hero_frames, save full 2x45 bones for both real start seats."""
import os,sys,shutil
from pathlib import Path
import cache,run
from cache import HERE,QA,need,digest,scan,listing,FINAL_LIST,ENGINE,hashlib
def main():
    repo,work,output=map(lambda s:Path(s).resolve(),sys.argv[1:4])
    need(work.is_relative_to(QA.parent/'.runs/nextqa') and output.is_relative_to(QA/'evidence/retake03-2b866e6d'),'private paths')
    need(digest(work/'hero.gd')=='de20319ac301692410df298d939b461e03937622770135a76dffa474d3de03dd','hero recipe')
    need(digest(HERE/'freeze_record.gd')=='b65a47655e4746ed333d63c1b36e14e30657308b166600ce32e421cbcceee01e','schema')
    stage=work/'stage'
    need(hashlib.sha256(listing(scan(stage))).hexdigest()==FINAL_LIST,'frozen')
    exe=work/'engine'/'Godot_v4.8-stable_win64.exe'
    need(digest(exe)==ENGINE,'engine')
    output.mkdir(exist_ok=False)
    run.work=output
    run.env=dict(os.environ,OMP_NUM_THREADS='1',PYTHONUTF8='1')
    for k in ('APPDATA','LOCALAPPDATA','TEMP','TMP','TMPDIR','XDG_CONFIG_HOME','XDG_DATA_HOME','XDG_CACHE_HOME'):
        d=work/'bones-settings'/output.name/k
        d.mkdir(parents=True)
        run.env[k]=str(d)
    s=(work/'hero.gd').read_text(encoding='utf8')
    s=s[:s.index('func shot(')]+s[s.index('func battle_input('):s.index('func play_match(')]
    s=run.replace(s,'var commands := [a,b]','var commands := [a,b] if seat_oath==0 else [flip(b),flip(a)]')
    fmt=(HERE/'freeze_record.gd').read_text(encoding='utf8')
    s+=fmt[fmt.index('static func mat'):fmt.index('static func save')]+(HERE/'capture.inc').read_text(encoding='utf8')
    script=output/'capture.gd'
    script.write_bytes(s.encode())
    log=output/'capture.log'
    run.execute('capture',[sys.executable,'-B','-X','utf8',repo/'.runs/next_fighters/tools/run_serial.py','--',exe,
                '--headless','--audio-driver','Dummy','--max-fps','60','--single-threaded-scene','--path',stage,
                '--log-file',log,'--quit-after','120','--script',script,'--',output])
    logs=log.read_text(encoding='utf8')
    need('BONES_OK 20' in logs and not any(x in logs for x in ['ERROR:','WARNING:','SCRIPT ERROR']),'capture')
    need(hashlib.sha256(listing(scan(stage))).hexdigest()==FINAL_LIST,'stage drift')
    print("BONES_OK 20")
if __name__=='__main__':main()
