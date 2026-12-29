from PIL import Image
import numpy as np,sys
im=np.asarray(Image.open(sys.argv[1]))[:,:,:3]
assert im.shape[:2]==(720,1280)
for label,box in [('echo forelock',(935,294,965,310)),('echo face',(933,318,960,340)),('echo tee',(929,363,941,378)),('echo cargo',(912,481,934,525)),('echo sleeve',(963,363,987,402)),('echo sole',(960,532,996,537)),('oath cheek',(309,306,338,323)),('oath overall',(295,464,313,503)),('oath glove',(434,316,471,350)),('oath boots',(247,527,282,555))]:
 x,y,r,b=box
 a=im[y:b,x:r].reshape(-1,3)
 print(label,box,'n',len(a),'p10/50/90',np.percentile(a,[10,50,90],axis=0).astype(int).tolist(),'clipped',int((a.max(axis=1)==255).sum()),'rgb<5',int((a.max(axis=1)<5).sum()))
