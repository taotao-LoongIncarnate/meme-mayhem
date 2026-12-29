"""Offline retake02 receipt reader. Does not run archived code, engines or executables."""
import csv
import json
import hashlib
from pathlib import Path
import struct
import sys
import zipfile
import zlib

if not __debug__:
    raise SystemExit('Do not use -O')
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
DIST=ROOT/'dist/Meme-Mayhem-Heroes-eab22801'
GAME=HERE.parent/'game'
QA=HERE/'next_fighters_qa/evidence/retake02'
PACKAGE=HERE/'package'
PIN='eab22801856c7a8cdaafb219cc49625ebf85996c5d700eefb9b6413a5215c2cc'
EXE='89abd2c03983b9ddcbc1d27093bcb13f891df9bed3784f840dd8e57cc635f838'
ZIP='e1f5c2dea4c91e05b205c874b33465b2ba8305c2242bb5238823bb0383571038'


def sha(f):
    with f.open('rb') as s:
        return hashlib.file_digest(s,'sha256').hexdigest()


def read(f):
    return f.read_text('utf-8-sig')


def doc(f):
    return json.loads(read(f))


def pairs(f):
    rows=[line.split('  ',1) for line in read(f).splitlines()]
    mapping={n:h.lower() for h,n in rows}
    assert len(mapping)==len(rows)
    return mapping


def check(root, mapping):
    for name,digest in mapping.items():
        f=root/name
        assert root in f.parents and f.resolve()==f and f.is_file() and sha(f)==digest,name


def png(f):
    with f.open('rb') as s:
        assert s.read(8)==b'\x89PNG\r\n\x1a\n'
        z=zlib.decompressobj()
        total=0
        while True:
            length,kind=struct.unpack('>I4s',s.read(8))
            raw=s.read(length)
            assert zlib.crc32(kind+raw)==struct.unpack('>I',s.read(4))[0]
            if kind==b'IHDR':
                w,h,b,m,c,t,i=struct.unpack('>2I5B',raw)
                assert (w,h,b,c,t,i)==(1280,720,8,0,0,0) and m in (2,6)
            if kind==b'IDAT':
                total+=len(z.decompress(raw))
            if kind==b'IEND':
                total+=len(z.flush())
                assert z.eof and not z.unused_data and not s.read(1)
                assert total==h*(1+w*(3 if m==2 else 4))
                return


def archive_members(exe):
    with exe.open('rb') as stream:
        def readfmt(fmt):
            return struct.unpack(fmt,stream.read(struct.calcsize(fmt)))
        assert stream.read(2)==b'MZ'
        stream.seek(60)
        stream.seek(readfmt('<I')[0])
        assert stream.read(4)==b'PE\x00\x00' and readfmt('<H')[0]==0x8664
        stream.seek(-12,2)
        length,end=readfmt('<Q4s')
        offset=exe.stat().st_size-length-12
        stream.seek(offset)
        magic,fmt,major,minor,patch,flags,base,index=readfmt('<4s5I2Q')
        assert end==magic==b'GDPC' and (fmt,major,minor,patch,flags)==(4,4,8,0,2)
        assert 40<=base<index<length
        stream.seek(offset+index)
        count,=readfmt('<I')
        assert count==104
        rows={}
        for _ in range(count):
            n,=readfmt('<I')
            assert 0<n<=2048
            name=stream.read(n).rstrip(b'\0').decode('utf8')
            pos,size,md5,flags=readfmt('<QQ16sI')
            assert name not in rows and not flags and pos+base+size<=index
            assert not name.startswith(('tests/','training/verify','/')) and '..' not in name.split('/')
            assert 'cpu_capture' not in name
            cursor=stream.tell()
            stream.seek(offset+base+pos)
            m=hashlib.md5(usedforsecurity=False)
            h=hashlib.sha256()
            left=size
            while left:
                block=stream.read(min(left,262144))
                assert block
                m.update(block)
                h.update(block)
                left-=len(block)
            assert m.digest()==md5,name
            rows[name]={'bytes':size,'sha256':h.hexdigest()}
            stream.seek(cursor)
        assert 0<=offset+length-stream.tell()<=128 and not any(stream.read(offset+length-stream.tell()))
        return rows


