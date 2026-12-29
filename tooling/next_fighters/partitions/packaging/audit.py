"""Audit the immutable exported EXE. CLI accepts only runs within this folder."""
from pathlib import Path
import base64,sys,struct,json,hashlib,re,datetime,shutil
sys.path.insert(0,str(Path(__file__).resolve().parent))
from preflight import here,digest,fid,files,save,execute,engine,sha,pins
# PCK v4 reader from the local f0d3fa29 acceptance script, with variable asset counts.
def unpack(file):
 data=file.read_bytes()
 size,end=struct.unpack_from('<Q4s',data,len(data)-12)
 p=len(data)-size-12
 magic,fmt,major,minor,patch,flags,base,index=struct.unpack_from('<4s5I2Q',data,p)
 assert end==magic==b'GDPC' and (fmt,major,minor,flags)==(4,4,8,2) and data[:2]==b'MZ'
 assert struct.unpack_from('<H',data,struct.unpack_from('<I',data,60)[0]+4)[0]==0x8664
 idx=p+index
 n,=struct.unpack_from('<I',data,idx);idx+=4
 items={}
 for i in range(n):
  length,=struct.unpack_from('<I',data,idx);idx+=4
  name=data[idx:idx+length].rstrip(b'\0').decode()
  idx+=length
  off,sz,chk,fl=struct.unpack_from('<QQ16sI',data,idx);idx+=36
  assert name not in items and '..' not in name and not name.startswith('tests/') and not fl and base+off+sz<=index
  content=data[p+base+off:p+base+off+sz]
  assert len(content)==sz and hashlib.md5(content).digest()==chk,name
  items[name]=content
 assert not any(data[idx:-12])
 return items
def settings(items):
 blob=items['project.binary']
 assert blob[:4]==b'ECFG'
 n,=struct.unpack_from('<I',blob,4)
 idx=8
 settings={}
 for i in range(n):
  length,=struct.unpack_from('<I',blob,idx);idx+=4
  name=blob[idx:idx+length].decode().rstrip('\0');idx+=length
  size,=struct.unpack_from('<I',blob,idx);idx+=4
  val=blob[idx:idx+size];idx+=size
  settings[name]=struct.unpack_from('<i',val,4)[0] if val[:4]==b'\x02\x00\x00\x00' else val[:56].hex()
 return settings

def inspect_asset(p):
    raw=p.read_bytes()
    magic,vers,total,n,tag=struct.unpack_from('<4sIII4s',raw)
    assert magic==b'glTF' and vers==2 and total==len(raw) and tag==b'JSON'
    data=json.loads(raw[20:20+n])
    assert len(data['skins'])==1
    bones=[data['nodes'][i]['name'] for i in data['skins'][0]['joints']]
    assert len(bones)==len(set(bones))==45
    textures={}
    for im in data['images']:
        v=data['bufferViews'][im['bufferView']]
        s=28+n+v.get('byteOffset',0)
        png=p.with_name(p.stem+'_'+im['name']+'.png')
        b=raw[s:s+v['byteLength']]
        assert b==png.read_bytes() and b[:8]==b'\x89PNG\r\n\x1a\n',png
        textures['res://fighters/'+png.name]=struct.unpack_from('>II',b,16)
    prim=[pr for m in data['meshes'] for pr in m['primitives']]
    assert all({'POSITION','JOINTS_0','WEIGHTS_0'}<=set(pr['attributes']) for pr in prim)
    assert textures and prim
    return dict(bones=bones,textures=textures,surfaces=len(prim),materials=[v['name'] for v in data['materials']],
        mesh_names=[v['name'] for v in data['meshes']],glb_sha=digest(p))
def source(game,worktree=None):
    m=files(game)
    assets=['res://'+k for k in m if not k.startswith('tests/') and k!='training/verify.gd' and
            Path(k).suffix.lower() in ('.gd','.gdshader','.glb','.tscn','.tres','.png','.jpg','.ttf','.otf','.woff','.webp','.res','.svg','.wav','.ogg')]
    models={role:inspect_asset((worktree or game)/'fighters'/(role+'.glb')) for role in ('oath','echo')}
    for model in models.values():
        for path in model['textures']:
            if path not in assets:assets.append(path)
    subsets={}
    for p in sorted((game/'fonts').glob('QuayArenaSC-*.tres')):
        blob=base64.b64decode(re.search(r'PackedByteArray\("([^"]+)"\)',p.read_text('utf8'))[1],validate=True)
        subsets['res://fonts/'+p.name]=sha(blob)
    return dict(subsets=subsets,models=models,atlas=struct.unpack_from('>II',(game/'ui/portraits.png').read_bytes(),16),assets=assets,fingerprint=fid(m),fonts=list(subsets)+[a for a in assets if a.endswith(('.ttf','.otf','.woff'))])
