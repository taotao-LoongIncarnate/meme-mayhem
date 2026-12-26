"""Godot 4.8, CPU only. Read an RC source tree, instrument disposable copies."""
from pathlib import Path
import argparse, csv, hashlib, json, os, re, shutil, subprocess

HERE=Path(__file__).resolve().parent
BEFORE="c29c9302bc0dc3a8732a49d77617d09b1ee1dacbcadb89b0255b1fe2b27bf64b"
AFTER="f0d3fa29ca93f572fe39089c9a449bd8fd3cb5986517225e4a942af617828b30"
TRACE="9012a47cc7837712b434072cbdbc225af57586dd30c3642aab99b99245ccb191"
FLAGS=["--headless","--audio-driver","Dummy","--single-threaded-scene","--max-fps","60"]
def check(value,message):
    if not value:
        raise RuntimeError(message)

def fingerprint(root):
    hashes={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file() and ".godot" not in p.relative_to(root).parts}
    return hashlib.sha256(json.dumps(hashes,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def instrument(target):
    main=(target/"main.gd").read_text(encoding="utf8")
    body=(target/"visual/body.gd").read_text(encoding="utf8")
    assert main.count('await RenderingServer.frame_post_draw')==1
    assert main.count('get_texture().get_image()')==1
    main=main.replace('extends Node3D\n','''extends Node3D
signal audit_drawn
var reads := []
var requests := []
var reset_count := 0
''',1)
    main=main.replace('func _reset(play: bool):','func _reset(play: bool):\n\treset_count += 1')
    main=main.replace('shot_list.append(label)','shot_list.append(label)\n\trequests.append([label,elapsed,mode,guide_page])')
    main=main.replace('await RenderingServer.frame_post_draw','await audit_drawn')
    main=main.replace('var err := get_viewport().get_texture().get_image().save_png(captures.path_join(label+".png"))','reads.append([label,elapsed,mode,guide_page])\n\tvar err := 0')
    main=main.replace('if label == "result": get_tree().quit()','if label == "result": pass')
    assert 'get_image()' not in main
    body=body.replace('extends Node3D\n','''extends Node3D
static var writes:=0
static var colors:=0
static var built:=0
''',1)
    body=body.replace('func setup(id: String):','func setup(id: String):\n\tbuilt+=1')
    body=body.replace('\tbatches[kind].set_instance_transform','\twrites+=1\n\tbatches[kind].set_instance_transform')
    body=body.replace('if first: batches[kind].set_instance_color','if first: colors+=1\n\tif first: batches[kind].set_instance_color')
    body=body.replace('if not first and signal_dirty: batches[STRIP].set_instance_color','if not first and signal_dirty: colors+=1\n\tif not first and signal_dirty: batches[STRIP].set_instance_color')
    assert 'writes+=1' in body and body.count('static var writes')==1
    (target/'main.gd').write_text(main,encoding='utf8',newline='\n')
    (target/'visual/body.gd').write_text(body,encoding='utf8',newline='\n')
    
    check("save_png(" not in main and "get_image(" not in main and "await audit_drawn" in main,"Unsafe probe setup")

def run(engine,work,tag,game,extra):
    log=work/(tag+".log")
    p=subprocess.run([str(engine),*FLAGS,"--path",str(game),"--log-file",str(log),*extra],
            cwd=work,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding="utf8",errors="replace",
            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),timeout=240)
    result=log.read_text(encoding="utf8") if log.exists() else ""
    check(result and p.returncode==0 and not re.search(r"ERROR:|WARNING:|FAIL ",result+p.stdout),
          f"{tag} failed, see {log}\n"+p.stdout[-1200:])
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--editor",type=Path,required=True,help="Standard non-console Godot 4.8 executable")
    ap.add_argument("--game",type=Path,default=HERE.parent/"game")
    ap.add_argument("--out",type=Path,required=True,help="New output directory outside the source tree")
    args=ap.parse_args()
    game=args.game.resolve(strict=True)
    out=args.out.resolve()
    editor=args.editor.resolve(strict=True)
    check(not out.is_relative_to(game),"Output inside source")
    check(not editor.stem.endswith("_console"),"Specify the non-console executable to copy into isolation")
    check(fingerprint(game)==AFTER,"Unexpected source bytes")
    out.mkdir(parents=True,exist_ok=False)
    engine=out/editor.name
    shutil.copyfile(editor,engine)
    (out/"_sc_").touch()
    os.environ.update(TMP=str(out),TEMP=str(out))
    matches=[]
    for variant in ("before","after"):
        after=variant=="after"
        folder=out/variant/"game"
        shutil.copytree(game,folder,ignore=shutil.ignore_patterns(".godot"))
        if not after:
            old=HERE/"old"
            for p in old.rglob("*.txt"):
                shutil.copyfile(p,folder/p.relative_to(old).with_suffix(""))
            check(fingerprint(folder)=="cf7056f9ffea2ba5373239de0804ee43a0e7285fc0aaf1349a1f63e7579ffedb","Reference does not match rc-focus")
            old=HERE/"night"
            for p in old.rglob("*.txt"):
                shutil.copyfile(p,folder/p.relative_to(old).with_suffix(""))
            check(fingerprint(folder)=="9a0c9e3d9592ae08407a31cd12d6f6b1aef10f70ca4bc7b1895292b2ba0ebf78","Reference does not match rc-night")
            shutil.copyfile(HERE/"main.c29c9302.gd.txt",folder/"main.gd")
        version=fingerprint(folder)
        check(version==(AFTER if after else BEFORE),"Reference differs")
        print(variant,version,flush=True)
        instrument(folder)
        run(engine,out,variant+"-import",folder,["--import"])
        for test in ("matrix","match"):
            tag=variant+"-"+test
            script=HERE/("matrix.gd" if test=="matrix" else "probe.gd")
            table=out/(tag+".csv")
            result=run(engine,out,tag,folder,["--quit-after","1500","--script",str(script),"--",test,str(table)])
            record=[line for line in result.splitlines() if line.startswith(("SUMMARY ","MATRIX "))]
            check(len(record)==1 and "ok=true" in record[0],tag)
            print(record[0],flush=True)
            fields=dict(re.findall(r"(\w+)=([^ ]+)",record[0]))
            with table.open(encoding="utf8",newline="") as file:
                data=list(csv.DictReader(file))
            if test=="matrix":
                check(len(data)==36 and sum(int(i["reads"]) for i in data)==144,"matrix coverage")
                actual=(sum(int(x["wrong"]) for x in data),sum(int(x["wrong"])>0 for x in data),
                        max(int(x["max_per_draw"]) for x in data),sum(int(x["max_per_draw"])>1 for x in data))
                check(actual==((0,0,1,0) if after else (80,34,3,32)),f"unexpected schedule findings {actual}")
            else:
                check(len(data)==4828 and fields["trace"]==TRACE and fields["hits"]=="30","incomplete match")
                check([int(r["t"]) for r in data if r["shots"]]==[6,16,18,20,154,256,398,466,589,690,722,762,840,1010,4785,4828],"labels")
                values=tuple(int(data[649][key]) for key in ("t","built","writes","colors","nodes"))
                check(values==((650,2,504,252,56) if after else (650,4,756,504,70)),f"transition {values}")
                print("transition t,builds,transforms,colors,nodes",values,flush=True)
                matches.append(data)
    for a,b in zip(*matches):
        for key in a:
            if key in ("us_logic","us_pose") or (a["t"]=="650" and key in ("built","writes","colors","nodes")):
                continue
            check(a[key]==b[key],f"unexpected change t={a['t']} {key}")
    check(fingerprint(game)==AFTER,"Source changed")
    print("PASS PREVIEW matrix=36x2 match=4828x2 unchanged=true cpu_only=true")

if __name__=="__main__":
    main()
