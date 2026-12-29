"""Publish revised local plates from locked initial manifest and approved supplements. No model loads."""
from pathlib import Path
from html.parser import HTMLParser
import hashlib,json
here=Path(__file__).resolve().parent
d=here.parent
def data(p):return json.loads(p.read_bytes())
def sha(p):
    with p.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def text(f):return (here/f).read_text('utf8')
def verified(p,h):
    assert sha(p)==h,p
    return h
initial=d/'index-initial.html'
verified(initial,'eb06b8e60b07a8f43bc0b8ecf92780afdf636a2abbff8553308c06fd408c391e')
base=d/'evidence.json'
meta={'initial':verified(base,'ff541e6ca8a9cfb206cf4a5a6e34560a2c99edde971c27e1a69ed1017783d52e'),'supplements':{},'images':{}}
cards=json.loads(initial.read_text('utf8').split('const assets=')[1].split(';\n')[0])
ref=data(d.parent/'pro_reference/manifest.json')
ordered=list(ref['14']['views'])
old={k.replace(chr(92),'/'):v for k,v in data(base)['hashes'].items()}
for k,card in cards.items():
    card['paths']={t:card['base']+t+'.png' for t in ordered}
    card['hash']={t:old[p] for t,p in card['paths'].items()}
cards['oath']['name']='誓约 · 1.2C 历史'
cards['bolt']['name']='04 · 特写版 7747'
cards['14']['name']='14 · V4B 旧件'
root='../../../maquette_refinements/'
path14=root+'14/v5/'
path04=root+'04_hands/wrist/closeup/knuckle/'
lid='../../oath_v12/lidfit/'
auth14=data(d/path14/'fingerprints.json')['sha256']
auth04=data(d/path04/'manifest.json')['sha256']
report=data(d/path04/'checks.json')
assert report['changed']==4000 and report['source_glb']==cards['bolt']['sha']
assert report['target_glb']==auth04['Bolt.glb']
def external(p,h):
    meta['images'][p]=verified(d/p,h)
for k,prior,role,folder,manifest,filename,expected,label,pose,permitted in [
 ('ronaldo','14','14',path14,auth14,'Ronaldo','fa527020a2650521c9bbbbcaade20215d498f76bac652598176ccef34dba01e3','14 · V5 双手','右手 · 展指',[20,21,23,24]),
 ('knuckle','bolt','04',path04,auth04,'Bolt','b51f875fb5c7700ca8d4992d5d87132c3dc7b43ebbd6d2fa657aa960ea9c11fe','04 · 右手精修','右后手 · 展指',[14])]:
    prefix='tiles/'+k+'/'
    ev=data(d/prefix/'delta.json')
    assert ev['old']==cards[prior]['sha'] and ev['current']==manifest[filename+'.glb']==expected
    assert ev['changed']==permitted and all(ev['meshes'][i]==ev['old_meshes'][i] for i in ev['meshes'] if int(i) not in permitted)
    routes={};reuse={};hashes={};author=[];same=[]
    for t in ordered:
        if t in ['eye','lip','face','profile']:
            p=cards[prior]['paths'][t];h=cards[prior]['hash'][t]
            reuse[t]='V4B' if k=='ronaldo' else '特写版'
        elif k=='knuckle' and t in ('palm','angle','back'):
            p=folder+t+'.png';h=manifest[t+'.png'];external(p,h);author.append(t)
        else:
            p=prefix+t+'.png';cam=ev['views'][t];h=cam['actual_sha256']
            for f in ['center','axes','span','z_limit']:assert cam[f]==ref[role]['views'][t][f]
            assert len(h)==64 and (d/p).stat().st_size>1024
            meta['images'][p]=h
        routes[t]=p;hashes[t]=h
        if h==cards[prior]['hash'][t]:same.append(t)
    assert len(ev['views'])+len(author)==10 and not set(author)&set(ev['views'])
    cards[k]=dict(name=label,pose=pose,paths=routes,hash=hashes,sha=expected,reuse=reuse,author=author,same=same)
    meta['supplements'][k]=dict(glb=folder+filename+'.glb',sha256=expected,blend=manifest[filename+'.blend'],camera=prefix+'delta.json',prior=prior,views=routes,same=same,author=author,reuse=reuse)
    print(k,'read from author',author,'same',same)
