"""Package local comparison page. No model reads, concatenation of old/new input, or network."""
from pathlib import Path
from html.parser import HTMLParser
import json,hashlib,html
from PIL import Image
here=Path(__file__).resolve().parent;d=here.parent;ref=d.parent/'pro_reference'
if (d/'index-initial.html').exists():
    # Keep the initial evidence immutable. The supplement publisher reads its pinned copy.
    import runpy
    runpy.run_path(str(here/'upgrade.py'),run_name='__main__')
    raise SystemExit(0)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def data(f):return json.loads(f.read_bytes())
before=data(ref/'manifest.json')
ordered=['palm','back','angle','web','mesh','front','side','rear','chest','knee','face','profile','eye','lip']
cards={};meta={'original_cameras':'../pro_reference/manifest.json','models':{},'hashes':{}}
prev={'04':('oldbolt','04 · 旧版','右后手 · 展指','art/maquette_refinements/face_audit/04/ready/Bolt.glb'),
      'oath':('oldoath','誓约 · 1.0','右手 · 半指握拳','art/playable/oath/oath.glb'),
      'echo':('oldecho','回响 · 1.0','右手 · 张掌','art/playable/echo/echo.glb'),
      '14':('14','14 · V4B','右手 · 展指','art/maquette_refinements/14/v4/Ronaldo.glb'),
      'rain':('rain','Rain','原姿 · 放松','.runs/next_fighters/pro_reference/rain_v34.blend'),
      'snow':('snow','Snow','原姿 · 放松','.runs/next_fighters/pro_reference/Snow v4.3/snow_v4.3.blend'),
      'ellie':('ellie','Ellie','原姿 · 张掌','.runs/next_fighters/pro_reference/ellie_v01.blend')}
latest={'bolt':('04','04 · 特写版','右后手 · 展指','art/maquette_refinements/04_hands/wrist/closeup/Bolt.glb','774728c79efd580ef540414d3af11424b56173b36d1a344f009b1245a0f0e577'),
        'oath':('oath','誓约 · 1.2C','右手 · 半指握拳','.codex/worktrees/8e98/全明星大乱斗/art/playable/oath_v12/fitted/micro/oath.glb','91b0634ce87e86ea3738409ff30dbb46eb1a9161f26e25476adb184fc6e157ad'),
        'echo':('echo','回响 · 1.2 掌垫','右手 · 张掌','.codex/worktrees/6a40/全明星大乱斗/art/playable/echo_v12/bearing/echo.glb','30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d')}
if (here/'extensions.json').is_file():
    for k,fields in data(here/'extensions.json').items():
        assert k not in latest and len(fields)==5 and fields[0] in prev
        latest[k]=fields
def check(file,h):
    assert sha(file)==h,file
    meta['hashes'][str(file.relative_to(d)) if file.is_relative_to(d) else str(file)]=h
for k,(code,label,pose,path) in prev.items():
    h=before[k]['source_sha256'];base='../pro_reference/images/'+k+'-'
    for t in ordered:check(d/(base+t+'.png'),before[k]['views'][t]['sha256'])
    cards[code]=dict(name=label,pose=pose,base=base,sha=h,extra='')
    meta['models'][code]=dict(source=path,sha256=h,camera='original_cameras#'+k)
for code,(k,label,pose,path,h) in latest.items():
    base='tiles/'+code+'/'
    m=data(d/base/'evidence.json')
    assert m['current']==h and m['old']==before[k]['source_sha256']
    same=[];different=[]
    for tag,cam in m['views'].items():
        f=d/base/(tag+'.png');check(f,cam['actual_sha256'])
        if tag in ordered:
            for key in ('center','span','axes','z_limit'):assert cam[key]==before[k]['views'][tag][key]
            previous=before[k]['views'][tag]['sha256']
        else:
            previous=cam['old-actual_sha256']
            check(d/base/('old-'+tag+'.png'),previous)
        (same if previous==cam['actual_sha256'] else different).append(tag)
        with Image.open(f) as im:
            assert im.size==((512,512) if tag=='mesh' else (408,408))
            if tag in ['front','side','rear']:
                n=im.width-1
                assert all(im.getpixel((i,j))==(31,42,54) and im.getpixel((j,i))==(31,42,54) for i in range(n+1) for j in (0,n))
            else:im.verify()
    assert all(t in m['views'] for t in ordered) and different
    cards[code]=dict(name=label,pose=pose,base=base,extra=base,sha=h,same=same)
    cards[prev[k][0]]['extra']=base+'old-'
    meta['models'][code]=dict(source=path,sha256=h,camera=base+'evidence.json',same=same,different=different)
    print(code,'identical',same,'changed',len(different))
for name,h in [('grip.png','b03dd0c1b501c49311162d83f986ebeb807a5da598346eab54d3004279de551d'),('mount.png','245bf7f55c12b0159bf75c5e5e3a589cfcc28732ea33b4373ecb3be437703b9f')]:
    check(d/name,h)
assert data(d/'tips.json')['current']['sha256']==latest['bolt'][-1]
for f in ['cuts.png','compare.png','tips.json']:meta['hashes'][f]=sha(d/f)
versions=''.join('<tr><td>'+row['name']+'</td><td><code>'+row['sha'][:12]+'</code></td><td>'+row['pose']+'</td></tr>' for row in cards.values())
(d/'evidence.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1),encoding='utf8')
text=lambda file:(here/file).read_text('utf8')
layout=text('layout.html').replace('@@assets@@',json.dumps(cards,ensure_ascii=False)).replace('@@script@@',text('viewer.js')).replace('@@versions@@',versions).replace('@@findings@@',text('findings.html'))
if 'ronaldo' in latest:
    layout=layout.replace("['14 V4B','normal','angle',['snow','bolt','14']]","['14 右手','normal','angle',['snow','14','ronaldo']]")
assert '@@' not in layout
class Check(HTMLParser):
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k=='data-compare':
                tag,*ids=v.split(' ')
                assert tag in ordered and len(ids)==len(set(ids))==3 and set(ids)<=set(cards),v
            if k in ('src','href') and not v.startswith(('https://','#')):
                assert (d/v.split('#')[0]).is_file(),v
Check().feed(layout)
(d/'index.html').write_text(layout,encoding='utf8')
print('ready',len(cards),'models',len(meta['hashes']),'matched records')
