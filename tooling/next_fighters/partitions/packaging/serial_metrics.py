"""Use the shared single-slot runner unchanged on disk. Read CPU times of our own child."""
import sys,time,ctypes as c
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'tools'))
import run_serial as q
assert Path(q.__file__).resolve().parent==Path(sys.path[0])
orig=q.record_peak
def observe(child,args):
    v=[c.c_uint64() for _ in range(4)]
    if q.K.GetProcessTimes(q.w.HANDLE(int(child._handle)),*[c.byref(x) for x in v]):
        q.log('CPU kernel=%.3fs user=%.3fs wall=%.3fs'%(
            v[2].value/1e7,v[3].value/1e7,(v[1].value-v[0].value)/1e7))
    orig(child,args)
q.record_peak=observe
if not __debug__ or '--headless' not in sys.argv or '--audio-driver' not in sys.argv:
    raise SystemExit(125)
raise SystemExit(q.main())
