"""Complete only the missing motion samples, using the 193-item copy. No import or editor."""
from pathlib import Path
import json,os,sys
HERE=Path(__file__).resolve().parent
QA=HERE.parent
T=QA/'retake04'
sys.path.insert(0,str(T))
import cache, run
from cache import need,scan,listing,digest,hashlib
def build():
    start=(T/'ranges.gd').read_text('utf8')
    start=start[:start.index('func snapshot()')]
    rec=(QA/'rebound/prepare.py').read_text('utf8')
    sys.path.insert(0,str(QA/'rebound'))
    import prepare
    base=prepare.extend(cache.prior('probe.gd').read_text('utf8'))
    block=base[base.index('static func rb_mat('):base.index('# Read-only callback')]
    inc=(T/'survey.inc').read_text('utf8')
    # Main already recorded 157 and 236; request concerns post-throw, cancels, new distance boundaries only.
    inc=inc[:inc.index('func survey_clock')]+inc[inc.index('func survey_bout'):]
    inc=run.replace(inc,'\t\tsurvey_hero(seat)\n\t\tawait process_frame\n','')
    return start+'\n'+block+'\n'+inc+'''
func _initialize():call_deferred("collect_missing")
func collect_missing():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(2)
		return
	paused=true
	await survey()
	check(written==398,"capture coverage")
	quit(int(problems>0))
'''
def main():
    repo,wd=map(lambda x:Path(x).resolve(strict=True),sys.argv[1:3])
    need(wd.is_relative_to(QA.parent/'.runs/nextqa'),'private')
    exe=wd/'engine/Godot_v4.8-stable_win64.exe'
    project=wd/'stage'
    def verify():
        need(digest(exe)==cache.ENGINE and digest(wd/'manifest.json')==cache.FINAL and hashlib.sha256(listing(scan(project))).hexdigest()==cache.FINAL_LIST,'project drift')
    verify()
    root=wd/(sys.argv[3] if len(sys.argv)>3 else 'supplement')
    need(root.parent==wd and not root.exists(),'fresh output only')
    root.mkdir()
    f=root/'survey.gd'
    f.write_bytes(build().encode())
    run.env=dict(os.environ,OMP_NUM_THREADS='1',PYTHONUTF8='1')
    for name in ('APPDATA','LOCALAPPDATA','TEMP','TMP','TMPDIR','XDG_CONFIG_HOME','XDG_DATA_HOME','XDG_CACHE_HOME'):
        loc=wd/'isolated'/root.name/name
        loc.mkdir(parents=True)
        run.env[name]=str(loc)
    run.work=root
    run.execute('survey',[sys.executable,'-B','-X','utf8',repo/'.runs/next_fighters/tools/run_serial.py','--',exe,'--headless','--audio-driver','Dummy','--max-fps','60','--single-threaded-scene','--path',project,'--log-file',root/'survey.log','--quit-after','900','--script',f,'--',root])
    text=(root/'survey.log').read_text('utf8')
    need('SURVEY poses=398 capture_errors=0' in text and not any(x in text for x in ['ERROR:','WARNING:','SCRIPT ERROR','FAIL ']),'capture log')
    verify()
    print(text.splitlines()[-1])
if __name__=='__main__':main()
