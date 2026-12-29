"""Independent 594 test. True line segments, per-segment view rays and projections."""
from plates import *
from check_mitt import test
exec(Path('wrist.py').read_text('utf8').split('def intersects(a,b):')[1].split('C=np.array')[0].join(['def intersects(a,b):','']))
path=Path('oath.glb')
m=screen.Asset(path)
def ids(mat,lo,hi):
    s=m.parts[mat]
    t=m.t[:,0]-s.start
    return np.where((t>=lo)&(t<hi)&(m.mat==mat))[0]
arm=ids(0,6400,7581)
stud=ids(5,12751,12839)
strap=ids(6,15989,16735)
other=ids(5,12839,12927)
