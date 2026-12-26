"""Run python -B -X utf8 verify_overview.py [project_root] [--baseline old.json] [--snapshot new.json].
Requires trusted local project with original EXEs, BLEND files, Python >=3.11, lxml and Node.js.
CPU-only DOM and media state simulation. No browser, media playback, GPU or filesystem writes
except a requested NEW JSON snapshot. Snapshots contain relative image paths, hashes and IDs.
Compare against a known-good snapshot for deltas. Approval records, not snapshots, gate new pieces.
"""
from pathlib import Path
from lxml import html
from urllib.parse import urlsplit,unquote
import json, re, hashlib,struct,zlib,collections,mmap
import subprocess,sys
if not __debug__:raise SystemExit("Use Python without -O")
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('root',type=Path,nargs='?')
parser.add_argument('--baseline',type=Path)
parser.add_argument('--snapshot',type=Path)
parser.add_argument('--locked',action='store_true',help='Require the approved 18-piece delivery and image lists')
parser.add_argument('--archive',action='store_true',help='Implies --locked. Report missing local originals, reject changed bytes.')
args=parser.parse_args()
if args.archive:args.locked=True
if args.root:
 root=args.root.resolve(strict=True)
else:
 root=next((d for d in (*Path(__file__).resolve().parents,Path.cwd()) if (d/'成果总览.html').is_file()),None)
 if root is None:parser.error('Supply project root')
if args.snapshot and (args.snapshot.suffix.lower()!='.json' or args.snapshot.exists()):
 parser.error('Snapshot must be a new .json file')
def digest(f):
 with f.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def read(f):return f.read_text(encoding='utf-8-sig')
def read_json(f):return json.loads(read(f))

from functools import lru_cache
digest=lru_cache(None)(digest)
here=Path(__file__).resolve().parent
skipped=set()
ledger=read_json(here/'delivery-18.json') if args.locked else {'local':{},'checked':{}}
if args.locked:
 if args.baseline:parser.error('Use --baseline for a delta report or --locked for the archived version')
 args.baseline=here/'overview-18.json'
 assert digest(args.baseline)=='0c54f1b386ff9613eabe52c0f708a109c5730314e3d74d40b7452dbcc3bbe510'
 assert digest(here/'delivery-18.json')=='3877e7deca4df2eb81cff30c1ec9d168e03dabd3a2e1b9a1c65496588ddeb16c'
 frozen=root/'candidates/f0d3fa29/game'
 assert digest(frozen/'visual/overlay.gd')=='95a5579c7788464d9e78bf397c5bc58fc8c7f27111c755d9104f0a1a5add3cd9'
 assert digest(frozen/'INTERFACE.md')=='ad3203735fa74009b9d4506ceb244dbc8d59c58c5f0c1c3c9f66d5a5bd3fa485'
 assert digest(root/'docs/demo/RC-f0d3fa29/notes/guide.patch')=='54d89cfd71356ab926b02d8b368de67f2eccce3f785d1c8fc32d984089ca767a'
 # The handoff kept two pre-refinement preview hashes. Correct only these two
 # in memory using the signed-off 02 inventory and the pinned image list.
 inventory=root/'docs/静态美术本地保留-02-14-43.json'
 assert digest(inventory)=='b9d9f82c00e0a744036f1499f9357ae69f8bd90299010a5fa9c546d3e625c487'
 originals={r['original']:r for r in read_json(inventory)}
 locked_images=read_json(args.baseline)['images']
 for view in ('Studio','Detail'):
  rel=f'art/maquettes/yu/YuTao_{view}.png'
  row=originals[rel]
  info=ledger['local'][rel]
  assert info['archive']==row['archive'] and info['bytes']==row['size']
  assert info['sha256']==row['sha256']==row['archive_sha256']==locked_images[row['archive']]
  info.update(kind='same_bytes',archive_sha256=row['archive_sha256'])
 print('02 Studio / Detail: verified revised preview hashes against the 02 inventory')
 for rel,h in ledger['checked'].items():
  p=(root/rel).resolve()
  assert p.is_relative_to(root) and p.is_file() and digest(p)==h,rel
 for rel,info in ledger['local'].items():
  p=(root/rel).resolve()
  assert p.is_relative_to(root)
  if 'archive' in info:
   alt=(root/info['archive']).resolve()
   assert alt.is_relative_to(root) and digest(alt)==info['archive_sha256'],rel
  if args.archive and not p.exists() and not (root/rel).is_symlink():
   skipped.add(rel)
  else:
   assert p.is_file() and p.stat().st_size==info['bytes'] and digest(p)==info['sha256'],rel
 print('Expected local originals:',len(ledger['local']),'absent in archive:',len(skipped),collections.Counter(ledger['local'][p]['kind'] for p in skipped))
 if skipped:
  copies=sum(ledger['local'][p]['kind']=='same_bytes' for p in skipped)
  print('Restorable from identical previews:',copies,'Require original local files:',len(skipped)-copies)
  for rel in sorted(skipped):print('Missing',ledger['local'][rel]['kind'],rel)

def local_hash(rel):
 if rel in skipped:return ledger['local'][rel]['sha256']
 return digest(root/rel)

def link_available(path):
 if not path.is_relative_to(root):return False
 if path.is_dir():return True
 if path.exists():return path.is_file() and path.stat().st_size>0
 rel=path.relative_to(root).as_posix()
 return rel in skipped or (rel+'/Meme-Mayhem.exe' in skipped)

