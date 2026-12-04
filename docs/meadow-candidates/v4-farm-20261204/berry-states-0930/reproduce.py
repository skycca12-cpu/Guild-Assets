from pathlib import Path
import sys, hashlib
from PIL import Image
import numpy as np
from scipy.ndimage import label,binary_dilation
src,dst=map(Path,sys.argv[1:3]); assert src.resolve()!=dst.resolve()
seasons=('spring','summer','autumn','winter')
hashes=('7178716b5d2aafc10d65f5a09daac72d2c13eb88c161a5bc489ec60443b4eb9f','234d7eeab4ee0d4ee90f51bc043613f70d696092709611ea1e4bf7b9dd21feb8','99f7cd3915cfb0d8ccde520233c15d4bf45279806816b56decb97828d593f904','011a8d3bd4c9758c925ce8b958426a40b0db462ec0d744c917602d193b0390b9')
a={}
for s,h in zip(seasons,hashes):
 p=src/f'berry_{s}.png';assert hashlib.sha256(p.read_bytes()).hexdigest()==h
 a[s]=np.array(Image.open(p).convert('RGBA'));assert a[s].shape==(48,53,4)
r,g,b,al=a['spring'].astype(int).transpose(2,0,1)
m0=(r>g+15)&(b>g*.75)&(r>b+10)&(al>0)
l,_=label(m0,np.ones((3,3)));m=np.isin(l,[1,2,3,4,5,6,9,10,13]);m|=binary_dilation(m)&(r>g+7)&(b>g*.65)&(r>b+5)&(al>0)
l,n=label(m,np.ones((3,3)));assert n==9 and m.sum()==154
shifts=[(5,-4),(-1,6),(-2,4),(5,0),(8,18),(6,1),(-1,5),(-2,8),(1,-11)]
dst.mkdir(parents=True,exist_ok=True)
for s,v in a.items():
 out=v.copy()
 for i,(dy,dx) in enumerate(shifts,1):
  y,x=np.where(l==i);out[y,x,:3]=v[y+dy,x+dx,:3]
 assert np.array_equal(v[:,:,3],out[:,:,3]) and np.array_equal(v[~m],out[~m])
 Image.fromarray(out).save(dst/f'leafy_bush_{s}.png')
