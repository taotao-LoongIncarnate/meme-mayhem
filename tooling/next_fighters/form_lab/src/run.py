"""Usage: python -B run.py PROJECT_PATH. All derived data goes under .runs/next_fighters/form_lab."""
from pathlib import Path
import datetime,sys,os,hashlib,subprocess,json,shutil
project=Path(sys.argv[1]).resolve()
work=project/'.runs/next_fighters/form_lab'
source=project/'art/playable/echo'
root=Path(__file__).resolve().parent
tools=work.parent/'tools'
exe=tools/'blender-5.3.1-windows-x64/blender.exe'
with exe.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='ec3f3c8b219a91de7bd6afe48d2e5dd46ce2b4e39d057b9ce6a39ba6a2df6820'
assert __debug__ and (tools/'run_serial.py').is_file()
out=work/datetime.datetime.now().strftime('test-%Y%m%d-%H%M%S-%f');out.mkdir(parents=True)
for f in ['echo.glb','live_motion.json']:shutil.copyfile(source/f,out/f)
print(out,flush=True)
env=os.environ.copy()
for k in 'TMP TEMP LOCALAPPDATA APPDATA HOME USERPROFILE BLENDER_USER_CONFIG BLENDER_USER_DATAFILES BLENDER_USER_RESOURCES BLENDER_USER_SCRIPTS BLENDER_USER_EXTENSIONS XDG_CACHE_HOME'.split():
    p=out/k;p.mkdir();env[k]=str(p)
for k in 'PYTHONPATH PYTHONHOME BLENDER_SYSTEM_SCRIPTS BLENDER_SYSTEM_RESOURCES BLENDER_SYSTEM_PYTHON BLENDER_SYSTEM_DATAFILES BLENDER_SYSTEM_EXTENSIONS'.split():env.pop(k,None)
env.update(OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',TMPDIR=env['TEMP'],PYTHONDONTWRITEBYTECODE='1')
with (out/'console.log').open('wb') as log:
    code=subprocess.call([sys.executable,'-B','-I','-X','utf8',tools/'run_serial.py','--',exe,'--background','--factory-startup','--disable-autoexec','--offline-mode','--threads','2','--python-exit-code','9','--python',root/'test.py','--',out],env=env,cwd=work,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
sys.exit(code)
