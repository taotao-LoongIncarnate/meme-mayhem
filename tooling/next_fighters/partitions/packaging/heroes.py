"""Build the frozen retake02 only. No dist writes in this stage."""
from pathlib import Path
import datetime,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from preflight import prepare,build,execute,files,fid,digest,here
SOURCE=Path('candidates/eab22801/game')
TARGET='eab22801856c7a8cdaafb219cc49625ebf85996c5d700eefb9b6413a5215c2cc'
PIN={'fighters/oath.glb':'65610c876e5c0e489269d95d767ad1dac0d265d51d2b0fd368ee5fddf57cfc04',
     'fighters/echo.glb':'d887dacd58e6b92e5db7802a4678099d12308bb25353e607af1bd0b98ced1a8d',
     'visual/fighter_motion.gd':'2feab2cf73e39054d9b36a46d7e6059ee5abc54ca4cf952b27ffc2ddc03b1a0a'}
def main():
    manifest=files(SOURCE)
    assert len(manifest)==141 and fid(manifest)==TARGET and PIN.items()<=manifest.items()
    if len(sys.argv)==1:
        base=here/'runs'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        prepare(SOURCE,base,TARGET)
        dest=build(base)
    else:
        assert sys.argv[1]=='--resume-export' and len(sys.argv)==3
        base=Path(sys.argv[2]).resolve(strict=True)
        assert base.parent==here/'runs' and not (base/'boot').exists()
        dest=base/'单文件 试包/Meme-Mayhem.exe'
    package=json.loads((base/'package.json').read_text('utf8'))
    assert package['source']==TARGET and package['sha256']==digest(dest)
    assert list(dest.parent.iterdir())==[dest]
    original=digest(dest)
    from audit import inspect_asset
    assert files(base/'snapshot')==manifest==files(SOURCE)
    w=files(base/'work')
    assert manifest.items()<=w.items()
    textures=[k[6:] for role in ('oath','echo') for k in inspect_asset(base/'work/fighters'/(role+'.glb'))['textures']]
    assert len(textures)==7 and set(w)-set(manifest)=={k+ext for k in textures for ext in ('','.import')}
    for k in textures:assert 'source_file="res://'+k+'"' in (base/'work'/(k+'.import')).read_text('utf8')
    print('Verified 141 source files + 7 GLB textures and their 7 import sidecars',flush=True)
    marker=['QUALITY fast=true','DUEL READY stage=LanternQuay external HUD=true']
    execute(base,'boot',dest,['--quit-after','10'],marker)
    out=execute(base,'match',dest,['--quit-after','11000','--','--auto'],marker+['ROUND 1 score','ROUND 2 score','MATCH COMPLETE'])
    print([x for x in out.splitlines() if x.startswith(('ROUND ','MATCH COMPLETE'))],flush=True)
    for stage in ('boot','match'):
        assert not list((base/stage/'空白 working').iterdir())
        assert (base/stage/'APPDATA/Godot/app_userdata/全明星大乱斗').is_dir()
    assert list(dest.parent.iterdir())==[dest] and digest(dest)==original
    from audit import audit
    audit(base)
if __name__=='__main__':main()
