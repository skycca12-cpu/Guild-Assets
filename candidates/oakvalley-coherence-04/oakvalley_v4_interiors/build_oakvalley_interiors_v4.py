"""Five compact, lived-in Oakvalley candidate interiors from supplied originals.

Only oakvalley_v4_interiors/ is written. No production maps, external doors,
runtime, saves, source art, characters or previous candidate bundles are edited.
Source RGBA is retained here; any later styled derivative is a separate step.
"""
from pathlib import Path
from PIL import Image, ImageDraw
from collections import deque
import argparse,base64,copy,hashlib,io,json,os,zipfile

ROOT=Path(os.environ.get('OAKVALLEY_V4_WORKSPACE',Path(__file__).resolve().parents[1])).resolve()
OUT=ROOT/'oakvalley_v4_interiors';SPR=OUT/'sprites'
SPR.mkdir(parents=True,exist_ok=True);(OUT/'previews').mkdir(exist_ok=True)
W,H,T,COLS,ROWS=1440,1008,16,90,63
STAMP='2026-12-04T23:50:00+09:00'
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def box(x,y,w,h):return {'offsetX':x,'offsetY':y,'w':w,'h':h}
PACKS={
 'A04':{'sha':'d704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b','native':16,'url':'https://anokolisa.itch.io/free-pixel-art-asset-pack-topdown-tileset-rpg-16x16-sprites'},
 'A02':{'sha':'844756ba8c456caa4d3fe3e4431768771021b053ad21424720d723323c570b59','native':32,'url':'https://cainos.itch.io/pixel-art-platformer-village-props'},
}
archives={sha(p.read_bytes()):p for p in (ROOT/'project/local-only').glob('*.zip')}
B='Pixel Crawler - Free Pack/Environment/'
FILES={
 'props':('A04',B+'Structures/Buildings/Interior/Interior_Props_01.png'),
 'walls':('A04',B+'Structures/Buildings/Interior/Interior_Walls_01.png'),
 'floors':('A04',B+'Tilesets/Floors_Tiles.png'),
 'furniture':('A04',B+'Props/Static/Furniture.png'),
 'esoteric':('A04',B+'Props/Static/Esoteric.png'),
 'pan':('A04',B+'Props/Static/Pan.png'),
 'workbench':('A04',B+'Structures/Stations/Workbench/Workbench.png'),
 'anvil':('A04',B+'Structures/Stations/Anvil/Anvil.png'),
 'furnace':('A04',B+'Structures/Stations/Furnace/Furnace.png'),
 'sawmill':('A04',B+'Structures/Stations/Sawmill/Level_1.png'),
 'cooking':('A04',B+'Structures/Stations/Cooking Station/Cooking Station.png'),
 'village':('A02','Textures/TX Village Props.png'),
}
SOURCES={};SHEETS={};ASSETS={};IMAGES={};PILIM={};PROVENANCE=[];SOURCE_VALIDATION=[]
for key,(pack,member)in FILES.items():
 archive=archives.get(PACKS[pack]['sha'])
 if archive is None:raise FileNotFoundError(f'{pack}: unchanged user original ZIP not available')
 with zipfile.ZipFile(archive)as z:data=z.read(member)
 SHEETS[key]=Image.open(io.BytesIO(data)).convert('RGBA')
 SOURCES[key]={'pack':pack,'file':member,'archiveSha256':PACKS[pack]['sha'],'fileSha256':sha(data),'nativeTilePx':PACKS[pack]['native'],'logicalTilePx':16,'creatorUrl':PACKS[pack]['url']}

def part(key,rect,dest=(0,0),label='complete_original_sprite'):
 x,y,w,h=rect;src=SHEETS[key]
 assert x>=0 and y>=0 and x+w<=src.width and y+h<=src.height,(key,rect,src.size)
 im=src.crop((x,y,x+w,y+h))
 if not im.getchannel('A').getbbox():raise ValueError(f'Empty source crop {key} {rect}')
 p={**SOURCES[key],'rect':{'x':x,'y':y,'w':w,'h':h},'destination':list(dest),'cropPixelSha256':sha(im.tobytes()),'compositionScale':1,'compositionMode':'overwrite_nontransparent_original_rgba','label':label,'pixelEdits':'none'}
 return im,p

def paste_original(canvas,im,dest):canvas.paste(im,dest,im.getchannel('A').point(lambda a:255 if a else 0))

def image_file(aid,im):
 path=SPR/(aid+'.png');im.save(path);key='oakvalley-v4-interiors/'+path.name
 IMAGES[key]='data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode();PILIM[key]=im
 return key,path

def register(aid,name,im,parts,pivot=None,collision=None,category='props',render='ySort',function='decor',role='',extra=None):
 native=parts[0]['nativeTilePx'];factor=native/16
 assert all(p['nativeTilePx']==native for p in parts)
 key,path=image_file(aid,im);ls={'w':im.width/factor,'h':im.height/factor}
 bb=im.getchannel('A').getbbox();pivot=pivot or (ls['w']/2,bb[3]/factor)
 a={'id':aid,'version':1,'name':name,'category':category,'compositionRole':role,'tags':['오크밸리 생활 실내','원본 재사용','미승인 후보'],
  'file':str(path.relative_to(OUT)),'source':{'pack':parts[0]['pack'],'file':str(path.relative_to(OUT)),'url':key,'hash':sha(path.read_bytes())},
  'sourceParts':parts,'sourceRect':parts[0]['rect']if len(parts)==1 else None,
  'logicalSize':ls,'originalSize':{'w':im.width,'h':im.height},'pixelScale':{'nativeTilePx':native,'logicalTilePx':16},'pivot':{'x':pivot[0],'y':pivot[1]},
  'supportedDirections':['S'],'allowFlipX':False,'directionalSprites':{'S':{'url':key}},
  'collisionByDirection':{'S':collision or []},'elevationPolicy':{'blocksMovement':bool(collision),'minElevation':0,'maxElevation':0},
  'renderPass':render,'layerGroup':'structures'if category=='architecture'else 'ground'if render=='ground'else 'foliage_props','height':(bb[3]-bb[1])/factor,
  'functionType':function,'state':'static_original_candidate','status':'candidate','licenseStatus':'local_allowed','approvalStatus':'unverified',
  'implementationStatus':'candidate_static_prop_only','distribution':'private_only','sourceRGBChanged':False,'sourceAlphaChanged':False,
  'connectionRules':{'orientation':'fixed native view only; no generated directions','scale':'native16->logical16 for A04; native32->logical16 for A02'},
  'reviewStatus':{'source':'exact crop/composition recorded','visual':'source-contact-sheet review pending','runtime':'unverified','user':'unapproved'}}
 if extra:a.update(extra)
 ASSETS[aid]=a;PROVENANCE.append({'assetId':aid,'sourceParts':parts,'outputFile':str(path.relative_to(OUT)),'outputSha256':sha(path.read_bytes()),'originalSize':a['originalSize'],'logicalSize':ls,'publicUploadAllowed':False})
 # Verify that each visible output pixel is an unchanged native source RGBA.
 colors=set();rebuilt=Image.new('RGBA',im.size)
 for p in parts:
  sk=next(k for k,s in SOURCES.items()if s['file']==p['file']and s['pack']==p['pack']);r=p['rect'];q=SHEETS[sk].crop((r['x'],r['y'],r['x']+r['w'],r['y']+r['h']))
  assert sha(q.tobytes())==p['cropPixelSha256'];colors.update(v for v in q.get_flattened_data()if v[3]);paste_original(rebuilt,q,tuple(p['destination']))
 unchanged=all(v in colors for v in im.get_flattened_data()if v[3]);exact=all(v==w for v,w in zip(im.get_flattened_data(),rebuilt.get_flattened_data())if v[3]or w[3])
 assert unchanged and exact,aid
 SOURCE_VALIDATION.append({'id':aid,'nativeRGBAFromOriginal':unchanged,'visibleReconstructionExact':exact,'pngHash':sha(path.read_bytes()),'sourceParts':len(parts)})
 return aid

