"""Once-only controlled export from the frozen cache. Export result is not opened."""
import hashlib, json, os, sys, subprocess, re
from pathlib import Path
here=Path(__file__).resolve().parent
run=here/'runs'/'cached-2b866e6d7097-20261228-031723-260223'
queue=here.parent/'tools/run_serial.py'
def require(ok,msg):
    if not ok:raise SystemExit(msg)
require(sys.argv[1:] in (['plan'],['export']),'plan or export')
data=(run/'export.ready.json').read_bytes()
require(hashlib.sha256(data).hexdigest()=='5683366c36fa48d6e281791f7ad3f38fc5bf4ac1f05882b986fac39c4e50c91c','input changed')
d=json.loads(data)
env=dict(os.environ,**d['environment'])
env['NEXT_FIGHTERS_WAIT_SEC']='3600'
def cmd(k):return [sys.executable,'-I','-B','-X','utf8',str(queue),k,'--',*d['argv']]
if sys.argv[1]=='plan':sys.exit(subprocess.call(cmd('--plan'),env=env,cwd=run))
with (run/'export.queue.log').open('xb') as f:
    code=subprocess.call(cmd('--require-review'),env=env,cwd=run,stdout=f,stderr=subprocess.STDOUT,
                         creationflags=subprocess.CREATE_NO_WINDOW)
print('QUEUE EXIT',code,flush=True)
require(code==0,'no automatic retry')
log=(run/'export.engine.log').read_text(encoding='utf8',errors='replace')
out=(run/'export.queue.log').read_text(encoding='utf8',errors='replace')
for line in out.splitlines():
    if line.startswith('[serial]'):print(line)
require('Godot Engine v4.8.stable.official.6b1d9928d' in log+out,'version')
issues=[l for l in (log+'\n'+out).splitlines() if re.search('ERROR:|SCRIPT ERROR|WARNING:|CrashHandlerException|FATAL:',l)]
require(not issues,repr(issues[:10]))
target=Path(d['argv'][-1])
require(list((run/'release').iterdir())==[target] and target.stat().st_size>60*1048576,'output metadata')
print('EXPORTED',target,target.stat().st_size)
