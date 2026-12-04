"""Build SUNLIT-MEADOW-STORY-01 with the owner's real local source pixels.

This creates a private, standalone review map, not an active game-map replacement.
Terrain is original atlas tiling; buildings are original modular sprite assembly.
No generated illustration, recolouring, arbitrary rescaling, or new quest rewards.
"""
from pathlib import Path
from PIL import Image, ImageDraw
import base64, hashlib, json, math, os, random, shutil

ROOT = Path(os.environ.get('GUILD_MEADOW_WORKSPACE', str(Path(__file__).resolve().parent))).resolve()
OUT = ROOT / 'meadow_candidate'
SPRITES = OUT / 'sprites'
SPRITES.mkdir(parents=True, exist_ok=True)
W, H, T, COLS, ROWS = 1440, 1008, 16, 90, 63
STAMP = '2026-12-04T15:00:00+09:00'
RNG = random.Random(4122026)
PACK_SHA = {
 'A01':'1307ddf193b5d6b1f0ff93c78dce2d793b4fa471d805eaa2164d072ce449afde',
 'A02':'844756ba8c456caa4d3fe3e4431768771021b053ad21424720d723323c570b59',
 'A03':'d9c829c02df3096bdc876e9865d5e95f79593c25b642de47aa869dcf844c5a5f',
 'A04':'d704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b',
}
PACK_ROOT = {'A01':ROOT/'sources/A01','A02':ROOT/'building_work/A02',
             'A03':ROOT/'sources/A03','A04':ROOT/'building_work/A04','USER_GAME':ROOT/'project'}
