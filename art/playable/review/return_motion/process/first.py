"""Compose a contact sheet from four whole frames and recorded observations; no geometry work."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import os,json,math
root=Path(__file__).resolve().parents[1]
data=json.loads((root/'samples.js').read_text(encoding='utf8').removeprefix('const archive=').rstrip(';\n'))
r=data['frames']['193']
im=Image.new('RGB',(1504,1150),'#0b1520');draw=ImageDraw.Draw(im)
def text(x,y,s,size,color,bold=False,width=700):
    font=ImageFont.truetype(str(Path(os.environ['SystemRoot'])/'Fonts'/('msyhbd.ttc'if bold else 'msyh.ttc')),size)
    assert draw.textlength(s,font=font)<=width,s
    draw.text((x,y),s,font=font,fill=color,anchor='lt')
white='#f4f3ed';old='#ffac91';new='#80e4c6';fog='#b0c7d6'
text(28,22,'墙角近投   /   第 193 步',34,white,True)
text(855,31,'左拳套与右掌   ·   同一输入   ·   同机位离线蒙皮',21,fog,width=615)
for i,(p,tone) in enumerate(zip(r['pair'],[old,new])):
    x=26+i*738
    label='原动作  5414d48c' if not i else '修订动作  '+data['version'][:8]
    text(x,80,label,24,tone,True)
    result=('拇指进入 %.2f mm'%p['depth']) if p['depth'] else ('分离至少 %.2f mm'%(math.floor(p['bounds'][0]*100)/100))
    text(x+425,81,result,23,tone,True,290)
    for n,mode in enumerate(['camera','top']):
        with Image.open(root/r['folder']/(mode+'-193-'+p['key']+'.jpg')) as tile:
            assert tile.size==(896,576)
            im.paste(tile.resize((714,459),Image.Resampling.LANCZOS),(x,122+501*n))
    text(x+1,591,'对局机位    /    重叠 %d px     ·     拳套壳内 %d / 2343 点'%(p['overlap'],p['inside']),18,fog)
text(26,1102,'斜俯视 68°    /    进入深度取同一拇指样点到主壳最近面的距离。分离量为整组选区的保守下界。',20,white,width=1440)
with (root/'first.png').open('xb') as f:im.save(f,'PNG',compress_level=3)