source=root/"成果总览.html"
raw=source.read_text(encoding="utf-8-sig")
page=html.fromstring(raw)
assert not re.search(r'(night_game|\.runs/|\.worktrees/|<iframe|<audio|<canvas|<script [^>]*src|@import|https?://(?!www\.w3\.org/)|requestAnimationFrame|setInterval|\.play\()',raw)
assert raw.count('{')==raw.count('}')
assert len(page.xpath('//*[@id]'))==len(set(page.xpath('//@id')))
assert page.get_element_by_id('shotVersion').text=='补键修正前的 Plus 实机截图'
assert '420b97fa' in raw and 'c29c9302' in raw and '3cf6bdc1' in raw
manifest=root/'docs/demo/Plus-渲染核验清单.json'
exe='dist/Meme-Mayhem/Meme-Mayhem.exe'
build=local_hash(exe)
assert build==json.loads(manifest.read_text(encoding="utf-8-sig"))['发行与回退 SHA-256'][exe] and build[:8]=='420b97fa'
rc=read_json(root/'docs/demo/RC-f0d3fa29/verification.json')
candidate=rc['executable']
assert rc['source'].startswith('f0d3fa29') and candidate=='dist/Meme-Mayhem-RC-f0d3fa29/Meme-Mayhem.exe'
assert rc['sha256']==local_hash(candidate)=='51635092d7c64be0228e7251449eac016ca330abc2d4507e8566f7411344ac9a'
assert rc['bytes']==116258080 and (candidate in skipped or (root/candidate).stat().st_size==rc['bytes'])
assert rc['runtime']['vsync_mode']==1 and rc['runtime']['cap']==60 and rc['runtime']['physical_fps'] is None
for name,link,field in [(exe,'dir','path'),(candidate,'rcDir','rcPath')]:
 d=Path(name).parent
 assert page.get_element_by_id(link).get('href')==d.as_posix()+'/'
 assert page.get_element_by_id(field).get('value')==d.as_posix().replace('/','\\')
 assert page.get_element_by_id(field).get('readonly') is not None
assert not re.search(r'(?:location(?:\.href)?\s*=|window\.open|\.exe\b[^<]*\.click\(|<form\b|http-equiv=["\x27]refresh)',raw,re.I)
for rel in (exe,candidate):
 print('Record only, EXE missing:' if rel in skipped else 'EXE bytes verified:',rel,local_hash(rel))
roster=html.fromstring((root/'design/人物检索.html').read_text(encoding='utf-8'))
assert len(roster.xpath('//article'))==100
links=page.xpath('//@href|//@src|//@poster')
targets=set()
for attr in links:
 u=urlsplit(attr);assert not u.scheme and not u.netloc and not attr.endswith('.exe'),attr
 if u.path:
  target=(root/unquote(u.path)).resolve()
  assert link_available(target),attr
  targets.add(target)
 if u.fragment:
  doc=roster if u.path else page
  assert len(doc.xpath('//*[@id=$name]',name=u.fragment))==1,attr

for f in targets:
 if f.relative_to(root).as_posix() in skipped:continue
 if f.suffix=='.png':
  with f.open('rb') as fh:
   assert fh.read(8)==b'\x89PNG\r\n\x1a\n'
   while True:
    n,typ=struct.unpack('>I4s',fh.read(8))
    crc=zlib.crc32(typ)
    tail=b''
    while n:
     data=fh.read(min(n,65536))
     assert data,f
     if typ in (b'tEXt',b'iTXt') and 'maquettes' in f.parts:
      assert not re.search(br'[A-Za-z]:[/\\]',tail+data),f
      tail=data[-2:]
     crc=zlib.crc32(data,crc)
     n-=len(data)
    assert struct.unpack('>I',fh.read(4))[0]==crc,f
    if typ==b'IEND':break
   assert not fh.read(1),f
 if f.suffix=='.glb':
  with f.open('rb') as fh:
   sig,v,sz,j,kind=struct.unpack('<4sIII4s',fh.read(20))
   assert sig==b'glTF' and kind==b'JSON' and v==2 and sz==f.stat().st_size
   obj=json.loads(fh.read(j));assert obj.get('meshes') and not obj.get('animations') and not obj.get('skins'),f
 if f.suffix=='.blend':
  with f.open('rb') as fh:
   hdr=fh.read(12)
   assert hdr.startswith((b'BLENDER',b'\x28\xb5\x2f\xfd',b'\x1f\x8b')),f
pieces=page.xpath('//article[@class="piece"]')
board=read(root/"design/角色交接看板.md")
known=set(re.findall(r"角色交接记录/(\d+)/美术验收\.json",next(l for l in board.splitlines() if "件独立静态美术样稿通过" in l)))
shown=[p.get('data-num') for p in pieces]
assert len(known)==len(shown) and known==set(shown),(known,shown)
static_rows={m[1]:m[0] for m in re.finditer(r'^\| (\d+) [^\n]+? \| 静态 \| [^\n]*',board,re.M)}
drafts=page.xpath('//a[@class="draftPic"]')
draft_ids=[p.get('data-num') for p in drafts]
assert len(set(draft_ids))==len(drafts) and not set(draft_ids).intersection(shown)
assert set(draft_ids+shown)==set(static_rows),(set(static_rows),set(draft_ids+shown))
assert page.get_element_by_id('boardCount').text==str(len(static_rows))
assert page.get_element_by_id('sculptureCount').text==str(len(known))
assert not page.xpath('//*[@id="concepts"]//a[@download]')
for a in drafts:
 n=a.get('data-num');ref=a.get('href')
 assert ref.startswith('art/concepts/') and ref in static_rows[n] and '仅概念手板' in a.get('data-title')
 assert roster.get_element_by_id('fighter-'+n).xpath('h2')[0].text in a.text_content()
 assert digest(root/ref)==read_json(root/'design/角色交接记录'/n/'概念组.json')['输出'][ref]
