"""Independent review of root-relative elbow travel including real throw and super transitions."""
import math,sys,json,csv
from pathlib import Path
from cache import need
def main():
    root=Path(sys.argv[1])
    prev={}
    pairs=[]
    with (root/'transitions.tsv').open('x',encoding='utf8',newline='') as f:
        report=csv.writer(f,delimiter='\t',lineterminator='\n')
        report.writerow('case role seat face move joint tick0 tick1 f0 f1 held0 held1 freeze0 freeze1 combo0 combo1 root0 root1 target0 target1 x0 y0 z0 x1 y1 z1 delta_mm kind'.split())
        for line in (root/'frames.jsonl').open(encoding='utf8'):
            r=json.loads(line)
            if r['actor']!=r['slot'] or not r['move']:continue
            k=r['id'],r['role'],r['actor']
            a=prev.get(k)
            prev[k]=r
            if not a or a['move']!=r['move'] or a['face']!=r['face'] or a['tick']+1!=r['tick']:continue
            for arm in ['forearm.L','forearm.R']:
                pos=[[u['pts'][arm][0]-u['x'],u['pts'][arm][1]-u['y'],u['pts'][arm][2]] for u in [a,r]]
                mm=math.dist(*pos)*1000
                kind='continuous' if r['frame']==a['frame']+1 else 'transition'
                if mm>400 or (r['id']=='shared.throw' and r['role']=='oath' and arm.endswith('L') and 165<=r['tick']<=173):
                    row=[r['id'],r['role'],r['actor']+1,r['face'],r['move'],arm,a['tick'],r['tick']]
                    report.writerow(row+[s[key] for key in ['frame','held','freeze','combo','x','target_x'] for s in [a,r]]+pos[0]+pos[1]+[mm,kind])
                    if mm>400:pairs.append((r['id'],r['actor']+1,r['tick'],arm,round(mm,3),kind))
    print('Over 400 mm',pairs)
if __name__=='__main__':main()
