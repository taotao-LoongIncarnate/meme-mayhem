"""No project jobs. Isolated test of the live Windows admission policy and handles."""
import os, sys, tempfile, time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_serial as q

def test():
    root=q.ROOT
    root.mkdir()
    godot=["Godot_v4.8-stable_win64.exe","--headless","--audio-driver","Dummy"]
    assert q.profile(godot)==("headless",0,1792,1536)
    assert q.profile(godot+["--import"])[2:]==(2304,2048)
    assert q.profile(["blender.exe","-b","-P","art/playable/echo/echo.py"])==("fighter",0,2816,2560)
    assert q.profile(["blender.exe","-b","-P","sculpt.py"])==("blender",2,3584,3072)
    assert q.profile(["qemu-system-x86_64.exe","-m","size=3G"])[2:]==(5120,4864)
    assert q.profile(["python.exe","preview.py"])[2:]==(4096,3584)
    py=["python.exe","-B","-I","-X","utf8"]
    assert q.profile(py+[str(q.GLB),"probe.glb"])[0]=="readback"
    assert q.profile(py+[str(q.GLB),"a.glb","b.glb"])[0]=="other"
    assert q.profile(py+["-c","x",str(q.FACE),"source"])[0]=="other"
    assert q.profile(py+["-m","trial",str(q.TRIAL),"setup"])[0]=="other"
    assert q.profile(py+[str(root/"inspect_faces.py"),"source"])[0]=="other"
    assert q.profile(py+[str(q.FACE),"source"])[0]==("readback" if q.reviewed(q.FACE) else "other")
    assert q.profile(py+[str(q.FACE),"01"])[0]==("geometry" if q.reviewed(q.FACE) else "other")
    assert q.profile(py+[str(q.FACE)]+["01"]*6)[0]==("geobatch" if q.reviewed(q.FACE) else "other")
    assert q.profile(py+[str(q.FACE)]+["01"]*7)[0]=="other"
    assert q.profile(py+[str(q.TRIAL),"echo","trim"])[0]==("geobatch" if q.reviewed(q.TRIAL) and q.reviewed(q.REVIEW) else "other")
    with patch.object(q,'reviewed',return_value=False):
        assert q.profile(py+[str(q.TRIAL),"echo","trim"])[0]=="other"
    print("PASS bounded CPU reviews, changed code fallback and indirect shell rejection")
    contact=py+[str(q.CONTACT)]
    lighting=py+[str(q.LIGHT)]
    diag=py+[str(q.DIAG14)]
    for args in (contact+["after","v1"],contact+["../after"],lighting+[str(q.GAME02.parent)],
                 lighting+[str(q.GAME02),"extra"],diag+["extra"],py+[str(q.DIAG14.parent/"first/diagnose.py")]):
        assert q.profile(args)[0]=="other",args
    with patch.object(q,"pinned_input",return_value=False):
        for args in (contact+["after"],lighting+[str(q.GAME02)],diag):
            assert q.profile(args)[0]=="other"
    with patch.object(q,"reviewed",return_value=True),patch.object(q,"pinned_input",return_value=True):
        assert q.profile(contact+["after"])[2:]==(2560,2304)
        assert q.profile(diag)[2:]==(2560,2304)
        if (q.LIGHT.parent.parent/'evidence/pose.json').is_file():
            assert q.profile(lighting+[str(q.GAME02)])[2:]==(2304,2048)
    assert q.profile(py+['stream.py'])[2:]==(4096,3584)
    print("PASS scoped contact, lighting, static pair checks and mismatched inputs")
    for args in (["Godot.exe","--","--headless"],["blender.exe","--","-b"]):
        try:q.profile(args)
        except ValueError:pass
        else:raise AssertionError("unsafe engine")
    for gate in q.LIMITS.values():
        r,c=gate
        assert q.fits(gate,gate) and not q.fits((r-1,c),gate) and not q.fits((r,c-1),gate)
    with patch.dict(os.environ,{"NEXT_FIGHTERS_PEAK_MIB":"2048"}):
        assert q.profile(godot)[2:]==(3840,3584)
    print("PASS profiles, RAM and commit edges, high-water floors")
    def ticket(age,pid,kind,priority):
        a,b=q.LIMITS[kind]
        path=root/f"{time.time_ns()-age*10**9:020d}-{pid:08d}-{kind}-{priority}-{a}-{b}.v2"
        path.touch()
        return path
    # All synthetic tickets are confined to a fresh temporary directory.
    old=ticket(300,1,"blender",2)
    recent=ticket(60,2,"blender",2)
    fighter=ticket(30,3,"fighter",0)
    small=ticket(20,4,"headless",0)
    def order(mem):
        return [row[2] for row in q.tickets(mem) if not row[0][0]]
    assert order((6000,5000))==[1,3,4,2]
    assert order((3163,2135))==[4]
    assert order((3163,2600))==[3,4]
    assert order((1600,1500))==[]
    for p in [old,recent,fighter,small]:p.unlink()
    print("PASS priority, FIFO, aging, skip memory-blocked head")
    legacy=q.claim(root/"00000000000000000001-00000001.job")
    def fake_launch(args,handles):
        assert q.claim(root/"active.lock") is None and len(handles)==4 and (root/f"{os.getpid()}.running").exists()
        return 37
    with patch.object(sys,"argv",["run_serial.py","--",*godot]),patch.object(q,"launch",side_effect=fake_launch) as child:
        slot=q.claim(root/"active.lock")
        with patch.object(q,"memory",return_value=(3163,2135)):
            assert q.main()==125 and not child.called
            q.K.CloseHandle(slot)
            assert q.main()==37 and child.call_count==1
        with patch.object(q,"memory",side_effect=[(3163,2135),(3163,1200)]):
            assert q.main()==125 and child.call_count==1
        q.K.CloseHandle(legacy)
    assert not list(root.iterdir())
    print("PASS v1 held lock, v1 blocked ticket, lock-time memory drop, cleanup")
    # Tiny real child exercises the production handle inheritance and peak API.
    for args,code in [([sys.executable,"-B","-c","import sys;sys.exit(17)"],17)]:
        handles=[q.claim(root/f"synthetic{i}") for i in range(3)]
        try:assert q.launch(args,handles)==code
        finally:
            for h in handles:q.K.CloseHandle(h)
    assert not list(root.iterdir())
    print("PASS tiny child exit and cleanup")

if __name__=="__main__":
    if not __debug__:raise SystemExit("run without -O")
    with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as base:
        with patch.object(q,"ROOT",Path(base)/".serial"),patch.dict(os.environ,{"NEXT_FIGHTERS_WAIT_SEC":"1","NEXT_FIGHTERS_PEAK_MIB":"0"}):
            test()
