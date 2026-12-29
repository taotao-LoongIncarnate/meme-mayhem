"""Build a private guard,echo input variant of scene group's exact frozen driver."""
from pathlib import Path
import hashlib,difflib,sys
here=Path(__file__).resolve().parent
batch,lab=map(Path,sys.argv[1:3])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(batch/"frames.gd")=="0a1894b89e3d120823cd967f1a375b499cb8f79e11f3cf699410eb52755392fc"
assert sha(batch/"capture.py")=="6d02d837b956182dbfa49fcde9c7026cc16f1c5a08d3f429f1d136b7a6182801"
src=(batch/"frames.gd").read_text(encoding="utf8")
start=src.index("\t\t# Walk into break range.")
end=src.index("\t\telse: drive(0,0)",start)
def variant(walk,mask):
    return src[:start]+f"""		# Retake02 'guard,echo' only. 2.577 m at contact. First fight tick = step 65.
		if t<=10: drive(2,1)
		elif t<=16: drive(1,2)
		elif t==17: drive(1,0)
		elif t==26: drive(64,0)
		elif t>=74 and t<=105: drive(192 if t==81 else 0,128)
		elif t>=138 and t<{138+walk}: drive(0,1)
		elif t==165: drive(0,{mask})
"""+src[end:]
lab.mkdir(exist_ok=True,parents=True)
for name,s in [('frames',variant(16,72)),('enhanced',variant(13,200)),('control',src)]:
    (lab/(name+".gd")).write_bytes(s.encode())
    if name!="control":
        (lab/(name+".patch")).write_bytes(''.join(difflib.unified_diff(src.splitlines(True),s.splitlines(True),'a/frames.gd','b/frames.gd')).encode())
    if (here/"measure.inc").exists():
        check=(here/"measure.inc").read_text(encoding="utf8")
        obs=s.replace('\tprint("RECORD "', '\taudit(label)\n\tprint("RECORD "')
        obs=obs.replace('func go():','func go():\n\tif DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy":quit(2);return')
        (lab/(name+"_audit.gd")).write_bytes((obs+'\n'+check).encode())
(lab/"search.gd").write_bytes((src.split("func shot(label: String):")[0]+(here/"search.inc").read_text(encoding="utf8")).encode())
(lab/"reply.gd").write_bytes(((lab/"search.gd").read_text(encoding="utf8").split("func go():")[0]+(here/"reply.inc").read_text(encoding="utf8")).encode())