assert len(page.xpath('//a[@download]'))==2*len(shown)+1
assert len(page.xpath('//*[@id="pair"]//img[@loading="lazy" and not(@src)]'))==3
assert not page.xpath('//article[@class="piece" and @hidden]')
assert not page.xpath('//video[@autoplay]|//a[contains(@href,".exe")]')
assert page.xpath('//nav/a/@href')==['#watch','#moves','#library','#demo']
for url in ('docs/demo/出招与反制.html','docs/demo/新手战术.md','design/人物检索.html','docs/demo/README.md'):
 assert page.xpath('//a[@href=$u and not(ancestor::*[@hidden])]',u=url),url
assert len(page.xpath('//noscript//a'))==5 and '#gallery:not([data-ready])' in raw
checked=previews=0
config=read_json(root/'design/角色交接配置.json')
def png_without_text(f):
 with f.open("rb") as stream:
  stream.read(8)
  h=hashlib.sha256()
  while True:
   n,k=struct.unpack('>I4s',stream.read(8))
   if k in (b'tEXt',b'iTXt',b'zTXt'):
    stream.seek(n+4,1)
    continue
   h.update(k)
   n+=4
   while n:
    chunk=stream.read(min(65536,n))
    assert chunk,f
    h.update(chunk)
    n-=len(chunk)
   if k==b'IEND':return h.digest()
assert page.get_element_by_id('pieceCount').text==str(len(pieces))
for p in pieces:
 n=p.get('data-num')
 assert p.get('data-name')==roster.get_element_by_id('fighter-'+n).xpath('h2')[0].text
 assert p.get('data-meme')==roster.get_element_by_id('fighter-'+n).xpath('h3')[0].text
 hrefs=p.xpath('.//a/@href')
 assert 'design/人物检索.html#fighter-'+n in hrefs
 imgs=p.xpath('.//a[@class="preview"]/@href')
 assert len(imgs)>=4 and p.get('data-name') in imgs[0] and '三视图' in imgs[0]
 assert len({a.split('/')[2] for a in hrefs if 'maquettes/' in a})==1
 assert imgs[0] in static_rows[n],(n,imgs[0])
 assert digest(root/imgs[0])==config[n]['概念基准'],n
 assert sum(l.endswith('.glb') for l in hrefs)==sum(l.endswith('.blend') for l in hrefs)==1
 folder=root/'design/角色交接记录'/n
 audit=read_json(folder/'美术验收.json')
 assert audit['状态']=='通过' and audit['姓名']==p.get('data-name') and audit['用户确认'] is False
 matched={item.replace('/preview/','/') for item in hrefs if item.startswith('art/maquettes/') and item.endswith(('.png','.glb','.blend'))}
 assert matched==set(audit['输入']),(n,matched.symmetric_difference(audit['输入']))
 glb=next(root/l for l in hrefs if l.endswith('.glb'))
 with glb.open('rb') as f:
  header=f.read(20)
  model=json.loads(f.read(struct.unpack_from('<I',header,12)[0]))
 report=read_json(root/audit['校验报告'])
 stats=report.get('native',report)
 if 'imported_glb' in report:
  assert report['static'] and stats==report['imported_glb'],n
 assert (len(model['meshes']),len(model['materials']))==(stats['meshes'],stats['materials']),n
 primitives=[q for mesh in model['meshes'] for q in mesh['primitives']]
 assert all(q.get('mode',4)==4 and not q.get('targets') for q in primitives)
 assert sum(model['accessors'][q['indices']]['count'] for q in primitives)==stats['triangles']*3,n
 for item,h in audit['输入'].items():
  assert local_hash(item)==h,(n,item)
  if item in skipped:continue
  if item not in hrefs:
   ref=next(l for l in hrefs if l.replace('/preview/','/')==item)
   assert png_without_text(root/ref)==png_without_text(root/item),item
   previews+=1
  checked+=1
 concept=folder/'概念组.json'
 if concept.exists():
  refs=read_json(concept)['输出']
  assert digest(root/imgs[0])==refs[imgs[0]],n
  checked+=1
 assert p.xpath('h3/span[@class="fallbackName"]')[0].text.strip()==n+" · "+p.get("data-name")
print("看板和展厅",shown,"逐件交付摘要",checked,"同图预览",previews)
print('链接和路径引用',len(links),'独立本地目标',len(targets),collections.Counter(f.suffix for f in targets))



