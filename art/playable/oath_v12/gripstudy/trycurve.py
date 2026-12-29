from angles import *
from tips import inspect
from curve import revise
Q=revise(X)
inspect(Q)
for g in (None,1.):
    print(g,gaps(pose(Q,weights,g),T,group,skin),flush=True)
sheet(apply(Q-X),sys.argv[1],206,('cover','wrap','web','back','knuckles',65,282,594))
