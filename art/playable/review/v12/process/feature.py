"""Use native cross-section line segments and unmodified GLB images only."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont
d=Path(__file__).resolve().parent.parent
meta=json.loads((d/'tips.json').read_bytes())
ink='#102030';board='#1f2a36';text='#f1f4f3';sub='#b6c6d3';mint='#83e2ce';coral='#ffbd80'
def label(draw,x,y,s,size,c=text,bold=False):
    font=ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)
    draw.text((x,y),s,fill=c,font=font,anchor='lm')
def plot(key,h):
    img=Image.new('RGB',(1320,500),ink);draw=ImageDraw.Draw(img)
    # A constant scale and an identical local B,D window. No resynthesis of obscured segments.
    def pt(b,d):return ((b+40)*10,(13-d)*10)
    for b in range(-40,93,10):
        draw.line([pt(b,-37),pt(b,13)],fill='#21374b',width=2)
    for y in range(-30,14,10):draw.line([pt(-40,y),pt(92,y)],fill='#21374b',width=2)
    cut=meta[key]['cuts'][str(h)]
    for mat,mesh,prim,face,p,q in cut['segments']:
        draw.line([pt(*p),pt(*q)],fill=coral if mat=='Nails' else (mint if key=='current' else '#e5eef4'),width=7)
    return img
def charts():
    im=Image.new('RGB',(1460,754),ink);w=ImageDraw.Draw(im)
    label(w,28,45,'04  左前手   /   沿各自甲列横切',31,text,True)
    for i,(k,name) in enumerate([('old','旧版   3a026064'),('current','特写版   774728c7')]):
        x=28+i*718;label(w,x,105,name,23,sub if i==0 else mint,True)
        for h,y in [(5.5,138),(16.5,420)]:
            im.paste(plot(k,h).resize((660,250),Image.Resampling.LANCZOS),(x,y))
            label(w,x+4,y+18,'A = '+str(h),16,sub)
    label(w,28,699,'橙色为甲面。格距 10，B 轴横向、D 轴向上。两版各自定轴，不能逐像素量缝宽。图框只取指端附近。',20,sub)
    label(w,28,730,'新件两刀均有五个最大 D 高于 −10 的独立轮廓。判读时排除掌体，甲片不另外计作手指。',19,mint)
    im.save(d/'cuts.png')
def cover():
    im=Image.new('RGB',(1512,896),ink);w=ImageDraw.Draw(im)
    label(w,33,44,'04    /    松握时，指尖还连在一起吗？',34,text,True)
    label(w,1016,47,'左前手    ·    同一正交镜头    ·    旧与新',21,sub)
    for i,(path,heading,caption) in enumerate([
        ('tiles/bolt/old-lead.png','旧版    3a026064','末节之间仍有相连的实体'),
        ('tiles/bolt/lead.png','特写版    774728c7','五个指端在这一层各自分开'),
        ('../fist_reference/palm.png','Snow    /    左手握拳','不同握法，只参考拇指怎样横包')]):
        x=32+i*488;col=[coral,mint,sub][i]
        label(w,x,111,heading,24,col,True)
        with Image.open(d/path) as pic:
            img=pic.convert('RGB').resize((404,404),Image.Resampling.LANCZOS)
        w.rectangle((x,142,x+466,545),fill=board if i<2 else img.getpixel((0,0)));im.paste(img,(x+31,142))
        label(w,x,578,caption,22,col,True)
        if i<2:im.paste(plot(['old','current'][i],5.5).resize((466,177),Image.Resampling.LANCZOS),(x,611))
        else:
            for j,ln in enumerate(['左两格看同一只手，画幅宽 196 mm。','下方是指端横截，橙色为甲面。','按各自甲列校准截面，不能量差值。','Snow 的握法、画幅与布光不同。']):
                label(w,x,635+40*j,ln,20,sub)
    label(w,33,818,'两份 GLB 直接切面   /   A = 5.5     ·     此处只检查指端分离，不据此推断指腹受力。',20,text)
    label(w,33,862,'Snow Rig (CC) Blender Foundation | studio.blender.org     ·     CC BY 4.0     ·     studio.blender.org/characters/snow/v5/     ·     Local static study',18,sub)
    im.save(d/'compare.png')
if __name__=='__main__':
    charts()
    if (d/'tiles/bolt/lead.png').exists():cover()
