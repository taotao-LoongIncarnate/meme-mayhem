"""Read fixed boxes in the opening from retake01. Only compare the identical framing."""
import os
os.environ["OPENBLAS_NUM_THREADS"]="1"
from PIL import Image
import numpy as np,sys
im=np.asarray(Image.open(sys.argv[1]))[:,:,:3]
assert im.shape[:2]==(720,1280)
boxes=[
 ("echo knot",(1129,164,1171,196)), ("echo glasses",(1029,211,1088,241)),
 ("echo cheek",(1089,226,1105,242)), ("echo tee",(1060,295,1074,310)),
 ("echo trousers",(1021,443,1071,482)), ("echo jacket",(1098,289,1147,343)),
 ("echo sole",(978,590,1013,601)), ("oath hair",(159,157,220,182)),
 ("oath chest",(176,268,217,307)), ("oath sleeve",(66,281,106,315)),
 ("oath glove",(356,258,401,296)), ("oath spring",(326,296,354,322)),
 ("oath forearm",(74,357,132,396))]
for name,(x,y,r,b) in boxes:
    region=im[y:b,x:r].astype(float)
    a=region.reshape(-1,3)
    Y=region@np.array([.2126,.7152,.0722])
    ridge=Y[1:-1,1:-1]-np.maximum(Y[2:,1:-1],Y[:-2,1:-1])
    print(name,(x,y,r,b),"pixels",len(a),"Y10/50/95",np.rint(np.percentile(Y,[10,50,95])).astype(int),
          "rgb50",np.rint(np.median(a,axis=0)).astype(int),"clipped",int((a.max(axis=1)==255).sum()),"ridge>40",int((ridge>40).sum()))
