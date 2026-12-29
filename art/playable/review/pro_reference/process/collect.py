"""Start one read-only snapshot from a verified offline source. Invoke from project root."""
import sys,os,json,hashlib,subprocess,shutil
from pathlib import Path
here=Path(__file__).resolve().parent
project=Path.cwd()
base=project/'.runs/next_fighters'
store=base/'pro_reference'
tools=base/'tools'
temp=base/'skill-forward-art/pro-reference'
exe=tools/'blender-5.3.1-windows-x64/blender.exe'
queue=tools/'run_serial.py'
assets={'rain':('rain_v34.blend','b146bdfe74ead7d80468325a4fb410eb785b6a7c880ad39a69eafb52bf32784d'),
        'snow':('Snow v4.3/snow_v4.3.blend','65fa84021fce4dff4d149a6b1c4a6e133f2c3c3dd3dfdcf37c54a1a745b05701'),
        'ellie':('ellie_v01.blend','3dd235218725a9e68890073bbeacb4820f9b34db65d44f80c31bb88696a3c54c')}
def sha(f):
    with f.open('rb') as io:return hashlib.file_digest(io,'sha256').hexdigest()
def collect(role):
    assert __debug__ and sha(exe)=='ec3f3c8b219a91de7bd6afe48d2e5dd46ce2b4e39d057b9ce6a39ba6a2df6820'
    name,checksum=assets[role]
    chosen=None
    for check in sorted(store.glob('checks/'+role+'*/status.json')):
        d=json.loads(check.read_bytes())
        if d['code']!=0 or d['input_sha256']!=checksum:continue
        meta=json.loads(check.with_name('check.json').read_bytes())
        if not meta['external_libraries'] and not meta['texture_summary'].get('missing'):chosen=check
    assert chosen and sha(store/name)==checksum
    root=temp/('snow-tiled' if role=='snow' else role)
    root.mkdir(parents=True)
    source=root/Path(name).name
    shutil.copyfile(store/name,source)
    if role=='snow':
        tex=(store/name).parent/'textures'
        images=list(tex.iterdir())
        assert len(images)==33 and not tex.is_symlink()
        (root/'textures').mkdir()
        for path in images:
            assert path.suffix=='.png' and path.is_file() and not path.is_symlink()
            assert sha(path)==sha(chosen.parent/'textures'/path.name)
            shutil.copyfile(path,root/'textures'/path.name)
    assert sha(source)==checksum
    env={k:v for k,v in os.environ.items() if not k.startswith(('BLENDER_','PYTHON'))}
    for k in 'APPDATA LOCALAPPDATA USERPROFILE HOME TEMP TMP BLENDER_USER_RESOURCES BLENDER_USER_CONFIG BLENDER_USER_SCRIPTS BLENDER_USER_EXTENSIONS BLENDER_USER_DATAFILES XDG_CACHE_HOME'.split():
        (root/k).mkdir();env[k]=str(root/k)
    env.update(OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',TMPDIR=env['TEMP'],INPUT_SHA=checksum)
    cmd=[sys.executable,'-I','-B','-X','utf8',str(queue)]
    args=['--',str(exe),'--background','--factory-startup','--disable-autoexec','--offline-mode','--threads','2','--python-exit-code','9','--python',str(here/'extract.py'),'--',role,source.name]
    with (root/'console.log').open('xb') as log:
        for tail in [['--status'],['--plan']+args,args]:
            rc=subprocess.run(cmd+tail,env=env,cwd=root,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW).returncode
            if rc:break
    msg=(root/'console.log').read_text('utf8',errors='replace')
    print(msg[-750:],flush=True)
    assert sha(source)==sha(store/name)==checksum
    assert rc==0 and 'STATIC_DRESSED_OK' in msg and (root/'assembly.npz').exists()
    (root/'receipt.json').write_text(json.dumps(dict(input_sha256=checksum,check=str(chosen.relative_to(store)),snapshot_sha256=sha(root/'assembly.npz'),script=sha(here/'extract.py'))),encoding='utf8')
if __name__=='__main__':
    for key in sys.argv[1:]:collect(key)
