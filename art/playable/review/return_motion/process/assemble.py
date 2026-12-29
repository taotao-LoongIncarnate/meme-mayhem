"""Lightweight join of per-sample view metadata and independent geometry observations.
No mesh, pose binary or rendered image decoded. Arg 1: an independently handed-off
wall.json (relative to project root). Optional 'candidate' label before approval.
"""
import csv,hashlib,json,os,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=root.parents[3];lab=p/'.runs/next_fighters/motion/return_lab';audit=p/'tooling/next_fighters/anatomy_review'
def read(f):return json.loads(f.read_bytes())
def path(f):return os.path.relpath(f,root).replace(chr(92),'/')
def main():
    final=(p/sys.argv[1]).resolve()
    assert final.is_relative_to(p) and final.name=='wall.json'
    approved=read(final)
    assert hashlib.sha256((final.parent/'fighter_motion.gd').read_bytes()).hexdigest()==approved['motion']
    roles=['oath','echo'];keys=['parent','sixth']
    obs=[read(audit/('return_'+t+'_samples.json')) for t in ['5414d48c','a2b44f01']]
    src=[read(lab/('review_'+k)/'wall.json') for k in keys]
    assert all(approved[k]==src[0][k]==src[1][k] for k in roles)
    data=dict(version=approved['motion'],candidate='candidate' in sys.argv,ref=path(final),frames={},model={k:approved[k] for k in roles})
    inputs=[]
    for s,k in enumerate(keys):
        assert all(src[s][r]==obs[s]['index'][r] for r in roles)
        with (lab/(k+'_index.tsv')).open(encoding='utf-8-sig') as f:
            inputs.append({(int(v['step']),v['name']):v for v in csv.DictReader(f,delimiter='\t') if v['name'] in ('wall_0_0','wall_1_0') and 184<=int(v['step'])<=226})
        assert len(inputs[s])==86
    for pair,v in inputs[0].items():
        for key in ['move','f0','state1','f1','freeze','attack_mask','opponent_mask','gap']:
            assert v[key]==inputs[1][pair][key],(key,pair)
    pick=sys.argv[2]
    groups={'focus':[193,190,191,192,194,195,226],'early':[*range(184,190),*range(196,202)],'middle':list(range(202,214)),'end':list(range(214,226))}
    assert approved['rows']==src[1]['rows']==obs[1]['index']['rows']
    assert src[0]['rows']==obs[0]['index']['rows']
    for part in [pick]:
        j=read(root/part/'data.json')
        assert j['roles']==data['model'] and j['seat']==0
        for t,x in j['ticks'].items():
            assert t not in data['frames']
            assert approved['rows'][t]==src[1]['rows'][t]
            row=dict(folder=part,thumb=x['thumb_mm'],hand=x['hand'],pair=[],cam=x['camera'],fov=x['fov'])
            for s,k in enumerate(keys):
                r=x['actors'][k];o=obs[s]['samples'][t]
                hashes=src[s]['rows'][t]
                assert hashes==obs[s]['index']['rows'][t] and r['sha256']==hashes[0] and src[s]['motion']==j['motion'][k]
                for i in [0,1]:
                    assert inputs[s][int(t),'wall_'+str(i)+'_0']['sha256']==hashes[i]
                assert r['projection_residual']<.005
                a=o['poses'][0]
                assert a['source_tick']==int(t) and a['oath']==[r['state'],r['frame']]
                assert len(r['images'])==2
                for name in r['images']:
                    assert (root/part/name).is_file()
                passed=o.get('vertex_10956')
                if passed:assert max(abs(a-b) for a,b in zip(x['thumb_mm'],passed['position']))<.02
                row['pair'].append(dict(key=k,inside=a['inside'],overlap=a['projection']['overlap_px'],
                    depth=passed['inside_mm'] if passed else None,bounds=o.get('separation_bounds'),shell=r['shell']))
                row['label']=a['oath'];row['other']=a['echo']
            data['frames'][t]=row
    assert set(map(int,data['frames']))==set(groups[pick])
    file='samples.js' if pick=='focus' else pick+'.js'
    with (root/file).open('x',encoding='utf-8') as f:
        if pick=='focus':
            f.write('const archive='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n')
        else:
            f.write('Object.assign(archive.frames,'+json.dumps(data['frames'],separators=(',',':'))+');\n')
    print('paired',len(data['frames']),approved['motion'],'86 hashes / both seats; one seat displayed')
if __name__=='__main__':main()