def crop(aid,name,key,rect,pivot=None,collision=None,**kwargs):
 im,p=part(key,rect);return register(aid,name,im,[p],pivot,collision,**kwargs)

def composite(aid,name,size,entries,pivot,collision,**kwargs):
 im=Image.new('RGBA',size);parts=[]
 for key,rect,xy,label in entries:
  q,p=part(key,rect,xy,label);paste_original(im,q,xy);parts.append(p)
 return register(aid,name,im,parts,pivot,collision,**kwargs)

# Source frame boundaries were inspected in the actual A04 interior atlas.
cream=crop('ovi3_wall_cream','목재 테두리 회벽','walls',(496,88,64,56),(32,56),[box(-32,-8,64,8)],category='architecture',role='north_wall')
timber=crop('ovi3_wall_timber','목재 벽','walls',(400,88,64,56),(32,56),[box(-32,-8,64,8)],category='architecture',role='north_wall')
cream_half=crop('ovi4_wall_cream_half','회벽 끝부분 원본 모듈','walls',(496,88,32,56),(16,56),[box(-16,-8,32,8)],category='architecture',role='north_wall_terminal')
timber_half=crop('ovi4_wall_timber_half','목재 벽 끝부분 원본 모듈','walls',(400,88,32,56),(16,56),[box(-16,-8,32,8)],category='architecture',role='north_wall_terminal')
side=crop('ovi3_wall_side','원본 측면 목재 벽 단면','walls',(480,32,7,16),(3.5,16),[box(-3.5,-16,7,16)],category='architecture',role='side_wall')
rail=crop('ovi3_wall_cutaway','낮게 보이는 목재 벽 상단','walls',(512,88,16,8),(8,8),[box(-8,-8,16,8)],category='architecture',role='cutaway_wall')
window=crop('ovi3_window','실내 창문','props',(64,176,32,32),(16,49),[],category='architecture',role='wall_attachment',extra={'wallFixtureFootAnchor':True,'note':'Place at parent north-wall footY+1; pivot49 renders the window on the wall face while normal Y-sort keeps the fixture after its wall and before the walking player.'})
window_open=crop('ovi3_window_shutters','덧문 달린 실내 창문','props',(176,176,48,32),(24,49),[],category='architecture',role='wall_attachment',extra={'wallFixtureFootAnchor':True,'note':'Original wall fixture; same wall-foot Y-sort contract as ovi3_window, no foreground/ground bypass.'})
window_closed=crop('ovi4_window_closed_shutters','닫힌 목재 덧문','props',(128,176,48,32),(24,49),[],category='architecture',role='wall_attachment',extra={'wallFixtureFootAnchor':True,'note':'Complete original closed-shutter sprite. No recoloring or generated window.'})
door=crop('ovi3_exit_door','바깥으로 나가는 문','props',(224,208,48,48),(24,48),[],category='architecture',role='exit_door',function='building',extra={'anchorsByDirection':{'S':{'door':{'x':0,'y':-16},'interact':{'x':0,'y':-16}}}})
bed=crop('ovi3_bed_single','단정한 침상','props',(0,288,32,64),(16,59),[box(-15,-53,30,53)],role='bed')
bed_wide=crop('ovi3_bed_wide','넓은 침상','props',(32,288,48,64),(24,59),[box(-23,-53,46,53)],role='bed')
table=crop('ovi3_table_long','긴 나무 식탁','props',(0,0,64,32),(32,26),[box(-30,-18,60,18)],role='table')
round_table=crop('ovi3_table_round','둥근 나무 탁자','props',(80,0,32,48),(16,42),[box(-14,-22,28,22)],role='table')
chair=crop('ovi3_chair','나무 의자','props',(64,32,16,32),(8,26),[box(-6,-10,12,10)],role='chair')
chair_small=crop('ovi3_chair_small','낮은 나무 의자','props',(64,64,16,32),(8,26),[box(-6,-8,12,8)],role='chair')
stool=crop('ovi3_stool','작은 발판 의자','props',(80,80,16,16),(8,16),[box(-6,-8,12,8)],role='stool')
bench=crop('ovi3_bench','실내 긴 의자','props',(128,288,48,32),(24,28),[box(-23,-11,46,11)],role='bench')
shelf=crop('ovi3_shelf','열린 목재 선반','props',(48,96,48,48),(24,48),[box(-23,-15,46,15)],role='shelf')
pantry=crop('ovi3_pantry','그릇 수납장','props',(176,144,48,32),(24,32),[box(-23,-13,46,13)],role='storage')
hearth=crop('ovi3_hearth','돌로 만든 화덕','props',(272,48,48,96),(24,96),[box(-23,-28,46,28)],role='hearth')
chest=crop('ovi3_chest','목재 보관함','furniture',(48,16,32,32),(16,31),[box(-15,-17,30,17)],role='storage')
barrel=crop('ovi3_barrel','보관용 나무통','props',(224,112,16,32),(8,32),[box(-7,-12,14,12)],role='storage')
water_bucket=crop('ovi4_wood_water_bucket','물을 담은 나무 물통','furniture',(752,16,16,16),(8,16),[box(-6,-7,12,7)],role='kitchen')
basket=crop('ovi3_basket','작은 바구니','props',(496,272,16,16),(8,16),[box(-6,-7,12,7)],role='storage')
plant=crop('ovi3_leaf_pot','잎이 자라는 화분','props',(32,352,16,32),(8,32),[box(-5,-7,10,7)],role='plant')
rug=crop('ovi3_rug_small','테두리 있는 작은 카펫','props',(384,336,48,48),(24,48),[],render='ground',role='floor_mat')
manual=crop('ovi3_manual_workbench','수공구 작업대','workbench',(48,64,48,48),(24,47),[box(-22,-19,44,19)],role='workbench')
anvil=crop('ovi3_anvil_station','모루와 수공구 작업대','anvil',(0,32,64,48),(32,43),[box(-29,-23,58,23)],role='workbench')
furnace=crop('ovi3_brick_furnace','작업장 벽돌 화로','furnace',(48,256,48,64),(24,63),[box(-22,-24,44,24)],role='furnace')
saw=crop('ovi3_sawing','손톱 작업대','sawmill',(0,0,32,32),(16,31),[box(-13,-13,26,13)],role='workbench')
logs=crop('ovi3_logs','쌓아 둔 목재','village',(160,336,104,52),(26,24),[box(-23.5,-13.5,47,13.5)],role='storage')

