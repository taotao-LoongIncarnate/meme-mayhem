"""Compose a contact sheet from native 408 px projections. No image synthesis or retouching."""
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
import json
d=Path(__file__).resolve().parents[1]
rec=json.loads((d/'surface/record.json').read_bytes())
obj=rec['objects']
experiment=any(o.get('projected_by')!='native_stack' for o in obj.values())
bg='#101e29';panel='#1f2a36';fg='#f4f4e9';sub='#b9cad7';cyan='#79e6c8';amber='#ffc487'
im=Image.new('RGB',(1440,1116),bg);g=ImageDraw.Draw(im)
def label(x,y,s,n,c=fg,b=False):
    f=ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if b else '')+'.ttc',n)
    assert x+g.textlength(s,font=f)<1434,s
    g.text((x,y),s,fill=c,font=f,anchor='lm')
label(27,45,'同一副面孔，细分改变了什么？',36,fg,True)
label(922,47,'静态灰模   /   同角度正交投影   /   相机空间布光',21,sub)
g.line((28,89,1410,89),fill='#3a505f',width=2)
for x,title,c in zip([159,583,1007],['Snow   /   控制网格','Snow   /   二级细分','回响   /   导出实模'],[fg,cyan,amber]):
    label(x,123,title,25,c,True)
for y,code,tag,name,row,tip in [(157,'01','eye','眼颊','head','下眼睑'),(618,'02','palm','右掌','body','拇指根')]:
    label(25,y+37,code,23,cyan,True);label(25,y+86,name,30,fg,True)
    label(25,y+142,'看这里',17,sub);label(25,y+175,tip,21,fg,True)
    for x,src in zip([159,583,1007],['snow/control-','surface/surface-','../v12/tiles/echo/']):
        with Image.open(d/(src+tag+'.png')) as pic:
            assert pic.size==(408,408)
            im.paste(pic,(x,y))
    level=obj[row]['surface']['level']
    label(159,y+428,'原姿   ·   细分 0 级',18,sub)
    used=any(obj[k].get('projected_by')!='native_stack' for k in (['head','eyebrows','eyes'] if tag=='eye' else ['body']))
    label(583,y+428,'脸、眉原链 2 级  ·  仅眼球为副本实验' if used else '原修改器   ·   '+str(level)+' 级   ·   Catmull-Clark',18,cyan)
    label(1007,y+428,'GLB   ·   30107a1d   ·   '+('眼镜保留镜框' if tag=='eye' else '拇指外展'),18,amber)
g.line((28,1072,1410,1072),fill='#3a505f')
label(26,1095,'Snow Rig (CC) Blender Foundation | studio.blender.org  ·  CC BY 4.0  ·  studio.blender.org/characters/snow/v5/',16,sub)
label(970,1095,'静态求值，按面宽或掌宽取景。未渲染原片材质。',17,sub)
im.save(d/'compare.png',compress_level=6)
