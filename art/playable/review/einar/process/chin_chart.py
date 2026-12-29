from pathlib import Path
out=Path(__file__).resolve().parent.parent
def plot():
    import json
    rows=json.loads((out/'chin.json').read_bytes())
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="694" viewBox="0 0 1200 694"><rect width="1200" height="694" rx="16" fill="#132131"/><g font-family="Microsoft YaHei, sans-serif" fill="#edf1f3">']
    def text(x,y,s,size=17,c='#bed1df'):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}">{s}</text>')
    text(30,44,'靠近中线看颌面　/　原始几何截线',26,'#ffffff')
    text(670,42,'X = −0.105 F　 ·　向右为前　 ·　两轴等比例',17)
    for i,(title,color) in enumerate([('Einar　头部基础面','#9de9d2'),('Oath　皮肤和下颌层','#ffc483'),('截线叠看','#fff')]):
        x=227+i*377
        text(x-140,92,title,21,color)
        parts.append(f'<defs><clipPath id="plot{i}"><rect x="{x-159}" y="108" width="318" height="480"/></clipPath></defs>')
        for yy in range(-7,-1):
            y=-38-yy*880
            parts.append(f'<path d="M{x-160} {y} h320" stroke="#3d5669" stroke-width="1"/>')
            if i==0:text(12,y+5,f'{yy*.1:.1f}',15)
        for xx in [-88,0,88]:parts.append(f'<path d="M{x+xx} 108 v480" stroke="#364c60" stroke-dasharray="5 6"/>')
        parts.append(f'<circle cx="{x}" cy="138" r="4" fill="#fff"/>')
        for j,d in enumerate(rows.values()):
            if i<2 and i!=j:continue
            coords=' '.join(f'M{x+(a[0]-d["depth_anchor"])*880:.3f} {-38-a[1]*880:.3f} L{x+(b[0]-d["depth_anchor"])*880:.3f} {-38-b[1]*880:.3f}' for a,b in d['segments'])
            col=['#9de9d2','#ffc483'][j]
            parts.append(f'<path clip-path="url(#plot{i})" fill="none" stroke="{col}" stroke-width="2.5" stroke-linecap="round" d="{coords}"/>')
        text(x-133,612,'−0.10 F               0                +0.10 F',14)
    text(30,650,'白点为眼线下 0.20 F 的前表面锚点。实际边线相交后连接，保留内壁和分件线。纵轴按参考眼线计。',17)
    text(30,678,'Einar Rig (CC-BY) Blender Foundation | studio.blender.org     ·     studio.blender.org/characters/einar/v1/     ·     CC BY 4.0     ·     Local cross-sections',14)
    parts.append('</g></svg>')
    (out/'chin.svg').write_text(''.join(parts),encoding='utf8')
if __name__=='__main__':plot()