# Small original objects sit on original furniture, not above it by fake Y-sort.
reading=composite('ovi3_reading_desk','펼친 책이 있는 책상',(64,32),[
 ('props',(0,0,64,32),(0,0),'original_table'),('esoteric',(0,160,16,16),(25,2),'original_open_book'),
 ('props',(528,256,16,16),(44,0),'original_cup')],(32,26),[box(-30,-18,60,18)],role='desk')
dining=composite('ovi3_dining_set','그릇이 놓인 식탁',(64,32),[
 ('props',(0,0,64,32),(0,0),'original_table'),('props',(416,272,16,16),(24,1),'original_serving_plate'),
 ('props',(528,256,16,16),(4,0),'original_cup'),('props',(528,256,16,16),(48,0),'original_cup')],(32,26),[box(-30,-18,60,18)],role='dining')
wares=composite('ovi3_wares_shelf','생활 용기가 놓인 선반',(48,48),[
 ('props',(48,96,48,48),(0,0),'original_shelf'),('esoteric',(80,16,32,16),(8,8),'original_bottle_rack'),
 ('props',(496,272,16,16),(8,27),'original_basket'),('props',(528,256,16,16),(28,25),'original_cup')],(24,48),[box(-23,-15,46,15)],role='shelf')

# Native floor pieces. They are terrain references and never decorative counts.
FLOOR_WOOD=[];FLOOR_PARQUET=[]
for i,(x,y)in enumerate([(16,592),(32,592),(48,592),(16,608),(32,608),(48,608),(16,624),(32,624),(48,624)]):
 aid=f'ovi3_floor_wood_{i}';im,p=part('walls',(x,y,16,16));assert im.getchannel('A').getextrema()==(255,255)
 register(aid,'원본 목재 바닥',im,[p],(8,16),[],category='terrain',render='ground',role='floor');FLOOR_WOOD.append(aid)
for i,(x,y)in enumerate([(176,592),(192,592),(208,592),(176,608),(192,608),(208,608)]):
 aid=f'ovi3_floor_parquet_{i}';im,p=part('walls',(x,y,16,16));assert im.getchannel('A').getextrema()==(255,255)
 register(aid,'원본 쪽매 바닥',im,[p],(8,16),[],category='terrain',render='ground',role='floor');FLOOR_PARQUET.append(aid)
stonefloor=crop('ovi3_floor_stone','화로 주변 돌 바닥','floors',(112,160,16,16),(8,16),[],category='terrain',render='ground',role='floor')

CHARACTER_SOURCES=[]
def original_actor(aid,name,sheet,npcid=None):
 path=ROOT/'project/public/assets/sd_sprites'/sheet;raw=path.read_bytes();im=Image.open(io.BytesIO(raw)).convert('RGBA')
 assert im.size==(384,96),(sheet,im.size)
 target=SPR/sheet
 if not target.exists()or target.read_bytes()!=raw:target.write_bytes(raw)
 key='oakvalley-v4-interiors/characters/'+sheet;IMAGES[key]='data:image/png;base64,'+base64.b64encode(raw).decode();PILIM[key]=im
 item={'id':aid,'version':1,'name':name,'category':'npc','tags':['기존 주민 원본','후보 배치'],'source':{'pack':'USER_GAME','file':str(target.relative_to(OUT)),'url':key,'hash':sha(raw),'rect':{'x':0,'y':0,'w':96,'h':96}},
  'logicalSize':{'w':32,'h':32},'originalSize':{'w':96,'h':96},'pivot':{'x':16,'y':32},'supportedDirections':['S'],'allowFlipX':False,
  'directionalSprites':{'S':{'url':key,'rect':{'x':0,'y':0,'w':96,'h':96}}},'collisionByDirection':{'S':[box(-5,-6,10,6)]},
  'elevationPolicy':{'blocksMovement':True,'minElevation':0,'maxElevation':0},'renderPass':'ySort','layerGroup':'foliage_props','functionType':'npc','implementationStatus':'existing_npc_static_candidate',
  'licenseStatus':'local_allowed','approvalStatus':'unverified','distribution':'private_only','sourceRGBChanged':False,'sourceAlphaChanged':False,
  'sourceNpcId':npcid,'ownershipClaimed':False,'newCharacterArt':False,'animationChanged':False}
 ASSETS[aid]=item;CHARACTER_SOURCES.append({'assetId':aid,'npcId':npcid,'sourceFile':str(path.relative_to(ROOT)),'sourceSha256':sha(raw),'copySha256':sha(target.read_bytes()),'copiedByteIdentical':target.read_bytes()==raw,'drawRect':{'x':0,'y':0,'w':96,'h':96},'logicalSize':{'w':32,'h':32},
  'mappingEvidence':{'sourceFile':'project/src/game/sdCharacters.ts','sourceSha256':sha((ROOT/'project/src/game/sdCharacters.ts').read_bytes()),'mapping':{'vil_tomas':'adv_archer','vil_leo':'adv_rogue'}[npcid],
   'villagerSourceFile':'project/src/game/exteriorWorldEngine.ts','villagerSourceSha256':sha((ROOT/'project/src/game/exteriorWorldEngine.ts').read_bytes()),'existingCottageId':{'vil_tomas':'cottage_farmer','vil_leo':'cottage_rancher'}[npcid],'minRestoredPlots':0},
  'staticCandidatePlacementOnly':True,'newCharacterArt':False,'ownershipClaimed':False})
 return aid,key
