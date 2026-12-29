"""Offline verification of this archive. No engine, write, or network access."""
import csv,hashlib,json,zipfile,sys
from pathlib import Path
root=Path(__file__).resolve().parent
def check(ok,detail):
    if not ok:raise SystemExit('FAIL '+detail)
def sha(buf):return hashlib.sha256(buf).hexdigest()
manifest=root/'evidence.sha256'
items={r[66:]:r[:64] for r in manifest.read_text('utf8').splitlines()}
for name,expected in items.items():
    path=(root/name).resolve(strict=True)
    check(path.is_relative_to(root) and sha(path.read_bytes())==expected,name)
for name,digest in [('version/manifest.json','ede6484fc3301610a9daf5b3d89e01bf9a31ba2faded44d8c11f1cdb40443124'),('version/imported.sha256','eb24f4fd2e20862e4f3059e606ec2279ac9a5a9fd0933748863c47de043744c7'),('version/identity.json','e492b2eaa7636f8408fd14fb66f2853ea1e15f23ae552792d01698969b5f3ac9')]:
    check(items[name]==digest,name)
with zipfile.ZipFile(root/'poses/matrices.zip') as z:
    rows=list(csv.DictReader((root/'poses/index.tsv').open(encoding='utf8'),delimiter='\t'))
    check(len(rows)==len(z.namelist())==len(set(x['file'] for x in rows))==398,'index')
    for r in rows:check(sha(z.read(r['file']))==r['sha256'],r['file'])
a=json.loads((root/'audit.json').read_bytes())
check(a['counts']['records']==42940 and a['contacts']=={'hit':246,'guard':24},'coverage')
s=json.loads((root/'poses/result.json').read_bytes())
check(s['low_above_400']==40 and s['unresolved'],'failure evidence')
print('Integrity OK',len(items),'files, 398 poses. Open posture findings retained.',sha(manifest.read_bytes()))
