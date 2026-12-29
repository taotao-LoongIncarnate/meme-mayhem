"""Number of other-material samples between projected upper and visible eye, per column."""
from PIL import Image
from pathlib import Path
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,json
a=np.asarray(Image.open('masks.png'))
report=[]
for r in [0,1]:
    for k in range(4):
        x=10+k*272
        y=45+r*195+27
        block=a[y:y+156,x:x+264]
        upper=(block==[200,109,67]).all(2)
        seen=(block==[238,233,222]).all(2)|(block==[11,169,190]).all(2)
        depth=[]
        for u,e in zip(upper.T,seen.T):
            if not e.any():continue
            top=e.argmax()
            if not u[:top].any():continue
            depth.append(int(top-1-np.flatnonzero(u[:top])[-1]))
        record=dict(side='.R' if k<2 else '.L',model='406a4aac' if k%2 else '91b0634c',angle=[22,58][r],columns_with_upper_and_eye=len(depth),intervening_samples=sum(depth),maximum=max(depth),width_in_columns=sum(d>0 for d in depth))
        print(record);report.append(record)
Path('aperture.json').write_text(json.dumps(report,indent=2),'utf8')