v,=page.xpath('//video')
assert not v.xpath('@autoplay|@muted|@loop') and v.get('preload')=='none' and len(v.xpath('@controls|@playsinline'))==2
assert v.get('poster').endswith('/night/step-0126.png') and v.get('src').endswith('Night-Market-SFX.mp4')
assert len(page.xpath('//div[@class="lessons"]//img[@loading="lazy"]'))==9
assert not any(k in page.get_element_by_id('oldKeys').text_content() for k in ['F4','F5','3cf6bdc1','f0d3fa29'])
assert all(k in page.get_element_by_id('rcKeys').text_content() for k in ['F1','F3','F4','F5','2P','1P','f0d3fa29'])
assert all(t in raw for t in ('历史实机回放','Windows 141','未签名','核显复测已暂停'))
assert all(t not in raw for t in ('9a0c9e3d','cf7056f9'))
assert len(page.xpath('//section[@id="demo"]//a[@class="dir"]'))==2
if args.locked:
 old_keys=page.get_element_by_id('oldKeys').text_content()
 new_keys=page.get_element_by_id('rcKeys').text_content()
 assert all(x in old_keys for x in ('J → J → K','默认接普通重击','按住 5 防御','S＋I'))
 assert all(x in new_keys for x in ('11 课','誓约 5 课','回响 6 课','末课再按 F5 隐藏','S＋I','S＋K','5 防御'))
 assert '两个版本都未保证图形稳定' in page.get_element_by_id('demo').text_content()
 assert len(shown)==18 and not draft_ids
readme=root/'docs/demo/night/README.md'
s=readme.read_text(encoding='utf-8')
urls=re.findall(r'\]\(([^)]+)\)',s)
assert all(link_available((readme.parent/url).resolve()) for url in urls)
assert 'f0d3fa29' in s and '420b97fa' in s and 'c29c9302' in s and '3cf6bdc1' in s
assert not re.search(r'[A-Z]:[\\/]|file://|https?://',s+raw)
assert all(p in targets for p in readme.parent.glob('*.png'))
plus=readme.parent.parent/'README.md'
plus_text=read(plus)
plus_urls=re.findall(r'\]\(([^)]+)\)',plus_text)
assert all(link_available((plus.parent/url).resolve()) for url in plus_urls)
if args.locked:
 assert all(t in plus_text for t in ('141','J → J → K','未立重击誓言','↓＋5','S＋I'))
 assert all(t in s for t in ('141','F5','蹲防扫腿','S＋K'))
print('说明文件链接',len(urls),'+',len(plus_urls),'视频与版本隔离检查通过')


assert '@media(min-width:681px) and (max-width:890px)' in raw and '@media(max-width:680px)' in raw and '@media(max-width:400px)' in raw
assert 'repeat(3,minmax(0,1fr))' in raw and 'repeat(2,minmax(0,1fr))' in raw
sizes=[(320,568),(360,800),(375,667),(390,844),(412,915),(430,932),(568,320),(667,375),(680,780),(681,870),(768,1024),(820,1180),(890,788),(891,756),(1024,768),(1080,840),(1249,768),(1250,800),(1280,720),(1366,768),(1440,900),(1536,864),(1920,1080)]
def checkwidth(w,h):
 edge=14 if w<=400 else 20 if w<=680 else .04*w if w<=1080 else min(94,max(22,.05*w))
 avail=min(1500,w)-2*edge
 nc=2 if w<=680 else 3
 gap=7 if w<=680 else 10
 tile=(avail-gap*(nc-1))/nc
 name=tile-(10 if w<=680 else 8 if w<=890 else 66)
 # The compact two-column selector explicitly allows long names to wrap.
 char=14 if w<=680 else 15 if w<=890 else 16
 width_in_chars=int(name//char)
 assert width_in_chars>=8,(w,tile,name)
 longest=max(len(p.get("data-name")) for p in pieces)
 if longest>width_in_chars:
  assert '.artist b,.artist small{overflow-wrap:anywhere}' in raw and longest<=2*width_in_chars,(w,longest)
 keys=avail if w<=890 else avail*.95*.46
 pcol=keys*(.305 if w<=680 else .29)
 assert pcol>(70 if w<=680 else 85),(w,pcol)
 row=avail-31 if w<=680 else avail-47 if w<=890 else avail*.95*.54-47
 key=14 if w<=680 else 15
 minrow=(42 if w<=400 else 56)+5*key*.94*(1.68 if w<=400 else 1.85)+key*4+9*(4 if w<=680 else 7)
 assert row>=minrow,(w,row,minrow)
 frame=.96*w
 assert frame>=2*84+42+76 and .96*h-144>=156,(w,h)
 stage=(avail-7)/2 if w<=680 else (avail-12)/2 if w<=890 else (avail-24)/2.9
 assert stage>=142,(w,stage)
 if w<=680:
  assert (avail-24)/5>=53
 reel=avail if w<=890 else avail*(.97*.65 if w<=1080 else .96*.66)
 font=13 if w<=360 else 14 if w<=680 else 15
 inside=reel-(3+(12+5 if w<=360 else 16+7 if w<=680 else 24+10)+2*font*.9)
 assert inside>=17*font,(w,inside)
 card=(avail-14)/2 if w>680 else avail
 inner=card-2-2*min(24,max(15,.017*w))
 assert inner>=240 and (w<=890 or inner-125>=208),(w,inner)
 cols=3 if w<=680 else 6
 assert (reel-5*(cols-1))/cols>=72,w
 lessons=1 if w<=540 else 2 if w<=890 else 3
 assert (avail-22*(lessons-1))/lessons>=225,w
 return [name,pcol,row-minrow,stage]
s=[checkwidth(w,h) for w,h in sizes]
print('静态宽度预算',len(s),'组，最小值 / 人名区、按键列、最长连段余量、对照图宽度',[round(min(x)) for x in zip(*s)])
for w in range(320,2049):checkwidth(w,700)
print("320至2048像素逐宽度预算通过")

bookfile=root/'docs/demo/出招与反制.html'
assert digest(bookfile)=='4ca0b6c6841f66bebe2d62d8a42d2e9e5bf842531595d84403f274c281a5eb45'
doc=html.fromstring(read(bookfile))
for url in doc.xpath('//@href|//@src'):
 assert url.startswith('#') and doc.get_element_by_id(url[1:]) is not None
book=json.loads(doc.get_element_by_id('data').text)
assert book['fingerprint'].startswith('3cf6bdc1') and len(book['moves'])==59
assert len({m['id'] for m in book['moves']})==59 and sum(m['group']=='连段' for m in book['moves'])==11
assert digest(root/v.get('src'))=='a6be8266c7d926edce102bb09902c4d9e9cc597f96d2610d04338df79263d263'
# Capture metadata only. Never start a player, codec or game.
import csv

import struct
def inspect_movie(path):
 with path.open('rb') as stream:
  data=mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ)
 def u32(i): return struct.unpack_from('>I',data,i)[0]
 def boxes(start,end):
  out=[]
  while start<end:
   size,tag=struct.unpack_from('>I4s',data,start);offset=8
   if size==1:size=struct.unpack_from('>Q',data,start+8)[0];offset+=8
   assert size>=offset and start+size<=end
   out.append((tag,start+offset,start+size))
   start+=size
  return out
 def children(atom):return boxes(atom[1],atom[2])
 def get(atoms,tag):
  match,=[a for a in atoms if a[0]==tag]
  return match
 top=boxes(0,len(data));movie=children(get(top,b'moov'))
 tracks={}
 for atom in movie:
  if atom[0]!=b'trak':continue
  sub=children(atom)
  m=children(get(sub,b'mdia'))
  typ=data[get(m,b'hdlr')[1]+8:get(m,b'hdlr')[1]+12].decode()
  st=children(get(children(get(m,b'minf')),b'stbl'))
  codec=get(st,b'stsd')[1]+12
  head=get(m,b'mdhd')[1]
  assert data[head]==0
  scale,duration=struct.unpack_from('>II',data,head+12)
  samples=u32(get(st,b'stsz')[1]+8)
  t=get(sub,b'tkhd')[2]
  assert typ not in tracks and scale>0
  tracks[typ]=(data[codec:codec+4].decode(),samples,duration/scale,u32(t-8)>>16,u32(t-4)>>16)
 return tracks,data,top,movie

