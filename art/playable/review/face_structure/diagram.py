"""Small flat technical diagram drawn only from mesh–plane intersections."""
from section_data import F,collect,params
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
import numpy as np,json
ink='#182f3d';sub='#4e6271';paper='#f4f3ed';rule='#dcded9';red='#c22e36'
colors=dict(skin='#00796f',jaw='#00796f',lid='#bd4069',mouth='#bd4069',tooth='#ca6913',eye='#4b60b0',access='#858793',brow='#858793')
@lru_cache(None)
def font(size,bold=False):
 return ImageFont.truetype('msyhbd.ttc' if bold else 'msyh.ttc',size)
art=Image.new('RGB',(1920,1784),paper);d=ImageDraw.Draw(art)
def txt(x,y,msg,size=22,clr=ink,b=False,limit=None):
 f=font(size,b)
 if limit:assert d.textlength(msg,font=f)<limit,(msg,d.textlength(msg,font=f))
 d.text((x,y),msg,font=f,fill=clr,anchor='lt')
def line(x,y,x2,y2,col=rule,w=2):d.line((x,y,x2,y2),fill=col,width=w)
d.rectangle((0,0,1920,165),fill=ink)
txt(51,35,'眼下的凹面，嘴角的折线',47,'#ffffff',True)
txt(52,108,'四份静态网格的真实截面　 /　 只连同一面上的交点，保留分件和遮挡',23,'#dceae9')
txt(1425,43,'FACIAL SECTIONS',25,'#a3dbcb',True)
txt(1425,96,'同格等比例　·　单位 mm',21,'#f5fbfd')
for x,(key,title) in zip([52,372,668,976,1390],[('skin','脸面及下颌'),('eye','眼球与眼片'),('tooth','牙与牙龈'),('mouth','独立睑片或口周件'),('access','眉、睫或镜片')]):
 line(x,213,x+43,213,colors[key],6);txt(x+58,200,title,23,ink,True)
for i,(name,note) in enumerate(zip(params,['v34 文件 · 求值三角面','v1 · 基础多边形','v12 · 91b0634c','v12 · 30107a1d'])):
 x=48+i*460;line(x,255,x+440,255,colors['skin'] if i<2 else ink,4)
 txt(x,273,name,31,ink,True);txt(x+126,282,note,20,sub,False,315)
labels=[
 [('下睑翻回眼球一侧，再向前隆起。','眼下浅凹与颊面沿同一皮肤延续。'),('眼下先平后凸，后方另有眼球。','下睑翻入眶内，外缘与面颊连续。'),('上睑下缘比眼白前出 16.8 mm。','下睑是另一个弧片，向颊面收回。'),('镜片在最前方，下面还有睑线。','沿皮肤看，眼下弧面向下渐退。')],
 [('牙龈弧在唇面之后。向嘴角走，','外层逐渐后收，内外轮廓分开。'),('外唇包住弯曲牙列。靠近中线，','牙列靠近唇内侧的回折。'),('笑口牙列前于口内衬面。到嘴角，','衬面收近脸面，两层不能算一条。'),('X −27 处，唇面遮在牙前 5.3 mm。','同一横切两段口裂可见，勿补线。')],
 [('唇峰以下先回收，再落入下巴。','内侧回折是口腔轮廓。'),('颏唇沟内收后再前挺约 2.3 mm。','凹面属于连续的唇颏转折。'),('唇下小弧与下巴轮廓相叠。','胡茬分区接上前倾的下颌。'),('牙片边缘藏在回折的唇面以内。','下唇以下快速后收，颏峰较弱。')]]
# window centre horizontal, centre vertical, height; 390 x 230. Camera looks along X or -Y.
windows=[
 [(120,1460,83),(121,1668,57),(206,1900,92),(163,1684,76)],
 [(-29,141,49),(-23,127,44),(-62,207,93),(-42,145,67)],
 [(131,1374,77),(129,1587,77),(237,1750,126),(147,1560,82)]]
