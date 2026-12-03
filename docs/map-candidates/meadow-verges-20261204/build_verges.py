"""Versioned road-verge candidate from the supplied V3.3 ground and V3.4 grass art.
Usage: python build_verges.py GAME_ROOT OUTPUT_DIR (Pillow, numpy, scipy).
Never overwrites source. Only the road shoulders change; no placement or collision edits.
"""
import sys,json,hashlib,random,math
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import distance_transform_edt, binary_fill_holes
root,out=map(Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True)
layout=json.loads((root/'data/sunlit-meadow-layout.json').read_text())
w,h=layout['width'],layout['height']; yy,xx=np.ogrid[:h,:w]
dist=np.full((h,w),np.inf)
for route in layout['paths']:
 for a,b in zip(route,route[1:]):
  dx,dy=b['x']-a['x'],b['y']-a['y']; t=np.clip(((xx-a['x'])*dx+(yy-a['y'])*dy)/(dx*dx+dy*dy),0,1)
  dist=np.minimum(dist,np.hypot(xx-a['x']-dx*t,yy-a['y']-dy*t))
colors={'spring':[(154,123,75),(174,139,86),(135,108,65),(202,167,111),(188,153,98)],'summer':[(157,122,71),(178,140,84),(135,103,59),(208,171,111),(193,154,94)],'autumn':[(158,113,65),(178,129,79),(136,95,57),(209,160,106),(192,143,91)],'winter':[(174,166,153),(156,149,136),(139,133,120),(210,202,192),(193,185,173)]}
grass={'spring':[(74,100,51),(102,132,63),(124,152,75),(137,161,83)],'summer':[(65,91,44),(93,121,53),(119,146,66),(132,154,73)],'autumn':[(87,89,47),(122,119,58),(151,142,67),(167,152,73)],'winter':[(139,162,164),(175,192,191),(211,224,218),(224,235,230)]}
f=layout['farm']; p=layout['pond']; exclude=((xx>=f['x']-12)&(xx<=f['x']+f['w']+12)&(yy>=f['y']-12)&(yy<=f['y']+f['h']+12))|(((xx-p['x']-p['w']/2)/(p['w']/2+14))**2+((yy-p['y']-p['h']/2)/(p['h']/2+14))**2<1.25**2)
reports={}
for s,palette in colors.items():
 src=root/layout['groundLayers'][s].removeprefix('/'); src=root/'public'/layout['groundLayers'][s].removeprefix('/') if not src.exists() else src
 orig=np.array(Image.open(src).convert('RGB')); road=np.zeros((h,w),bool)
 for c in palette: road|=np.all(orig==c,axis=2)
 road=binary_fill_holes(road)&(dist<54)
 inner=distance_transform_edt(road); outer=distance_transform_edt(~road)
 allowed=(dist<54)&(dist>17)&~exclude&((road&(inner<=2))|(~road&(outer<=12)))
 rng=random.Random(4162); stamps=[]
 for i in range(3):
  a=Image.open(root/f'public/assets/gpt_regions/meadow_v34/grass_{i}_{s}.png').convert('RGBA'); a=np.array(a.resize((a.width//2,a.height//2),Image.Resampling.NEAREST)); lum=a[:,:,:3].astype(float).mean(2); values=np.unique(lum[a[:,:,3]>127]);
  for k in range(45):
   sw=rng.randint(4,9); sh=rng.randint(4,7); x=rng.randrange(a.shape[1]-sw+1); y=rng.randrange(a.shape[0]-sh+1); frag=a[y:y+sh,x:x+sw]; m=frag[:,:,3]>127
   if not .26<m.mean()<.84 or not m[-1].any() or not m[0].any():continue
   levels=np.searchsorted(values,lum[y:y+sh,x:x+sw]); levels=np.minimum(3,1+levels*3//max(1,len(values))); stamps.append((m,np.array(grass[s],dtype=np.uint8)[levels]))
 if not stamps: raise RuntimeError('No valid art fragments')
 result=orig.copy(); occupancy=np.zeros((h,w),bool); coords=np.argwhere((outer>=2)&(outer<=7)&allowed); rng.shuffle(coords)
 for y,x in coords:
  density=.10+.17*(.5+.5*math.sin(x*.038+y*.023))+.08*(.5+.5*math.cos(x*.082-y*.061))
  if rng.random()>density or occupancy[max(0,y-3):y+4,max(0,x-4):x+5].any():continue
  m,c=rng.choice(stamps); sh,sw=m.shape; x0=x-sw//2; y0=y-sh//2
  if x0<0 or y0<0 or x0+sw>w or y0+sh>h:continue
  sl=np.s_[y0:y0+sh,x0:x0+sw]; valid=m&allowed[sl]
  if valid.sum()<m.sum()*.8:continue
  result[sl][valid]=c[valid];occupancy[sl]|=valid
 changed=np.any(result!=orig,axis=2); assert np.all(~changed|allowed); assert not np.any(changed&exclude); assert not np.any(changed&road&(inner>2)); assert not np.any(changed&(dist<=17))
 target=out/f'ground_{s}.png';Image.fromarray(result).save(target,optimize=True)
 reports[s]={'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'output_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'changed_pixels':int(changed.sum()),'road_pixels_changed':int((changed&road).sum()),'dimensions':[w,h],'core_path_unchanged':True,'farm_and_pond_exclusion_unchanged':True}
 if s=='spring':
  box=(600,350,1000,560); b=Image.fromarray(orig).crop(box); a=Image.fromarray(result).crop(box); comp=Image.new('RGB',(800,420));comp.paste(b.resize((800,420),Image.Resampling.NEAREST));comp.save(out/'before-junction.png');a.resize((800,420),Image.Resampling.NEAREST).save(out/'after-junction.png')
  Image.fromarray(result).crop((690,447,754,495)).save(out/'junction-sample.png',optimize=True)
new=json.loads(json.dumps(layout));new['groundLayers']={s:f'/assets/gpt_regions/meadow_verge_candidate_1204/ground_{s}.png' for s in colors};assert {k:v for k,v in new.items() if k!='groundLayers'}=={k:v for k,v in layout.items() if k!='groundLayers'}
(out/'sunlit-meadow-layout.candidate.json').write_text(json.dumps(new,ensure_ascii=False,indent=2)+'\n');(out/'verification.json').write_text(json.dumps(reports,indent=2)+'\n');print(json.dumps(reports,indent=2))