tracks,data,top,movie=inspect_movie(root/v.get('src'))
assert tracks['vide']==('avc1',300,20.0,1280,720)
assert set(tracks)=={'vide','soun'} and tracks['soun'][0]=='mp4a' and abs(tracks['soun'][2]-20)<0.03
assert not re.search(rb'(?i)([A-Z]:[/\\]+users[/\\]|file:///|\.codex[/\\])',data)
data.close()
selection=list(csv.DictReader(read(readme.parent/'selection.csv').splitlines()))
chosen={Path(s['建议接入路径']).name:s['SHA256'] for s in selection}
assert len(selection)==len(chosen)==10
assert set(chosen)=={p.name for p in readme.parent.glob('*.png') if not p.name.startswith('step-')}
for name,h in chosen.items():assert digest(readme.parent/name)==h,name
print('Movie container: H.264, 1280x720, 300 frames / 20 s, MP4 audio. 10 teaching PNG checksums OK.')

frames=[20,66,103,187,218,251]
assert [int(i) for i in page.xpath('//@data-frame')]==frames
assert [float(i) for i in page.xpath('//@data-time')]==[round(i/15,2) for i in frames]
assert [float(i) for i in page.xpath('//@data-rate')]==[.5,1]
assert not page.xpath('//video//*') and page.get_element_by_id("coach").getparent().tag=="figcaption"
assert 'document.addEventListener(' not in page.xpath('//script')[0].text
assert 'requestVideoFrameCallback' not in raw
cap=root/'.runs/highlights'
src=cap/'video-c29c9302'
def tsv(f):return list(csv.DictReader(read(f).splitlines(),delimiter='\t'))
if (src/'manifest.tsv').is_file():
 manifest=tsv(src/'manifest.tsv')
 assert len(manifest)==300
 assert all(int(row['frame0'])==i and int(row['step'])==4*i+2 and abs(float(row['time_sec'])-i/15)<1e-6 for i,row in enumerate(manifest))
 assert [int(manifest[i]['step']) for i in frames]==[82,266,414,750,874,1006]
 for step in [126,1102]:
  fn=f'step-{step:04d}.png'
  assert digest(src/fn)==digest(readme.parent/fn)
 events=tsv(cap/'sfx-c29c9302/events.tsv')
 assert all(abs(float(e['seconds'])-(int(e['step'])-2)/60)<1e-7 for e in events)
 log=read(src/'draw3.log')
 for step,kind,hp in [(126,'guard','100,100'),(165,'guard','100,100'),(282,'hit','100,79'),(411,'vow','95,79'),(487,'hit','82,79'),(594,'guard','82,79'),(617,'hit','74,79'),(750,'charge','59,79'),(803,'hit','41,79'),(874,'cue','41,79'),(894,'guard','39,79'),(1005,'vow','39,79'),(1086,'cue','39,79'),(1090,'guard','39,79'),(1099,'hit','39,62')]:
  assert any(int(e['step'])==step and e['kind']==kind and e['hp1_after']+','+e['hp2_after']==hp for e in events),step
  assert re.search(rf'^{step:04d}\|.*\|fight\|{hp}\|',log,re.M),step
 inputs=[r.split('\t') for r in read(src/'keys.tsv').splitlines()[1:]]
 for step,key in [(126,'I'),(165,'I'),(594,'5'),(609,'1'),(750,'2+3'),(874,'3'),(894,'I'),(1000,'S+L'),(1086,'I')]:
  assert any(int(a)<=step<=int(b) and k==key for a,b,k in inputs),step
 print('300 sampled frame records, event timings, inputs and two stills OK')
