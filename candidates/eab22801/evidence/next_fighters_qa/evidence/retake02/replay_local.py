"""Replay the immutable retake02 collection. Takes repo, game, godot, fresh output."""
from pathlib import Path
import sys,os,subprocess
here=Path(__file__).resolve().parent
qa=here.parents[1]
sys.path.insert(0,str(qa))
from run import need,fingerprint,manifest,digest
from check_external import pin
repo,game,engine,dest=map(lambda x:Path(x).resolve(),sys.argv[1:])
need(not dest.is_relative_to(repo) and not dest.is_relative_to(game.parent) and not dest.is_relative_to(here),"use separate output")
need(fingerprint(manifest(game))==pin==digest(game.parent/"manifest.json"),"retake02 source only")
dest.mkdir(exist_ok=False,parents=True)
py=[sys.executable,"-B","-X","utf8"]
queue=repo/".runs/next_fighters/tools/run_serial.py"
subprocess.run(py+[qa/"support/tools/verify_candidate.py","--source",game,"--sha",pin,"--base",repo/"candidates/f0d3fa29/game"],check=True)
flags=["--repo",repo,"--game",game,"--sha",pin,"--mode","final","--godot",engine]
rc=subprocess.call(py+[qa/"run.py",*flags,"--suite","regression","--out",dest/"reg"])
# Document the historical check that cannot run on a Skeleton3D. Fail closed on any other issue.
log=(dest/"reg/external.txt").read_text(encoding="utf8")
need(rc!=0 and log.count("SCRIPT ERROR:")==1 and "key 'batches'" in log and "QA_DONE|cases=251 failures=0" in log and "RuntimeError: base failed" in log and "FAIL|" not in log,"review historical incompatibility")
subprocess.run(py+[here/"check_external.py",*flags,"--suite","external","--out",dest/"updated"],check=True)
v=dest/"visual"
subprocess.run(py+[qa/"run.py",*flags,"--suite","visual","--out",v],check=True)
exe,=(v/"engine").glob("*.exe")
need((exe.parent/"_sc_").is_file(),"isolated data")
env=dict(os.environ,TEMP=str(v),TMP=str(v),TMPDIR=str(v),OMP_NUM_THREADS="1")
for test,markers in {
    "guard_impact":["GUARD_IMPACT cases=12 checks=328 failures=0"],
    "night_trajectory":["TRAJECTORY ","REPLAY steps=2400 ","CONTACTS pairs=","errors 0"],
    "plume":["PLUME trials=16 "],
    "steps":["STEPS trials=8 "],
    "face":["GUARD_IMPACT cases=12 checks=336 failures=0"],
    "vows":["VOWS trials=8 frames=88 failures=0"],
    "clip":["CLIP samples=22 capture_errors=0"]
}.items():
    path=v/(test+".log")
    local=test in ("plume","steps","face","vows","clip")
    args=[here/(test+".gd"),"--",v/(test+".tsv")] if local else ["res://tests/"+test+".gd"]
    subprocess.run(py+[queue,"--",exe,"--headless","--audio-driver","Dummy","--max-fps","60","--single-threaded-scene","--path",v/"stage","--log-file",path,"--script",*args],env=env,cwd=v,check=True)
    log=path.read_text(encoding="utf8")
    need(all(m in log for m in markers) and not any(m in log for m in ["ERROR:","WARNING:","FAIL "]),test+" failed")
    if test=="face":need(log.count("FACE157 ")==8,"face coverage")
subprocess.run(py+[here/"elbow.py",v/"frames.jsonl",v/"elbow.tsv"],check=True)
subprocess.run(py+[here/"collect_local.py",game,repo,dest,dest/"proof"],check=True)
print("COMPLETE retake02 data capture",pin,flush=True)
sys.exit(subprocess.call(py+[here/"gate.py",dest/"proof"]))
