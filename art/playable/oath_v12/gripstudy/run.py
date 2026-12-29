from study import *
from time import perf_counter
Q=revise(X)
for v in [None,1.]:
    result=meshcheck(Q,v,True)
    print(v,result['crossing'],{p:q[0]for p,q in result['gaps'].items()})
delta=Q-X
print('delta',delta.min(0),delta.max(0))
sheet(apply(delta),sys.argv[1],214,('cover','wrap','web','back','knuckles',282,594,894))
