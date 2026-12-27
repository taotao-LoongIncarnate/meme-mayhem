"""Copy only pinned local hand-study inputs. Never starts a queue job."""
import re
from pathlib import Path
import sys
import shutil
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_serial as q

def prepare(family,tag):
    if family not in q.TRIAL_BASE or not re.fullmatch('[a-z0-9]{1,20}',tag):
        raise ValueError('expected bolthand | echohand | echoasset | oathhand and 1-20 lowercase letters/digits')
    dst=q.TRIAL_ROOT/family/('exp-'+tag)
    if dst.resolve()!=dst or dst.exists():raise ValueError('choose a fresh trial ID')
    pairs=list(q.trial_files(family,dst))
    for src,target,digest in pairs:
        if target.resolve()!=target or q.stage_digest(src) not in q.accepted_pins(src,digest):
            raise ValueError(f'input changed: {src.name}')
        if target.exists() and q.stage_digest(target)!=q.stage_digest(src):raise ValueError('existing data mismatch')
    dst.mkdir(parents=True)
    for src,target,digest in pairs:
        if src==target:continue
        if not target.exists():
            target.parent.mkdir(parents=True,exist_ok=True)
            with src.open('rb') as inf,target.open('xb') as outf:
                shutil.copyfileobj(inf,outf,262144)
        if q.stage_digest(target) not in q.accepted_pins(src,digest):raise ValueError('copy mismatch; use a new ID')
    return dst

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('prepare_trial.py bolthand|echohand|echoasset|oathhand ID')
    try:print(prepare(*sys.argv[1:]))
    except (OSError,ValueError,RuntimeError) as exc:raise SystemExit(str(exc))