images, image_files, assets, provenance, objects, interactions, terrain = {}, {}, [], [], [], {}, []
AMAP = {}

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write_json(name, value): (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')
def box(x,y,w,h): return {'offsetX':x,'offsetY':y,'w':w,'h':h}
def imgref(path, key=None):
    path=Path(path);key=key or 'sprites/'+path.name
    images[key]='data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode()
    image_files[key]=path
    return key

def register(id,name,path,logical,pivot,collision=None,category='nature',function='decor',pack='A01',render='ySort',anchors=None):
    path=Path(path);target=SPRITES/(id+'.png')
    if path.resolve()!=target.resolve():shutil.copy2(path,target)
    key=imgref(target);im=Image.open(target)
    a=dict(id=id,version=1,name=name,category=category,tags=['햇살 초원','원본 재사용','후보'],
      source=dict(pack=pack,file='sprites/'+target.name,url=key,hash=sha(target)),
      licenseStatus='local_allowed',approvalStatus='unverified',
      logicalSize={'w':logical[0],'h':logical[1]},originalSize={'w':im.width,'h':im.height},
      pivot={'x':pivot[0],'y':pivot[1]},supportedDirections=['S'],allowFlipX=False,
      directionalSprites={'S':{'url':key}},collisionByDirection={'S':collision or []},
      elevationPolicy={'blocksMovement':bool(collision),'minElevation':0,'maxElevation':1},
      renderPass=render,layerGroup='structures' if function in ['building','fence','stair'] else 'foliage_props',
      functionType=function,implementationStatus='pending')
    if anchors:a['anchorsByDirection']={'S':anchors}
    assets.append(a);AMAP[id]=a
    return id

def crop(id,name,pack,file,rect,pivot=None,collision=None,category='nature',function='decor',render='ySort',divisor=None,anchors=None):
    original=PACK_ROOT[pack]/file;x,y,w,h=rect
    divisor=divisor or (1 if pack=='A04' else 2)
    im=Image.open(original).convert('RGBA').crop((x,y,x+w,y+h));p=SPRITES/(id+'.png');im.save(p)
    logical=(w/divisor,h/divisor);pivot=pivot or (logical[0]/2,logical[1]-2)
    register(id,name,p,logical,pivot,collision,category,function,pack,render,anchors)
    provenance.append(dict(id=id,pack=pack,zipSha256=PACK_SHA.get(pack),file=file,fileSha256=sha(original),sourceRect=dict(x=x,y=y,w=w,h=h),
      originalSize={'w':w,'h':h},logicalSize=AMAP[id]['logicalSize'],scale={'numerator':1,'denominator':divisor},
      transform='exact source crop; unchanged RGBA; nearest-neighbor native-to-logical scale',approval='unverified'))
    return id

def level(x,y): return elevation[max(0,min(ROWS-1,int(y//T)))*COLS+max(0,min(COLS-1,int(x//T)))]
def add(aid,x,y,instance=None,label=None,kind=None,text=None,solid=True,z=None,state='candidate'):
    a=AMAP[aid];id=instance or f'sms1_{aid}_{len(objects):04d}'
    o=dict(instanceId=id,assetId=aid,assetVersion=1,x=round(x),y=round(y),z=level(x,y) if z is None else z,
      direction='S',layerGroup=a['layerGroup'],label=label or a['name'],solid=solid,state=state)
    if kind:interactions[id]={'kind':kind,'text':text or o['label']}
    if kind=='forage':o.update(behaviorRef='meadow_berry_candidate',resourceRef='candidate:wild_berry');interactions[id]['amount']=1
    objects.append(o);return o

def poly_dist(x,y,points):
    d=1e10
    for (ax,ay),(bx,by) in zip(points,points[1:]):
        dx,dy=bx-ax,by-ay;t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
        d=min(d,math.hypot(x-ax-t*dx,y-ay-t*dy))
    return d
def inside(x,y,poly):
    result=False
    for (ax,ay),(bx,by) in zip(poly,poly[1:]+poly[:1]):
        if (ay>y)!=(by>y) and x<(bx-ax)*(y-ay)/(by-ay)+ax:result=not result
    return result

# Story positions come from region-plan.json; source game pond/east gate stay in place.
left_poly=[(192,128),(288,96),(464,96),(560,128),(624,192),(624,352),(608,416),(576,448),(480,448),(432,432),(368,448),(272,432),(192,384),(160,288),(160,192)]
right_poly=[(848,112),(976,96),(1120,96),(1216,128),(1264,192),(1264,304),(1232,352),(1152,384),(1056,384),(960,368),(864,384),(816,336),(800,240),(800,160)]
high={(tx,ty) for ty in range(ROWS) for tx in range(COLS) if inside(tx*T+8,ty*T+8,left_poly) or inside(tx*T+8,ty*T+8,right_poly)}
# Two-tile original stair widths must have identical upper edges.
for tx in (34,35):
    for ty in (25,26,27):high.add((tx,ty))
for tx in (67,68):
    for ty in (21,22,23):high.add((tx,ty))
stairs=[{'id':'farm','x':544,'y':416,'topEdgeY':448,'lowCellY':28,'cols':[34,35]},
        {'id':'lookout','x':1072,'y':352,'topEdgeY':384,'lowCellY':24,'cols':[67,68]}]
elevation=[1 if (tx,ty) in high else 0 for ty in range(ROWS) for tx in range(COLS)]
ground=['meadow_grass']*(COLS*ROWS);water=['none']*(COLS*ROWS);path=['none']*(COLS*ROWS)

main_road=[(1440,376),(1344,376),(1232,416),(1168,448),(1040,480),(880,500),(768,544),(624,568),(512,592),(400,640),(240,688),(0,704)]
forest_road=[(688,0),(680,96),(704,192),(704,304),(720,400),(744,488),(768,544)]
farm_road=[(624,568),(584,528),(560,480),(560,416),(552,336),(520,288),(448,280),(304,280)]
lookout_road=[(1120,464),(1088,424),(1088,352),(1088,320)]
pond_road=[(768,544),(784,608),(800,672),(800,736),(832,784),(848,784)]
routes=[(main_road,18),(forest_road,12),(farm_road,14),(lookout_road,11),(pond_road,10)]
def route_distance(x,y):return min(poly_dist(x,y,p) for p,r in routes)
def road_inside(x,y):
    return any(poly_dist(x,y,p)<r for p,r in routes)

tilefile=PACK_ROOT['A03']/'TopDownEnvironments/Tileset.png';tileim=Image.open(tilefile).convert('RGBA')
tilekey=imgref(tilefile,'terrain/bluexel-tileset.png')
provenance.append({'id':'terrain_bluexel','pack':'A03','zipSha256':PACK_SHA['A03'],'file':'TopDownEnvironments/Tileset.png','fileSha256':sha(tilefile),'transform':'complete original tile source; native32 to logical16, no recolouring','approval':'unverified'})
def draw(rect,x,y,w=16,h=16,key=tilekey):
    terrain.append({'image':key,'rect':dict(zip(('x','y','w','h'),rect)),'x':int(x),'y':int(y),'w':w,'h':h})

# Four-corner original Wang atlas. No bitmap-painted imitation of dirt or edges.
wang={0:(0,0),1:(256,32),2:(288,32),3:(64,64),4:(288,64),6:(32,32),7:(320,32),8:(256,64),9:(96,32),11:(224,32),12:(64,0),13:(224,64),14:(320,64),15:(64,32)}
# Isolate the original green edge pixels so the different pack's real warm soil
# can show through. This is alpha separation, never an RGB recolour.
dirt_palette={p[:3] for p in tileim.crop((0,0,32,32)).get_flattened_data()}
grass_overlay=tileim.crop((0,0,352,128));removed_edge=0
for yy in range(grass_overlay.height):
    for xx in range(grass_overlay.width):
        r,g,b,a=grass_overlay.getpixel((xx,yy))
        if a and (r,g,b) in dirt_palette:
            grass_overlay.putpixel((xx,yy),(r,g,b,0));removed_edge+=1
overlay_file=SPRITES/'meadow_original_grass_edges.png';grass_overlay.save(overlay_file)
overlay_key=imgref(overlay_file,'terrain/original-grass-edges.png')
soil_file=PACK_ROOT['A04']/'Pixel Crawler - Free Pack/Environment/Tilesets/Floors_Tiles.png'
soil_key=imgref(soil_file,'terrain/pixel-crawler-floors.png')
soil_tiles=[(176,160),(192,160),(208,160),(176,176),(192,176),(208,176)]
provenance.extend([
 {'id':'terrain_grass_alpha_edges','pack':'A03','zipSha256':PACK_SHA['A03'],'file':'TopDownEnvironments/Tileset.png','sourceRect':{'x':0,'y':0,'w':352,'h':128},'transform':'alpha-only separation of original dirt palette taken from source rect0,0,32,32; RGB unchanged; original diagonal edge cells used for corners','alphaRemovedPixels':removed_edge,'approval':'unverified'},
 {'id':'terrain_warm_soil','pack':'A04','zipSha256':PACK_SHA['A04'],'file':'Pixel Crawler - Free Pack/Environment/Tilesets/Floors_Tiles.png','fileSha256':sha(soil_file),'nativeTilePx':16,'logicalTilePx':16,'sourceTileOrigins':soil_tiles,'transform':'exact native16 tiles under original A03 grass edge alpha; no RGB edits','approval':'unverified'}])
plain=[]
for sy in range(0,1088,32):
    for sx in range(0,352,32):
        region=tileim.crop((sx,sy,sx+32,sy+32))
        pixels=list(region.get_flattened_data())
        if pixels.count((97,165,63,255))>=800 and all(a==255 and g>r+12 and g>b+20 for r,g,b,a in pixels):plain.append((sx,sy))
if not plain:plain=[(64,32)]
ambiguous=[]
for ty in range(ROWS):
    for tx in range(COLS):
        x,y=tx*T,ty*T
        mask=sum(bit for bit,px,py in [(1,x,y),(2,x+T,y),(4,x+T,y+T),(8,x,y+T)] if not road_inside(px,py))
        if mask not in wang:ambiguous.append((tx,ty));mask=15
        sx,sy=RNG.choice(plain) if mask==15 else wang[mask]
        if mask==15:draw((sx,sy,32,32),x,y)
        else:
            dx,dy=RNG.choice(soil_tiles);draw((dx,dy,16,16),x,y,key=soil_key)
            if mask:draw((sx,sy,32,32),x,y,key=overlay_key)
        if mask!=15:path[ty*COLS+tx]='forest_trail' if poly_dist(x+8,y+8,forest_road)<18 else 'dirt_path'

# Joined original deep-grass patches provide depth without random tile-colour seams.
dense_centers=[(220,528,60,38),(372,760,68,38),(588,746,64,36),(685,870,74,36),
 (930,575,74,30),(1190,624,48,34),(1208,832,40,46),(1090,285,75,45),(910,222,40,40),
 (187,334,28,40),(579,152,28,30),(1000,930,76,20)]
dense_cells=set()
for ty in range(ROWS):
    for tx in range(COLS):
        x,y=tx*T+8,ty*T+8
        if path[ty*COLS+tx]!='none':continue
        if any(((x-cx)/rx)**2+((y-cy)/ry)**2<1 for cx,cy,rx,ry in dense_centers):dense_cells.add((tx,ty))
for tx,ty in sorted(dense_cells,key=lambda p:(p[1],p[0])):
    n=(tx,ty-1)not in dense_cells;s=(tx,ty+1)not in dense_cells;w=(tx-1,ty)not in dense_cells;e=(tx+1,ty)not in dense_cells
    draw((32 if w else 96 if e else 64,800 if n else 864 if s else 832,32,32),tx*T,ty*T)

# Real original grass/stone border components, retaining the source rock silhouette.
study=ROOT/'meadow_assets/terrain-study'
study_contract=json.loads((study/'hill-source-contract.json').read_text())
parts=study_contract['sourceParts']
hill_keys={}
for side in ['nw','n','ne','w','e','sw','s','se']:
    p=parts['grass_on_stone_'+side];r=p['rect'];im=tileim.crop((r['x'],r['y'],r['x']+r['w'],r['y']+r['h']))
    mask_side={'nw':'nw','n':'n','ne':'ne','w':'w','e':'e','sw':'w','se':'e'}.get(side)
    if mask_side:
        mr=parts['rock_mask_'+mask_side]['rect'];mask=tileim.crop((mr['x'],mr['y'],mr['x']+mr['w'],mr['y']+mr['h'])).getchannel('A');im.putalpha(mask)
    out=SPRITES/('meadow_hill_edge_'+side+'.png');im.save(out);hill_keys[side]=imgref(out,'terrain/hill-edge-'+side+'.png')
    provenance.append({'id':'terrain_hill_edge_'+side,'pack':'A03','zipSha256':PACK_SHA['A03'],'file':'TopDownEnvironments/Tileset.png',
      'sourceRect':r,'alphaMaskSourceRect':parts['rock_mask_'+mask_side]['rect'] if mask_side else None,
      'transform':'source grass-on-stone pixels with original rock alpha silhouette; no RGB edits; native32 to logical16','approval':'unverified'})

for tx,ty in sorted(high,key=lambda p:(p[1],p[0])):
    n=(tx,ty-1)not in high;s=(tx,ty+1)not in high;w=(tx-1,ty)not in high;e=(tx+1,ty)not in high
    side=('n' if n else 's' if s else '')+('w' if w else 'e' if e else '')
    if side:
        if side not in hill_keys:side='s' if s else 'n' if n else 'w' if w else 'e'
        draw((0,0,32,32),tx*T,ty*T,key=hill_keys[side])

# South-facing cliff pixels are actual ground-pass assets with matching solid faces.
face_ids={}
for suffix in ['sw','s','se']:
    r=parts['cliff_face_'+suffix]['rect']
    face_ids[suffix]=crop('meadow_cliff_'+suffix,'자연 절벽 '+suffix,'A03','TopDownEnvironments/Tileset.png',tuple(r[k] for k in ('x','y','w','h')),
       pivot=(0,0),collision=[box(0,0,16,16)],category='elevation',render='ground')
cliff_cells=set()
for tx,ty in sorted(high,key=lambda p:(p[1],p[0])):
    if (tx,ty+1) in high:continue
    below=(tx,ty+1)
    stair=any(tx in st['cols'] and ty+1==st['lowCellY'] for st in stairs)
    if stair:continue
    suffix='sw' if (tx-1,ty)not in high else 'se' if (tx+1,ty)not in high else 's'
    cliff_cells.add(below);path[below[1]*COLS+below[0]]='none'
    add(face_ids[suffix],tx*T,(ty+1)*T,instance=f'cliff_{tx}_{ty+1}',z=0,state='terrain-boundary')

# Original stairs: explicit uniform backing colour may be alpha-isolated, never recoloured.
stair_source=PACK_ROOT['A01']/'Texture/TX Struct.png';stair_im=Image.open(stair_source).convert('RGBA').crop((32,32,96,128))
removed=0
for y in range(stair_im.height):
    for x in range(stair_im.width):
        r,g,b,a=stair_im.getpixel((x,y))
        if (r,g,b)==(114,117,27) and (y<16 or y>=80):stair_im.putpixel((x,y),(r,g,b,0));removed+=1
stair_out=SPRITES/'meadow_stair_stone_n.png';stair_im.save(stair_out)
stair_id=register('meadow_stair_stone_n','언덕 돌계단',stair_out,(32,48),(0,0),[box(0,0,3,48),box(29,0,3,48)],'elevation','stair','A01','ground')
AMAP[stair_id]['elevationPolicy'].update(isStair=True,elevationDelta=1)
AMAP[stair_id]['anchorsByDirection']={'S':{'stairEntry':{'x':16,'y':48},'stairExit':{'x':16,'y':0}}}
provenance.append({'id':stair_id,'pack':'A01','zipSha256':PACK_SHA['A01'],'file':'Texture/TX Struct.png','sourceRect':{'x':32,'y':32,'w':64,'h':96},'transform':'unchanged original RGB; explicit uniform ground backing #72751b removed only from first/last16 source rows','alphaRemovedPixels':removed,'approval':'unverified'})
transitions=[]
for st in stairs:
    add(stair_id,st['x'],st['y'],instance='stair_'+st['id'],z=0,state='terrain-connection')
    for tx in st['cols']:
        transitions.append({'id':f"{st['id']}_stair_{tx}",'from':0,'to':1,'cellX':tx,'cellY':st['lowCellY'],'direction':'N','kind':'stairs'})
        for ty in range(st['y']//T,st['y']//T+3):path[ty*COLS+tx]='cobble_path'

# A single pond retains the real game's southeast bounds, with connected native shores.
pond_cells=set()
def pond_inside(x,y):
    u=(x-1036)/176;v=(y-772)/112;angle=math.atan2(v,u)
    return math.hypot(u,v)<1+.045*math.sin(3*angle+.6)+.028*math.cos(5*angle-.7)
for ty in range(41,56):
    for tx in range(53,77):
        if pond_inside(tx*T+8,ty*T+8):pond_cells.add((tx,ty))
water_wang={0:(64,320),1:(256,352),2:(288,352),3:(64,288),4:(288,384),6:(96,320),7:(320,352),8:(256,384),9:(32,320),11:(224,352),12:(64,352),13:(224,384),14:(320,384)}
# The author's diagonal diamond has its water texture shifted by half a native
# tile. Separating only its four water colours lets the original shore pixels
# sit on one consistently phased original water tile, without a texture seam.
water_palette={p[:3] for p in tileim.crop((64,320,96,352)).get_flattened_data()}
shore_overlay=tileim.crop((0,288,352,448));water_alpha_removed=0
for yy in range(shore_overlay.height):
    for xx in range(shore_overlay.width):
        r,g,b,a=shore_overlay.getpixel((xx,yy))
        if a and (r,g,b)in water_palette:
            shore_overlay.putpixel((xx,yy),(r,g,b,0));water_alpha_removed+=1
shore_file=SPRITES/'meadow_original_shore_edges.png';shore_overlay.save(shore_file)
shore_key=imgref(shore_file,'terrain/original-shore-edges.png')
provenance.append({'id':'terrain_original_shore_edges','pack':'A03','zipSha256':PACK_SHA['A03'],'file':'TopDownEnvironments/Tileset.png',
 'sourceRect':{'x':0,'y':288,'w':352,'h':160},'transform':'alpha-only isolation of four original water-palette colours; original grass and rocky shore RGB unchanged; consistent original32px water tiles beneath',
 'alphaRemovedPixels':water_alpha_removed,'approval':'unverified'})
for ty in range(40,57):
    for tx in range(52,78):
        x,y=tx*T,ty*T
        gm=sum(bit for bit,px,py in [(1,x,y),(2,x+T,y),(4,x+T,y+T),(8,x,y+T)] if not pond_inside(px,py))
        if gm==15:continue
        if gm not in water_wang:raise ValueError('Ambiguous water connection: '+str((tx,ty,gm)))
        sx,sy=water_wang[gm];draw((64,320,32,32),x,y)
        if gm:draw((sx,sy-288,32,32),x,y,key=shore_key)
        if (tx,ty)in pond_cells:
            i=ty*COLS+tx;water[i]='shallow_water' if gm else 'deep_water';path[i]='none'

# Reusable vegetation. Native scale is preserved; these are placements, not new art variants.
tree_ids=[]
for i,(rect,pivot) in enumerate([((16,0,128,160),(32,76)),((144,0,128,160),(32,76)),((288,16,96,144),(25,67))]):
    tree_ids.append(crop(f'meadow_tree_a01_{i+1}',f'숲 활엽수 {i+1}','A01','Texture/Extra/TX Plant with Shadow.png',rect,pivot,[box(-6,-8,12,12)],function='tree'))
saplings=[]
for i,(rect,pivot) in enumerate([((0,16,64,64),(16,29)),((64,0,64,80),(16,37)),((128,0,64,80),(16,37))]):
    saplings.append(crop(f'meadow_young_tree_a03_{i+1}',f'어린 나무 {i+1}','A03','TopDownEnvironments/Decorations.png',rect,pivot,[box(-3,-4,6,6)],function='tree'))
bushes=[]
for i,(x,y,w,h) in enumerate([(32,192,32,32),(96,192,32,32),(152,184,48,48),(208,176,64,64),(280,176,48,64),(344,184,48,56)]):
    bushes.append(crop(f'meadow_bush_a01_{i+1}',f'숲 가장자리 수풀 {i+1}','A01','Texture/Extra/TX Plant with Shadow.png',(x,y,w,h),(w/4,h/2-3),[box(-w/6,-3,w/3,5)]))
green_bush=crop('meadow_green_bush_a03','초록 덤불','A03','TopDownEnvironments/Decorations.png',(16,352,32,32),(8,14),[box(-6,-3,12,6)])
blue_bush=crop('meadow_slim_bush_a03','작은 덤불','A03','TopDownEnvironments/Decorations.png',(48,352,16,32),(4,14),[box(-3,-3,6,6)])
grass=[]
for i,(rect,name) in enumerate([((144,368,16,16),'갈대 잎'),((160,368,16,16),'넓은 풀잎'),((160,384,16,16),'작은 풀잎'),((144,384,16,16),'풀 포기')]):
    grass.append(crop(f'meadow_grass_a03_{i+1}',name,'A03','TopDownEnvironments/Decorations.png',rect))
flowers=[]
for i,(x,y) in enumerate([(80,368),(96,368),(80,384),(96,384)]):
    flowers.append(crop(f'meadow_flower_a03_{i+1}',f'들꽃 {i+1}','A03','TopDownEnvironments/Decorations.png',(x,y,16,16)))
flora04=[]
for id,name,rect in [('fern','고사리',(96,176,16,16)),('foxglove','분홍 들꽃',(192,160,16,32)),('foxglove_short','작은 분홍 들꽃',(208,176,16,16))]:
    flora04.append(crop('meadow_'+id+'_a04',name,'A04','Pixel Crawler - Free Pack/Environment/Props/Static/Vegetation.png',rect))
rocks=[]
for i,rect in enumerate([(16,288,32,16),(48,272,32,32),(80,256,48,48)]):
    w,h=rect[2:];rocks.append(crop(f'meadow_moss_rock_a03_{i+1}',f'이끼 돌 {i+1}','A03','TopDownEnvironments/Decorations.png',rect,(w/4,h/2-2),[box(-w/6,-4,w/3,6)]))
fallen=crop('meadow_fallen_log_a03','이끼 낀 쓰러진 나무','A03','TopDownEnvironments/Decorations.png',(144,208,48,48),(12,22),[box(-10,-6,20,9)])
shore_rock=crop('meadow_shore_boulder_a01','호숫가 큰 돌','A01','Texture/Extra/TX Props with Shadow.png',(0,416,64,64),(16,29),[box(-11,-9,22,12)])
lily=crop('meadow_lily_a03','수련 잎','A03','TopDownEnvironments/Decorations.png',(176,384,32,16),(8,4),category='water',render='ground')
bank_bench=crop('meadow_bank_bench_a01','호숫가 돌 의자','A01','Texture/Extra/TX Props with Shadow.png',(288,16,80,48),(20,21),[box(-17,-10,34,11)],category='props')
berry=crop('meadow_existing_wild_berry','야생 열매 수풀','USER_GAME','public/assets/gpt_regions/nature_v2/berry_spring.png',(0,0,53,48),(13.25,23.5),[box(-9,-5,18,7)],category='gatherable',function='resource')

# Farmhouse / barn / actual farm props made from original pack modules.
structures=json.loads((OUT/'structure-assets/structure-assets.json').read_text())
attachment_groups=[]
for b in structures:
    pack=b['sourceParts'][0]['pack'];func=b.get('functionType','decor');cat='architecture' if func=='building' else 'farm'
    anchors=None
    if b.get('door'):
        door={'x':b['door']['x']-b['pivot']['x'],'y':b['door']['y']-b['pivot']['y']}
        anchors={'door':door,'interact':{'x':door['x'],'y':door['y']+8}}
    register(b['id'],b['name'],OUT/'structure-assets'/b['file'],(b['logicalSize']['w'],b['logicalSize']['h']),
      (b['pivot']['x'],b['pivot']['y']),b['collisionByDirection']['S'],cat,func,pack,b.get('renderPass','ySort'),anchors)
    if b.get('shadowForAssetId'):attachment_groups.append({'parentAssetId':b['shadowForAssetId'],'childAssetId':b['id'],'offset':{'x':0,'y':0},'role':'shadow'})
    provenance.append(b)

# Same original source crops as the earlier guild candidate, independently reproducible.
crop('meadow_sign_a02','나무 이정표','A02','Textures/TX Village Props.png',(476,16,40,48),(10,23),[box(-4,-4,8,4)],category='props',anchors={'interact':{'x':0,'y':8}})
crop('meadow_notice_a02','농가 게시판','A02','Textures/TX Village Props.png',(184,160,76,64),(19,30),[box(-17,-5,34,5)],category='props',anchors={'interact':{'x':0,'y':8}})

farmhouse=add('meadow_farmhouse_a04',496,256,'meadow_farmhouse','하롤드의 농가',kind='door',text='하롤드의 농가 · 본편의 멧돼지 의뢰와 씨앗 선택으로 이어질 자리입니다. 이 파일에서는 농가 앞까지 걸어와 배치를 확인할 수 있어요.')
barn=add('meadow_barn_a04',288,260,'meadow_barn','언덕 위 축사',kind='door',text='목조 축사. 이 둘러보기 맵에는 축사 내부와 동물이 포함되어 있지 않아요.')
for g in attachment_groups:
    parent=farmhouse if g['parentAssetId']==farmhouse['assetId'] else barn
    add(g['childAssetId'],parent['x'],parent['y'],instance=parent['instanceId']+'_shadow',solid=False,state='attached:'+parent['instanceId'])

def struct_containing(part):return next(b['id'] for b in structures if part in b['id'])
well=struct_containing('roofed_well');logs=struct_containing('logs');hay=struct_containing('hay_bale');hay_stack=struct_containing('hay_stack');bucket=struct_containing('bucket');cart=struct_containing('cart')
add(well,560,300,'meadow_farm_well','농가 우물',kind='inspect',text='밭과 축사 사이, 매일 물을 길어 쓰는 우물입니다.')
add(logs,396,272,'meadow_stacked_logs');add(hay,352,264);add(hay_stack,238,276);add(bucket,537,307);add(cart,352,291)
add('meadow_notice_a02',592,316,'meadow_quest_board','하롤드 의뢰 위치',kind='sign',text='하롤드의 밭 의뢰 · 본편에서는 멧돼지 의뢰와 씨앗 선택이 연결됩니다. 이 후보에서 퀘스트 보상은 지급하지 않아요.')

# Only ONE agricultural plot, on the left hill. Fence has an actual south gate.
field=(304,328,180,80)
for ty in range(field[1]//T,(field[1]+field[3])//T):
    for tx in range(field[0]//T,(field[0]+field[2])//T):
        draw((0,0,32,32),tx*T,ty*T);ground[ty*COLS+tx]='farmland';path[ty*COLS+tx]='none'
fence_h=struct_containing('fence_h');fence_v=struct_containing('fence_v')
for x in range(304,485,36):
    add(fence_h,x,322)
    if not 368<=x<=404:add(fence_h,x,416)
for y in (350,382):add(fence_v,294,y);add(fence_v,493,y)
crop_ids=[struct_containing(x) for x in ['carrot','beet','cabbage']]
for row,y in enumerate((346,368,390)):
    for col,x in enumerate(range(320,477,24)):
        add(crop_ids[col//3%3],x,y,solid=False)
add(struct_containing('scarecrow'),466,346,solid=False)
add('meadow_sign_a02',504,402,'meadow_field_note','단일 농경지',kind='inspect',text='언덕 위 하나의 밭. 당근과 비트, 양배추가 줄지어 자라고 있어요.')

# Signposts preserve route intent without silently enabling unfinished game transitions.
add('meadow_sign_a02',1320,409,'meadow_oakvalley_sign','오크밸리 방면',kind='sign',text='동쪽 길 → 오크밸리 마을. 다른 지역으로 이동하려면 본편 연결이 필요해요.')
add('meadow_sign_a02',112,742,'meadow_farm_route_sign','농장·목장·호수 방면',kind='sign',text='남서쪽 길 → 농장·목장·호수. 다음 지역은 이 파일에 포함되어 있지 않아요.')
add('meadow_sign_a02',740,158,'meadow_outer_forest_sign','외곽 숲 방면',kind='sign',text='두 언덕 사이 낮은 숲길 → 외곽 숲. 농가 오르막과는 다른 길입니다.')
add('meadow_sign_a02',832,812,'meadow_fishing_bank','연못 낚시터',kind='fishing',text='햇살 초원 연못의 서쪽 낚시터. 물가 접근을 확인할 수 있으며, 본편 낚시 미니게임과 보상은 연결 전입니다.')
add(bank_bench,784,818,'meadow_bank_bench','연못 옆 돌 의자',kind='inspect',text='연못 쪽으로 열린 작은 휴식 자리. 바위와 풀 사이로 물가가 보여요.')
add(tree_ids[0],748,856,'meadow_bank_tree',state='protected')
add(fallen,1036,276,'meadow_overlook_log','언덕 위 이끼 나무',kind='inspect',text='풀과 들꽃 사이의 오래된 나무. 이곳에서는 연못 쪽을 내려다볼 수 있어요.')

# Distribution excludes every authored route, cliff face, farm, and shoreline approach.
def lake(x,y,pad=0):return ((x-1036)/(176+pad))**2+((y-772)/(112+pad))**2<1
def farm_area(x,y,pad=0):return 224-pad<x<606+pad and 108-pad<y<424+pad
def important(x,y,pad=0):
    return farm_area(x,y,pad) or route_distance(x,y)<36+pad or lake(x,y,16+pad) or abs(x-844)<24+pad and abs(y-780)<35+pad
def on_face(x,y):return (int(x//T),int(y//T)) in cliff_cells
def boundary_distance(x,y):
    if (int(x//T),int(y//T))not in high:return 1000
    return min([abs(x-(tx+.5)*T)+abs(y-(ty+.5)*T) for tx,ty in high if (tx+1,ty)not in high or (tx-1,ty)not in high or (tx,ty+1)not in high or (tx,ty-1)not in high] or [1000])
def north_line(x):return 99+16*math.sin(x/71)+22*math.sin(x/149)+(62 if 610<x<824 else 0)
def left_line(y):return 110+23*math.sin(y/86)+17*math.cos(y/37)+50*math.exp(-((y-516)/125)**2)
def right_line(y):return 1340+25*math.sin(y/87)-40*math.exp(-((y-682)/126)**2)
def south_line(x):return 954+24*math.sin(x/129)+14*math.cos(x/53)-55*math.exp(-((x-380)/158)**2)
def forest(x,y):
    return y<north_line(x) or x<left_line(y) or x>right_line(y) or y>south_line(x)
forest_points=[]
for attempt in range(24000):
    x=RNG.randint(4,W-4);y=RNG.randint(14,H-2)
    if not forest(x,y) or route_distance(x,y)<48 or farm_area(x,y,28) or lake(x,y,5) or on_face(x,y):continue
    if any((x-a)**2+(y-b)**2<27**2 for a,b in forest_points):continue
    forest_points.append((x,y));add(RNG.choice(tree_ids),x,y,state='protected')

# A few deliberate groves shape viewpoints instead of filling every open lawn.
groves=[(184,492,60,50,5),(320,824,72,46,6),(586,806,74,60,6),(1184,564,58,54,5),(1248,878,60,45,6),(832,286,26,63,3),(1200,244,28,44,3),(920,148,50,25,3)]
free_trees=[]
for cx,cy,rx,ry,n in groves:
    for attempt in range(200):
        if n<=0:break
        a=RNG.random()*math.tau;r=math.sqrt(RNG.random());x=cx+math.cos(a)*r*rx;y=cy+math.sin(a)*r*ry
        if important(x,y,8)or on_face(x,y)or boundary_distance(x,y)<25:continue
        if any(math.hypot(x-a,y-b)<40 for a,b in free_trees):continue
        free_trees.append((x,y));add(RNG.choice(tree_ids),x,y,state='protected');n-=1

# Hand-authored forage places support a small search loop without inventing a quest.
berry_places=[(922,316),(1162,306),(472,766),(672,697),(1172,605)]
for i,(x,y) in enumerate(berry_places):
    add(berry,x,y,f'meadow_berry_{i+1}','야생 열매 수풀',kind='forage',text='익은 야생 열매를 살펴봅니다. 이 맵에서의 채집 기록만 저장돼요.')
for x,y in [(932,302),(1181,296),(1190,582),(452,751),(665,676)]:add(green_bush,x,y)

# Moss rocks at the foot of slopes, not across roads or the stair landings.
for x,y in [(260,469),(310,480),(454,466),(606,445),(813,408),(888,415),(1004,397),(1195,417),(1262,378),(923,653),(1111,647),(1210,750),(1126,884),(967,900),(409,801),(488,822)]:
    if route_distance(x,y)>34 and not lake(x,y,-15) and not on_face(x,y):add(RNG.choice(rocks),x,y)
for x,y in [(934,656),(1209,751),(1118,889)]:add(shore_rock,x,y)

# Dense, uneven understory follows forest edges and slopes; individual source pixels stay unchanged.
for _ in range(2500):
    x=RNG.randint(80,W-65);y=RNG.randint(100,H-35)
    near=min(abs(x-left_line(y)),abs(x-right_line(y)),abs(y-south_line(x)),abs(y-north_line(x)))<42
    if not near or important(x,y,10)or on_face(x,y):continue
    add(RNG.choice(bushes+[green_bush,blue_bush]),x,y,state='protected')

patches=[(258,552,90,65),(459,548,68,41),(394,745,90,60),(589,697,80,55),(706,866,102,50),
 (970,583,116,48),(1166,604,80,46),(1230,799,38,82),(983,927,124,27),(1075,286,110,68),
 (922,233,50,54),(816,569,36,30),(674,226,15,80),(602,397,18,45)]
vegetation_spots=[]
for pidx,(cx,cy,rx,ry) in enumerate(patches):
    for j in range(52):
        angle=RNG.random()*math.tau;r=math.sqrt(RNG.random());x=cx+rx*math.cos(angle)*r;y=cy+ry*math.sin(angle)*r
        if important(x,y,-10)or on_face(x,y)or boundary_distance(x,y)<12:continue
        if any((x-a)**2+(y-b)**2<7**2 for a,b in vegetation_spots):continue
        vegetation_spots.append((x,y))
        aid=RNG.choice(flowers if j%3==0 else grass)
        add(aid,x,y,solid=False)
        if j%7==0:add(RNG.choice(flowers),x+RNG.randint(-9,9),y+RNG.randint(-6,6),solid=False)

# Low original shrubs make layered clumps at the edge of grass, leaving the paths clear.
for cx,cy in [(268,530),(430,775),(610,718),(696,885),(948,587),(1188,628),(1218,838),(931,246),(1154,270)]:
    for j in range(4):
        x=cx+RNG.randint(-22,22);y=cy+RNG.randint(-12,12)
        if not important(x,y,0) and not on_face(x,y):add(RNG.choice([green_bush,blue_bush,bushes[0],bushes[1]]),x,y)

# Sparse native A04 flower accents stay close to human scale and do not dominate the meadow.
for x,y in [(450,278),(530,273),(244,300),(517,365),(594,402),(946,280),(1138,332),(1180,641),(972,908)]:
    add(flora04[2],x,y,solid=False)
for x,y in [(211,504),(318,800),(631,824),(1212,605),(1218,841),(860,255),(950,160),(596,142)]:
    if not on_face(x,y):add(RNG.choice(saplings),x,y,state='protected')

# Original reeds and lilies mark the actual shore; the west fishing approach stays clear.
for i in range(92):
    a=RNG.choice([.2,.8,1.7,2.4,3.6,4.1,5.3])+RNG.uniform(-.16,.16);x=1036+math.cos(a)*RNG.uniform(166,187);y=772+math.sin(a)*RNG.uniform(105,125)
    if x<891 and abs(y-780)<50:continue
    add(RNG.choice(grass[:2]),x,y,solid=False)
for cx,cy in [(950,705),(1118,734),(1165,813),(1008,844),(927,795)]:
    for _ in range(4):add(lily,cx+RNG.randint(-14,14),cy+RNG.randint(-9,9),solid=False,z=0)
for i,(x,y) in enumerate([(771,832),(800,831),(812,825),(809,842),(776,845),(828,839)]):
    add(flowers[2+i%2],x,y,solid=False)

# Logical source routes, not activation of another region or an existing save.
portals=[
 {'id':'meadow_oakvalley_candidate','label':'오크밸리 방면','x':1360,'y':376,'radiusPx':28,'targetRegionId':'oakvalley_village','targetSpawnX':370,'targetSpawnY':496,'direction':'E'},
 {'id':'meadow_farm_country_candidate','label':'농장·목장·호수 방면','x':80,'y':704,'radiusPx':28,'targetRegionId':'meadow_farm_lake','targetSpawnX':1264,'targetSpawnY':376,'direction':'W','requireStoryFlag':'candidate_route_not_connected'},
 {'id':'meadow_outer_forest_candidate','label':'외곽 숲 방면','x':688,'y':24,'radiusPx':24,'targetRegionId':'outer_forest','targetSpawnX':720,'targetSpawnY':944,'direction':'N','requireStoryFlag':'candidate_route_not_connected'},
]
doc=dict(schemaVersion=2,regionId='sunlit_meadow',revision=1,status='candidate',width=COLS,height=ROWS,tileSize=T,
 ground=ground,elevation=elevation,water=water,path=path,transitions=transitions,objects=objects,portals=portals,
 spawn={'x':1264,'y':376},settings={'name':'햇살 초원 · 두 언덕 사이','environment':'meadow','bgm':'','defaultSeason':'spring','defaultWeather':'clear','ambientLight':1},
 requiredAssetVersions={a['id']:1 for a in assets if any(o['assetId']==a['id'] for o in objects)},updatedAt=STAMP,
 notes='SUNLIT-MEADOW-STORY-01. Private atlas candidate. Original two hills, left farm/barn/ONE field, low forest path, original SE pond bounds/east gate retained. SW next-region route follows newest plan but is NOT activated. No tree-felling, new quest rewards, production save changes or approved status. Source-based terrain images accompany semantic arrays; terrain editing requires rebuilding the atlas. No animal source PNG available, held assets excluded.')
player=imgref(ROOT/'project/public/assets/sd_sprites/npc_manager.png','player/npc_manager.png')
qa_points={'village_entry':{'x':1264,'y':376},'crossroads':{'x':768,'y':544},'farm_door':{'x':512,'y':280},
 'barn_door':{'x':288,'y':280},'field_gate':{'x':388,'y':424},'farm_well':{'x':560,'y':320},
 'right_hill_view':{'x':1088,'y':320},'low_forest_trail':{'x':704,'y':192},'forest_exit':{'x':688,'y':40},
 'southwest_route':{'x':80,'y':704},'fishing_bank':{'x':844,'y':780},'berry_loop':{'x':944,'y':328}}
bundle=dict(document=doc,assets=assets,images=images,terrainDraws=terrain,interactions=interactions,provenance=provenance,
 player={'image':player,'frameW':96,'frameH':96,'cols':4,'rows':1,'drawW':32,'drawH':32,'directions':{'S':0,'W':1,'N':2,'E':3}},
 attachmentGroups=attachment_groups,portalBindings=[],rendering={'elevationVisualOffsetPx':0},qa={'waypoints':qa_points},
 candidateInfo={'id':'SUNLIT-MEADOW-STORY-01','approved':False,'actualGameIntegration':False,'sourceGameZip':'file_00000000f6e88211982aaffcf4c13081',
 'terrainPolicy':'source-native tiles; two heights; low-cell exact stair edge; solid cliff faces; no extra z visual shift',
 'unavailable':['approved sheep/chicken/duck PNG','farmhouse/barn interior','real quest and fishing integration'],
 'originalPondBounds':{'x':860,'y':660,'w':352,'h':224},'terrainAmbiguousCornerCount':len(ambiguous)})

for name,value in [('sunlit-meadow-map.json',doc),('asset-registry.json',{'schemaVersion':2,'assets':assets,'approvalStatus':'unverified'}),
 ('terrain-draws.json',terrain),('interactions.json',interactions),('source-provenance.json',provenance),('bundle.json',bundle),('qa-waypoints.json',qa_points)]:write_json(name,value)
manifest={'id':'SUNLIT-MEADOW-STORY-01','version':1,'status':'candidate','userApproval':'pending','region':'sunlit_meadow','grid':[COLS,ROWS],
 'logicalTilePx':T,'nativeTilePx':{'A01':32,'A02':32,'A03':32,'A04':16},'sourcePacks':PACK_SHA,'excludedPacks':['A05','A07','A08'],
 'reusedProjectImages':['public/assets/sd_sprites/npc_manager.png','public/assets/gpt_regions/nature_v2/berry_spring.png'],
 'objectCount':len(objects),'uniqueAssetDefinitions':len(assets),'forageCount':len(berry_places),'groundDrawCount':len(terrain),
 'images':{k:{'file':str(p.relative_to(ROOT)),'sha256':sha(p),'bytes':p.stat().st_size}for k,p in image_files.items()},
 'officialIntegration':False,'sourceUploadPolicy':'owner-local private only; public Git must exclude source PNGs, source ZIPs, image data and embedded HTML'}
write_json('manifest.json',manifest)

# Exact draw-list reference render. No labels, geometric prop fallback, or painted background.
canvas=Image.new('RGBA',(W,H));cache={k:Image.open(p).convert('RGBA') for k,p in image_files.items()}
for d in terrain:
    r=d['rect'];src=cache[d['image']].crop((r['x'],r['y'],r['x']+r['w'],r['y']+r['h']))
    canvas.alpha_composite(src.resize((d['w'],d['h']),Image.Resampling.NEAREST),(d['x'],d['y']))
base=canvas.copy()
for o in sorted(objects,key=lambda o:(0 if AMAP[o['assetId']]['renderPass']=='ground' else 1,o['y'],o['z'])):
    a=AMAP[o['assetId']];sz=a['logicalSize'];p=a['pivot'];im=cache[a['source']['url']]
    canvas.alpha_composite(im.resize((round(sz['w']),round(sz['h'])),Image.Resampling.NEAREST),(round(o['x']-p['x']),round(o['y']-p['y'])))
canvas.convert('RGB').save(OUT/'sunlit-meadow-overview.png');base.save(OUT/'ground-atlas-private.png')
canvas.crop((128,64,736,512)).resize((1216,896),Image.Resampling.NEAREST).convert('RGB').save(OUT/'sunlit-meadow-farm.png')
canvas.crop((752,544,1312,928)).resize((1120,768),Image.Resampling.NEAREST).convert('RGB').save(OUT/'sunlit-meadow-lake.png')
if (OUT/'runtime.js').exists():
    template=(OUT/'index.template.html').read_text();data=json.dumps(bundle,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    html=template.replace('/*__ESTATE_BUNDLE__*/','window.MEADOW_BUNDLE='+data+';').replace('/*__ESTATE_RUNTIME__*/',(OUT/'runtime.js').read_text())
    (OUT/'Sunlit-Meadow-Two-Hills.html').write_text(html,encoding='utf8')
print(json.dumps({'objects':len(objects),'assets':len(assets),'terrainDraws':len(terrain),'trees':len(forest_points)+len(free_trees),'grassVariants':len(plain),'ambiguousTerrainCorners':ambiguous,'out':str(OUT)},ensure_ascii=False))