for p in ['Hand_Left.png','Hand_Right.png','Body.png']:external(path14+p,auth14[p])
external(path04+'sections.png',auth04['sections.png'])
audit='../../../../tooling/next_fighters/anatomy_review/'
external(audit+'fourteen_profiles_fa527020.png','e5e5ed9e77c820a4a39c6efc819cf91d1a544f0371ef3c1425df78bab8b72c05')
eyes={p:h for h,p in (line.split(None,1) for line in (d/lid/'SHA256SUMS.txt').read_text('utf8').splitlines() if line.strip())}
eye='406a4aac4623171d0478d0ac028c31b19e42d16f9731192f8b9e80d784a3a797'
diff=data(d/lid/'delta.json')
assert diff['after']==eye==eyes['oath.glb'] and diff['before']==cards['oath']['sha'] and diff['blend']==eyes['oath.blend']
assert diff['blend']=='6c9ec7cdb4feed408d81cb8a03d2b3d1279bbf88833ba1e7788f42f03f5d2a5f'
for p in ['open.png','closed.png','impact.png','gaze.png','delta.json']:external(lid+p,eyes[p])
ind=data(d/audit/'lidfit_406a4aac.json')
assert ind['glb']['sha256']==eye
frames={(x['step'],x['mirror'],x['side']):(x['white_px2'],x['iris_px2']) for x in ind['frames']}
assert all(frames[487,m,'R']==(0,0) for m in [False,True]) and [round(x,2) for x in frames[65,False,'R']]==[134.94,48.83]
meta['images'][audit+'lidfit_406a4aac.png']=sha(d/audit/'lidfit_406a4aac.png')
meta['supplements']['lidfit']=dict(prior='oath',glb=lid+'oath.glb',sha256=eye,blend=diff['blend'],camera=lid+'camera.json',angles=lid+'angles.json',scope='Author closeups only, no substitution in 1.2C plates')
meta['supplements']['echo']=dict(glb='../../echo_v12/bearing/echo.glb',sha256=cards['echo']['sha'])
auth=''.join(f'<figure><a class="plate scroll" href="{path14}{k}.png"><img loading="lazy" src="{path14}{k}.png" alt="{s}"></a><figcaption>{s}</figcaption></figure>' for k,s in [('Hand_Right','人物右手'),('Hand_Left','人物左手'),('Body','着装与站姿')])
versions=''.join('<tr><td>'+row['name']+'</td><td><code>'+row['sha'][:12]+'</code></td><td>'+row['pose']+'</td></tr>' for row in cards.values())
versions+='<tr><td>誓约 · 1.2D 正式</td><td><code>'+eye[:12]+'</code></td><td>独立睁闭眼与受击近景</td></tr>'
layout=text('layout.html')
for k,v in [('assets',json.dumps(cards,ensure_ascii=False)),('script',text('viewer.js')),('versions',versions),('findings',text('findings.html')),('revisions',text('revisions.html')),('author14',auth),('eyes',text('eyepanel.html')),('lids',lid)]:
    assert '@@'+k+'@@' in layout,k
    layout=layout.replace('@@'+k+'@@',v)
assert '@@' not in layout
class Check(HTMLParser):
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k=='data-compare':
                t,*ids=v.split(' ')
                assert t in ordered and len(ids)==len(set(ids))==3 and set(ids)<=set(cards),v
            if k in ('src','href') and v.startswith('#'):assert 'id="'+v[1:]+'"' in layout,v
            if k in ('src','href') and not v.startswith(('https://','#')) and v!='supplement.json':
                assert (d/v).is_file(),v
Check().feed(layout)
(d/'supplement.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1),encoding='utf8')
(d/'index.html').write_text(layout,encoding='utf8')
print('models',len(cards),'plus lidfit, evidence',len(meta['images']))