tomas,_=original_actor('ovi3_existing_tomas','토마스 · 기존 마을 주민','adv_archer.png','vil_tomas')
leo,_=original_actor('ovi3_existing_leo','레오 · 기존 마을 주민','adv_rogue.png','vil_leo')
player_path=ROOT/'project/public/assets/sd_sprites/npc_manager.png';player_bytes=player_path.read_bytes();player_key='oakvalley-v4-interiors/characters/npc_manager.png'
IMAGES[player_key]='data:image/png;base64,'+base64.b64encode(player_bytes).decode();PILIM[player_key]=Image.open(io.BytesIO(player_bytes)).convert('RGBA')
PLAYER={'image':player_key,'frameW':96,'frameH':96,'cols':4,'rows':1,'drawW':32,'drawH':32,'directions':{'S':0,'W':1,'N':2,'E':3}}

def source_contact():
 rows=[a for a in ASSETS.values()if a['category']not in ('terrain','npc')]
 cw,ch=200,240;sheet=Image.new('RGBA',(cw*5,ch*((len(rows)+4)//5)),(139,136,111,255));d=ImageDraw.Draw(sheet)
 for i,a in enumerate(rows):
  x=(i%5)*cw;y=(i//5)*ch;im=PILIM[a['source']['url']]
  im=im.resize((int(a['logicalSize']['w']*2),int(a['logicalSize']['h']*2)),Image.Resampling.NEAREST)
  sheet.alpha_composite(im,(x+(cw-im.width)//2,y+8));d.text((x+6,y+211),a['id'].replace('ovi3_',''),fill=(245,240,218,255))
 sheet.save(OUT/'previews/source-props-contact-sheet.png')
source_contact()
dump(OUT/'asset-registry.json',{'schemaVersion':1,'assets':list(ASSETS.values())})
dump(OUT/'source-receipt.json',{'task':'OAKVALLEY-V4-LIVING-INTERIORS','sources':SOURCES,'assets':PROVENANCE,'existingCharacters':CHARACTER_SOURCES,'player':{'sourceFile':str(player_path.relative_to(ROOT)),'sha256':sha(player_bytes),'edited':False},'originalSourceRGBAUnchanged':True,'styledDerivativeIncluded':False,'publicUploadAllowed':False,'approval':'pending'})
dump(OUT/'source-pixel-validation.json',{'passed':all(x['nativeRGBAFromOriginal']and x['visibleReconstructionExact']for x in SOURCE_VALIDATION),'assets':SOURCE_VALIDATION,'existingCharactersByteIdentical':all(x['copiedByteIdentical']for x in CHARACTER_SOURCES),'scope':'source bytes/rectangles/RGBA only; visual and runtime review remain separate'})

if __name__=='__main__' and '--assets-only' in __import__('sys').argv:
 print(json.dumps({'sourceAssets':len(ASSETS),'sourceValidation':True,'phase':'assets-only'},ensure_ascii=False));raise SystemExit(0)

# Scene construction follows below. The 90x63 document is an editor container;
# the walkable room and its doorway are deliberately much smaller.
class Scene:
 def __init__(self,rid,name,tx,ty,cols,rows,exterior_instance,style='wood',wall=cream):
  self.rid=rid;self.name=name;self.tx=tx;self.ty=ty;self.cols=cols;self.rows=rows
  self.x=tx*T;self.y=ty*T;self.right=(tx+cols)*T;self.bottom=(ty+rows)*T
  assert self.bottom==672
  self.floor={(x,y)for y in range(ty,ty+rows)for x in range(tx,tx+cols)}|{(44,42),(45,42)}
  self.objects=[];self.interactions={};self.terrain=[];self.points={'entry':{'x':720,'y':632},'exit':{'x':720,'y':672}}
  self.blocked={'outside_void':{'x':self.x-32,'y':self.y+64,'expectedReason':'interior_void'},'north_wall':{'x':self.x+40,'y':self.y+6,'expectedReason':'object'}}
  self.roles={};self.exterior=exterior_instance
  # Current numeric return positions from the runtime agent's agreed door
  # contract. Root rebinds these if its final exterior moves a building.
  return_xy={'village_inn':(544,376),'village_shop':(768,376),'village_workshop':(944,632),'village_home_west':(400,632),'village_home_south':(640,776)}[exterior_instance]
  self.doc={'schemaVersion':2,'regionId':rid,'revision':1,'status':'candidate','width':COLS,'height':ROWS,'tileSize':T,
   'ground':['stone_floor']*(COLS*ROWS),'water':['none']*(COLS*ROWS),'path':['none']*(COLS*ROWS),'elevation':[0]*(COLS*ROWS),
   'objects':self.objects,'transitions':[],'portals':[{'id':rid+'_exit','label':'마을로 나가기','x':720,'y':680,'radiusPx':26,'targetRegionId':'oakvalley_village','targetPortalId':exterior_instance+'_door','targetSpawnX':return_xy[0],'targetSpawnY':return_xy[1],'direction':'S'}],
   'spawn':{'x':720,'y':632},'settings':{'name':name,'environment':'interior','bgm':'','defaultSeason':'spring','defaultWeather':'clear','ambientLight':1},
   'requiredAssetVersions':{},'updatedAt':STAMP,'notes':'Private candidate scene extension. Actual A04 source interior modules. Source RGB unchanged; production editor support/user approval pending. Out-of-room void is blocked with collisionZones.'}
  floors=FLOOR_PARQUET if style=='parquet'else FLOOR_WOOD
  for x,y in sorted(self.floor,key=lambda p:(p[1],p[0])):
   aid=floors[((y-ty)% (2 if style=='parquet'else 3))*3+(x-tx)%3]
   self.tile(aid,x,y)
  # North walls are the source front-facing cream/timber modules. The south
  # and side borders use original top-view beam pieces, not painted lines.
  for x in range(self.x,self.right,64):
   width=min(64,self.right-x);assert width in (32,64)
   module=wall if width==64 else cream_half if wall==cream else timber_half
   self.add(module,x+width/2,self.y+8,state='terrain-boundary')
  for y in range(ty,ty+rows):
   self.add(side,self.x+3.5,y*T+16,state='terrain-boundary');self.add(side,self.right-3.5,y*T+16,state='terrain-boundary')
  for x in range(tx,tx+cols):
   if x not in (44,45):self.add(rail,x*T+8,self.bottom,state='terrain-boundary')
  self.add(door,720,696,iid=rid+'_door',solid=False,state='terrain-boundary',interaction={'kind':'door','portalId':rid+'_exit','text':'마을로 나갑니다.'})
  self.camera={'x':self.x-8,'y':self.y-56,'w':self.right-self.x+16,'h':704-(self.y-56)}
 def add(self,aid,x,y,iid=None,interaction=None,solid=True,state='candidate',label=None):
  a=ASSETS[aid];iid=iid or f'{self.rid}_{aid}_{len(self.objects):03d}'
  o={'instanceId':iid,'assetId':aid,'assetVersion':a['version'],'x':x,'y':y,'z':0,'direction':'S','layerGroup':a['layerGroup'],'solid':solid,'state':state,'label':label or a['name']}
  self.objects.append(o)
  if interaction:self.interactions[iid]=interaction
  return o
 def inspect(self,aid,x,y,text,iid=None,solid=True):return self.add(aid,x,y,iid,{'kind':'inspect','text':text},solid)
 def tile(self,aid,tx,ty):
  a=ASSETS[aid];self.terrain.append({'image':a['source']['url'],'rect':{'x':0,'y':0,'w':16,'h':16},'x':tx*T,'y':ty*T,'w':16,'h':16})
 def patch(self,aid,tx,ty,w,h):
  # Replace the source floor tile in this region; no generated floor shape.
  remove={(x*T,y*T)for y in range(ty,ty+h)for x in range(tx,tx+w)}
  self.terrain=[t for t in self.terrain if(t['x'],t['y'])not in remove]
  for y in range(ty,ty+h):
   for x in range(tx,tx+w):
    if(x,y)in self.floor:self.tile(aid,x,y)
 def hwall(self,x1,x2,y,gaps=()):
  for x in range(x1,x2,16):
   if any(lo<=x<hi for lo,hi in gaps):continue
   self.add(rail,x+8,y,state='terrain-boundary')
 def vwall(self,x,y1,y2):
  for y in range(y1,y2,16):self.add(side,x+3.5,y+16,state='terrain-boundary')
 def point(self,key,x,y):self.points[key]={'x':x,'y':y}
 def zone(self,key,label,rect):self.roles[key]={'label':label,'bounds':dict(zip(('x','y','w','h'),rect))}
 def void(self):
  merged=[];active={}
  for y in range(ROWS):
   runs=[];x=0
   while x<COLS:
    if(x,y)in self.floor:x+=1;continue
    start=x
    while x<COLS and(x,y)not in self.floor:x+=1
    runs.append((start,x-start))
   now={}
   for x,w in runs:
    k=(x,w)
    if k in active:z=active[k];z['h']+=16
    else:z={'id':self.rid+'_void_'+str(len(merged)),'x':x*16,'y':y*16,'w':w*16,'h':16,'z':0,'reason':'interior_void'};merged.append(z)
    now[k]=z
   active=now
  return merged
 def bundle(self):
  used={o['assetId']for o in self.objects};aset=[ASSETS[k]for k in ASSETS if k in used]
  self.doc['requiredAssetVersions']={a['id']:a['version']for a in aset}
  keys={a['source']['url']for a in aset}|{t['image']for t in self.terrain}|{player_key}
  return {'document':self.doc,'assets':aset,'images':{k:IMAGES[k]for k in sorted(keys)},'terrainDraws':self.terrain,'player':PLAYER,'interactions':self.interactions,'collisionZones':self.void(),
   'attachmentGroups':[],'portalBindings':[{'parentInstanceId':self.rid+'_door','portalId':self.rid+'_exit','offset':{'x':0,'y':-16}}],
   'cameraBounds':self.camera,'rendering':{'elevationVisualOffsetPx':0,'candidateCollisionExtension':'collisionZones world-pixel AABBs explicitly block the outside void',**({'cameraPlayerYRatio':0.84}if self.rid=='oakvalley_inn_interior'else {})},
   'qa':{'waypoints':self.points,'blockedPoints':self.blocked,'viewpoint':dict(self.doc['spawn'])},'livingZones':self.roles,
   'provenance':[p for p in PROVENANCE if p['assetId']in used or ASSETS[p['assetId']]['source']['url']in keys],
   'candidateInfo':{'task':'OAKVALLEY-V4-LIVING-INTERIORS','subscene':True,'newArtGenerated':False,'sourceRGBChanged':False,'styledDerivativeIncluded':False,'publicUploadAllowed':False,
    'officialEditorCompatible':False,'sourceGameIntegrationVerified':False,'actualRuntimeTested':False,'userApproved':False,'commercialQualityApproved':False,
    'newQuestOrReward':False,'newCharacterArt':False,'houseOwnershipClaimed':False,'externalDoorPlacementPendingRoot':True,'furnitureAnimationImplemented':False}}

def bounds_for(o):
 a=ASSETS[o['assetId']]
 return[(o['x']+b['offsetX'],o['y']+b['offsetY'],b['w'],b['h'],o['instanceId'])for b in a['collisionByDirection']['S']]if o['solid']else[]

def geometry(scene):
 boxes=[b for o in scene.objects for b in bounds_for(o)];zones=scene.void()
 def blocked(x,y,r=5):
  for z in zones:
   if x+r>z['x']and x-r<z['x']+z['w']and y+r>z['y']and y-r<z['y']+z['h']:return {'reason':'interior_void','id':z['id']}
  for bx,by,bw,bh,iid in boxes:
   if x+r>bx and x-r<bx+bw and y+r>by and y-r<by+bh:return {'reason':'object','id':iid}
  return None
 def step(p,q):
  for n in range(1,5):
   if blocked(p[0]+(q[0]-p[0])*n/4,p[1]+(q[1]-p[1])*n/4):return False
  return True
 start=(scene.doc['spawn']['x'],scene.doc['spawn']['y']);visited={start};todo=deque([start])
 while todo:
  p=todo.popleft()
  for dx,dy in [(8,0),(-8,0),(0,8),(0,-8)]:
   q=(p[0]+dx,p[1]+dy)
   if q not in visited and not blocked(*q)and step(p,q):visited.add(q);todo.append(q)
 routes={}
 for key,p in scene.points.items():
  q=(p['x'],p['y']);nearest=min(visited,key=lambda v:(v[0]-q[0])**2+(v[1]-q[1])**2)
  routes[key]={'point':p,'reachable':not blocked(*q)and abs(nearest[0]-q[0])<=8 and abs(nearest[1]-q[1])<=8 and step(nearest,q),'collision':blocked(*q)}
 checks={k:{'point':p,'actual':blocked(p['x'],p['y']),'expectedReason':p['expectedReason']}for k,p in scene.blocked.items()}
 interactable=[o for o in scene.objects if o['instanceId']in scene.interactions]
 inspect_checks={}
 for o in interactable:
  if scene.interactions[o['instanceId']]['kind']!='inspect':continue
  options=[]
  for p in visited:
   distance=(p[0]-o['x'])**2+(p[1]-o['y'])**2
   if distance>38**2:continue
   if any((p[0]-other['x'])**2+(p[1]-other['y'])**2<distance-1e-7 for other in interactable if other is not o):continue
   options.append((distance,p[0],p[1]))
  best=min(options)if options else None
  inspect_checks[o['instanceId']]={'reachableAndSelectable':best is not None,'approach':{'x':best[1],'y':best[2]}if best else None,'sameElevation':True,'rangePx':38}
 return {'scope':'geometry only; 5px feet, 8px BFS, 2px subdivisions; not runtime play approval','spawnSafe':not blocked(*start),'routes':routes,'blockedPoints':checks,'inspectApproaches':inspect_checks,'allInspectsReachableAndSelectable':all(v['reachableAndSelectable']for v in inspect_checks.values()),'reachableSamples':len(visited),'allRoutesReachable':all(v['reachable']for v in routes.values()),'allBlockedChecksMatch':all(v['actual']and v['actual']['reason']==v['expectedReason']for v in checks.values())}

def render(scene):
 canvas=Image.new('RGBA',(W,H),(26,32,25,255))
 for t in scene.terrain:
  im=PILIM[t['image']];canvas.alpha_composite(im,(t['x'],t['y']))
 objs=scene.objects+[{'assetId':'PLAYER','x':scene.doc['spawn']['x'],'y':scene.doc['spawn']['y'],'z':0}]
 def order(o):return(-10000 if o['assetId']!='PLAYER'and ASSETS[o['assetId']]['renderPass']=='ground'else o['y'])
 for o in sorted(objs,key=order):
  if o['assetId']=='PLAYER':im=PILIM[player_key].crop((0,0,96,96)).resize((32,32),Image.Resampling.NEAREST);xy=(o['x']-16,o['y']-32)
  else:
   a=ASSETS[o['assetId']];im=PILIM[a['source']['url']];sr=a['directionalSprites']['S'].get('rect')
   if sr:im=im.crop((sr['x'],sr['y'],sr['x']+sr['w'],sr['y']+sr['h']))
   im=im.resize((int(a['logicalSize']['w']),int(a['logicalSize']['h'])),Image.Resampling.NEAREST);xy=(int(o['x']-a['pivot']['x']),int(o['y']-a['pivot']['y']))
  canvas.alpha_composite(im,xy)
 folder=OUT/scene.rid;folder.mkdir(exist_ok=True)
 canvas.save(folder/'overview.png');c=scene.camera;room=canvas.crop((c['x'],c['y'],c['x']+c['w'],c['y']+c['h']));room.resize((room.width*2,room.height*2),Image.Resampling.NEAREST).save(folder/'room-preview.png')

SCENES=[]
def finish(scene):
 folder=OUT/scene.rid;folder.mkdir(exist_ok=True);b=scene.bundle();qa=geometry(scene)
 dump(folder/'bundle.json',b);dump(folder/'map.json',scene.doc);dump(folder/'asset-registry.json',{'schemaVersion':1,'assets':b['assets']});dump(folder/'qa-waypoints.json',b['qa']);dump(folder/'geometry-qa.json',qa)
 dump(folder/'source-receipt.json',{'sources':SOURCES,'assets':b['provenance'],'existingCharacters':[x for x in CHARACTER_SOURCES if x['assetId']in {o['assetId']for o in scene.objects}],'sourceRGBChanged':False,'userApproved':False,'officialEditorCompatible':False})
 render(scene);SCENES.append(scene)
 print(json.dumps({'scene':scene.rid,'furnitureAndWalls':len(scene.objects),'geometryPassed':qa['allRoutesReachable']and qa['allBlockedChecksMatch'],'failedWaypoints':[k for k,v in qa['routes'].items()if not v['reachable']]},ensure_ascii=False),flush=True)

# V4: the reference is spatial organization only. Every visible pixel below
# remains the supplied A04/A02 original, never a Stardew Valley pixel.
# Smaller authored rooms, continuous wall furniture, short physical screens and
# table/chair groups replace V3's empty floor between unrelated single props.
west=Scene('oakvalley_home_west_interior','마을 서쪽 집',40,34,10,8,'village_home_west')
west.add(window,656,553,solid=False,state='terrain-boundary')
west.add(window_closed,752,553,solid=False,state='terrain-boundary')
# Full-size source furniture grouped at the wall, with a supplied brick hearth
# and timber pail replacing the previous modern-looking kitchen fixtures.
west.inspect(bed,664,604,'선반으로 나눈 작은 잠자리입니다.')
west.add(wares,704,592)
west.add(rug,664,640,solid=False)
west.inspect(furnace,776,616,'장작을 때는 벽돌 화덕과 나무 물통입니다.')
west.add(water_bucket,744,576)
west.inspect(dining,680,648,'부엌 가까이 붙여 놓은 식탁입니다.')
west.add(chair,664,664)
west.add(chair_small,688,664)
west.inspect(tomas,744,632,'토마스가 집 안에서 쉬고 있습니다.',iid='oakvalley_home_west_tomas')
west.zone('sleep','선반으로 구분한 잠자리',(648,552,80,64))
west.zone('kitchen','벽돌 화덕과 물통',(736,552,64,88))
west.zone('dining','식탁과 의자를 붙인 생활 자리',(648,622,64,48))
west.zone('entry','가운데 출입 동선',(712,608,24,64))
for key,x,y in [('bedside',664,616),('kitchen',776,640),('dining',720,648),('resident_tomas',744,656)]:west.point(key,x,y)
west.blocked['bed_body']={'x':664,'y':580,'expectedReason':'object'}
finish(west)

# SOUTH HOUSE: the same dark-wood family with a mirrored daily layout.
# Native sprite directions are retained; no pixel mirroring is applied.
south=Scene('oakvalley_home_south_interior','마을 남쪽 집',40,34,10,8,'village_home_south')
south.add(window_open,672,553,solid=False,state='terrain-boundary')
south.add(window,768,553,solid=False,state='terrain-boundary')
south.inspect(bed_wide,768,604,'선반 뒤에 마련한 작은 잠자리입니다.')
south.add(wares,720,592)
south.add(rug,768,640,solid=False)
south.inspect(furnace,664,616,'장작을 넣어 쓰는 벽돌 화덕입니다.')
south.inspect(reading,760,648,'책을 펼쳐 놓은 목재 책상입니다.')
south.add(chair,752,664)
south.add(chair_small,776,664)
south.inspect(leo,696,632,'레오가 집 안에서 잠시 쉬고 있습니다.',iid='oakvalley_home_south_leo')
south.zone('sleep','선반 뒤 잠자리',(696,552,96,64))
south.zone('hearth','벽돌 화덕',(640,552,48,88))
south.zone('reading','책상과 의자',(728,622,64,48))
south.zone('entry','가운데 출입 동선',(704,608,24,64))
for key,x,y in [('bedside',768,616),('hearth',664,640),('reading',720,648),('resident_leo',696,656)]:south.point(key,x,y)
south.blocked['bed_body']={'x':768,'y':580,'expectedReason':'object'}
finish(south)

# SHOP: a stocked medieval dry-goods corner and ledger counter. Only a small
# rear rest nook remains; a large empty second showroom is not carried over.
shop=Scene('oakvalley_shop_interior','마을 상점',39,33,12,9,'village_shop')
shop.add(window_open,672,537,solid=False,state='terrain-boundary')
shop.add(window,784,537,solid=False,state='terrain-boundary')
shop.vwall(744,544,624)
shop.hwall(752,816,624,gaps=[(768,800)])
shop.inspect(wares,656,584,'병과 작은 생활 용기를 진열한 목재 선반입니다.')
shop.add(pantry,704,568)
shop.inspect(reading,672,626,'물품을 기록해 둔 장부 책상입니다.')
shop.add(stool,656,650)
shop.inspect(bed,784,592,'물건을 정리하다 쉬어 갈 수 있는 작은 뒷방입니다.')
shop.add(barrel,800,656)
shop.zone('stock','북벽 생활용품 수납',(632,536,104,56))
shop.zone('counter','장부와 응대 자리',(640,600,72,56))
shop.zone('rest','벽으로 나눈 작은 뒷방',(752,536,64,96))
shop.zone('entry','계산대와 뒷방을 잇는 통로',(712,584,32,88))
for key,x,y in [('stock',688,584),('counter',704,648),('back_rest',784,608),('rear_entry',784,640)]:shop.point(key,x,y)
shop.blocked['display_body']={'x':656,'y':576,'expectedReason':'object'}
finish(shop)

# WORKSHOP: source brick forge, hand tools and timber storage are attached to
# the back wall. The main walking strip and the entrance remain open.
work=Scene('oakvalley_workshop_interior','마을 작업장',39,33,12,9,'village_workshop',wall=timber)
work.add(window_open,720,537,solid=False,state='terrain-boundary')
work.patch(stonefloor,39,33,4,5)
work.inspect(furnace,656,600,'벽돌 화로 주변에 돌바닥을 깔아 두었습니다.')
work.inspect(manual,720,584,'망치와 수공구를 정리한 목재 작업대입니다.')
work.inspect(anvil,784,580,'쇠를 두드려 손질하는 모루 자리입니다.')
work.inspect(saw,784,624,'통나무와 손톱을 놓은 목공 자리입니다.')
work.add(chest,784,664)
work.inspect(reading,664,648,'작업 기록을 펼쳐 놓은 작은 책상입니다.')
work.add(chair,648,664)
work.add(chair_small,672,664)
work.zone('forge','돌바닥과 벽돌 화로',(624,528,64,80))
work.zone('tools','북벽 수공구와 모루',(696,536,120,64))
work.zone('timber_storage','손톱과 원목 보관함',(752,592,56,80))
work.zone('record','작업 기록과 앉는 자리',(632,622,64,48))
for key,x,y in [('furnace',688,600),('workbench',720,608),('anvil',784,592),('sawing',752,624),('record',704,648)]:work.point(key,x,y)
work.blocked['furnace_body']={'x':656,'y':584,'expectedReason':'object'}
finish(work)

# INN: two small guest nooks, one service hearth and a compact shared table.
# Furniture size stays native; four-times-too-large floor area is removed.
inn=Scene('oakvalley_inn_interior','오크밸리 여관',38,31,14,11,'village_inn')
for aid,x in [(window,632),(window,704),(window_open,784)]:inn.add(aid,x,505,solid=False,state='terrain-boundary')
inn.vwall(672,512,592)
inn.vwall(736,512,592)
inn.hwall(608,672,592,gaps=[(624,656)])
inn.hwall(672,736,592,gaps=[(688,720)])
inn.inspect(bed,632,560,'공용 식사 자리에서 들어오는 첫 번째 작은 객실입니다.')
inn.add(plant,656,536)
inn.add(rug,640,592,solid=False)
inn.inspect(bed,704,560,'침구를 갖춘 두 번째 작은 객실입니다.')
inn.add(plant,728,536)
inn.add(rug,704,592,solid=False)
inn.add(chest,760,536)
inn.inspect(furnace,800,568,'여관 음식을 데우는 장작 화덕입니다.')
inn.add(water_bucket,760,560)
inn.inspect(reading,792,640,'투숙과 물품을 기록하는 장부 자리입니다.')
inn.add(stool,784,664)
inn.inspect(dining,656,648,'손님들이 함께 쓰는 목재 식탁입니다.')
inn.add(chair,640,664)
inn.add(chair_small,664,664)
inn.zone('guest_room_west','첫 번째 잠자리',(616,504,56,88))
inn.zone('guest_room_east','두 번째 잠자리',(680,504,56,88))
inn.zone('service_hearth','장작 화덕과 물품 보관',(744,504,80,80))
inn.zone('service','작은 장부 자리',(760,614,64,56))
inn.zone('common_dining','함께 앉는 식탁',(624,622,64,48))
for key,x,y in [('west_guest_room',632,576),('east_guest_room',704,576),('common_table',680,624),('service_counter',768,656),('hearth',776,592)]:inn.point(key,x,y)
inn.blocked['guest_bed_body']={'x':632,'y':536,'expectedReason':'object'}
finish(inn)

manifest={'taskId':'OAKVALLEY-V4-LIVING-INTERIORS','sceneCount':len(SCENES),'bundles':{},'reports':{},'portalContract':{},'sourceReceipt':'oakvalley_v4_interiors/source-receipt.json','sourceValidation':'oakvalley_v4_interiors/source-pixel-validation.json',
 'characterReuse':CHARACTER_SOURCES,'officialEditorCompatible':False,'productionIntegration':False,'runtimeVerified':False,'userApproved':False,'commercialQualityApproved':False,
 'referenceUse':'Spatial analysis of owner-requested reference screenshots only; no reference pixels or assets are included.',
 'sourceRGBUnchanged':True,'newArtCount':0,'phase':'five_quarter_size_interiors'}
for s in SCENES:
 folder=OUT/s.rid;qa=json.loads((folder/'geometry-qa.json').read_text());manifest['bundles'][s.rid]=str((folder/'bundle.json').relative_to(ROOT))
 manifest['reports'][s.rid]={'bundleSha256':sha((folder/'bundle.json').read_bytes()),'roomSizeTiles':{'w':s.cols,'h':s.rows},'objectCount':len(s.objects),'furnitureCount':sum(o['state']!='terrain-boundary'for o in s.objects),'cameraBounds':s.camera,'allRoutesReachable':qa['allRoutesReachable'],'allBlockedChecksMatch':qa['allBlockedChecksMatch'],'allInspectsReachableAndSelectable':qa['allInspectsReachableAndSelectable']}
 manifest['portalContract'][s.rid]={'externalInstanceId':s.exterior,'externalPortalId':s.exterior+'_door','spawn':{'x':720,'y':632},'exit':{'id':s.rid+'_exit','x':720,'y':680,'radiusPx':26},'exitDoorInstanceId':s.rid+'_door','exitDoorFoot':{'x':720,'y':696},'exitPortalOffset':{'x':0,'y':-16},'targetRegionId':'oakvalley_village','targetPortalId':s.exterior+'_door','targetSpawnPendingFinalExternalDoor':True}
dump(OUT/'interior-manifest.json',manifest)
dump(OUT/'qa-waypoints.json',{s.rid:{'waypoints':s.points,'blockedPoints':s.blocked,'viewpoint':dict(s.doc['spawn'])}for s in SCENES})

# The outside doors and return spawns stay at their authored V3 coordinates.
# Only the smaller interior entry position changes; this file is the merge
# contract, not a production editor compatibility claim.
contract_path=ROOT/'oakvalley_v3/door-contract.json'
contract_bytes=contract_path.read_bytes();contract=json.loads(contract_bytes)
contract['candidateId']='WORLD-OAKVALLEY-COHERENCE-04'
contract['sourceContractSha256']=sha(contract_bytes)
contract['placementNote']='Exterior door offsets, positions, bindings and return spawns retained from V3. Interior spawn moved from (720,616) to (720,632) for quarter-area rooms.'
contract['userApproved']=False
contract['sourceGameIntegrationVerified']=False
for entry in contract['doors'].values():
 entry['portal']['targetSpawnX']=720;entry['portal']['targetSpawnY']=632
 entry['interiorSpawn']={'x':720,'y':632}
contract['interiorEntryExitSeparationPx']=48
contract['outsideDoorContractChanged']=False
dump(OUT/'door-contract.json',contract)

old_sizes={'oakvalley_home_west_interior':(20,16),'oakvalley_home_south_interior':(20,16),'oakvalley_shop_interior':(24,18),'oakvalley_workshop_interior':(24,18),'oakvalley_inn_interior':(28,22)}
area_rows=[]
for s in SCENES:
 old=old_sizes[s.rid];old_area=old[0]*old[1];new_area=s.cols*s.rows
 assert new_area*4==old_area
 qa=json.loads((OUT/s.rid/'geometry-qa.json').read_text())
 assert qa['spawnSafe'] and qa['allRoutesReachable'] and qa['allInspectsReachableAndSelectable'] and qa['allBlockedChecksMatch'],s.rid
 area_rows.append({'regionId':s.rid,'originalFloorTiles':{'w':old[0],'h':old[1]},'originalFloorAreaTiles':old_area,'candidateFloorTiles':{'w':s.cols,'h':s.rows},'candidateFloorAreaTiles':new_area,'areaRatio':new_area/old_area,'floorBoundsPx':{'x':s.x,'y':s.y,'w':s.cols*T,'h':s.rows*T},'doorApronExtraTiles':2,'furnitureScaleChanged':False,'geometryPassed':True})
excluded=['ovi3_prep','ovi3_sink','ovi3_cookpot_stove']
assert all(not any(o['assetId']in excluded for o in s.objects)for s in SCENES)
dump(OUT/'area-and-material-review.json',{
 'candidateId':'WORLD-OAKVALLEY-COHERENCE-04','scope':'Five compact candidate interiors; quarter-area floor excludes the unchanged two-tile door apron.',
 'rooms':area_rows,'containerTiles':{'w':90,'h':63},'logicalTilePx':16,'sourceRGBUnchanged':True,'sourceAlphaUnchanged':True,'newArtGenerated':False,
 'modernLookingFixtureIdsRemoved':excluded,'materialSelection':'Original dark timber furniture, plaster/wood walls, brick hearths, wooden water pail and original subdued blue bed linen; no recolor filter.',
 'sourcePixelValidation':'source-pixel-validation.json','characterSheetsByteIdentical':all(x['copiedByteIdentical']for x in CHARACTER_SOURCES),
 'geometryValidation':'5px player feet, 8px BFS with 2px segment checks, reachable and selectable inspect targets, blocked void/solid furniture checks.',
 'visualReview':'Original sprite/crop and five rendered room previews inspected; candidate quality only. Parent combined-scene review pending.',
 'actualBrowserPlayVerified':False,'officialEditorCompatible':False,'productionIntegration':False,'userApproved':False,'commercialQualityApproved':False,
 'doorContract':'door-contract.json','outsideDoorOffsetsChanged':False,'interiorSpawn':{'x':720,'y':632},'interiorExit':{'x':720,'y':680},
 'remainingLimits':['Static source furniture has no new use animations.','Inspect interactions do not add quests, production rewards or household simulation.','Source-level geometry and PNG rendering are not browser play approval.']})
print(json.dumps({'completedScenes':len(SCENES),'output':str(OUT),'actualRuntime':'pending','userApproval':False},ensure_ascii=False))

