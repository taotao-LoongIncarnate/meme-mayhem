"""Native source only: two new wrist bridges, no old GLB load, no rendering, no import."""
import sys,os,gzip,re,hashlib,json,gc
from pathlib import Path
import bpy as b,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sculpt import B,source,forge,arrays,test
assert sys.argv[-1]=='native'
def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(262144),b''):h.update(chunk)
    return h.hexdigest()
file=source/'Bolt.blend'
assert digest(file)=='6bcbea8ba4c5e5e9546de23f388f54abbf969d54514a8b96103147cc8c7261f5'
assert not (B/'Bolt.blend').exists()
b.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
b.context.preferences.filepaths.save_version=0
sc=b.context.scene
sc.render.threads=2;sc.render.threads_mode='FIXED';sc.cycles.device='CPU'
sc.cycles.denoising_use_gpu=False;sc.render.use_stamp=False;sc.render.filepath='//Studio.png'
D=B/'study';D.mkdir(exist_ok=True)
report={}
for side in ('L','R'):
    obj=forge(side)
    p,n,t,a,l=arrays(obj)
    report[side]=test(p,t,l,side=='L')
    print(side,report[side],flush=True)
    assert report[side]['disjoint_face_intersections']==0
    dst=D/('arm_'+side+'.npz')
    np.savez(dst,p=p,n=n,t=t,a=a,l=l)
    report[side]['sha256']=digest(dst)
    del p,n,t,a,l
    gc.collect()
# Clear factory file browser history in bounded chunks. Leave unrelated datablocks intact.
raw=D/'native_stream.tmp.blend'
b.ops.wm.save_as_mainfile(filepath=str(raw),compress=False,relative_remap=False,copy=True)
paths=[str(Path.home()),Path.home().as_posix(),str(B),B.as_posix(),str(Path.home())[3:],Path.home().as_posix()[3:]]
rx=re.compile(b'(?:'+b'|'.join(re.escape(x.encode()) for x in paths if len(x)>4)+rb')[^\x00]{0,1024}(?=\x00)',re.I)
dest=B/'Bolt.blend'
state=b''
with raw.open('rb') as stream,dest.open('wb') as f,gzip.GzipFile(fileobj=f,mode='wb',compresslevel=4,mtime=0) as out:
    while True:
        chunk=stream.read(524288)
        block=rx.sub(lambda m:b'//'.ljust(len(m[0]),b'\x00'),state+chunk)
        if not chunk:
            out.write(block);break
        out.write(block[:-4096]);state=block[-4096:]
raw.unlink()
with gzip.open(dest,'rb') as f:
    tail=b''
    while True:
        data=f.read(524288)
        if not data:break
        data=tail+data.lower()
        for s in paths+[os.environ.get('COMPUTERNAME',''),os.environ.get('USERNAME','')]:
            if len(s)>4:assert s.lower().encode() not in data
        tail=data[-1024:]
report['blend']=digest(dest)
(D/'native.json').write_text(json.dumps(report,indent=2),'utf8')
print(report['blend'])
