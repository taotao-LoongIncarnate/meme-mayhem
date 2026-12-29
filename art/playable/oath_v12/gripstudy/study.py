from angles import *
from form import revise
def check(Q,tag):
    for d in [None,1.]:
        q=pose(Q,weights,d)
        print(d,report(q,T,group,True))
        print(gaps(q,T,group,skin),flush=True)
    sheet(apply(Q-X),tag,196,('cover','wrap','web','back','knuckles',282,594,894))
if __name__=='__main__':check(revise(X),'trial01')
