"""Close views from original vertices and two field evaluations, no product readback."""
import views as v
from views import np,Image,ImageDraw,ImageFont,p,t,reshape,D,project
def ease(x):
 x=np.clip(x,0.,1.)
 return (3-2*x)*x*x
def bell(x,w):return np.exp(-(x/w)**2)
def first(p):
 x,y,z=p.T;d=-y
 out=p.astype('f8').copy()
 # Forearm load path. Leave chair-facing contact strip and hand untouched.
 rise=3.6*bell(d-129,13.5)+1.69*bell(d-111,19)-7.15*bell(d-162,24.)
 rise*=ease((d-67)/29)*ease((202-d)/19)
 skin=ease((z-325.6)/29)
 out[:,2]+=rise*skin
 # Fold wrist underside toward heel of hand. Protect support and palm.
 region=ease((-x-175)/11)*ease((z-308)/6)
 w=region*ease((d-161)/7)*ease((z-305)/8)*ease((324-z)/10)
 out[:,1]-=2.95*bell(d-169,7.6)*w
 out[:,2]+=region*np.clip((177-d)*.70,-2.05,4.75)*ease((d-161)/7)*ease((189-d)/11)*ease((z-305)/7)*ease((327-z)/14)
 out[:,1]-=1.06*bell(z-323.5,2.82)*ease((z-310)/7)*ease((d-187)/9)
 out[(z<=325.6)&(d<=161)]=p[(z<=325.6)&(d<=161)]
 return out

w,h=460,336
v.W=w;v.H=h
out=Image.new('RGB',(3*w+88,2*h+176),'#12212c')
ink=ImageDraw.Draw(out)
def label(x,y,text,size,col):
    ink.text((x,y),text,fill=col,font=ImageFont.truetype('msyhbd.ttc',size),anchor='lt')
label(28,22,'腕背过渡    /    上排沿棚拍轴线，下排沿正面',25,'#f1f1e8')
for k,(s,q) in enumerate(zip(['原件  ·  横沟贯穿腕背','第一步  ·  改前臂后仍有暗带','第二步  ·  按腕背弧度接顺'],[p,first(p),reshape(p)])):
    x=28+k*(w+16)
    label(x,78,s,19,'#58ebd5' if k==2 else '#ffbc85')
    for j,cam in enumerate([project(-20,1.15,[-195,-189,324],80),project(0,0,[-195,-189,324],80)]):
        out.paste(Image.fromarray(v.pic(q,t,cam)),(x,112+j*(h+12)))
label(28,2*h+138,'同一份原网格，按各阶段顶点重算法线。无皮肤贴图、环境遮蔽、图像修补或额外细分。',17,'#aabec8')
out.save(D/'wrist.png')
