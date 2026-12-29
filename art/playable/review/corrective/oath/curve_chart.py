"""Small static plot from measured traces. No script or external asset in the SVG."""
from pathlib import Path
import json
from html import escape
out=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="488" viewBox="0 0 1000 488"><rect width="1000" height="488" rx="14" fill="#111B27"/><g font-family="Microsoft YaHei, sans-serif">']
def text(x,y,s,size=14,fill='#cedae5',align='start'):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{align}">{escape(s)}</text>')
def line(x,y,u,v,color='#324355',w=1):
    out.append(f'<path d="M{x} {y}L{u} {v}" stroke="{color}" stroke-width="{w}"/>')
def x(a):return 81+((a-60)/65)*872
def y(w):return 340-w*229
def cubic(a,b,c):
    t=min(1,max(0,(c-a)/(b-a)))
    return t*t*(3-2*t)
def weight(angle):
    r=cubic(74,95,angle);p=cubic(95,117,angle)
    return (r*(1-p),p)
text(40,43,'誓约 1.2D   /   右膝屈曲与裤面补形',24,'#ffffff')
text(40,74,'两个形态键只由当前关节角驱动。实战步号仅用来标出验证样本。',15)
for i in range(5):
    h=i/4
    line(81,y(h),953,y(h));text(64,y(h)+5,str(round(h*100))+'%',13,align='end')
for h in [60,74,84,95,106,117,125]:
    line(x(h),111,x(h),340,'#65768a' if h in [74,95,117] else '#263444')
    text(x(h),366,str(h)+'°',14,align='middle')
colors=['#60d5c6','#ffae64']
for i,label in enumerate(['浅屈 Gather','深压 Compression']):
    pts=' '.join('%.2f,%.2f'%(x(v/10.),y(weight(v/10.)[i])) for v in range(600,1251))
    out.append(f'<polyline points="{pts}" fill="none" stroke="{colors[i]}" stroke-width="4"/>')
    line(585+i*170,38,617+i*170,38,colors[i],4);text(628+i*170,43,label,15,colors[i])
for k,dx,dy in [(1111,-11,29),(894,-14,30),(593,-10,-22),(592,-27,32),(591,19,32)]:
    r=json.loads(Path(f'pose-{k}-0.json').read_text())
    a=r['angle'];i=0 if k in (1111,894) else 1
    assert abs(r['weights'][i]-weight(a)[i])<1e-6
    xp=x(a);yp=y(r['weights'][i])
    out.append(f'<circle cx="{xp}" cy="{yp}" r="5" stroke="{colors[i]}" stroke-width="3" fill="#111b27"/>')
    text(xp+dx,yp+dy,str(k),14,colors[i],align='middle')
line(42,394,958,394)
text(42,425,'74° 以内保持原样',16,'#f2f6fb')
text(333,425,'74° 至 95° 逐步收褶',16,'#60d5c6')
text(648,425,'95° 至 117° 平滑转入深压',16,'#ffae64')
text(42,458,'超过 117° 后保持深压权重 1。未验证更深的实际姿势。',14)
out.append('</g></svg>')
Path('weights.svg').write_text(''.join(out),'utf8')

