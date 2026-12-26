"""Headless pause regression and focused legacy checks on disposable source copies."""
from pathlib import Path
import argparse, os, re, shutil, subprocess
from verify_preview import HERE, AFTER, FLAGS, check, fingerprint, run
from pace_inputs import make

FOCUS="cf7056f9ffea2ba5373239de0804ee43a0e7285fc0aaf1349a1f63e7579ffedb"
RED={"minimal":2,"race":4,"cross_page":15}
PACED=("probe","transitions","edges","lessons","boundaries","reconnect")

def sample(engine,out,folder,tag,script,expected=0):
    sandbox=out/tag
    sandbox.mkdir()
    log=out/(tag+".log")
    p=subprocess.run([str(engine),*FLAGS,"--path",str(folder),"--log-file",str(log),
                      "--quit-after","120","--script",str(script),"--",str(sandbox)],
            cwd=out,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding="utf8",errors="replace",
            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),timeout=240)
    result=log.read_text(encoding="utf8")
    marker=script.stem.upper()
    marker+={"boundaries":" cases=50","held":" cases=21"}.get(script.stem,"")
    marker+=" failures="+str(expected)
    check(p.returncode==(10 if expected else 0) and marker in result.splitlines()
          and len(re.findall(r"^REGRESSION ",result,re.M))==expected
          and not re.search(r"ERROR:|WARNING:|ABORT|FAIL ",result+p.stdout),f"Unexpected result, see {log}")
    print(tag,marker,flush=True)
    return result.splitlines()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--editor",type=Path,required=True)
    ap.add_argument("--game",type=Path,default=HERE.parent/"game")
    ap.add_argument("--out",type=Path,required=True)
    args=ap.parse_args()
    game=args.game.resolve(strict=True)
    editor=args.editor.resolve(strict=True)
    out=args.out.resolve()
    check(not out.is_relative_to(game),"Use a new output directory outside the source")
    check(not editor.stem.endswith("_console"),"Pass the standard non-console Godot executable")
    check(fingerprint(game)==AFTER,"Unexpected candidate")
    out.mkdir(parents=True,exist_ok=False)
    engine=out/editor.name
    shutil.copyfile(editor,engine)
    (out/"_sc_").touch()
    os.environ.update(TMP=str(out),TEMP=str(out),APPDATA=str(out),LOCALAPPDATA=str(out))
    patch=make(out/"paced")
    (out/"timing.patch").write_bytes(patch.encode())
    check(patch.encode()==(HERE.parent/"samples-timing.patch").read_bytes(),"Timing patch mismatch")
    traces=[]
    lessons=[]
    for phase,ref in (("before",FOCUS),("after",AFTER)):
        folder=out/phase/"game"
        shutil.copytree(game,folder,ignore=shutil.ignore_patterns(".godot"))
        old=HERE/"old"
        if phase=="before":
            for p in old.rglob("*.txt"):
                shutil.copyfile(p,folder/p.relative_to(old).with_suffix(""))
        check(fingerprint(folder)==ref,"Unexpected source before import")
        print(phase,ref,flush=True)
        run(engine,out,phase+"-import",folder,["--import"])
        for test,expected in RED.items():
            sample(engine,out,folder,phase+"-"+test,HERE/"qa"/(test+".gd"),expected if phase=="before" else 0)
        if phase=="after":
            sample(engine,out,folder,phase+"-held",HERE/"qa/held.gd")
        for test in PACED:
            lines=sample(engine,out,folder,phase+"-"+test,out/"paced"/(test+".gd"))
            if test=="lessons":
                records=[x for x in lines if x.startswith("EVIDENCE ")]
                check(len(records)==24,"Expected all lesson samples")
                lessons.append(records)
        result=run(engine,out,phase+"-mirror",folder,["--quit-after","120","--script",str(HERE/"focus/mirror.gd")])
        summary=[line for line in result.splitlines() if line.startswith("MIRROR ")]
        check(len(summary)==1 and summary[0].startswith("MIRROR credits=2 "),result)
        print(phase,summary[0],flush=True)
        traces.append(summary[0].split(" trace=")[1])
        check(fingerprint(folder)==ref,"Imported files changed")
    check(lessons[0]==lessons[1],"Lesson event, contact frame or damage changed")
    check(traces[0]==traces[1],"Ninth timings or combat trace changed")
    check(fingerprint(game)==AFTER,"Input source changed")
    print("PASS PAUSE unchanged=true mirrored=true lessons=24 cpu_only=true")

if __name__=="__main__":
    main()