notes=[
 [(0,126.2,1454),(0,126.0,1655),(1,223.2899,1916.71874),(0,158.862,1677)],
 [(0,-27,142.294),(0,-24,133.44),(0,-106,183.55),(1,-27,165.7044)],
 [(0,153.82,1383),(0,138.695,1594),(0,243.04,1757.31),(0,165.02,1560)]]
def diagram(r,i,rows):
 S=3;w=434;h=235
 tile=Image.new('RGB',(w*S,h*S),'#fffefa');pen=ImageDraw.Draw(tile)
 a,b,span=windows[r][i]
 scale=222/span
 def mapxy(x,y):return ((x-a)*scale+w/2,(b-y)*scale+h/2)
 def point(x,y):return tuple(round(z*S) for z in mapxy(x,y))
 def link(p,q,c,t=3):
    pen.line([p,q],fill=c,width=round(S*t))
 def dot(p,c,t):
    x,y=p;t=round(t*S);pen.ellipse((x-t,y-t,x+t,y+t),fill=c)
 for key,style,seg in sorted(rows,key=lambda it:['access','brow','eye','jaw','skin','mouth','tooth','lid'].index(it[1])):
    for (u,v) in seg[:,:,[0,2] if r==1 else [2,1]]:
        p=point(*u);q=point(*v);c=colors[style]
        wt={'skin':3.7,'jaw':3.7,'eye':1.7,'tooth':1.9,'lid':3,'mouth':3}.get(style,2)
        link(p,q,c,wt)
        dot(p,c,wt/2);dot(q,c,wt/2)
 mark,x,y=notes[r][i]
 p=point(x,y)
 if mark:
    q=point(206.5106,y) if r==0 else point(x,160.379)
    link(p,q,red,2.4);dot(q,red,3.7)
    label='16.8' if r==0 else '5.3'
    px,py=p[0]+S*13,p[1]-S*(12 if r==0 else 44)
    pen.rounded_rectangle([px,py,px+S*55,py+S*25],radius=S*6,fill=red)
    pen.text((px+S*6,py+S*5),label,font=font(17*S,True),fill='white',anchor='lt')
 dot(p,'#fffefa',6.6);dot(p,red if mark else ink,4.3)
 # constant bar length in mesh units, not an imported ruler

 length=round(10*scale*S)
 X=48+i*460;Y=335+r*439+65
 line(X+359,Y,int(X+359+length/S),Y,ink,2)
 txt(X+282,Y-9,'10 mm',16,sub)
 return tile.resize((w,h),Image.Resampling.LANCZOS)
def run():
 data=collect()
 for r,(title,note) in enumerate([
    ('01　眼睑到颧颊','纵切　 /　 右方是面前，过瞳孔附近。红线量同一高度前后差。'),
    ('02　嘴角与牙弓','横切　 /　 上方是面前，从画面左侧嘴角读向右侧中线。'),
    ('03　下唇到下颌','纵切　 /　 右方是面前，取略偏中线位置。黑点标出阅读位置。')]):
    y=335+r*439
    txt(49,y,title,27,ink,True)
    txt(390,y+5,note,21,sub)
    for i,k in enumerate(params):
        x=48+i*460;xx,eye,mo,cx,chin=params[k]
        d.rounded_rectangle((x,y+46,x+440,y+413),radius=12,fill='#fffefa')
        art.paste(diagram(r,i,data[k][r]),(x+3,y+75))
        cut=['X '+f'{xx:.1f}','Y '+str(mo),'X '+f'{cx:.1f}'][r]
        txt(x+13,y+56,cut,17,sub,True)
        line(x+15,y+316,x+425,y+316)
        for j,s in enumerate(labels[r][i]):txt(x+14,y+333+j*33,s,21,ink,j==0,417)
 line(48,1660,1870,1660)
 txt(49,1684,'各格按部位独立放大。前后差不等于最近距离。两位工作室角色与原创角色的表情、比例和制作阶段不同。',21,sub)
 txt(49,1728,'Rain Rig (CC)  /  Einar Rig (CC-BY)  ·  Blender Foundation  |  studio.blender.org  ·  CC BY 4.0     /     派生截面图，限项目内静态对读',19,sub)
 art.save(F/'sections.png')
if __name__=='__main__':run()
