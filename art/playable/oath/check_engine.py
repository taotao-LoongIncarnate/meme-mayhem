import os, sys, subprocess, tempfile
from pathlib import Path
root=Path(__file__).resolve().parent
project=Path(os.environ.get('NEXT_FIGHTERS_PROJECT',root.parents[2])).resolve()
shared=project/'tooling/next_fighters'
engine=Path(os.environ['GODOT_BIN']).resolve()
with tempfile.TemporaryDirectory(dir=root/'probe') as work:
    env=os.environ.copy()
    for key in ['APPDATA','LOCALAPPDATA','TEMP','TMP','TMPDIR']:
        target=Path(work)/key
        target.mkdir()
        env[key]=str(target)
    args=[sys.executable,project/'.runs/next_fighters/tools/run_serial.py','--',engine,'--headless','--audio-driver','Dummy','--max-fps','60','--single-threaded-scene','--path',root/'probe','--log-file',root/'engine.log','--quit-after','80','--script','res://check.gd','--',(shared/'rig/rig_pose.gd').as_posix()]
    sys.exit(subprocess.run(args,cwd=root/'probe',env=env,creationflags=subprocess.CREATE_NO_WINDOW).returncode)
