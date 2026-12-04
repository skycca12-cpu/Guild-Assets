"""New native-pixel grass clusters. The palette is the V3 grass sprite palette,
not pixels from the reference image. Masks are independent small silhouettes.
The rendered overlay is cosmetic only; it never changes terrain collision."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, distance_transform_edt
MASKS=[
['.......','...h...','..mh.h.','.hmmhm.','.msmsm.','..ss...'],
['.........','..h...h..','..mh.h...','.smmhm...','.smmms.h.','..smsmh..','...ssm...'],
['......','..h...','..m.h.','.smhm.','..smm.','..ss..'],
['..........','.....h....','..h..mh.h.','..mh.smhm.','.hmm.smmm.','.smsmssm..','..sss.....'],
['........','.....h..','..h..m..','.hm.hm..','.smmms..','..smmsh.','...ss...'],
['.......','..h....','..m.h..','.hmhmh.','.smmmm.','..ssm..']]
# V3 grass colors, darkened/blended during compositing to avoid excessive contrast in short ground grass.
PALETTE={'s':(48,77,50,255),'m':(94,129,62,255),'h':(161,183,93,255)}
def make_assets(out):
 out.mkdir(exist_ok=True,parents=True);assets=[]
 for i,mask in enumerate(MASKS):
  a=np.zeros((len(mask),len(mask[0]),4),np.uint8)
  for y,row in enumerate(mask):
   for x,k in enumerate(row):
    if k!='.':a[y,x]=PALETTE[k]
  im=Image.fromarray(a);assets.append(im);im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(out/f'short-grass-{i+1:02d}-hd.png')
 return assets

def apply(ground,allowed,path,forest,raised,face,water,seed,out):
 h,w=allowed.shape; rng=np.random.default_rng(seed+619); sprites=make_assets(out)
 # Multi-scale patchiness makes open areas short and sparse, edges richer. No regularly tiled stamps.
 def field(w0,h0):return np.asarray(Image.fromarray(rng.integers(0,255,(h0,w0),dtype=np.uint8)).resize((w,h),Image.Resampling.BICUBIC),dtype=float)/255
 n=field(32,22)*.6+field(76,52)*.4;pd=distance_transform_edt(~path);fd=distance_transform_edt(~forest);wd=distance_transform_edt(~water);ed=distance_transform_edt(~face)
 edge=np.maximum.reduce([np.exp(-pd/18),.82*np.exp(-fd/24),.78*np.exp(-wd/15),.85*np.exp(-ed/13)])
 prob=np.clip(.006+.135*np.maximum(0,n-.25)**2+.095*edge*n,0,.18)
 # Vary luminance on ground using the same original texture, never over paths, water, cliffs or crops.
 shade=(n-.5)*.10; ground[allowed]*=(1+shade[allowed,None]);
 # transparent overlay carries just the new grass pixels, exact native coordinates.
 overlay=np.zeros((h,w,4),np.uint8); count=0; choices=np.argwhere(allowed & (rng.random((h,w))<prob/2.6));rng.shuffle(choices)
 for y,x in choices:
  sprite=sprites[int(rng.integers(len(sprites)))];a=np.array(sprite); 
  if rng.random()<.5:a=a[:,::-1].copy()
  sh,sw=a.shape[:2];x0=x-sw//2;y0=y-sh+1
  if x0<0 or y0<0 or x0+sw>w or y0+sh>h:continue
  mask=(a[:,:,3]>0)&allowed[y0:y0+sh,x0:x0+sw];
  if mask.sum()<5:continue
  # Make the shadow/bright tips local to the original ground color. Native pixel edges remain crisp.
  base=ground[y0:y0+sh,x0:x0+sw]; strength=.24+.28*edge[y,x]+.18*n[y,x]; strength=min(.78,strength)
  color=base*(1-strength)+a[:,:,:3]*strength
  tile=overlay[y0:y0+sh,x0:x0+sw]; tile[mask,:3]=np.clip(color[mask],0,255).astype(np.uint8);tile[mask,3]=255;count+=1
 im=Image.fromarray(overlay); im.save(out.parent/'grass-detail-overlay.png');print('short grass clusters',count,'pixel coverage',int((overlay[:,:,3]>0).sum()));return im,count
