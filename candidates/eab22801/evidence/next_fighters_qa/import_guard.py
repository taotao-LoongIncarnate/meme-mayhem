"""Verify additions in a freshly imported private project without touching the source."""
import hashlib, json, struct

def embedded(root):
    for role in ('oath','echo'):
        glb=root/'fighters'/(role+'.glb')
        if not glb.is_file():
            continue
        raw=glb.read_bytes()
        magic,version,size,length,chunk=struct.unpack_from('<4sIII4s',raw)
        if (magic,version,size,chunk)!=(b'glTF',2,len(raw),b'JSON'):
            raise ValueError('bad GLB header '+role)
        doc=json.loads(raw[20:20+length])
        for im in doc.get('images',[]):
            if 'bufferView' not in im:continue
            v=doc['bufferViews'][im['bufferView']]
            if v['buffer']!=0:continue
            start=28+length+v.get('byteOffset',0)
            yield role,hashlib.sha256(raw[start:start+v['byteLength']]).hexdigest()

def additions(stage,original,current):
    for path,sha in original.items():
        if current.get(path)!=sha:raise ValueError('removed or modified frozen file: '+path)
    extra={p:current[p] for p in current.keys()-original.keys()}
    textures=set(embedded(stage))
    for name,digest in extra.items():
        p=stage/name
        if name.endswith('.gd.uid') and name[:-4] in original and p.read_text().strip().startswith('uid://'):
            continue
        if p.parent==stage/'fighters':
            if p.suffix=='.import' and name[:-7] in current:
                text=p.read_text(encoding='utf8')
                if ('source_file="res://'+name[:-7]+'"') in text and 'path="res://.godot/imported/' in text:
                    continue
            if p.suffix=='.png' and name+'.import' in current and (p.stem.split('_')[0],digest) in textures:
                continue
        raise ValueError('unexpected generated file: '+name)
    return dict(sorted(extra.items()))
