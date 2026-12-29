"""Layout and read-only verification of locally produced and referenced evidence."""
import json,struct,hashlib,re,os
from pathlib import Path
from PIL import Image
A=Path(__file__).resolve().parent
P=A.parents[2]
def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as file:
        for data in iter(lambda:file.read(262144),b''):h.update(data)
    return h.hexdigest()
def data(p):return json.loads(p.read_text('utf-8-sig'))
for k in ['04','61']:
    c=A/k/'revised'
    if not (c/'after.png').exists():continue
    imgs=[Image.open(c/f'{stage}.png').convert('RGB') for stage in ['before','after']]
    w,h=imgs[0].size
    assert imgs[1].size==(w,h)
    out=Image.new('RGB',(w*2+4,h),'#353331')
    out.paste(imgs[0]);out.paste(imgs[1],(w+4,0))
    out.save(c/'Studio_pair.png')
dest=A/'04'/'final'
def pair(paths,outname):
    imgs=[Image.open(p).convert('RGB') for p in paths]
    w,h=imgs[0].size
    assert all(im.size==(w,h) for im in imgs)
    out=Image.new('RGB',((w+4)*len(imgs)-4,h),'#353331')
    for i,img in enumerate(imgs):out.paste(img,(i*(w+4),0))
    out.save(dest/outname)
pair([dest.parent/'revised'/'before.png',dest/'after.png'],'Studio_pair.png')
pair([dest/f'expression_{stage}.png' for stage in ('before','after')],'expression.png')
pair([dest/f'grip_{i}.png' for i in range(3)],'grip.png')
final=data(dest/'validation.json')
assert final['exact_GLTF_surviving_positions_and_normals'] and final['readback_match'] and final['native']['zero_area_all']==final['glb']['zero_area_all']==0
for f,h in final['sha256'].items():assert digest(dest/f)==h,f
dest=A/'04'/'ready'
pair([dest.parent/'revised'/'before.png',dest/'after.png'],'Studio_pair.png')
pair([dest/f'seam_{stage}.png' for stage in ('before','after')],'seam.png')
pair([dest/f'grip_{i}.png' for i in range(3)],'grip.png')
report=data(dest/'validation.json')
assert report['exact_GLTF_surviving_positions_and_normals_except_contact_mesh'] and report['readback_match'] and report['native']['zero_area_all']==report['glb']['zero_area_all']==0
for f,h in report['sha256'].items():assert digest(dest/f)==h,f
links=re.findall('(?:href|src)="([^"]+)"',(A/'index.html').read_text('utf8'))
bad=[lnk for lnk in links if not lnk.startswith('#') and not (A/lnk).is_file()]
print('Links pending',bad)
records={}
for f in sorted(A.glob('??/evidence.json')):
    r=data(f)
    src=P/r['source']
    assert r['hash_in_original_report'] and r['face']['boundary_edges']==r['face']['overused_edges']==r['face']['zero_area']==0
    assert r['face']['euler']==2
    assert all((src.parent/name).is_file() for name in r['sha256'])
    assert digest(src)==r['sha256'][src.name],src
    records[f.parent.name]=r['source']
assert len(records)==18
for k in ['04','61']:
    c=A/k/'revised'
    doc=data(c/'validation.json')
    assert doc['readback_match'] and doc['source_preserved'] and doc['native']['triangles']==doc['glb']['triangles']
    for f,h in doc['sha256'].items():assert digest(c/f)==h,f
    src=P/records[k]
    assert digest(src.with_suffix('.blend'))==data(c/'changes.json')['blend_original']
assert not bad,bad
checks={}
for f in sorted(A.rglob('*')):
    if not f.is_file() or f.name=='manifest.json' or '__pycache__' in f.parts:continue
    if f.suffix=='.png':
        with Image.open(f) as im:im.verify()
        buf=f.read_bytes();off=8
        while off<len(buf):
            assert buf[off+4:off+8] not in (b'tEXt',b'iTXt',b'zTXt',b'eXIf',b'tIME'),f.name
            off+=12+struct.unpack_from('>I',buf,off)[0]
    if f.suffix in ('.md','.py','.json','.txt','.html','.ps1'):
        txt=f.read_text('utf8').lower()
        for s in [str(Path.home()),Path.home().as_posix(),os.environ.get('COMPUTERNAME','')]:
            if len(s)>4:assert s.lower() not in txt
    checks[f.relative_to(A).as_posix()]=digest(f)
manifest=dict(numbered_items=records,all_source_glb_hashes_rechecked=True,link_count=len(links),sha256=checks)
(A/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),'utf8')
print('Checked',len(checks),'files,',len(links),'references')
