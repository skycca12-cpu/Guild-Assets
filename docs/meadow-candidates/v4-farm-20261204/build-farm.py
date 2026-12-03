from pathlib import Path
from PIL import Image
import numpy as np,json,re,hashlib,sys
from scipy.ndimage import distance_transform_edt
root,out=map(Path,sys.argv[1:3]); dx,dy=-16,32
assert root.resolve()!=out.resolve()
assert hashlib.sha256((root/'src/game/sunlitMeadowRegion.ts').read_bytes()).hexdigest()=='d6e8099113f33cbc71cc5276f74c92ac47ee174a4ac5129507774ef98efb4972'
assert hashlib.sha256((root/'data/sunlit-meadow-layout.json').read_bytes()).hexdigest()=='2bb25d15b5d0cd5ff2bcff894fe5146fe22fa1c285ca9c87aff368c69f609842'
p=root/'src/game/sunlitMeadowRegion.ts';s=p.read_text()
for name in ['MEADOW_FENCE_SEGMENTS','MEADOW_FENCE_LINKS','MEADOW_FENCE_POSTS']:
 pat=rf'({name} = )(\[.*?\])( as const;)'; m=re.search(pat,s); arr=json.loads(m[2])
 for a in arr:
  for k in a:a[k]+=dx if k.startswith('x') else dy
 s=s[:m.start(2)]+json.dumps(arr,separators=(',',':'))+s[m.end(2):]
s=s.replace("SUNLIT_MEADOW_LAYOUT.props.filter(p => p.asset !== 'fence_v3'), ...MEADOW_V2_FOREST", "SUNLIT_MEADOW_LAYOUT.props.filter(p => p.asset !== 'fence_v3').map(p => p.asset === 'crop_row' ? {...p, x:p.x-16, y:p.y+32} : p), ...MEADOW_V2_FOREST")
s=s.replace('function getGroundV33(season: SeasonId): HTMLImageElement | null {\n  return loadImg(SUNLIT_MEADOW_LAYOUT.groundLayers[season], true);','function getGroundV33(season: SeasonId, style: MeadowVisualStyle = activeVisualStyle): HTMLImageElement | null {\n  return loadImg(style === \'v35_polished\' ? '+chr(96)+'/assets/gpt_regions/meadow_v4_farm/ground_'+chr(36)+'{season}.png'+chr(96)+' : SUNLIT_MEADOW_LAYOUT.groundLayers[season], true);')
s=s.replace('const baseImg = getGroundV33(season);','const baseImg = getGroundV33(season, style);')
s=s.replace('/meadow_direct/farm-ground_'+chr(36)+'{season}.png','/meadow_v4_farm/farm-ground_'+chr(36)+'{season}.png')
s=s.replace('if (f.farm && x > f.farm.x - 10 && x < f.farm.x + f.farm.w + 10 && y > f.farm.y - 10 && y < f.farm.y + f.farm.h + 14)', 'if (f.farm && x > f.farm.x - 26 && x < f.farm.x + f.farm.w - 6 && y > f.farm.y + 22 && y < f.farm.y + f.farm.h + 46)')
s=s.replace('const MEADOW_V2_SCENE_PROPS', 'export const MEADOW_POLISHED_FARM = { x: 344, y: 288, w: 240, h: 176, entrance: {x:486,y:296}, offset: {x:-16,y:32} } as const;\nconst MEADOW_V2_SCENE_PROPS')
(out/'src/game').mkdir(parents=True,exist_ok=True); (out/'src/game/sunlitMeadowRegion.ts').write_text(s)
layout=json.loads((root/'data/sunlit-meadow-layout.json').read_text()); h,w=layout['height'],layout['width']; yy,xx=np.ogrid[:h,:w]; dist=np.full((h,w),np.inf)
for route in layout['paths']:
 for a,b in zip(route,route[1:]):
  vx,vy=b['x']-a['x'],b['y']-a['y'];t=np.clip(((xx-a['x'])*vx+(yy-a['y'])*vy)/(vx*vx+vy*vy),0,1);dist=np.minimum(dist,np.hypot(xx-a['x']-vx*t,yy-a['y']-vy*t))
assets=out/'public/assets/gpt_regions/meadow_v4_farm';assets.mkdir(parents=True,exist_ok=True)
report={}
for season,path in layout['groundLayers'].items():
 src=root/'public'/path.lstrip('/'); im=Image.open(src).convert('RGB'); a=np.array(im); overlay=Image.open(root/f'public/assets/gpt_regions/meadow_direct/farm-ground_{season}.png').convert('RGBA'); ov=np.array(overlay)
 farm=overlay.crop((350,270,600,430)); ov[270:430,350:600]=0; newov=Image.fromarray(ov);newov.paste(farm,(350+dx,270+dy));newov.save(assets/f'farm-ground_{season}.png')
 rect=(xx>=350)&(xx<590)&(yy>=270)&(yy<430); protected=dist<=27
 plot=np.zeros((h,w),bool)
 for x0,y0,x1,y1 in [(368,273,493,346),(514,273,568,346),(368,361,493,415),(514,361,568,415)]:plot[y0:y1,x0:x1]=True
 protected &= ~plot
 mask=rect&~protected
 donor=a[205:365,770:1010].copy(); assert donor.shape==(160,240,3)
 assert dist[205:365,770:1010].min()>27
 blend=np.minimum(1,distance_transform_edt(mask)/4); blend[~mask]=0; blend[plot]=1
 b=a.copy(); b[270:430,350:590]=np.rint(a[270:430,350:590]*(1-blend[270:430,350:590,None])+donor*blend[270:430,350:590,None]).astype('uint8')
 aisle=((xx>=355)&(xx<=578)&(yy>=347)&(yy<=358))|((xx>=497)&(xx<=510)&(yy>=275)&(yy<=421))
 aisle &= (dist>27)
 y,x=np.where(aisle); nx=x+dx;ny=y+dy; good=dist[ny,nx]>27; b[ny[good],nx[good]]=a[y[good],x[good]]
 spur=np.zeros((h,w),bool)
 for y in range(264,310):
  half=12-int(5*max(0,y-294)/16)+(y%7==0)
  for x in range(486-half,487+half):
   if y>=273 or not protected[y,x]:
    b[y,x]=a[241+(y-264)%12, 475+(x-474)%23];spur[y,x]=True
 protected &= ~spur
 assert np.array_equal(a[protected],b[protected]); Image.fromarray(b).save(assets/f'ground_{season}.png',optimize=True)
 report[season]={'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'ground_changed_pixels':int(np.any(a!=b,2).sum()),'protected_path_unchanged_outside_new_entrance_and_old_plot':True,'entrance_spur_pixels':int(spur.sum()),'crop_overlay_pixels':int((np.array(farm)[:,:,3]>0).sum())}
(out/'ground-verification.json').write_text(json.dumps(report,indent=2)); print(report)
