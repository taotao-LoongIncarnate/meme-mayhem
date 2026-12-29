"""One serialized background Cycles job. Exactly one isolated folder per invocation."""
from pathlib import Path
import sys,os,subprocess,tempfile,hashlib,datetime,json,argparse,struct
root=Path(__file__).resolve().parents[1]
base=root/'rebuild'
p=argparse.ArgumentParser()
p.add_argument('mode',choices=['proof','final','check','measure'])
p.add_argument('--blender',type=Path,default=os.getenv('BLENDER_BIN'))
project=root.parents[2]
queue=project/'.runs/next_fighters/tools/run_serial.py'
rig=project/'tooling/next_fighters/rig'
if not __debug__:raise RuntimeError('Run without -O')
args=p.parse_args()
config={'oath':('65610c876e5c0e489269d95d767ad1dac0d265d51d2b0fd368ee5fddf57cfc04',105330,6),
        'echo':('d887dacd58e6b92e5db7802a4678099d12308bb25353e607af1bd0b98ced1a8d',127248,1)}
def sha(s): return hashlib.sha256(s).hexdigest()
def digest(file): return sha(file.read_bytes())
manifest={}
for role,(signature,count,num) in config.items():
    path=root.parent/role/(role+'.glb')
    data=path.read_bytes()
    assert signature==sha(data) and signature in (root.parent/role/'STABLE.md').read_text(encoding='utf8').lower()
    size=struct.unpack_from('<I',data,12)[0]
    g=json.loads(data[20:20+size]);primitives=g['meshes'][0]['primitives']
    tri=sum(g['accessors'][m['indices']]['count']//3 for m in primitives)
    assert tri==count and len(primitives)==7 and len(g['skins'][0]['joints'])==45 and len(g['images'])==num
    images={}
    for img in g['images']:
        b=g['bufferViews'][img['bufferView']];pos=size+28+b.get('byteOffset',0)
        images[img['name']]=sha(data[pos:pos+b['byteLength']])
    manifest[role]=dict(sha256=signature,bytes=len(data),triangles=tri,embedded=images,rig_sha256=digest(rig/(role+'.json')))
    print(role,signature,tri,num,flush=True)
pinned=json.loads((root/'inputs.json').read_bytes())
assert all(manifest[role]==pinned[role] for role in config)
for name,h in pinned['scripts'].items():
    if name!='run.py':assert digest(base/name)==h
if args.mode=='check':sys.exit(0)
if args.mode!='measure':
    assert args.blender and args.blender.is_file() and queue.is_file()
import shutil
stamp=datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
job=project/'.runs/next_fighters/rooftop-repro'/stamp
job.mkdir(parents=True)
for folder in ['rebuild','assets','evidence']:(job/folder).mkdir()
for role in config:
    shutil.copyfile(root.parent/role/(role+'.glb'),job/'assets'/(role+'.glb'))
    shutil.copyfile(rig/(role+'.json'),job/'assets'/(role+'.json'))
for name in pinned['scripts']:shutil.copyfile(base/name,job/'rebuild'/name)
base=job/'rebuild'
if args.mode=='measure':
    subprocess.run([sys.executable,'-B',str(base/'check.py')],cwd=job,check=True)
    fresh=json.loads((job/'evidence/deformation.json').read_bytes())
    assert fresh==json.loads((root/'evidence/deformation.json').read_bytes())
    print('PASS: deformation matches saved evidence')
    sys.exit(0)
root=job
dest=root/(args.mode+'-'+stamp)
dest.mkdir()
manifest['scripts']={f.name:digest(f) for f in base.glob('*.py')}
manifest['mode']=args.mode
(dest/'inputs.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(dest,flush=True)
env=os.environ.copy()
with tempfile.TemporaryDirectory(dir=root,ignore_cleanup_errors=True) as tmp,(dest/'render.log').open('wb') as log:
    for k in ['APPDATA','LOCALAPPDATA','TMP','TEMP','BLENDER_USER_RESOURCES']:
        d=Path(tmp)/k
        d.mkdir()
        env[k]=str(d)
    env.update(OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',CUDA_VISIBLE_DEVICES='-1',NEXT_FIGHTERS_WAIT_SEC='14400',NEXT_FIGHTERS_PEAK_MIB='3302' if args.mode=='final' else '1320')
    run=subprocess.run([sys.executable,'-B',queue.resolve(),'--',args.blender.resolve(),'--background','--factory-startup','--disable-autoexec','--threads','3','--python-exit-code','1','--python',base/'hero.py','--',dest],cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    if run.returncode:sys.exit(run.returncode)
img=dest/'Rooftop-Blender-CPU.png'
assert img.is_file() and (args.mode=='proof' or (dest/'Rooftop.blend').is_file())
print(img,digest(img))
