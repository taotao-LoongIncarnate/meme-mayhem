"""Static page contact sheet assembly from hash checked local views. Never regenerates subjects."""
from pathlib import Path
import hashlib,sys,json
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent;out=here.parent;old=out.parent/'pro_reference'
cache=Path('.runs/next_fighters/pro_reference/einar')
draft='sample' in sys.argv
dest=cache/'trial' if draft else out/'images'
manifest=json.loads((old/'manifest.json').read_bytes());data=json.loads((dest/'views.json').read_bytes())
def read(role,tag):
    if role=='einar':
        path=dest/('einar-'+tag+'.png');check=data['views'][tag]['sha256']
    else:
        path=old/'images'/(role+'-'+tag+'.png');check=manifest[role]['views'][tag]['sha256']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==check
    with Image.open(path) as im:return im.convert('RGB')
def font(size,bold=False):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)
def draw(d,x,y,txt,size,col='#eef1f1',bold=False):d.text((x,y),txt,font=font(size,bold),fill=col,anchor='lm')
if draft:
    img=Image.new('RGB',(7*174,3*204),'#101e2d');d=ImageDraw.Draw(img)
    for i,tag in enumerate(data['views']):
        x=i%7*174;y=i//7*204
        img.paste(read('einar',tag),(x,y));draw(d,x+8,y+185,tag,15)
    img.save(cache/'sample.png');sys.exit(0)
def comparison():
    bg='#101e2d';mint='#8fe4d3';gold='#ffcc8b'
    img=Image.new('RGB',(2020,2128),bg);d=ImageDraw.Draw(img)
    draw(d,40,48,'EINAR     /     CHARGE       +       PROJECT STUDIES     01',23,mint,True)
    draw(d,40,116,'同一束光下，形体如何相接',54,bold=True)
    draw(d,40,182,'左两列为 Einar 的原始网格，右两列为项目封版几何。正交视图按近似脸宽 F、掌宽 W、着装高度 H 分别归一。',26,'#bdced7')
    rows=[
    [('einar','eye','眼睑与眶缘'),('einar','wire','同位原始边线'),('echo','eye','Echo 1.0　眼睑'),('14','eye','14 v4　眼睑')],
    [('einar','profile','侧面'),('einar','face','正面'),('oath','profile','Oath 1.0　侧面'),('04','profile','04 旧版　侧面')],
    [('einar','back','右手掌背'),('einar','angle','右手斜视'),('echo','angle','Echo 1.0　右手'),('oath','angle','Oath 1.0　握拳')],
    [('einar','chest','肩胸'),('einar','socket','机械左肩 · 局部放大'),('oath','chest','Oath 1.0　肩胸'),('echo','chest','Echo 1.0　肩胸')]]
    for i,row in enumerate(rows):
        y=223+454*i
        draw(d,31,y+186,['眼眶','颌面','掌腕','肩袖'][i],29,bold=True);draw(d,31,y+229,['0.55 F','1.70 F','2.64 W','0.51 H'][i],22,mint)
        for j,(role,tag,label) in enumerate(row):
            x=156+460*j
            d.rectangle((x,y,x+452,y+398),fill='#1f2a36')
            img.paste(read(role,tag).resize((398,398),Image.Resampling.LANCZOS),(x+27,y))
            draw(d,x+8,y+424,('Einar　' if j<2 else '')+label,23,mint if j<2 else gold,True)
    draw(d,35,2061,'人手戴半指手套。左肩放大格宽 455 mm，独立观察接口。未求值电影驱动、位移、粒子发或最终材质。',23,'#c1d2dc')
    draw(d,35,2101,'Einar Rig (CC-BY) Blender Foundation | studio.blender.org     •     studio.blender.org/characters/einar/v1/     •     CC BY 4.0     •     Local raw mesh studies, adapted lighting and framing.',19,'#9eb5c8')
    img.save(out/'comparison.png')
comparison()
for tag in data['views']:read('einar',tag)
print('checked',len(data['views']),'Einar views')
