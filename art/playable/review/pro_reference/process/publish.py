"""Assemble only after all true-size images exist. No server or remote imports."""
from pathlib import Path
import json,hashlib
from PIL import Image
import sys
draft='--preview' in sys.argv
temp=Path('.runs/next_fighters/skill-forward-art/pro-reference')
hands=['back','palm','angle','web','mesh']
here=Path(__file__).resolve().parent;out=here.parent;d=out/'images'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
roles=['rain','snow','ellie','04','14','echo','oath']
names=['Rain','Snow','Ellie','04 Bolt','14 v4','Echo','Oath']
limits=['围巾遮颈，手为静态原姿','衬衫遮肩，不调整绑定','旧版角色，不评粒子发','回头姿态，不和张掌同分','举臂庆祝定格，不测变形','忽略透明镜片，保留框体','戴套握拳，不评张指间隙']
rows='';manifest={}
for i,k in enumerate(roles):
    a=json.loads(((temp/'preview'/(k+'-drafthand.json')) if draft else (d/(k+'-hand.json'))).read_bytes())
    b=json.loads((d/(k+'-body.json')).read_bytes())
    assert a['source_sha256']==b['source_sha256']
    a['views'].update(b['views'])
    assert len(a['views'])==14
    for tag,cam in a['views'].items():
        file=(temp/'preview' if draft and tag in hands else d)/(k+'-'+tag+'.png')
        assert cam['sha256']==sha(file)
        with Image.open(file) as im:
            assert im.size==((160,160) if draft and tag in hands else ((512,512) if tag=='mesh' else (408,408)))
            im.verify()
    manifest[k]=a
    w=a['width'];f=a['views']['face']['span']/1.7;h=a['bounds'][1][1]-a['bounds'][0][1]
    rows+=f'<tr><td>{names[i]}</td><td>≈ {w*1000:.0f}</td><td>≈ {f*1000:.0f}</td><td>{h*1000:.1f}</td><td>{limits[i]}</td></tr>'
manifest['hand_status']='160px draft' if draft else '408px and 512px final'
manifest['sheets']={k:sha((temp if draft and k=='hand' else out)/(k+'.png')) for k in ['hand','body','face']}
manifest['scripts']={k.name:sha(k) for k in here.glob('*.py')}
(out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=1),encoding='utf8')
page=(here/'template.html').read_text('utf8').replace('@@metrics@@',rows).replace('@@notes@@',(here/'notes.html').read_text('utf8'))
if draft:
    url='../../../../'+temp.as_posix()+'/'
    page=page.replace('"hand.png"','"'+url+'hand.png"').replace("p.href='images/'","p.href=(['back','palm','web','mesh','angle'].includes(active)?'"+url+"preview/':'images/')").replace('并排查看同一部位','并排查看同一部位 · 手部暂用 160 px 试样')
assert '@@' not in page
(out/'index.html').write_text(page,encoding='utf8')
print('Verified 98 local views, 3 contact sheets hashed. index.html ready.')