def evidence():
    assert sha(HERE/'manifest.json')==sha(HERE.parent/'manifest.json')==PIN
    src=doc(HERE/'manifest.json')
    assert len(src)==141 and set(src)=={f.relative_to(GAME).as_posix() for f in GAME.rglob('*') if f.is_file()}
    check(GAME,src)
    imp=pairs(HERE/'imported.sha256')
    assert len(imp)==193 and all(imp[n]==h for n,h in src.items())
    args=doc(HERE/'batch-relative.json')
    assert args['inputs_sha256']==sha(HERE/'inputs.json')
    assert args['runtime_sha256']==sha(HERE/'runtime.json')
    inputs=doc(HERE/'inputs.json')
    assert inputs['game/cpu_capture.gd']==sha(HERE/'frames.gd')
    assert sum(n.startswith('game/') and imp.get(n[5:])==h for n,h in inputs.items())==159
    upstream=pairs(HERE/'upstream.sha256')
    assert len(upstream)==15
    check(HERE,{n:h for n,h in upstream.items() if n not in ('batch-init.sh','modules.txt')})
    log=read(HERE/'guest.log')
    assert 'llvmpipe' in log and 'RENDER_EXIT=0' in log and 'GUEST_NO_GPU' in log
    guest=[json.loads(x[7:]) for x in log.splitlines() if x.startswith('RECORD ')]
    frames=[json.loads(x) for x in read(HERE/'frames.jsonl').splitlines()]
    rows=doc(HERE/'verified.json')
    assert len(guest)==len(rows)==len(frames)==2
    for i,(label,step) in enumerate([('opening',64),('guard',157)]):
        f=HERE/(label+'.png')
        r=rows[i]
        assert r['path']==f.name and r['step']==frames[i]==guest[i] and frames[i]['step']==step
        assert r['headless_match'] and r['guest_exit_ok'] and r['inputs_sha256']==sha(HERE/'inputs.json')
        assert r['bytes']==f.stat().st_size and r['sha256']==sha(f) and sha(f)+'  /tmp/'+f.name in log
        png(f)
    assert frames[1]['players'][1]['state']=='block' and frames[1]['players'][1]['hp']==98
    assert frames[1]['freeze']==4 and frames[1]['clock']==93
    print('PASS 141 source hashes, 193 import records, 159 mapped inputs, PNG CRC + guest/headless records at steps 64/157')
    return imp


def bundle(imp):
    delivered=doc(PACKAGE/'delivered.json')
    assert len(delivered)==11
    check(DIST,delivered)
    exe=DIST/'Meme-Mayhem.exe'
    archive=DIST/(DIST.name+'-Windows-x64.zip')
    assert delivered[exe.name]==EXE and delivered[archive.name]==ZIP
    assert pairs(DIST/'ZIP-SHA256.txt')=={archive.name:ZIP}
    listed=pairs(DIST/'SHA256.txt')
    assert len(listed)==8 and all(delivered[n]==h for n,h in listed.items())
    files=set(listed)|{'SHA256.txt'}
    with zipfile.ZipFile(archive) as z:
        assert len(z.infolist())==9 and set(z.namelist())=={DIST.name+'/'+n for n in files}
        for name in files:
            with z.open(DIST.name+'/'+name) as f:
                assert hashlib.file_digest(f,'sha256').hexdigest()==delivered[name],name
    entries=archive_members(exe)
    assert {n:[r['bytes'],r['sha256']] for n,r in entries.items()}==doc(PACKAGE/'pck.json')
    texture=[n for n in entries if n.endswith('.ctex')]
    assert len(texture)==13 and all(imp[n]==entries[n]['sha256'] for n in texture)
    receipt=doc(PACKAGE/'receipt.json')
    assert receipt['source']==PIN and receipt['exe_sha']==EXE and receipt['probe']==sha(PACKAGE/'packed.gd')
    remaps=doc(PACKAGE/'remaps.json')
    assert len(remaps)==receipt['assets']==52 and all(t in entries for dest in remaps.values() for t in dest)
    assert 'PACK_AUDIT|checks=265|failures=0' in receipt['events']
    assert 'MATCH COMPLETE [2, 0]' in read(PACKAGE/'match.log')
    assert len(read(PACKAGE/'passed.tsv').splitlines())==28
    assert (DIST/'检验记录.txt').read_bytes()==(PACKAGE/'检验记录.txt').read_bytes()
    print('PASS 9 ZIP members / 11 disk files / PE x64 / 104 PCK entries / 52 asset mappings / 13 textures')


def rows(name):
    with (QA/name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f,delimiter='\t'))


def motion():
    check(QA,pairs(QA/'evidence.sha256'))
    proof=doc(QA/'proof.json')
    assert proof['sha256']==PIN and proof['file_count']==141 and proof['list_sha256']==sha(HERE.parent/'game.sha256')
    for key in ('assets','core_match','fonts'):
        check(GAME,proof[key])
    check(QA,proof['manual'])
    report=doc(QA/'summary.json')
    assert report['matches_f0d3fa29'] and (report['cases'],report['contacts'],report['mirrors'])==(190,270,21470)
    assert read(QA/'external.txt').count('PASS|')==411
    vows=rows('vows.tsv')
    clip=rows('clip.tsv')
    steps=[r for r in rows('steps.tsv') if r['leg']]
    assert (len(vows),len(clip),len(steps))==(88,22,136)
    bad=[r for r in vows if float(r['elbow_step_m'])>.4]
    out=[r for r in clip if int(r['outside'])>0 or float(r['margin_px'])<0]
    assert {(r['seat'],r['vow'],int(r['frame'])) for r in bad}=={(s,'2',f) for s in ('1','2') for f in (4,8)}
    assert len(bad)==4 and len(out)==10 and 'VIOLATIONS 14' in read(QA/'gate.txt')
    assert {(r['seat'],int(r['frame'])) for r in out}=={(s,f) for s in ('1','2') for f in (2,4,5,6,8)}
    for direction,expected in [(1,-8.2),(-1,5.9)]:
        delta=[1000*float(r['dx_forward']) for r in steps if int(r['dir'])==direction and r['role']=='echo']
        assert len(delta)==34 and max(abs(x-expected) for x in delta)<.001
    print('Preserved QA failure: Oath 4 elbow + 10 clipping violations. Echo support drift -8.2/+5.9 mm per step (review only).')
    print('Evidence integrity only. No game execution, no motion sign-off.')


if __name__=='__main__':
    check(HERE,pairs(HERE/'local.sha256'))
    bundle(evidence())
    motion()
