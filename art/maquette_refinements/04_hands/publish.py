"""Assemble side-by-side evidence without touching the rendered pixels."""
from pathlib import Path
import numpy as np
from PIL import Image
import re,os,hashlib,json,struct
from visual import B,old
root=B;B=B/"wrist"
def digest(p):
    with p.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def montage(dest,rows):
    rows=[[Image.open(p).convert('RGB') for p in row] for row in rows]
    w,h=rows[0][0].size
    canvas=Image.new('RGB',((w+5)*len(rows[0])-5,(h+5)*len(rows)-5),'#192433')
    for y,row in enumerate(rows):
        for x,im in enumerate(row):
            assert im.size==(w,h)
            canvas.paste(im,((w+5)*x,(h+5)*y))
    canvas.save(B/(dest+'.png'))
montage('comparison',[[B/f'{k}_{stage}.png' for stage in ('rejected','candidate')] for k in ('palm','dorsal')])
montage('full',[[old/'ready'/'after.png',B/'Studio.png']])
def check():
    report=json.loads((B/'validation.json').read_text('utf8'))
    for key,val in report['sha256'].items():assert digest(B/key)==val
    for path in (old/'final',old/'ready'):
        info=json.loads((path/'validation.json').read_text('utf8'))
        for name,h in info['sha256'].items():assert digest(path/name)==h
    sums={}
    for p in sorted(root.rglob('*')):
        if not p.is_file() or '__pycache__' in p.parts or p.name=='manifest.json':continue
        if p.suffix=='.png':
            with Image.open(p) as im:im.verify()
            raw=p.read_bytes();i=8
            while i<len(raw):
                assert raw[i+4:i+8] not in (b'tEXt',b'iTXt',b'zTXt',b'eXIf',b'tIME')
                i+=12+struct.unpack_from('>I',raw,i)[0]
        if p.suffix in ('.py','.md','.html','.json','.ps1'):
            s=p.read_text('utf8').lower()
            for x in [str(Path.home()),Path.home().as_posix(),os.environ.get('COMPUTERNAME','')]:
                if len(x)>4:assert x.lower() not in s
        sums[p.relative_to(root).as_posix()]=digest(p)
    for fn in ['index.html','README.md']:
        for link in re.findall(r'(?:src="|href="|\]\()([^")]+)',(B/fn).read_text('utf8')):
            assert link=="manifest.json" or link.startswith(('https:','#')) or (B/link).exists(),link
    (B/'manifest.json').write_text(json.dumps(dict(sha256=sums,prior_files_verified=True),indent=2),'utf8')
    print(len(sums),'files checked')
if __name__=='__main__':check()
