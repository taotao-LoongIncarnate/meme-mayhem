"""Inventory the original ZIP and stream only the character project out as inert data."""
import hashlib,json,struct,zipfile,shutil,stat,gzip,sys
from pathlib import Path,PurePosixPath
BASE=Path('.runs/next_fighters/pro_reference/einar')
def sha(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def scan():
    p=BASE/'einar.zip'
    assert sha(p)=='3cbb5a1dd9ffd3ca39edab420a83ea7f7db337b435a78ef27a0c87ff3e6977f7'
    with zipfile.ZipFile(p) as z:
        rows=[];seen=set()
        for a in z.infolist():
            x=PurePosixPath(a.filename)
            assert not x.is_absolute() and '..' not in x.parts and not set('\\:').intersection(a.filename) and not stat.S_ISLNK(a.external_attr>>16)
            assert a.filename.casefold() not in seen and not a.flag_bits&1
            seen.add(a.filename.casefold())
            if a.is_dir():continue
            rows.append(dict(name=a.filename,bytes=a.file_size,crc32=f'{a.CRC:08x}'))
        assert len(rows)<2000 and sum(r['bytes'] for r in rows)<4000000000
        print('Archive',len(rows),'files',sum(r['bytes'] for r in rows),'bytes')
        blends=[r for r in rows if r['name'].lower().endswith('.blend')]
        print(blends[:12])
        assert len(blends)==1
        a=blends[0]
        with z.open(a['name']) as f:
            head=f.read(16);print(head)
        dst=BASE/'raw.blend'
        if not dst.exists():
            with z.open(a['name']) as fr, dst.open('xb') as fw:shutil.copyfileobj(fr,fw,512*1024)
        assert dst.stat().st_size==a['bytes']
        a['sha256']=sha(dst)
        assert z.testzip() is None
        if head.startswith(b'BLENDER'):return
        raw=BASE/'einar.raw'
        if not raw.exists():
            if head.startswith(bytes.fromhex('28b52ffd')):
                import zstandard
                data=zstandard.ZstdDecompressor(max_window_size=16777216).stream_reader(dst.open('rb'),read_across_frames=True)
            elif head.startswith(bytes.fromhex('1f8b')):data=gzip.open(dst,'rb')
            else:raise ValueError('unexpected compression')
            with data as fr, raw.open('xb') as fw:
                while block:=fr.read(262144):
                    assert fw.tell()+len(block)<3000000000
                    fw.write(block)
        with raw.open('rb') as stream:print(raw.stat().st_size,stream.read(12))
        (BASE/'inventory.json').write_text(json.dumps(dict(sha256=sha(p),bytes=p.stat().st_size,contents=rows),indent=1),encoding='utf8')
if __name__=='__main__':scan()
