"""Check mirror inputs, cancel peaks, wall separation and pause equivalence."""
from pathlib import Path
from collections import defaultdict,Counter
import csv,sys,json,math
from probes import rows
from cache import need
def main():
    out=Path(sys.argv[1])
    data=rows(out,'ranges')
    pauses=rows(out,'pause')
    need(len(pauses)==14 and all(x['clock']==x['resume_clock'] and x['mode']=='fight' and x['errors']=='0' for x in pauses),'pause status')
    by=defaultdict(list)
    for r in data:by[r['label'],r['seat']].append(r)
    need(len(by)==104,'coverage')
    mismatches=[]
    pause_delta=0.
    gates=[]
    base_peaks={}
    mirror_max=0.
    with (out/'range-summary.tsv').open('x',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('label seat gap chosen hits combo hp advance_mm move frame arm t cancel_mm link_frame link_count'.split())
        for (label,seat),trial in by.items():
            r=trial[0]
            kind=r['kind']
            n=int(r['n'])
            expected=80 if kind in ('chain','palm') else 32
            need(len(trial)==expected,'truncated')
            mirror=by[label,str(3-int(seat))]
            for a,b in zip(trial,mirror):
                for field in ['chosen','hits','max_combo','final_hp','t','move','frame','freeze','held','phase','hp','combo']:
                    need(a[field]==b[field],f'mirror {label} {field}')
                for col in ['x','opponent_x','lx','ly','lz','rx','ry','rz']:
                    diff=abs(float(a[col])*(-1 if col.endswith('x') else 1)-float(b[col]))
                    mirror_max=max(diff,mirror_max)
                    need(diff<.0001,'mirror position '+label)
            if r['style']:
                baseline=by[f'{kind}-{n}--0',seat]
                for u,v in zip(trial,baseline):
                    for field in ['t','cmd','target','move','frame','freeze','held','phase','hp','combo','x','opponent_x']:
                        if u[field]!=v[field]:mismatches.append((label,seat,u['t'],field,u[field],v[field]))
                    for col in ['lx','ly','lz','rx','ry','rz']:
                        pause_delta=max(pause_delta,abs(float(u[col])-float(v[col])))
            edges=Counter(x['phase'] for x in trial)
            def peak(phase):
                return max(((float(x[col]),x['move'],x['frame'],col,x['t']) for x in trial if x['phase']==phase for col in ['left_mm','right_mm']),default=(0.,'','','',''))
            advance,link=peak('advance'),peak('link')
            w.writerow([label,seat,r['gap'],r['chosen'],r['hits'],r['max_combo'],r['final_hp'],*advance,link[0],link[4],edges['link']])
            if not r['style']:
                for name,peakrow in [('advance',advance),('link',link)]:
                    key=kind+'_'+name
                    if key not in base_peaks or peakrow[0]>base_peaks[key][0]:base_peaks[key]=[*peakrow,label]
            if advance[0]>400:gates.append([label,seat,*advance])
    result=dict(rows=len(data),cases=len(by),interruptions=len(pauses),max_mirror_m=mirror_max,max_paused_m=pause_delta,
                pause_differences=mismatches,peaks=base_peaks,over400=gates)
    (out/'ranges.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print('RANGES',len(by),'interruptions',len(pauses),'pause drift',pause_delta,'mismatches',len(mismatches),'over400',len(gates))
    need(not mismatches and pause_delta<.0001,'resume changed replay')
    need(not gates,'range over 400 mm')
if __name__=='__main__':main()
