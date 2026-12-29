"""Freeze only a successful isolated import of the intended game into a NEW directory."""
from pathlib import Path
from hashlib import sha256
import argparse, shutil, json, re, struct
from check_source import manifest_bytes


def fingerprint(root):
    return {p.relative_to(root).as_posix():sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file()}


def listing(table):
    return ''.join(f'{table[k]}  {k}\n' for k in sorted(table))


def write(path, text):
    path.write_bytes(text.encode('utf8'))


def check(test, note):
    if not test:
        raise ValueError(note)


def verify_textures(game):
    names=set()
    for role in ('oath','echo'):
        data=(game/'fighters'/f'{role}.glb').read_bytes()
        doc=json.loads(data[20:20+struct.unpack_from('<I',data,12)[0]])
        for img in doc.get('images',[]):
            check(img['mimeType']=='image/png',img)
            names.add(role+'_'+img['name']+'.png')
    actual={f.name for f in (game/'fighters').glob('*.png')}
    check(actual==names, (actual,names))
    out='asset\tbytes\tsha256\timported_resource\timported_sha256\n'
    for name in sorted(names|{'oath.glb','echo.glb'}):
        source=game/'fighters'/name
        sidecar=source.with_name(name+'.import').read_text(encoding='utf8')
        targets=re.findall(r'^path(?:\.[\w]+)?="res://([^"]+)"',sidecar,re.M)
        check(targets,name)
        for path in targets:
            f=game/path
            check(path.startswith('.godot/imported/') and f.is_file() and f.stat().st_size>0,path)
            out+=f'{name}\t{source.stat().st_size}\t{sha256(source.read_bytes()).hexdigest()}\t{path}\t{sha256(f.read_bytes()).hexdigest()}\n'
    return out


def run(args):
    root=Path(__file__).resolve().parents[1]
    source=root/'game'
    work=(root/'.runs'/args.origin).resolve()
    dest=(root/'.runs'/args.name).resolve()
    check(dest.parent==work.parent==root/'.runs' and not dest.exists(),dest)
    src=fingerprint(source)
    old=fingerprint(args.base)
    compiled=fingerprint(work/'game')
    check('.godot' not in [p.name for p in source.iterdir()],source)
    check(all(compiled.get(k)==v for k,v in src.items()),[k for k in src if src[k]!=compiled.get(k)])
    for k in set(compiled)-set(src):
        check(k.startswith('.godot/') or (k.startswith('fighters/') and k.endswith(('.png','.png.import'))),k)
    textures=verify_textures(work/'game')
    reports=[]
    verify=work/'.runs'/'verification'
    for item in json.loads((root/args.sources).read_text('utf8')):
        check(src[item['into'].removeprefix('game/')]==item['sha256'],item['into'])
    for label, phrase in [('import','Godot Engine'),('poses',' errors 0'),('full','crosses=5 ok=true'),('half','crosses=5 ok=true'),('nav','NAV cases=34 failures=0')]:
        path=work/(label+'.log')
        if args.suite and label!='import':
            path=verify/({'poses':'trajectory','full':'camera_extended','half':'camera_extended_half','nav':'navigation'}[label]+'.log')
        text=path.read_text('utf8')
        check(phrase in text and not re.search(r'ERROR:|WARNING:|FAIL ',text),label)
        reports.append(path)
    if args.suite:
        names=[m.group(1) for m in re.finditer(r'^Invoke-DuelCheck "([^"]+)"', (source/'tests'/'Verify-Game.ps1').read_text('utf8'), re.M)]
        check(len(names)==23, names)
        for name in names:
            text=(verify/(name+'.log')).read_text('utf8')
            check(text and not re.search(r'ERROR:|WARNING:|FAIL ',text),name)
    changes='status\tfile\tbase\tintegrated\n'
    for key in sorted(set(old)|set(src)):
        if old.get(key)!=src.get(key):
            status='added' if key not in old else 'removed' if key not in src else 'updated'
            changes+=f'{status}\t{key}\t{old.get(key,"")}\t{src.get(key,"")}\n'
    dest.mkdir()
    shutil.copytree(work/'game',dest/'game')
    check(fingerprint(dest/'game')==compiled,'snapshot readback')
    for f in reports:
        shutil.copy2(f,dest/f.name)
    shutil.copytree(work/'.runs'/'verification',dest/'verification')
    for directory in [root,dest]:
        (directory/'manifest.json').write_bytes(manifest_bytes(src))
        write(directory/'game.sha256',listing(src))
        write(directory/'from-f0d3fa29.tsv',changes)
    write(dest/'imported.sha256',listing(compiled))
    write(dest/'textures.tsv',textures)
    shutil.copy2(root/args.sources,dest/Path(args.sources).name)
    print('SOURCE',sha256(manifest_bytes(src)).hexdigest())
    print('IMPORTED',sha256(listing(compiled).encode()).hexdigest(),dest)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('origin')
    cli.add_argument('name')
    cli.add_argument('sources')
    cli.add_argument('--suite',action='store_true')
    cli.add_argument('--base',type=Path,required=True)
    run(cli.parse_args())
