from views import *
mode=sys.argv[1]
im=Image.open(D/(mode+'.png'))
data=json.loads((D/(mode+'_sections.json')).read_text('utf8'))
assert mode=='fit'
q,f=reshape(p),t
def mid(q,t):
 a=q.copy();a[:,0]+=200.5-.2*(-q[:,1]-155)
 return cut(a,t,0,0)
W0=1548;H0=1100
page=Image.new('RGB',(W0,H0),'#12212c')
draw=ImageDraw.Draw(page)
white='#f1f1e8';ink='#aabec8';warm='#ffbc85';cool='#58ebd5';grey='#607d8e';dark='#12212c'
def txt(x,y,s,size=20,fill=white,bold=False,anchor='lt',stroke=0):
    font=ImageFont.truetype('msyhbd.ttc' if bold else 'msyh.ttc',size)
    draw.text((x,y),s,font=font,fill=fill,anchor=anchor,stroke_width=stroke,stroke_fill=dark)
def line(points,col,w=2):
    draw.line(points,fill=col,width=w,joint='curve')
def dot(point,col,r=5):
    x,y=point
    draw.ellipse((x-r,y-r,x+r,y+r),fill=col,outline=dark,width=2)
def crop(i,j):
    return im.crop((i*W,j*H,(i+1)*W,(j+1)*H))
def xy(i,pt):
    c,R,s=cams[i]
    a=(np.array(pt)-c)@R
    return int(W/2+a[0]*W/s)+40+496*i,int(H/2-a[1]*W/s)+172
def note(i,pos,label,at,col):
    x,y=xy(i,pos);tx,ty=at;tx+=40+496*i;ty+=172
    line([(x,y),(tx,ty+13)],col,2);dot((x,y),col,6)
    txt(tx,ty,label,18,col,True,'lt' if tx>x else 'rt',2)
txt(40,28,'95    /    葛优躺     右前臂与垂腕',35,white,True)
txt(1508,42,'原网格     '+data['in'][:8]+'   →   写盘前小样',19,cool,False,'rt')
txt(40,86,'旧轮廓在扶手前缘先抬后落。侧面也能看见这段反弯，主镜头的透视缩短又让它显得更陡。'.replace('透视缩短','投影缩短'),22,ink)
for i,title in enumerate(['01   原作  /  主机位','02   修订  /  外侧','03   修订  /  俯视']):
    txt(40+496*i,132,title,21,white,True)
    page.paste(crop(i,int(i>0)),(40+i*496,172))
crest=data['before']['profiles'][10]['high']
note(0,crest,'反弯高点',(322,41),warm)
note(0,[-194,-197,324],'腕背横沟',(354,139),white)
note(0,[-163.19,-182,282],'拇指遮挡',(372,305),cool)
note(1,[-206,-126,322.4],'承托带',(168,243),cool)
note(1,[-195,-184,319],'腕点',(412,91),cool)
note(1,[-193,-190,310],'掌根',(306,244),white)
for side,col in [(1,cool),(-1,warm)]:
    pts=[xy(2,(x+side*k,-d,z)) for x,d,z,k in [(-226,34,346,7),(-218,78,342,8),(-206,131,335,7),(-199,164,336,6),(-195,184,319,6)]]
    line(pts,col,3)
    for pt in pts[::2]:dot(pt,col)
note(2,[-211,-78,342],'桡侧  ·  拇指侧',(296,86),cool)
note(2,[-213,-131,335],'尺侧',(123,242),warm)
note(2,[-163,-182,282],'拇指',(395,236),white)
txt(40,570,'上图圆点为投影定位。腕点取自原造型控制线，双色线沿实网两侧示意前臂方向，模型内没有骨骼。',19,ink)
line([(40,620),(1508,620)],grey,1)
txt(40,649,'斜纵切面    /    沿前臂穿过扶手与腕掌',23,white,True)
# Project the oblique plane without exaggerating its height.
panel=Image.new('RGB',(1800,700),dark);dr=ImageDraw.Draw(panel)
def point(a):
    return int((-a[1]-47)*10.19),int((372-a[2])*10)
for i in [80,105,130,155,180]:
    x=point([0,-i,0])[0]
    dr.line((x,0,x,700),fill='#28404c',width=2)
for m,colour,width in [(33,grey,8),(34,grey,6),(-1,warm,7),(-2,cool,4)]:
    a,b=read(old,m)[::2] if m>=0 else ((p,t) if m==-1 else (q,f))
    for l,r in mid(a,b):dr.line((point(l),point(r)),fill=colour,width=width)
page.paste(panel.resize((900,350),Image.Resampling.LANCZOS),(40,699))
for i in [80,105,130,155,180]:txt(40+point([0,-i,0])[0]/2,1055,'d '+str(i),16,ink,False,'mt')
for x,name,col in [(50,'原件',warm),(164,'修订',cool),(278,'扶手与滚边',grey)]:
    line([(x,1024),(x+31,1024)],col,4);txt(x+41,1014,name,17,white)
txt(990,650,'腕前上缘  ·  d 130 → 155',21,ink)
txt(990,691,'{:+.1f}  →  {:+.1f}  mm'.format(*[data[k]['rise_mm'] for k in ['before','after']]).replace('-','−'),34,cool,True)
txt(990,746,'两道平行切面各取最高点，按模型比例换算。',18,ink)
txt(990,806,'腕背纵线  ·  最大相邻折角',21,ink)
txt(990,848,'{:.1f}°  →  {:.1f}°'.format(*[data[k]['dorsal'][2][1] for k in ['before','after']]),34,cool,True)
txt(990,904,'x = −195，逐格取最靠镜头正前方的皮面。'.replace('最靠镜头正前方的','正面最前方的'),18,ink)
txt(990,962,'数值描述模型局部，不能用作关节活动角度。',18,white)
txt(990,1000,'横坐标 d 为原坐标 −y，每单位为 2.21 mm。',18,white)
txt(990,1039,'同色叠线处保有原支撑间隙，未作承重模拟。'.replace('同色叠线处','下缘重合处'),18,white)
page.save(D/(mode+'_audit.png'))
