"""Static fixture tests. Uses dummy bytes, never opens a candidate or starts an engine."""
import json,hashlib,struct,tempfile
import cache,probes
from cache import HERE,need,scan,exact_cache,ASSETS,EXTRAS
def fixture(root):
    def put(path,data):
        p=root/path
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data)
    def asset(path,data):
        put(path,data)
        obj='.godot/imported/'+path.split('/')[-1]+('.scn' if path.endswith('.glb') else '.ctex')
        put(path+'.import',f'path="res://{obj}"\nsource_file="res://{path}"\n'.encode())
        dest=b'dummy-object-'+path.encode()
        put(obj,dest)
        put(obj.rsplit('.',1)[0]+'.md5',('source_md5="'+hashlib.md5(data).hexdigest()+'"\ndest_md5="'+hashlib.md5(dest).hexdigest()+'"\n').encode())
    put('.godot/uid_cache.bin',b'dummy')
    for key in ASSETS[:6]:asset(key,key.encode())
    extra=set()
    for role,names in EXTRAS.items():
        views=[]
        body=b''
        for name in names:
            k=f'fighters/{role}_{name}.png'
            data=k.encode()
            asset(k,data)
            extra.update([k,k+'.import'])
            views.append(dict(buffer=0,byteOffset=len(body),byteLength=len(data)))
            body+=data
        text=json.dumps(dict(images=[dict(bufferView=i) for i in range(len(views))],bufferViews=views)).encode()
        asset(f'fighters/{role}.glb',struct.pack('<4sIII4s',b'glTF',2,len(text)+len(body)+28,len(text),b'JSON')+text+struct.pack('<I4s',len(body),b'BIN\0')+body)
    files=scan(root)
    return {k:v for k,v in files.items() if k not in extra and not k.startswith('.godot/')},files

def reject(name,fn):
    try:fn()
    except (RuntimeError,ValueError,FileNotFoundError) as error:
        print("REJECT",name,str(error)[:75])
    else:raise RuntimeError("accepted "+name)

def main():
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        out=cache.Path(temp)
        root=out/'dummy'
        source,full=fixture(root)
        need(len(exact_cache(root,source,full))==14,'dummy cache')
        print('OK dummy cache 15 pairs')
        reject("missing approval",lambda:cache.verify(out,out,out))
        (out/'approved.json').write_bytes(b'invalid contract')
        reject("wrong contract",lambda:cache.verify(out,out,out))
        reject("wrong 141-file pin",lambda:cache.source_pin({str(i):'0'*64 for i in range(141)}))
        reject("changed source digest",lambda:exact_cache(root,{**source,ASSETS[0]:"0"*64},full))
        reject("incomplete inventory",lambda:exact_cache(root,source,{k:v for k,v in full.items() if k!='.godot/uid_cache.bin'}))
        for name,rel in [('broken md5','.godot/imported/oath.glb.md5'),('foreign texture','fighters/echo_Twill.png'),('changed object','.godot/imported/echo.glb.scn'),('wrong remap','fighters/echo_Twill.png.import'),('empty uid','.godot/uid_cache.bin'),('unexpected import','.godot/imported/extra.scn')]:
            path=root/rel
            before=path.read_bytes() if path.exists() else None
            path.write_bytes(b'')
            reject(name,lambda:exact_cache(root,source,scan(root)))
            if before is not None:path.write_bytes(before)
        tests=out/'tests'
        tests.mkdir()
        (tests/'fighter_replay.gd').write_text('extends RefCounted\n\t\t\tgame.fx._process(1./60)\n',encoding='utf8')
        probes.generate(out,out,fixture=True)
        for name,token in [('counter','observe_arm(side,i)'),('clip','count!=87333'),('hero','surface_get_array_index_len')]:
            need(token in (out/(name+'.gd')).read_text(encoding='utf8'),'static insertion '+name)
        print('OK pinned legacy templates and static insertions only')
if __name__=='__main__':main()
