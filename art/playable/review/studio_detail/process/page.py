"""Package static comparison and orthographic depth plots. Read original measurement arrays only."""
from pathlib import Path
import json,math,hashlib
from html.parser import HTMLParser
p=Path(__file__).resolve().parent
d=p.parent
def get(path):return json.loads(path.read_bytes())
def text(k):return (p/k).read_text('utf8')
rec=get(d/'surface/record.json')
meta=get(d.parent/'pro_reference/manifest.json')['snow']
echo=get(d.parent/'v12/tiles/echo/evidence.json')
assert echo['current']=='30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d'
assert meta['source_sha256']==rec['sha256']
objects=rec['objects']
labels={'head':'头部','body':'身体与手','eyebrows':'眉','eyes':'眼球'}
for k,o in objects.items():
    assert o['type']=='CATMULL_CLARK' and o['surface']['level']==o['target'] and o['control']['level']==0
rows=''.join(f"<tr><td>{labels[k]}</td><td>{o['original_view']} / {o['original_render']}</td><td>{o['surface']['level']}</td><td>{o['control']['polygons']:,} / {o['surface']['polygons']:,}</td><td>{o['crease_edge'][0]} / {o['crease_vert'][0]}</td></tr>" for k,o in objects.items())
limits=('载入时 Blender 报告禁用了脚本，CloudRig 等内嵌脚本未运行。' if rec['driver_warning'] else '内嵌脚本未运行。')
limits+='保留原场景当前静态姿势和修改器顺序。未重现依赖脚本的表情驱动、动态变形或最终电影渲染。'
if any(o['drivers_muted'] for o in objects.values()):limits+='为固定对比级别，本次仅在内存会话内暂停目标细分修改器的视口开关或视口级别驱动。'
if any(o.get('projected_by')!='native_stack' for o in objects.values()):
    isolated=[labels[k] for k,o in objects.items() if o.get('projected_by')!='native_stack']
    limits+=' '+ '、'.join(isolated)+'采用原始求值多边形副本和同参数原生修改器复验，属于局部实验。'
method={'snow':rec['sha256'],'echo':echo['current'],'views':{},'cpu':'Static orthographic depth. 816 samples per side -> 408 px','files':dict(rec['pictures'])}
def chart(k,subspan,span):
    a=rec['measures']['control-'+k];b=rec['measures']['surface-'+k]
    lo,hi=subspan
    assert hi<=len(a)==len(b)
    pairs=[(i,x,y)for i,(x,y) in enumerate(zip(a,b)) if lo<=i<hi and x!=None and y!=None]
    assert len(pairs)>15
    diff=[y-x for i,x,y in pairs]
    extent=max(.02,math.ceil(max(map(abs,diff))*100)/100.)
    gap=span*1000/816
    maxDist=(hi-lo-1)*gap
    method['views'][k]['band']={'index_start':lo,'index_end_inclusive':hi-1,'pairs':len(pairs),'spacing_mm':gap,'delta_mm':[round(min(diff),5),round(max(diff),5)]}
    svg=['<svg viewBox="0 0 620 181" role="img" aria-label="细分相对控制网格的可见表面深度变化，毫米">']
    def line(x,y,z,w,color,width=1):
        svg.append(f'<line x1="{x}" y1="{y}" x2="{z}" y2="{w}" stroke="{color}" stroke-width="{width}"/>')
    def txt(x,y,s,anchor='start'):
        svg.append(f'<text x="{x}" y="{y}" fill="#294758" font-size="15" text-anchor="{anchor}">{s}</text>')
    txt(4,17,'细分后 − 控制网格   /   深度差，mm')
    txt(604,17,'正值更靠近镜头','end')
    for j in [-1,0,1]:
        y=92-52*j;line(70,y,598,y,'#acbdbe' if j==0 else '#d2dbd8');txt(62,y+5,f'{extent*j:+.2f}' if j else '0','end')
    last=-100;points=[]
    for (i,x,y),v in zip(pairs,diff):
        cx=70+(i-lo)/(hi-lo-1)*528;cy=92-v/extent*52
        points.append(('M' if i!=last+1 else 'L')+f'{cx:.2f},{cy:.2f}');last=i
    svg.append('<path d="'+' '.join(points)+'" fill="none" stroke="#007962" stroke-width="2.6"/>')
    txt(70,170,'0');txt(334,170,'沿观察线的位置','middle');txt(598,170,f'{maxDist:.1f} mm','end');svg.append('</svg>')
    return ''.join(svg)
views=get(p/'annotations.json')
for key,t in views.items():
    cam=meta['views'][key];ref=echo['views'][key]
    t['source']='脸部皮肤原链' if key=='eye' else '原修改器'
    method['views'][key]={'snow':cam,'echo':ref}
    t.update(control=f'snow/control-{key}.png',surface=f'surface/surface-{key}.png',echo=f'../v12/tiles/echo/{key}.png',level=objects['head' if key=='eye' else 'body']['target'])
    t['chart']=chart(key,t['segment'],cam['span'])
    for name in ('control','surface','echo'):assert (d/t[name]).is_file()
    method['files'][t['echo']]=ref['actual_sha256']
    lo,hi=t['segment']
    if key=='eye':
        x,y,w,h=384,430+lo,2,hi-lo
    else:
        x,y,w,h=(353 if key=='palm' else 380)+lo,578,hi-lo,2
    t['band']=[round(100*i/816,4)for i in [x,y,w,h]]
    t['axis']=('从上往下' if key=='eye' else '从左往右')+'读取叠图中橙线位置的深度，横轴按正交画幅换算。'
(d/'method.json').write_text(json.dumps(method,ensure_ascii=False,indent=1),encoding='utf8')
page=text('layout.html')
for k,v in [('views',json.dumps(views,ensure_ascii=False)),('script',text('viewer.js')),('observations',text('notes.html')),('rows',rows),('limits',limits)]:
    page=page.replace('@@'+k+'@@',v)
assert '@@' not in page
class Links(HTMLParser):
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k in ['src','href'] and not v.startswith(('https:','#')):assert (d/v).is_file(),v
Links().feed(page)
import subprocess
subprocess.run(['node',str(p/'check.js')],input=page.encode('utf8'),check=True)
(d/'index.html').write_text(page,encoding='utf8')
print('published',len(views),'views,',len(method['files']),'tiles')