def audit(base):
    package=json.loads((base/'package.json').read_text(encoding='utf8'))
    exe=base/'单文件 试包/Meme-Mayhem.exe'
    start=digest(exe)
    assert list(exe.parent.iterdir())==[exe] and package['sha256']==start
    assert all(digest(base/'engine'/name)==h for name,h in pins.items())
    work=base/('audit-'+datetime.datetime.now().strftime('%H%M%S-%f'))
    work.mkdir()
    print('AUDIT',work,flush=True)
    manifest=source(base/'snapshot',base/'work')
    assert manifest['fingerprint']==package['source']==fid(json.loads((base/'source.json').read_text(encoding='utf8')))
    if manifest['subsets']:
        chars=set()
        for res in files(base/'snapshot'):
            if res.startswith('tests/') or res=='training/verify.gd' or Path(res).suffix not in ('.gd','.godot','.tscn','.gdshader'):continue
            text=(base/'snapshot'/res).read_text('utf-8-sig')
            literals=''.join(re.findall(r'"((?:\\.|[^"\\])*)"',text))
            chars.update(c for c in literals if c.isprintable() or c=='\u3000')
        assert chars and chars <= set((base/'snapshot/fonts/coverage.txt').read_text('utf8'))
        manifest['used']=''.join(sorted(chars))
    save(work/'manifest.json',manifest)
    items=unpack(exe)
    if manifest['subsets']:
        assert len(manifest['subsets'])==3
        for name in ['fonts/OFL.txt','fonts/NOTICE.txt','fonts/coverage.txt']:
            assert items[name]==(base/'snapshot'/name).read_bytes()
        for leak in (b'worktrees',b'Users/',b'Users\\\\',b'next_fighters',b'source02'):
            assert not any(leak in value for value in items.values())
    save(work/'pck.json',{name:[len(data),sha(data)] for name,data in items.items()})
    cfg=settings(items)
    save(work/'project-settings.json',cfg)
    assert cfg['application/run/max_fps']==60 and cfg.get('display/window/vsync/vsync_mode',1)==1 and cfg.get('physics/common/physics_ticks_per_second',60)==60
    assert not any(re.search(r'(^|/)(tests/|training/verify.gd|.*benchmark)|\.ps1$|\.py$',p) for p in items)
    assert not any(tag in data for name,data in items.items() if name.endswith('.gdc')
        for tag in (b'--bench',b'window_set_vsync_mode',b'set_max_fps',b'VSYNC_DISABLED'))
    mappings={}
    for res in manifest['assets']:
        name=res[6:]
        if name in items:
            mappings[name]=[name]
            continue
        marker=next((x for x in (name+'.import',name+'.remap') if x in items),None)
        assert marker,name
        paths=re.findall(r'(?m)^path[^=\r\n]*=\s*"res://([^"]+)"',items[marker].decode())
        assert paths and all(x in items for x in paths),(name,paths)
        mappings[name]=paths
    save(work/'remaps.json',mappings)
    totals={ext:sum(k.endswith(ext) for k in items) for ext in ('.ctex','.scn','.gdshader','.gdc','.fontdata')}
    print('VERIFIED_PCK',len(items),totals,'source resources',len(mappings),'fonts',manifest['fonts'],flush=True)
    del items
    shutil.copyfile(here/'packed.gd',work/'packed.gd')
    out=execute(work,'mounted',base/'engine'/engine,['--main-pack',exe,'--quit-after','60','--script',work/'packed.gd','--',work/'manifest.json'],
        ['PERSON|oath|誓约','PERSON|echo|回响','DEMO|oath','DEMO|echo','REMATCH|fight','RESELECT|fight|echo|oath','PACK_AUDIT|','|failures=0'])
    assert out.count('RESULT|result|[2, 0]|round=2')==2
    assert digest(exe)==start and list(exe.parent.iterdir())==[exe]
    for key in ('import','export','boot','match'):
        s=json.loads((base/key/'check.json').read_text(encoding='utf8'))
        assert not s['code'] and not s['issues'] and not s['missing'],key
    receipt=dict(exe_sha=start,source=manifest['fingerprint'],assets=len(mappings),totals=totals,fonts=manifest['fonts'],
        probe=digest(work/'packed.gd'),runtime='headless only',events=[x for x in out.splitlines() if '|' in x])
    save(work/'receipt.json',receipt)
    print('HEADLESS_OK',receipt,flush=True)
if __name__=='__main__':
    base=Path(sys.argv[1]).resolve(strict=True)
    assert base.parent==here/'runs'
    audit(base)
