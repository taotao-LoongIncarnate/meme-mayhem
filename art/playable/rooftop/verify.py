"""Read-only handoff verification after transfer. Standard library only."""
import hashlib,json,sys,zlib,struct
from pathlib import Path
root=Path(__file__).resolve().parent
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def validate_png(path):
    with path.open('rb') as f:
        assert f.read(8)==b'\x89PNG\r\n\x1a\n'
        total=0
        decompressor=zlib.decompressobj()
        while True:
            size,kind=struct.unpack('>I4s',f.read(8))
            b=f.read(size)
            assert (zlib.crc32(kind+b)&0xffffffff)==struct.unpack('>I',f.read(4))[0]
            if kind==b'IHDR':
                w,h,bits,mode,compression,filtering,interlace=struct.unpack('>IIBBBBB',b)
                assert (w,h,bits,mode,interlace)==(2560,1280,16,2,0)
            elif kind==b'IDAT':
                total+=len(decompressor.decompress(b))
            elif kind==b'IEND':
                total+=len(decompressor.flush())
                assert decompressor.eof and total==h*(1+w*3*(bits//8))
                assert not f.read(1)
                return w,h,bits
def verify(d):
    inputs=json.loads((d/'inputs.json').read_bytes())
    rep=json.loads((d/'review.json').read_bytes())
    assert rep['save_reopen'] and rep['shield']['hand_gap_m']>0
    for key in ('oath','echo'):
        meta=inputs[key]
        assert digest(root.parent/key/(key+'.glb'))==meta['sha256']
        assert digest(root.parents[2]/'tooling/next_fighters/rig'/(key+'.json'))==meta['rig_sha256']
        assert meta['sha256'] in (root.parent/key/'STABLE.md').read_text(encoding='utf8').lower()
        assert rep[key]['bones']==45 and rep[key]['bbox_max_error_m']<.00001
        print(key,meta['triangles'],rep[key]['vertices'],meta['sha256'])
    for name,value in inputs['scripts'].items():
        if name!='run.py':assert digest(root/'rebuild'/name)==value,name
    assert {v['sha256'] for v in rep['images'].values() if v['packed']}=={s for key in ('oath','echo') for s in inputs[key]['embedded'].values()}
    assert len(rep['images'])==7
    evidence=json.loads((d/'evidence/source.json').read_bytes())
    assert evidence['upstream_scripts']==inputs['scripts']
    output=d/'preview/Rooftop-Blender-CPU.png'
    assert digest(output)==evidence['preview']
    print('Preview',validate_png(output),digest(output))
    for path,key in [(d/'Rooftop.blend','original_blend'),(d/output.name,'original_png')]:
        if '--archive' in sys.argv and not path.exists():
            print('Local only',path.name)
            continue
        assert digest(path)==evidence[key]
        print('Original',path.name,evidence[key])
    if (d/output.name).exists():
        assert validate_png(d/output.name)==validate_png(output)
        assert idat(output)==idat(d/output.name)
    print('Reopen evidence',rep['blender'],'/ gap m',rep['shield']['hand_gap_m'])

def idat(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        f.read(8)
        while True:
            n,k=struct.unpack('>I4s',f.read(8))
            buf=f.read(n)
            if k==b'IDAT':h.update(buf)
            if k==b'IEND':return h.digest()
            f.read(4)

if __name__=='__main__':
    if sys.flags.optimize:raise RuntimeError('Run without -O')
    keys=(root/'handoff.sha256').read_text(encoding='utf8').splitlines()
    for row in keys:
        h,name=row.split('  ',1)
        path=(root/name).resolve()
        assert path.is_relative_to(root) and digest(path)==h,name
    print('Manifest valid',len(keys))
    verify(root)
