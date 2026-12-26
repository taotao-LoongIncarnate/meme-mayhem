"""Insert real scene steps in legacy scripted menu sequences on temporary copies only."""
from pathlib import Path
import argparse, difflib, shutil

ROOT=Path(__file__).resolve().parent
# Keys are the original one-based line numbers after which we step once.
SAMPLES={
    "probe.gd":[87,88],
    "transitions.gd":[39,41,87,141,146,147,152,172,174,175,182,206,218,227,228,237,238,244],
    "edges.gd":[25,27,28,30,104,125],
    "lessons.gd":[63],
    "boundaries.gd":[140,141,172,222,241,242,250,260,261],
    "reconnect.gd":[34,35,44,47],
}
EXTERNAL={
    "probe.gd":[381,385,390,417,420,801,807,813,834,836],
    "night/input.gd":[251,257,260,261,270,271,383,385,390,392,407,409,414],
    "night/menus.gd":[85,93,100,112,121,126,128,129,132,134,208,211,213,214,217,231,257,259,357,359,421],
    "night/recheck.gd":[128,167,168,198,201,203],
}

def retime(source,steps,cmd="frames(1)"):
    data=source.read_text(encoding="utf8").splitlines(keepends=True)
    for n in sorted(steps,reverse=True):
        line=data[n-1]
        assert line.strip() and line.startswith("\t"),(source,n)
        indent=line[:len(line)-len(line.lstrip())]
        data.insert(n,indent+cmd+"\n")
    return "".join(data)

def make(folder,external=None):
    folder.mkdir(parents=True,exist_ok=False)
    patch=""
    for name,steps in (EXTERNAL if external else SAMPLES).items():
        src=(external/name if external else ROOT/("focus" if name in ("reconnect.gd","boundaries.gd") else "qa")/name)
        out=folder/name
        out.parent.mkdir(parents=True,exist_ok=True)
        cmd={"probe.gd":"main._physics_process(1.0/60)","night/recheck.gd":"step(1)"}.get(name,"frames(1)") if external else "frames(1)"
        data=retime(src,steps,cmd)
        if external and name=="night/menus.gd":
            # Two new playing ticks between three separate pause/resume cycles.
            # Check them independently before measuring the original final two ticks.
            anchor='\tcheck("unplug_stays_paused",h.mode=="pause" and not h.settings_open)\n'
            assert data.count(anchor)==1
            data=data.replace(anchor,anchor+"\tassert(h.duel.remaining==t-2)\n\tt=h.duel.remaining\n")
        patch+="".join(difflib.unified_diff(src.read_text(encoding="utf8").splitlines(True),data.splitlines(True),"a/"+name,"b/"+name))
        out.write_bytes(data.encode())
    if external:
        for item in ["verify.py","night/candidate.py"]:
            shutil.copyfile(external/item,folder/item)
    return patch

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--qa",type=Path,help="tooling/combat_qa from the repository")
    args=ap.parse_args()
    patch=make(args.out,args.qa)
    (args.out/"timing.patch").write_bytes(patch.encode())
    expected=ROOT.parent/("qa-timing.patch" if args.qa else "samples-timing.patch")
    if expected.read_bytes()!=patch.encode():
        raise RuntimeError("Fixture lines changed. Check the source version before using the timing patch.")
