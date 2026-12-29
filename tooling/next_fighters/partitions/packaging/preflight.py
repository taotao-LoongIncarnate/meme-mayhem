"""Snapshot, export and verify locally. Never publishes or writes back to source."""
import sys,os,shutil,hashlib,json,struct,subprocess,re,argparse,datetime
from pathlib import Path
if not __debug__ or os.name!='nt':raise SystemExit('Windows Python 3.11+, without -O')
here=Path(__file__).resolve().parent
project=here.parents[2]
prior=project/'.runs/rc-f0d3fa29/engine'
engine='Godot_v4.8-stable_win64.exe'
tpl='editor_data/export_templates/4.8.stable/'
pins={engine:'8c7728414c31641c0ce9411dc0e00f2f06915890d7fbf94e63b6592379ee491c',
      tpl+'windows_release_x86_64.exe':'582330ed96d4981bc408e6db5cf2c46033c5e46c43254f229a6ab1ee1711f9eb',
      tpl+'windows_release_x86_64_console.exe':'807045fc41f3a28a2340e142399b9985c39de764fee3f07dcd682da0596e9abe'}
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def files(folder):
    return {p.relative_to(folder).as_posix():digest(p) for p in sorted(folder.rglob('*'))
        if '.godot' not in p.relative_to(folder).parts and p.is_file()}
def fid(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
def prepare(src,base,expected):
    m=files(src)
    assert m and 'project.godot' in m and 'fighters/oath.glb' in m and 'fighters/echo.glb' in m
    assert not expected or fid(m)==expected,('source mismatch',fid(m))
    print('SNAPSHOT',base,fid(m),flush=True)
    base.mkdir(parents=True)
    save(base/'source.json',m)
    game=base/'snapshot'
    for name in m:
        dest=game/name
        dest.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(src/name,dest)
    assert files(game)==m==files(src)
    shutil.copytree(game,base/'work')
    for name,h in pins.items():
        dst=base/'engine'/name
        dst.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(prior/name,dst)
        assert digest(dst)==h,name
    (base/'engine'/tpl/'version.txt').write_text('4.8.stable\n',encoding='ascii')
    (base/'engine/_sc_').touch()
    (base/'单文件 试包').mkdir()

def execute(base,case,exe,flags,required=()):
    d=base/case
    d.mkdir()
    cwd=d/'空白 working'
    cwd.mkdir()
    env=os.environ.copy()
    for key in ('APPDATA','LOCALAPPDATA','TEMP','TMP','TMPDIR','USERPROFILE','HOME'):
        place=d/key
        place.mkdir()
        env[key]=str(place)
    env['NEXT_FIGHTERS_WAIT_SEC']='3600'
    log=d/'godot.log'
    command=[sys.executable,'-B','-I','-X','utf8',str(here/'serial_metrics.py'),'--',str(exe),
        '--headless','--audio-driver','Dummy','--max-fps','60','--single-threaded-scene','--log-file',str(log),*map(str,flags)]
    save(d/'command.json',command)
    print('QUEUE',case,flush=True)
    with (d/'console.log').open('xb') as out:
        proc=subprocess.run(command,cwd=cwd,env=env,creationflags=subprocess.CREATE_NO_WINDOW,
            stdout=out,stderr=subprocess.STDOUT)
    read=lambda p:p.read_text('utf8',errors='replace') if p.exists() else ''
    raw=read(d/'console.log')
    gl=read(log)
    messages=list(dict.fromkeys(line.strip() for line in (raw+'\n'+gl).splitlines()
        if re.search(r'ERROR:|WARNING:|SCRIPT ERROR|FAIL[ |]|FIGHTER_ASSETS:|FATAL:',line)))
    summary=dict(code=proc.returncode,issues=messages,metrics=[x for x in raw.splitlines() if x.startswith(('[serial] CPU','[serial] exit','[serial] start'))],
        missing=[s for s in [*required,'4.8.stable.official.6b1d9928d'] if s not in gl+raw])
    save(d/'check.json',summary)
    print(case,summary,flush=True)
    assert not proc.returncode and not summary['missing'] and not messages and gl,(case,raw[-1400:])
    return gl
def build(base):
    editor=base/'engine'/engine
    game=base/'work'
    dest=base/'单文件 试包/Meme-Mayhem.exe'
    execute(base,'import',editor,['--path',game,'--import'])
    execute(base,'export',editor,['--path',game,'--export-release','Win64',dest])
    assert list(dest.parent.iterdir())==[dest]
    report={'sha256':digest(dest),'bytes':dest.stat().st_size,'source':fid(files(base/'snapshot')),'toolchain':pins}
    save(base/'package.json',report)
    print('EXE',dest,report,flush=True)
    return dest
def native(base,dest):
    marker=['QUALITY fast=true','DUEL READY stage=LanternQuay external HUD=true']
    execute(base,'boot',dest,['--quit-after','10'],marker)
    out=execute(base,'match',dest,['--fixed-fps','60','--quit-after','11000','--','--auto'],marker+['ROUND 1 score','ROUND 2 score','MATCH COMPLETE'])
    print([x for x in out.splitlines() if x.startswith(('ROUND ','MATCH COMPLETE'))],flush=True)
    assert list(dest.parent.iterdir())==[dest] and digest(dest)==json.loads((base/'package.json').read_text())['sha256']
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--game',type=Path,required=True)
    cli.add_argument('--expect',help='Require exact source fingerprint')
    a=cli.parse_args()
    base=here/'runs'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    prepare(a.game.resolve(strict=True),base,a.expect)
    dest=build(base)
    native(base,dest)
    from_audit=here/'audit.py'
    subprocess.run([sys.executable,'-B','-I','-X','utf8',from_audit,base],check=True)
