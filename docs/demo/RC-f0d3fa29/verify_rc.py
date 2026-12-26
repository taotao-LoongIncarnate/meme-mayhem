"""Verify the frozen local Win64 RC. Use a new, empty output path. Python 3.11+."""
from pathlib import Path
import argparse,contextlib,json,hashlib,os,re,shutil,stat,struct,subprocess,sys,tempfile

if not __debug__:
    raise RuntimeError("Run without Python optimization")
here=Path(__file__).resolve().parent
root=here.parents[2]
target="f0d3fa29ca93f572fe39089c9a449bd8fd3cb5986517225e4a942af617828b30"
parser=argparse.ArgumentParser()
parser.add_argument("--editor",type=Path,required=True,help="Godot 4.8 x64 non-console editor")
parser.add_argument("--exe",type=Path,required=True)
parser.add_argument("--sha256",required=True,help="Expected SHA-256 of the candidate EXE")
parser.add_argument("--out",type=Path,required=True,help="New folder for verification evidence")
parser.add_argument("--game",type=Path,default=root/"candidates/f0d3fa29/game")
parser.add_argument("--qa",type=Path,default=None,help="Paced copy prepared by checks/pace_inputs.py")
args=parser.parse_args()
dst=args.game.resolve(strict=True)
source_exe=args.exe.resolve(strict=True)
run=args.out.resolve()
sha=lambda b:hashlib.sha256(b).hexdigest()
def digest(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def manifest(folder):
 return {p.relative_to(folder).as_posix():digest(p) for p in folder.rglob("*")
         if p.is_file() and ".godot" not in p.relative_to(folder).parts}
def fid(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
import struct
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
def hashes(items):return {k:sha(v) for k,v in items.items()}

def read_uids(blob):
 count,=struct.unpack_from('<I',blob)
 pos=4
 entries={}
 for i in range(count):
  key,n=struct.unpack_from('<QI',blob,pos)
  pos+=12
  name=blob[pos:pos+n].decode('utf8')
  pos+=n
  assert key not in entries and name.startswith('res://')
  entries[key]=name
 assert pos==len(blob) and len(set(entries.values()))==count
 return entries

def verify_clean(folder,items,exe,scripts):
 assert len(scripts)==16 and len(items)==59
 retired=5033213483401031074
 packed_ids=read_uids(items['.godot/uid_cache.bin'])
 assert retired not in packed_ids and len(packed_ids)==25
 uid_paths={'res://'+s for s in scripts}|{'res://'+s for s in manifest(dst) if s.endswith(('.gdshader','.png','.jpg'))}
 assert set(packed_ids.values())==uid_paths
 for path,content in items.items():
  assert not re.search('bench',path,re.I)
  assert not any(tag in content for tag in (b'visual/benchmark.gd',b'cdyej5ccetjv3',b'--bench',struct.pack('<Q',retired))),path
 for name in scripts:
  text=items[name+'c']
  assert not any(tag in text for tag in (b'window_set_vsync_mode',b'set_max_fps',b'VSYNC_DISABLED'))
 assert len([p for p in items if p.endswith('.ctex')])==5
 assert len([p for p in items if p.endswith('.scn')])==4
 assert len([p for p in items if p.endswith('.gdshader')])==4
 listing=json.loads((run/'pack-test/resources.json').read_text('utf8'))
 assert len(listing['assets'])==30 and len(listing['exclude'])==19
 log=(run/'evidence/packed-qa.log').read_text('utf8')
 assert '|assets=30|excluded_scripts=19' in log and 'PASS|extra.assets|[[], []]' in log
 with exe.open('rb') as f:
  f.seek(60)
  offset=struct.unpack('<I',f.read(4))[0]
  f.seek(offset)
  assert f.read(6)==b'PE\0\0\x64\x86'
  f.seek(offset+24)
  assert f.read(2)==b'\x0b\x02'
  f.seek(offset+24+112+4*8)
  security=struct.unpack('<II',f.read(8))
 print('PE certificate table',security,'retired UID absent. Runtime:',len(scripts),'of',len(packed_ids),'packed UIDs.')
 return {'PE_certificate_table':security,'resource_probe':listing,'packed_uids':packed_ids,'absent_uid':retired}

def audit(folder):
 exe=folder/'isolated/Meme-Mayhem.exe'
 assert list(exe.parent.iterdir())==[exe]
 items=unpack(exe)
 project=settings(items)
 print('exe',exe.stat().st_size,digest(exe),'members',len(items))
 print({k:v for k,v in project.items() if any(s in k for s in ['fps','vsync','physics_ticks','main_scene'])})
 assert project['application/run/max_fps']==60
 assert project.get('display/window/vsync/vsync_mode',1)==1 and project.get('physics/common/physics_ticks_per_second',60)==60
 inputs=manifest(dst)
 assert fid(inputs)==target
 assert not any('tests/' in p or 'training/verify' in p or '.runs/' in p or p.endswith(('.md','.py','.ps1','.gd.txt','.log','.uid','export_presets.cfg')) for p in items)
 scripts={p for p in inputs if p.endswith('.gd') and not (p.startswith('tests/') or p=='training/verify.gd')}
 assert {p+'c' for p in scripts}=={p for p in items if p.endswith('.gdc')}
 for p in scripts:
  assert ('res://'+p+'c').encode() in items[p+'.remap']
 clean=verify_clean(folder,items,exe,scripts)
 summary={'audit':clean,'source':target, 'size':exe.stat().st_size,'sha256':digest(exe),'scripts':sorted(scripts),'pck':hashes(items)}
 (run/'evidence/package.json').write_text(json.dumps(summary,indent=2),'utf8')
 return summary

assert digest(args.editor)=="8c7728414c31641c0ce9411dc0e00f2f06915890d7fbf94e63b6592379ee491c"
assert fid(manifest(dst))==target
assert not run.is_relative_to(dst) and not run.is_relative_to(source_exe.parent)
assert digest(source_exe)==args.sha256.lower()==json.loads((here/"verification.json").read_text("utf8"))["sha256"]
run.mkdir(parents=True,exist_ok=False)
wd=run/"pack-test"
wd.mkdir()
(run/"evidence").mkdir()
if args.qa is None:
 qa=run/"qa"
 subprocess.run([sys.executable,"-B","-X","utf8",str(dst.parent/"checks/pace_inputs.py"),
                 "--out",str(qa),"--qa",str(root/"tooling/combat_qa")],check=True)
else:
 qa=args.qa.resolve(strict=True)
reviewed=json.loads((here/"probe-sha256.json").read_text("utf8"))
assert all(digest(qa/p)==h for p,h in reviewed.items())
sys.path.insert(0,str(qa))
import verify
assert "--headless" in verify.FLAGS and "Dummy" in verify.FLAGS and "60" in verify.FLAGS
with tempfile.TemporaryDirectory(prefix="isolated-",dir=run) as temp:
 work=Path(temp)
 for key in ("APPDATA","LOCALAPPDATA","TEMP","TMP","TMPDIR"):
  (work/key).mkdir()
  os.environ[key]=str(work/key)
 engine=work/args.editor.name
 shutil.copyfile(args.editor,engine)
 (work/"_sc_").touch()
 (work/"isolated").mkdir()
 exe=work/"isolated/Meme-Mayhem.exe"
 shutil.copyfile(source_exe,exe)
 assert digest(exe)==args.sha256.lower()
 assert list(exe.parent.iterdir())==[exe]
 with (run/"evidence/packed-qa.log").open("x",encoding="utf8") as output,contextlib.redirect_stdout(output):
  for case,flags in [("boot",["--quit-after","5"]),("match",["--fixed-fps","60","--quit-after","9000","--","--auto"])]:
   cmd=[str(exe),*verify.FLAGS,"--log-file",str(wd/(case+".log")),*flags]
   proc=subprocess.run(cmd,cwd=exe.parent,creationflags=subprocess.CREATE_NO_WINDOW,timeout=240,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding="utf-8",errors="replace")
   print(case,"exit",proc.returncode,proc.stdout,flush=True)
   log=(wd/(case+".log")).read_text("utf8")
   assert proc.returncode==0 and "DUEL READY stage=LanternQuay external HUD=true" in log
   assert not re.search(r"(ERROR:|WARNING:|SCRIPT ERROR|FAIL[ |])",proc.stdout+log)
   if case=="match":
    assert [l for l in log.splitlines() if l.startswith(("ROUND ","MATCH COMPLETE"))]==[
        "ROUND 1 score [1, 0] hp 14/0","ROUND 2 score [2, 0] hp 65/0","MATCH COMPLETE [2, 0]"]
  assert verify.extra(dst,wd,engine,manifest(dst),True,exe)==0
  result=verify.execute(engine,wd,"return-menu",["--main-pack",str(exe),"--quit-after","30","--script",str(here/"return_menu.gd")],True)
  assert "RC_FLOW_OK" in result and result.count("RC_PROTECTED round=2 wins=[1, 0]")==2
  assert all(k in result for k in ["RC_SELECT mode=menu fast=true","RC_REMATCH fight","RC_RESELECT swap=","RC_BACK menu","RC_RESTART fight","RC_RESULT_2 result"])
 assert list(exe.parent.iterdir())==[exe] and digest(exe)==args.sha256.lower()
 assert fid(manifest(dst))==target
 entries=unpack(exe)
 assert len(entries)==59
 for l in (run/"evidence/packed-qa.log").read_text("utf8").splitlines():
  if l.startswith(("boot exit","match exit","PACK|","MATCH COMPLETE","EXTRA_DONE","STEP ","EXTERNAL_SCRIPT","RC_")):print(l)
 result=audit(work)
assert digest(source_exe)==result["sha256"]
print("RC_VERIFIED",target,result["sha256"])
