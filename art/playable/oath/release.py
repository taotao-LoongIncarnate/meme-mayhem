"""Assemble a local, version-pinned handoff archive. No network or game tree writes."""
import hashlib,re,json,sys,zipfile
from pathlib import Path
from html.parser import HTMLParser
from PIL import Image
ROOT=Path(__file__).resolve().parent
version='OATH-v1.0.0-portable'
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def read(name):return (ROOT/name).read_text(encoding='utf8')
class Links(HTMLParser):
    def handle_starttag(self,t,attrs):
        for key,value in attrs:
            if key in ('src','href'):
                assert (ROOT/value).is_file(),value
                files.add(value)
files={'index.html','STABLE.md','README.md','engine.log','inspection.json','hero_pose.json','probe/check.gd','probe/project.godot'}
Links().feed(read('index.html'))
for name in ('README.md','STABLE.md'):
    for link in re.findall(r'\]\(([^)]+)\)',read(name)):
        assert (ROOT/link).is_file(),link
        files.add(link)
for pattern in ('*.py','inputs/*.py','inputs/*/*.json','0?_*.png'):
    files.update(f.relative_to(ROOT).as_posix() for f in ROOT.glob(pattern))
for name in ('oath.glb','oath.blend'):
    assert digest(ROOT/name) in read('STABLE.md')
report=json.loads(read('inspection.json'))
assert report['triangles']==105330 and not report['degenerate']
assert 'bones=45 triangles=105330 surfaces=7 textures=6 failures=0' in read('engine.log')
for name in sorted(files):
    if name.endswith('.png'):
        with Image.open(ROOT/name) as im:
            print(name,im.size)
            im.verify()
        if not name.startswith('0'):
            assert name in read("render.log"),name
assert 'Saved source checked 27 mesh objects' in read('render.log') and 'exit=0' in read('render.log')
for name in files:
    if name.endswith('.py'):compile(read(name),name,'exec')
out=ROOT/(version+'.zip')
with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_STORED) as z:
    for name in sorted(files):
        z.write(ROOT/name,version+'/'+name)
    z.writestr(version+'/SHA256SUMS.txt',''.join(digest(ROOT/name)+'  '+name+'\n' for name in sorted(files)))

with zipfile.ZipFile(out) as z:
    assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
    for name in files:assert hashlib.sha256(z.read(version+'/'+name)).hexdigest().upper()==digest(ROOT/name)
    print('PASS',len(z.namelist()),'entries',out.stat().st_size,'bytes',digest(out))

