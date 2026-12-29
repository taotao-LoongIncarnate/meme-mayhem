"""Run inside a private copy of the approved candidate. All engine jobs use the shared serial queue."""
import argparse, pathlib, hashlib, sys, subprocess, shutil, tempfile, os, json, re
from pathlib import Path
root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--game', type=Path, required=True)
parser.add_argument('--queue', type=Path, required=True)
parser.add_argument('--godot', type=Path, required=True)
parser.add_argument('--only',nargs='+',choices=['local_controls','render_geometry','after_round','training','ui'])
args=parser.parse_args()
base=args.game.resolve(strict=True)
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows={p.relative_to(base).as_posix():digest(p) for p in base.rglob('*') if p.is_file() and '.godot' not in p.relative_to(base).parts}
sha=hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()
if sha!='f0d3fa29ca93f572fe39089c9a449bd8fd3cb5986517225e4a942af617828b30':
    sys.exit("Expected f0d3fa29 game, found "+sha)
print("Source",sha,flush=True)
manifest=root/'patch.sha256'
if manifest.exists():
    for row in manifest.read_text('utf8').splitlines():
        h,rel=row.split('  ',1)
        if digest(root/rel)!=h: sys.exit('Changed patch: '+rel)
work=root/'work'
work.mkdir(exist_ok=True)
queue=args.queue.resolve(strict=True)
godot=args.godot.resolve(strict=True)
with tempfile.TemporaryDirectory(dir=work) as dirname:
    local=Path(dirname)
    copy=local/'game'
    cfg=local/'profile'
    cfg.mkdir()
    shutil.copytree(base,copy,ignore=shutil.ignore_patterns('.godot'))
    shutil.copytree(root/'game',copy,dirs_exist_ok=True)
    if (root/'checks'/'ui.gd').exists(): shutil.copyfile(root/'checks'/'ui.gd',copy/'tests'/'ui.gd')
    env=dict(os.environ,APPDATA=str(cfg),LOCALAPPDATA=str(cfg),TEMP=str(cfg),TMP=str(cfg),USERPROFILE=str(cfg),HOME=str(cfg),PYTHONDONTWRITEBYTECODE='1')
    def run(label,*more):
        cmd=[sys.executable,'-B',str(queue),'--',str(godot),'--headless','--audio-driver','Dummy','--single-threaded-scene','--max-fps','60','--path',str(copy),'--log-file',str(local/(label+'.log')),*more]
        p=subprocess.run(cmd,cwd=copy,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',errors='replace')
        log=p.stdout
        fails=p.returncode or re.search(r'ERROR:|SCRIPT ERROR:|^FAIL |failures=[1-9]',log,re.M)
        if label!='import' and 'failures=0' not in log: fails=True
        print(label,'exit',p.returncode,flush=True)
        if fails:
            print(log[-4200:])
            sys.exit(1)
        for l in log.splitlines():
            if re.match(r'^(GUIDE |INPUT |RENDER |FONT |AFTER_ROUND |TRAINING |UI |Godot Engine|WARNING:)',l):print(l,flush=True)
    run('import','--import')
    for test in (args.only or ['ui','local_controls','render_geometry','after_round','training']):
        resource='training/verify.gd' if test=='training' else 'tests/'+test+'.gd'
        run(test,'--script','res://'+resource,'--quit-after','1200')
print('PASS isolated headless checks only')
