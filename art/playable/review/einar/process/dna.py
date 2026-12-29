"""Narrow little-endian SDNA reader. Treat .blend bytes as inert records, not an application."""
from pathlib import Path
import re,struct,math,json,sys
base=Path('.runs/next_fighters/pro_reference/einar')
raw=base/'einar.raw'
def records(stream):
    stream.seek(0)
    assert stream.read(12)==b'BLENDER-v305'
    while True:
        code,size,ptr,sdna,num=struct.unpack('<4sIQII',stream.read(24));p=stream.tell()
        if code==b'ENDB':break
        assert p+size<=318056182
        yield code.rstrip(b'\0'),ptr,p,size,sdna,num
        stream.seek(p+size)
def layout(data):
    def number():
        nonlocal i
        count=struct.unpack_from('<I',data,i)[0];i+=4;return count
    def strings(tag):
        nonlocal i
        assert data[i:i+4]==tag;i+=4
        out=[]
        for _ in range(number()):
            end=data.index(b'\0',i);out.append(data[i:end].decode('ascii'));i=end+1
        i=(i+3)&~3
        return out
    assert data[:4]==b'SDNA';i=4
    names=strings(b'NAME');types=strings(b'TYPE');assert data[i:i+4]==b'TLEN';i+=4
    sizes=struct.unpack_from('<%dH'%len(types),data,i);i=(i+2*len(types)+3)&~3
    assert data[i:i+4]==b'STRC';i+=4
    defs={};order=[]
    for _ in range(number()):
        tag,count=struct.unpack_from('<HH',data,i);i+=4;name=types[tag];order.append(name);fields={};off=0
        for j in range(count):
            t,n=struct.unpack_from('<HH',data,i);i+=4
            desc=names[n];pointer='*' in desc.split('[')[0]
            sz=(8 if pointer else sizes[t])*math.prod(map(int,re.findall(r'\[(\d+)\]',desc)))
            fields[desc.split('[')[0].lstrip('*')]=(off,sz,types[t],pointer)
            off+=sz
        if name in ('Mesh','Object','MVert','MPoly','CustomDataLayer','MLoop','CustomData','ID'):assert off==sizes[tag],(name,off,sizes[tag])
        defs[name]=fields
    return defs,order
class Project:
    def __init__(self):
        self.f=raw.open('rb')
        import hashlib
        assert hashlib.file_digest(self.f,'sha256').hexdigest()=='e83e3f6259339edf54e0ea373ae3a59d47701167459e02f81a32e1876242b3b2'
        self.d,self.order=layout(next(self.load(p,z) for c,a,p,z,d,n in records(self.f) if c==b'DNA1'))
        self.maps={};self.objects={};self.meshes={};self.libs=[]
        for c,a,p,z,d,n in records(self.f):
            if c in (b'OB',b'ME'):
                label=self.text(p,'ID','name')[2:]
                (self.objects if c==b'OB' else self.meshes)[label]=p
            if c==b'LI':self.libs.append(p)
            if c in (b'ME',b'OB',b'DATA') and (c!=b'DATA' or (d!=0 and self.order[d] in ('CustomDataLayer','MVert','MPoly','MLoop','MEdge'))):
                self.maps[a]=(p,z,self.order[d],n)
    def load(self,p,z):
        assert 0<=p<=318056182-z
        self.f.seek(p);return self.f.read(z)
    def at(self,p,tag,field):return p+self.d[tag][field][0]
    def text(self,p,t,f):
        off,size,_,_=self.d[t][f]
        return self.load(p+off,size).split(b'\0')[0].decode('utf8','replace')
    def get(self,p,t,f,fmt=None):
        off,size,_,ptr=self.d[t][f]
        if fmt is None:fmt={1:'b',2:'h',4:'i',8:'Q'}[size]
        assert size==struct.calcsize('<'+fmt),(t,f,size,fmt)
        result=struct.unpack('<'+fmt,self.load(p+off,size))
        return result if len(result)>1 else result[0]
    def layers(self,p,where):
        loc=self.at(p,'Mesh',where);a=self.get(loc,'CustomData','layers')
        if not a:return
        start,size,kind,count=self.maps[a];assert kind=='CustomDataLayer'
        for idx in range(count):
            l=start+(size//count)*idx
            addr=self.get(l,'CustomDataLayer','data')
            yield self.get(l,'CustomDataLayer','type'),self.text(l,'CustomDataLayer','name'),self.maps.get(addr)
def index():
    q=Project();assert not q.libs
    print(len(q.objects),len(q.meshes),len(q.maps))
    print(' '.join(q.d['Object'])[:710])
    result={}
    for name,p in q.objects.items():
        if not name.startswith(('GEO-','Eye_')) or any(u in name for u in ('blood','broken','wrench','dart','cut','messy','peach','anim','proxy')):continue
        a=q.get(p,'Object','data')
        if a not in q.maps or q.maps[a][2]!='Mesh':continue
        m=q.maps[a][0]
        layers={str(t):desc for f in ['vdata','pdata','ldata','edata'] for t,l,desc in q.layers(m,f) if t in (0,3,25,26)}
        rec=dict(mesh=q.text(m,'ID','name'),mat=q.get(p,'Object','obmat','16f'),hide=q.get(p,'Object','visibility_flag') if 'visibility_flag' in q.d['Object'] else None,layers=layers)
        result[name]=rec
    (base/'meshes.json').write_text(json.dumps(result),encoding='utf8')
    print(len(result),'indexed')
if __name__=='__main__':index()
