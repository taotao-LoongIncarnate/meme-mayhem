"""Offline counterexample on the right leg of Oath D. Nothing is exported."""
from ridge import *
static=(.80,40.,.66,1.,.63,.8,.73,.92,.81)
soft=(.42,40.,.42,.132,.58,.54,.81,.31,.43)
deep=(.74,40.,.66,1.,.91,.86,.92,1.2,1.28)
def case(mode,k):
    if mode=='D':return X,J,W,N
    assert mode in ('FIXED','TARGET')
    if mode=='TARGET':
        assert k in (894,591,588)
        pars=soft if k==894 else deep
    else:pars=static
    r,j,w=ridge(*pars)
    ids0=vert(~cloth)
    assert np.array_equal(X[ids0],r[ids0]) and np.array_equal(W[ids0],w[ids0]) and np.array_equal(J[ids0],j[ids0])
    assert np.max(abs(w.sum(1)-1))<.00001 and np.min(w)>-1e-6
    return r,j,w,shading(r)
def deck(k,modes=('D','FIXED','TARGET'),seat=0):
    s=get(k,seat)
    return s, [(key,*deform(s.m,*case(key,k)),None) for key in modes]
def render_comparison(k,mode='color',size=336):
    s,rows=deck(k)
    compare('review-'+str(k)+'-'+mode,s,rows,vs=('game','side','rear'),size=size,mode=mode)
if __name__=='__main__':
    for k in [894,591]:render_comparison(k)

