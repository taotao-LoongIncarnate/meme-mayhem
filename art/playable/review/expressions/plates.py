"""Static indexed diagnostic plates from the two numerical files only. No geometry or engine calls."""
from pathlib import Path
import os,json,sys,zipfile
assert os.environ.get('NEXT_FIGHTERS_SERIAL_ACTIVE')=='1' and len(sys.argv)==1
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','BLIS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import numpy as np
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).resolve().parent
assert (D/'audit.json').stat().st_size<100000
report=json.loads((D/'audit.json').read_bytes())
assert report['script_sha256']=='4747c2916c8c2dd7049c3c36b7765d06610ca1329fc5e3e08959d07a2e1b44d0'
with zipfile.ZipFile(D/'layers.npz') as z:
    assert sum(f.file_size for f in z.infolist())<120000000
    assert all(0<f.file_size<1300000 for f in z.infolist())
A=np.load(D/'layers.npz',allow_pickle=False)
def layer(k):
    a=A[k]
    assert a.shape in [(384,384),(464,640),(288,384)]
    return a
palette=np.array([[18,31,46],[234,158,119],[248,253,255],[35,223,211],[255,230,139],
   [99,35,56],[75,98,122],[255,171,30],[246,129,70],[222,126,95],[46,25,48],[64,77,100]],dtype='f4')
def map_image(k,scale=0):
    tag=layer(k+'_tag');z=layer(k+'_z').copy()
    z[~np.isfinite(z)]=0
    if k.endswith('_screen'):
        z=-1108./np.maximum(z,.001)
        z*=4/np.median(-z[tag>0]/1108.)
    elif k.endswith('_oblique'):z*=3
    else:z*=2
    dx=np.clip(np.gradient(z,axis=1),-3,3);dy=np.clip(np.gradient(z,axis=0),-3,3)
    f=.69+.36*np.maximum(0,(.48*dx+.49*dy+.72)/np.sqrt(1+dx**2+dy**2))
    f[np.isin(tag,[2,3,4])]=1
    rgb=palette[tag]*f[...,None]
    rgb[tag==0]=palette[0]
    return Image.fromarray(np.uint8(np.clip(rgb,0,255)))
bg='#101923';white='#F6F1E9';aqua='#60DFD1';orange='#FFBE6D';dim='#AEC3D6'
def new(w,h):
    global board,draw
    board=Image.new('RGB',(w,h),bg);draw=ImageDraw.Draw(board)
def label(x,y,s,n=21,col=white,bold=False):
    font=ImageFont.truetype('C:/Windows/Fonts/'+('msyhbd.ttc' if bold else 'msyh.ttc'),n)
    assert draw.textlength(s,font=font)+x<board.width
    draw.text((x,y),s,font=font,fill=col,anchor='lt')
def paste(im,x,y,w,h):
    board.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
def save(name):
    with (D/name).open('xb') as f:board.save(f,'PNG',compress_level=4)
def legend(y,role):
    for i,(k,text) in enumerate([(2,'眼白'),(3,'虹膜与眼神光'),(4,'牙面'),(7 if role=='echo' else 8,'镜框与反光' if role=='echo' else '上眼睑'),(11,'其余遮挡')]):
        x=32+232*i
        draw.rectangle((x,y,x+15,y+15),tuple(int(v) for v in palette[k]))
        label(x+24,y-3,text,18,dim)
new(1224,958)
label(32,25,'回响    /    受击、半闭和张口',33,white,True)
label(938,36,'ECHO    /    30107A1D',18,aqua,True)
label(32,83,'上排为回放相机下的 96 × 96 像素区域，保留双方遮挡。下两排将头部对齐至正面。均为几何分层图。',20,dim)
for i,(key,title) in enumerate([('hit','受击起点  ·  282'),('half','墙边受击  ·  第 11 帧'),('rise','蒸汽对空  ·  236')]):
    name='echo_'+key;x=32+392*i;row=report[name]
    label(x,136,title,23,aqua,True)
    paste(map_image(name+'_screen'),x,181,376,376)
    label(x,573,'闭合 %.1f%%    眼白 %.2f px²'%(row['blink']*100,row['screen_px2']['white']),19,white)
    front=map_image(name+'_front')
    paste(front.crop((38,60,602,258)),x,619,376,132)
    paste(front.crop((132,238,508,362)),x,759,376,124)
legend(913,'echo');save('echo.png')
new(1224,789)
label(32,25,'誓约    /    半闭抬眼与全闭分开看',33,white,True)
label(918,36,'OATH    /    406A4AAC',18,orange,True)
label(32,83,'上排与中排对齐到头部，观察右眼正面与斜下方。底排为同一姿势的实战机位重投影。',20,dim)
for i,(key,title) in enumerate([('blink','待机  ·  235'),('light','轻掌受击  ·  第 4 帧'),('rise','对空受击  ·  236'),('probe','局部试值  ·  抬眼')]):
    name='oath_'+key;x=32+294*i;row=report[name]
    label(x,132,title,21,orange if i==3 else aqua,True)
    label(x,172,'睑骨下移 %.2f mm'%(32*row['blink']),18,dim)
    paste(map_image(name+'_front').crop((24,58,300,238)),x,206,276,180)
    paste(map_image(name+'_oblique'),x,394,276,207)
    if i<3:
        paste(map_image(name+'_screen').crop((54,94,330,219)),x,609,276,125)
    else:
        label(x+8,634,'无对应实战帧',21,orange,True)
        label(x+8,681,'仅改变眼球、眼睑通道',18,dim)
legend(754,'oath');save('oath.png')
# Derive a few line-of-sight probes with no recolouring of existing assets.
stats={}
def ranges(v):
    return [round(float(x),3) for x in (np.min(v),np.median(v),np.max(v))] if len(v) else None
for k in ['echo_hit','echo_half','echo_rise','echo_block','echo_wall','echo_rest']:
    skin=layer(k+'_skin');lens=layer(k+'_lens');rim=layer(k+'_rim');tooth=layer(k+'_teeth')
    tag=layer(k+'_front_tag');X=np.arange(640)*.5-159.75;Y=1645+(231.5-np.arange(464))*.5
    def sample(front,back,y0,y1,x0,x1):
        keep=(Y[:,None]>=y0)&(Y[:,None]<=y1)&(X>=x0)&(X<=x1)&np.isfinite(front)&np.isfinite(back)&(back>90)
        v=front[keep]-back[keep]
        return dict(n=len(v),range_mm=ranges(v),negative=int(sum(v<0)))
    data={}
    for side,sign in [('R',-1),('L',1)]:
        lo,hi=sorted([sign*39,sign*113])
        data[side+'_lowframe']=sample(rim,skin,1605,1651,lo,hi)
        data[side+'_lens']=sample(lens,skin,1622,1672,lo,hi)
    for x in [-27,-1,27]:
        data[str(x)+'_lip']=sample(skin,tooth,1528,1638,x-.5,x+.5)
    for v in [2,3,4,5]:
        ids=np.nonzero(tag==v)
        data[report['legend'][v]+'_Y']=ranges(Y[ids[0]])
    stats[k]=data
for k in ['oath_rise','oath_light','oath_blink','oath_probe']:
    a=layer(k+'_iris');b=layer(k+'_lid');tag=layer(k+'_front_tag')
    both=np.isfinite(a)&np.isfinite(b)
    stats[k]=dict(shared=int(both.sum()),visible_iris_on_lid_mm2=float(((a>b)&both&(tag==3)).sum()/4))
with (D/'slices.json').open('x',encoding='utf8') as f:json.dump(stats,f,indent=2)
A.close()
