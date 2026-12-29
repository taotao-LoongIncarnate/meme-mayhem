"""Read-only trial of localized thumb-heel weights. Does not save a scene or write a model."""
from pathlib import Path
D=Path(__file__).resolve().parent
code=(D/'wrist_probe.py').read_text(encoding='utf8')
exec(code[:code.index('def immutable(')] + code[code.index('def source('):code.index('previous=immutable')] + "ctx=source('C')\n" +code[code.index('d,read,names=ctx',code.index('previous=immutable')):code.index('for side in [')])
assert ctx['result']['sha256']=='5f8bc2be27d729ac8feb7638e0261d611650de13c774d0c7b814125632902ab7'
wrist,axes=basis('L')
ids,f=np.unique(tri[(xyz[tri,0]>.5).all(axis=1)].ravel(),return_inverse=True)
f=f.reshape(-1,3);p=xyz[ids];rest=1e3*(p-wrist)@axes.T
h=np.column_stack((p,np.ones(len(p))))
prop=names.index('prop_socket.L');hand=names.index('hand.L')
parts=hardware(prims,d,read,prop,wrist,axes,None)
trees={k:hit_tree(v) for k,v in parts.items()}
def smooth(a):
 x=np.clip(a,0,1)
 return x*x*(3-2*x)
def delta(rest,q,w):
 x,y,z=rest.T
 only=((q==prop)|(q==hand)|(w==0)).all(axis=1)
 # Proximal palm only; never touch the wrist, digits, nails or any device.
 return (.35*only*(y>=23)*(z>2)*(x<4)*smooth((-x+4)/24)*smooth((z-2)/14)*smooth((y-2)/18)*smooth((86-y)/32)*(w*(q==hand)).sum(axis=1))
transfer=delta(rest,q[ids],w[ids])
mask=transfer>1e-8
assert mask.any() and np.all(rest[mask,1]>22.99)
q2=q[ids].copy();w2=w[ids].copy()
for i in np.flatnonzero(mask):
 hw=w2[i,q2[i]==hand].sum()-transfer[i]
 q2[i]=[hand,prop,0,0];w2[i]=[hw,1-hw,0,0]
out={'sha':ctx['result']['sha256'],'affected':int(mask.sum()),'extent':[v.round(3).tolist() for v in (rest[mask].min(axis=0),rest[mask].max(axis=0))],'frames':{}}
print('PATCH',out)
old=json.loads((D/'hand_C.json').read_text())['.L']['poses']
assert np.all(transfer[rest[:,1]>86]==0)
for label,pose in poses.items():
 mats=np.array([pose[k] for k in names])
 v=sum(np.einsum('ij,ijk->ik',h,mats[q2[:,i]])*w2[:,i,None] for i in range(4))
 tree=hit_tree(v[f])
 pairs=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(f[i]).intersection(f[j])]
 row=out['frames'][label]=dict(self_pairs=len(pairs),previous=old[label]['self_pairs'])
 local=1e3*((v-mats[prop,3])@np.linalg.inv(mats[prop,:3])-wrist)@axes.T
 tree=hit_tree(local[f])
 row['device']={k:len(tree.overlap(t)) for k,t in trees.items()}
 row['initial']=old[label]['collisions']
 row['gap_mm']=round(27.427-float(local[mask,2].max()),5)
 if row['self_pairs']!=row['previous'] or sum(row['device'].values()) or sum(row['initial'].values()):print('UPDATE',label,row,flush=True)
(D/'pad_probe.json').write_text(json.dumps(out,indent=2))