else:print('SKIP local capture records unavailable')
def pack(n):
 return [str(n.tag),dict(n.attrib),n.text_content().strip() if n.tag in ('a','b','small','strong','span','button','script') else '',[pack(c) for c in n if isinstance(c.tag,str) and (c.tag!='script' or c.get('id')=='data')]]
spec=dict(tree=pack(page),js=page.xpath("//script")[0].text,href=source.as_uri(),oldDir=str((root/exe).parent),newDir=str((root/candidate).parent),draftCount=len(drafts),book=pack(doc),bookjs=doc.xpath('//script[not(@type)]')[0].text)
mock=r"""const assert=require("node:assert/strict"),vm=require("node:vm"),spec=JSON.parse(require("fs").readFileSync(0,"utf8"));
let all=[],ids={},nodesByTag={};
class Element {
 constructor(n){let [tag,props,txt,children]=n;all.push(this);Object.assign(this,props);this.attrs=props;this.dataset={};this.tag=tag;this.textContent=txt;
 this.style={setProperty:(k,v)=>this.style[k]=v};this.hidden='hidden' in props;this.children=[];
 for (const [key,val] of Object.entries(props)){if(key.startsWith("data-"))this.dataset[key.slice(5)]=val}
 if(props.id)ids[props.id]=this;
 this.append(...children.map(c=>new Element(c)))}
 getAttribute(k){return this.attrs[k]}
 setAttribute(k,v){this.attrs[k]=v}
 removeAttribute(k){delete this.attrs[k];delete this[k]}
 append(...items){for(let n of items){n.parentElement=this;this.children.push(n)}}
 focus(){doc.activeElement=this}
 select(){this.selected=true}
 addEventListener(k,fn){this["on"+k]=fn}
 showModal(){assert(!this.open);this.open=true;this.back=doc.activeElement;ids.closeViewer.focus()}
 close(){this.open=false;doc.activeElement=this.back;this.onclose()}
 querySelectorAll(s){return this.children.flatMap(n=>[...(match(n,s)?[n]:[]),...n.querySelectorAll(s)])}
 querySelector(s){return this.querySelectorAll(s)[0]}
}
function match(n,s){return s[0]==='.'?(n.class||'').split(' ').includes(s.slice(1)):n.tag===s}
let root=new Element(spec.tree),doc={createElement:tag=>new Element([tag,{},'',[]]),getElementById:k=>ids[k],querySelectorAll:s=>s.split(' ').reduce((arr,token)=>arr.flatMap(el=>el.querySelectorAll(token)),[root])};
const loc=new URL(spec.href);
const nav={};let cols=3;let ctx={document:doc,location:loc,URL,navigator:nav,getComputedStyle:()=>({gridTemplateColumns:Array(cols).fill("112px").join(" ")})};
vm.runInNewContext(spec.js,ctx);
let order=doc.querySelectorAll('.artist button'),thumbs=doc.querySelectorAll('.thumbs button'),cards=doc.querySelectorAll('.piece'),view=ids.viewer
let event=(key,ctrlKey=false)=>({key,ctrlKey,preventDefault(){this.prevented=true}})
function press(el,key){let ev=event(key);el.focus();el.onkeydown(ev);assert(ev.prevented)}
function checksel(arr,i){assert.equal(arr.filter(e=>e.tabIndex===0).length,1);assert.equal(arr[i].attrs['aria-pressed'],'true')}
assert.equal(order.length,cards.length);assert.equal(thumbs.length,5);checksel(order,0);
ids.piecePrev.onclick();checksel(order,order.length-1);ids.pieceNext.onclick();checksel(order,0);
let total=0;
for(let i=0;i<cards.length;i++){
 const card=cards[i],pics=card.querySelectorAll('.preview');
 order[i].onclick();checksel(order,i);assert(!card.hidden);assert.equal(cards.filter(c=>!c.hidden).length,1)
 assert(ids.pieceTitle.textContent.includes(card.dataset.name))
 for(let j=0;j<pics.length;j++){
  let ev=event('click');pics[j].onclick(ev);assert(ev.prevented);assert(view.open);
  assert.equal(ids.full.href,pics[j].href);assert.equal(ids.big.src,pics[j].href);
  ids.imageNext.onclick();assert.equal(ids.full.href,pics[(j+1)%pics.length].href)
  press(view,"ArrowLeft");assert.equal(ids.full.href,pics[j].href)
  press(view,"End");assert.equal(ids.full.href,pics.at(-1).href)
  press(view,"Home");assert.equal(ids.full.href,pics[0].href)
  ids.imagePrev.onclick();assert.equal(ids.full.href,pics.at(-1).href)
  ids.closeViewer.onclick();assert(!view.open);total++;
  let c=event("",true);pics[j].onclick(c);assert(!c.prevented&&!view.open)
 }
 for(let [k,id]of ['drawing','studio','detail'].entries()){assert.equal(ids[id].src,pics[k].href);ids[id].parentElement.onclick();assert.equal(ids.full.href,pics[k].href);view.onclick({target:view});assert(!view.open)}
 press(order[i],"Enter");assert.equal(ids.full.href,pics[1].href);view.close();
 press(order[i],"ArrowRight");checksel(order,(i+1)%order.length);assert.equal(doc.activeElement,order[(i+1)%order.length]);
 press(doc.activeElement,"ArrowLeft");checksel(order,i)
}
assert.equal(doc.querySelectorAll(".artist img").length,0)
assert.equal(ids.gallery.attrs['data-ready'],'true')
for(cols of [2,3]){
 for(let i=0;i<order.length;i++){
  order[i].onclick();press(order[i],"ArrowUp");
  checksel(order,i<cols?i:i-cols);
  order[i].onclick();press(order[i],"ArrowDown");
  let last=order.length-1;checksel(order,i>=last-last%cols?i:Math.min(last,i+cols))
 }
}
press(order.at(-1),"Home");checksel(order,0);
for(let i=0;i<5;i++){
 thumbs[i].onclick();checksel(thumbs,i);
 const src=thumbs[i].querySelector('img').src;
 assert.equal(ids.mainShot.src,src)
 press(thumbs[i],"Enter");assert.equal(ids.big.src,src);assert(ids.viewerTitle.textContent.includes("补键修正前"));
 press(view,"ArrowRight");checksel(thumbs,(i+1)%5);view.close();assert.equal(doc.activeElement,thumbs[(i+1)%5])
 press(doc.activeElement,"ArrowLeft");checksel(thumbs,i)
}
ids.bigShot.onclick();assert(view.open);ids.closeViewer.onclick();
assert.equal(ids.path.value,spec.oldDir);assert.equal(ids.rcPath.value,spec.newDir)
assert.equal(Number(ids.boardCount.textContent),order.length+spec.draftCount)
assert.equal(Number(ids.sculptureCount.textContent),order.length)
let rp=ids.replay,cues=doc.querySelectorAll('.cuebar button'),loads=0;
assert.equal(cues.length,6);assert.equal(rp.currentTime,undefined);
const speed=doc.querySelectorAll('.rates button'),frames=[20,66,103,187,218,251];
assert.equal(speed.length,2)
rp.readyState=0;rp.paused=true;rp.load=()=>loads++;
assert.equal(rp.onkeydown,undefined)
speed[0].onclick();assert.equal(rp.playbackRate,.5);assert.equal(rp.defaultPlaybackRate,.5);assert.equal(loads,0)
cues[1].onclick();cues[3].onclick();assert.equal(loads,1);rp.readyState=1;rp.onloadedmetadata();assert.equal(rp.currentTime,187/15);
for(let [i,f] of frames.entries()){
 cues[i].onclick();assert.equal(rp.currentTime,f/15);assert.equal(rp.paused,true);
 assert.equal(cues[i].attrs['aria-current'],'true');assert.equal(rp.playbackRate,.5)
}
const expected=[[0,'橙色'],[20,'立誓'],[31,'滑盘'],[41,'没掉血'],[66,'推掌'],[70,'21'],[101,'轻击'],[103,'存下'],[122,'13'],[148,'重击'],[154,'收招'],[167,'轻击'],[171,'上挑'],[187,'开大'],[201,'存着'],[218,'另按 3'],[223,'只掉 2'],[251,'S＋L'],[271,'点 I'],[272,'接住上挑'],[275,'自动反打']]
order[2].focus()
let longest=0
for(const dir of [1,-1]){
 rp.paused=dir<0
 for(let i=0;i<=300;i++){
  const f=dir>0?i:300-i;rp.currentTime=f/15;
  if(dir>0)rp.ontimeupdate();else{rp.onseeking();rp.onseeked();rp.onpause()}
  let tag=expected.filter(e=>e[0]<=f).at(-1)[1]
  assert(ids.inMatch.textContent.includes(tag),f+' / '+ids.inMatch.textContent)
  assert(ids.tryNext.textContent.length>0)
  longest=Math.max(longest,ids.inMatch.textContent.length,ids.tryNext.textContent.length)
  let active=cues.filter(b=>b.attrs['aria-current']==='true')
  assert.deepEqual(active.map(b=>Number(b.dataset.frame)),frames.filter(i=>i<=f).slice(-1))
  assert.equal(doc.activeElement,order[2])
 }
}
assert(longest<=17)
rp.currentTime=18.283333;rp.onpause();assert(ids.inMatch.textContent.includes("接住"))
rp.currentTime=20;rp.onended();assert(ids.inMatch.textContent.includes("17")&&ids.inMatch.textContent.includes('精准防御'))
rp.currentTime=0;rp.onplay();assert(ids.inMatch.textContent.includes("橙色"))
rp.onloadeddata();rp.playbackRate=1.25;rp.onratechange();assert(speed.every(b=>b.attrs['aria-pressed']==='false'))
rp.paused=false;speed[1].onclick();assert.equal(rp.playbackRate,1);assert.equal(speed[1].attrs['aria-pressed'],'true')
cues[4].onclick();assert.equal(rp.paused,false);assert.equal(rp.currentTime,218/15)
rp.onerror();assert(ids.cueStatus.textContent.includes("MP4"));
console.log('300 frames forward/reverse + end, seek, pause, focus, 0.5x/1x and native speed OK, longest line:',longest)
for(let [type,count] of [['.replayPic',2],['.lessonPic',10],['.draftPic',spec.draftCount]]){
 let a=doc.querySelectorAll(type);assert.equal(a.length,count)
 for(let [i,link] of a.entries()){
  let e=event('click');link.onclick(e);assert(e.prevented&&view.open);assert.equal(ids.big.src,link.href)
  press(view,'ArrowRight');assert.equal(ids.full.href,a[(i+1)%count].href)
  press(view,'ArrowLeft');assert.equal(ids.full.href,link.href)
  view.close();let c=event('click',true);link.onclick(c);assert(!c.prevented&&!view.open)
 }
}
console.log("6 cues + metadata/error, 10 lesson + 2 replay links OK")

const mb=new Element(spec.book)
const mdoc={...doc,documentElement:mb,addEventListener:Element.prototype.addEventListener,
 querySelectorAll:s=>s.split(' ').reduce((a,t)=>a.flatMap(n=>n.querySelectorAll(t)),[mb])}
const radios=mdoc.querySelectorAll('.selectors input')
for(const i of radios)i.checked='checked' in i.attrs
ids.search.value='';ids.results.getBoundingClientRect=()=>({top:0});ids.results.scrollIntoView=()=>{}
const ctx2={document:mdoc,window:{addEventListener(){}}}
vm.runInNewContext(spec.bookjs,ctx2)
const moves=JSON.parse(ids.data.textContent).moves
const results=()=>Array.from(ids.cards.innerHTML.matchAll(/data-move="([^"]+)"/g),m=>m[1])
function toggle(key,val){
 const g=radios.filter(i=>i.name===key)
 g.forEach(i=>i.checked=i.value===val);g.find(i=>i.checked).onchange()
}
function search(t){ids.search.value=t;ids.search.oninput();return results()}
function expectStep(t,step){
 const want=moves.filter(m=>m.fighter!=='echo'&&m.steps.some(c=>c.join('+')===step)).map(m=>m.id)
 const found=search(t);assert.deepEqual(found,want);return found
}
const slash=event('/');mdoc.onkeydown(slash);assert(slash.prevented&&ids.search.selected)
const solo=expectStep('D','forward'),chord=expectStep('D+L+I','forward+skill+guard')
assert(chord.length);assert.deepEqual(chord,search('Ｄ ＋ Ｌ ＋ Ｉ'))
assert.deepEqual(search('JK'),search('J K'));assert(results().length)
let esc=event('Escape');esc.target=ids.search;mdoc.onkeydown(esc);assert.equal(ids.search.value,'')
const found=new Set(results())
toggle('fighter','echo');results().forEach(x=>found.add(x));assert.equal(found.size,59)
const combo=ids.groups.children.find(x=>x.textContent==='连段')
combo.onclick();const combos=new Set(results());toggle('fighter','oath');results().forEach(x=>combos.add(x));assert.equal(combos.size,11)
ids.reset.onclick();toggle('face','left');expectStep('A+L+I','forward+skill+guard')
toggle('seat','p2');expectStep('←+3+5','forward+skill+guard')
toggle('device','gamepad');assert.equal(ids.first.textContent,'A')
assert.equal(ids.next.textContent,'X');assert(search('AX').length)
console.log('movebook 59 / 11, search, keyboard, facing, seat, pad OK; oath D / D+L+I:',solo.length,chord.length)

;(async()=>{
 for(const [input,btn,message,expected] of [[ids.rcPath,ids.rcCopy,ids.rcFeedback,spec.newDir],[ids.path,ids.copy,ids.feedback,spec.oldDir]]){
  input.onclick();assert(input.selected);input.selected=false
  let copied;nav.clipboard={writeText:async t=>copied=t};await btn.onclick();assert.equal(copied,expected);assert(message.textContent.includes("已复制"));
  nav.clipboard=undefined;doc.execCommand=cmd=>cmd==='copy';await btn.onclick();assert(input.selected&&message.textContent.includes("已复制"));
  doc.execCommand=()=>false;await btn.onclick();assert(message.textContent.includes("Ctrl + C"));
 }
 console.log('JS mock passed. Gallery images:',total,'concept only:',spec.draftCount,'history:',thumbs.length,'clipboard: 2 x 3')
})().catch(e=>{console.error(e);process.exitCode=1});"""
rc_node=subprocess.run(['node','--single-threaded','-e',mock],input=json.dumps(spec).encode(),timeout=25).returncode
if rc_node:sys.exit(rc_node)
snapshot={'exhibits':sorted(shown),'conceptOnly':sorted(draft_ids),
          'images':{f.relative_to(root).as_posix():digest(f) for f in sorted(targets) if f.suffix=='.png'}}
if args.baseline:
 previous=read_json(args.baseline)
 for key,items in snapshot.items():
  add=set(items)-set(previous[key]); gone=set(previous[key])-set(items)
  changed={k for k in set(items)&set(previous[key]) if key=='images' and items[k]!=previous[key][k]}
  print(key,'added',sorted(add),'removed',sorted(gone),'changed',sorted(changed))
if args.locked:
 assert snapshot==previous,'Locked overview drift'
 print('Verified locked archive with local gaps' if skipped else 'Verified complete local delivery')
if args.snapshot:
 with args.snapshot.open('x',encoding='utf-8') as out:json.dump(snapshot,out,ensure_ascii=False,indent=2)
print('Verified images:',len(snapshot['images']))
