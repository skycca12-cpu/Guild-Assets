"""Five compact, lived-in Oakvalley candidate interiors from supplied originals.

Only oakvalley_v3_interiors/ is written. No production maps, external doors,
runtime, saves, source art, characters or previous candidate bundles are edited.
Source RGBA is retained here; any later styled derivative is a separate step.
"""
from pathlib import Path
from PIL import Image, ImageDraw
from collections import deque
import argparse,base64,copy,hashlib,io,json,os,zipfile

ROOT=Path(os.environ.get('OAKVALLEY_V3_WORKSPACE',Path(__file__).resolve().parents[1])).resolve()
OUT=ROOT/'oakvalley_v3_interiors';SPR=OUT/'sprites'
SPR.mkdir(parents=True,exist_ok=True);(OUT/'previews').mkdir(exist_ok=True)
W,H,T,COLS,ROWS=1440,1008,16,90,63
STAMP='2026-12-04T23:30:00+09:00'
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
 path=SPR/(aid+'.png');im.save(path);key='oakvalley-v3-interiors/'+path.name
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
side=crop('ovi3_wall_side','원본 측면 목재 벽 단면','walls',(480,32,7,16),(3.5,16),[box(-3.5,-16,7,16)],category='architecture',role='side_wall')
rail=crop('ovi3_wall_cutaway','낮게 보이는 목재 벽 상단','walls',(512,88,16,8),(8,8),[box(-8,-8,16,8)],category='architecture',role='cutaway_wall')
window=crop('ovi3_window','실내 창문','props',(64,176,32,32),(16,49),[],category='architecture',role='wall_attachment',extra={'wallFixtureFootAnchor':True,'note':'Place at parent north-wall footY+1; pivot49 renders the window on the wall face while normal Y-sort keeps the fixture after its wall and before the walking player.'})
window_open=crop('ovi3_window_shutters','덧문 달린 실내 창문','props',(176,176,48,32),(24,49),[],category='architecture',role='wall_attachment',extra={'wallFixtureFootAnchor':True,'note':'Original wall fixture; same wall-foot Y-sort contract as ovi3_window, no foreground/ground bypass.'})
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
prep=crop('ovi3_prep','나무 준비대','props',(64,224,48,32),(24,31),[box(-22,-16,44,16)],role='kitchen')
sink=crop('ovi3_sink','싱크대와 조리대','props',(112,216,96,40),(48,40),[box(-46,-17,92,17)],role='kitchen')
hearth=crop('ovi3_hearth','돌로 만든 화덕','props',(272,48,48,96),(24,96),[box(-23,-28,46,28)],role='hearth')
chest=crop('ovi3_chest','목재 보관함','furniture',(48,16,32,32),(16,31),[box(-15,-17,30,17)],role='storage')
barrel=crop('ovi3_barrel','보관용 나무통','props',(224,112,16,32),(8,32),[box(-7,-12,14,12)],role='storage')
water_bucket=crop('ovi3_water_bucket','물이 담긴 양동이','props',(144,128,16,16),(8,16),[box(-6,-7,12,7)],role='kitchen')
basket=crop('ovi3_basket','작은 바구니','props',(496,272,16,16),(8,16),[box(-6,-7,12,7)],role='storage')
plant=crop('ovi3_leaf_pot','잎이 자라는 화분','props',(32,352,16,32),(8,32),[box(-5,-7,10,7)],role='plant')
rug=crop('ovi3_rug_small','테두리 있는 작은 카펫','props',(384,336,48,48),(24,48),[],render='ground',role='floor_mat')
manual=crop('ovi3_manual_workbench','수공구 작업대','workbench',(48,64,48,48),(24,47),[box(-22,-19,44,19)],role='workbench')
anvil=crop('ovi3_anvil_station','모루와 수공구 작업대','anvil',(0,32,64,48),(32,43),[box(-29,-23,58,23)],role='workbench')
furnace=crop('ovi3_brick_furnace','작업장 벽돌 화로','furnace',(48,256,48,64),(24,63),[box(-22,-24,44,24)],role='furnace')
saw=crop('ovi3_sawing','손톱 작업대','sawmill',(0,0,32,32),(16,31),[box(-13,-13,26,13)],role='workbench')
cookpot=crop('ovi3_cookpot_stove','작은 솥과 조리 화덕','cooking',(80,80,32,48),(16,47),[box(-13,-17,26,17)],role='hearth')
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
 key='oakvalley-v3-interiors/characters/'+sheet;IMAGES[key]='data:image/png;base64,'+base64.b64encode(raw).decode();PILIM[key]=im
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
player_path=ROOT/'project/public/assets/sd_sprites/npc_manager.png';player_bytes=player_path.read_bytes();player_key='oakvalley-v3-interiors/characters/npc_manager.png'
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
dump(OUT/'source-receipt.json',{'task':'OAKVALLEY-V3-LIVING-INTERIORS','sources':SOURCES,'assets':PROVENANCE,'existingCharacters':CHARACTER_SOURCES,'player':{'sourceFile':str(player_path.relative_to(ROOT)),'sha256':sha(player_bytes),'edited':False},'originalSourceRGBAUnchanged':True,'styledDerivativeIncluded':False,'publicUploadAllowed':False,'approval':'pending'})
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
  self.objects=[];self.interactions={};self.terrain=[];self.points={'entry':{'x':720,'y':616},'exit':{'x':720,'y':672}}
  self.blocked={'outside_void':{'x':self.x-32,'y':self.y+64,'expectedReason':'interior_void'},'north_wall':{'x':self.x+40,'y':self.y+6,'expectedReason':'object'}}
  self.roles={};self.exterior=exterior_instance
  # Current numeric return positions from the runtime agent's agreed door
  # contract. Root rebinds these if its final exterior moves a building.
  return_xy={'village_inn':(544,376),'village_shop':(768,376),'village_workshop':(944,632),'village_home_west':(400,632),'village_home_south':(640,776)}[exterior_instance]
  self.doc={'schemaVersion':2,'regionId':rid,'revision':1,'status':'candidate','width':COLS,'height':ROWS,'tileSize':T,
   'ground':['stone_floor']*(COLS*ROWS),'water':['none']*(COLS*ROWS),'path':['none']*(COLS*ROWS),'elevation':[0]*(COLS*ROWS),
   'objects':self.objects,'transitions':[],'portals':[{'id':rid+'_exit','label':'마을로 나가기','x':720,'y':680,'radiusPx':26,'targetRegionId':'oakvalley_village','targetPortalId':exterior_instance+'_door','targetSpawnX':return_xy[0],'targetSpawnY':return_xy[1],'direction':'S'}],
   'spawn':{'x':720,'y':616},'settings':{'name':name,'environment':'interior','bgm':'','defaultSeason':'spring','defaultWeather':'clear','ambientLight':1},
   'requiredAssetVersions':{},'updatedAt':STAMP,'notes':'Private candidate scene extension. Actual A04 source interior modules. Source RGB unchanged; production editor support/user approval pending. Out-of-room void is blocked with collisionZones.'}
  floors=FLOOR_PARQUET if style=='parquet'else FLOOR_WOOD
  for x,y in sorted(self.floor,key=lambda p:(p[1],p[0])):
   aid=floors[((y-ty)% (2 if style=='parquet'else 3))*3+(x-tx)%3]
   self.tile(aid,x,y)
  # North walls are the source front-facing cream/timber modules. The south
  # and side borders use original top-view beam pieces, not painted lines.
  for x in range(self.x,self.right,64):self.add(wall,x+32,self.y+8,state='terrain-boundary')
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
   'qa':{'waypoints':self.points,'blockedPoints':self.blocked,'viewpoint':{'x':720,'y':528}},'livingZones':self.roles,
   'provenance':[p for p in PROVENANCE if p['assetId']in used or ASSETS[p['assetId']]['source']['url']in keys],
   'candidateInfo':{'task':'OAKVALLEY-V3-LIVING-INTERIORS','subscene':True,'newArtGenerated':False,'sourceRGBChanged':False,'styledDerivativeIncluded':False,'publicUploadAllowed':False,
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
 start=(720,616);visited={start};todo=deque([start])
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
 objs=scene.objects+[{'assetId':'PLAYER','x':720,'y':616,'z':0}]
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

# WEST HOUSE: a screened sleeping nook, kitchen, dining and entry storage.
west=Scene('oakvalley_home_west_interior','마을 서쪽 집',35,26,20,16,'village_home_west')
west.add(window,624,425,solid=False,state='terrain-boundary');west.add(window_open,784,425,solid=False,state='terrain-boundary')
west.add(wares,688,496)
west.inspect(bed,608,496,'침구를 단정히 정리한 침상입니다.');west.add(chest,656,464);west.add(plant,576,472)
west.add(rug,624,544,solid=False);west.add(bench,624,584)
west.inspect(sink,768,464,'씻어 둔 그릇과 조리대가 놓인 부엌입니다.');west.add(cookpot,848,464);west.add(water_bucket,848,496)
west.inspect(dining,800,560,'잔과 접시가 놓인 식탁입니다.');west.add(chair,784,592);west.add(chair_small,816,592)
west.add(pantry,848,544);west.add(barrel,864,608);west.add(basket,832,624)
west.add(chest,608,624);west.add(plant,656,640)
west.inspect(tomas,752,552,'토마스가 식탁 곁에서 잠시 쉬고 있습니다.',iid='oakvalley_home_west_tomas')
west.zone('sleep','잠자리',(576,432,112,112));west.zone('kitchen','조리 공간',(720,432,144,80));west.zone('dining','식사 공간',(752,528,112,80));west.zone('entry_storage','입구와 보관',(576,600,128,48))
for key,x,y in [('bedside',640,512),('kitchen',768,496),('dining',800,584),('storage',608,648),('resident_tomas',752,584)]:west.point(key,x,y)
west.blocked['bed_body']={'x':608,'y':472,'expectedReason':'object'}
finish(west)
if '--first-room-only' in __import__('sys').argv:raise SystemExit(0)

# SOUTH HOUSE: a small private east bedroom; reading/work and kitchen to west.
south=Scene('oakvalley_home_south_interior','마을 남쪽 집',35,26,20,16,'village_home_south',style='parquet')
south.add(window_open,624,425,solid=False,state='terrain-boundary');south.add(window,824,425,solid=False,state='terrain-boundary')
south.vwall(768,432,544);south.hwall(784,880,544,gaps=[(800,848)])
south.inspect(bed_wide,824,496,'침구와 베개를 가지런히 놓은 잠자리입니다.');south.add(chest,856,528);south.add(rug,816,544,solid=False)
south.inspect(sink,624,464,'물과 그릇을 정리해 둔 조리대입니다.');south.add(cookpot,704,464);south.add(water_bucket,688,496)
south.inspect(reading,624,552,'책과 잔이 놓인 작은 작업 책상입니다.');south.add(chair,624,592)
south.add(wares,600,624);south.add(bench,816,608);south.add(barrel,856,624);south.add(plant,672,640)
south.inspect(leo,680,552,'레오가 방 안에 정리된 물건들을 살펴보고 있습니다.',iid='oakvalley_home_south_leo')
south.zone('sleep','구분된 잠자리',(784,432,96,112));south.zone('kitchen','작은 부엌',(576,432,160,80));south.zone('reading_work','읽기와 작업',(576,520,144,80));south.zone('entry_storage','입구와 수납',(576,600,288,48))
for key,x,y in [('bedside',816,520),('kitchen',624,496),('reading',664,576),('storage',616,640),('resident_leo',680,584)]:south.point(key,x,y)
south.blocked['bed_body']={'x':824,'y':472,'expectedReason':'object'};finish(south)

# SHOP: clear central browsing route, two display islands, a counter, and a
# genuinely separate back-room resting/storage nook rather than another hall.
shop=Scene('oakvalley_shop_interior','마을 상점',33,24,24,18,'village_shop',style='parquet')
shop.add(window_open,624,393,solid=False,state='terrain-boundary');shop.add(window,848,393,solid=False,state='terrain-boundary')
shop.vwall(784,400,496);shop.hwall(784,912,496,gaps=[(816,864)])
for aid,x in [(pantry,576),(wares,648),(shelf,736)]:shop.add(aid,x,448)
shop.add(barrel,552,480);shop.add(basket,744,480)
shop.inspect(reading,664,496,'장부처럼 펼쳐 둔 책과 잔이 있는 계산대입니다.')
shop.inspect(wares,592,552,'생활 용기들을 진열한 선반입니다.');shop.inspect(wares,840,552,'그릇과 용기를 정리한 진열대입니다.')
shop.add(chest,600,600);shop.add(barrel,864,592);shop.add(basket,832,600)
shop.add(bench,600,640);shop.add(plant,552,624);shop.add(plant,888,640)
shop.inspect(bed,856,448,'뒷방 한쪽에 짧게 쉬어 갈 침상이 놓여 있습니다.');shop.add(chest,816,432);shop.add(plant,888,448);shop.add(water_bucket,888,480)
shop.zone('display','공용 진열과 둘러보는 통로',(552,512,328,112));shop.zone('counter','기록 책상과 계산대',(616,456,128,64));shop.zone('back_storage','뒤쪽 수납',(544,400,224,80));shop.zone('back_rest','작은 휴식방',(800,400,96,96))
for key,x,y in [('counter',664,528),('west_display',560,568),('east_display',808,568),('back_storage',704,472),('back_rest',856,472)]:shop.point(key,x,y)
shop.blocked['display_body']={'x':592,'y':544,'expectedReason':'object'};finish(shop)

# WORKSHOP: stone fire/tool pad in the north-west, two actual manual stations,
# wood stock to east, and a quiet tea/reading corner beside the entrance.
work=Scene('oakvalley_workshop_interior','마을 작업장',33,24,24,18,'village_workshop',wall=timber)
work.add(window,624,393,solid=False,state='terrain-boundary');work.add(window_open,848,393,solid=False,state='terrain-boundary')
work.patch(stonefloor,34,25,9,8)
work.inspect(furnace,592,464,'벽돌 화로와 그 주변을 돌바닥으로 정리해 두었습니다.')
work.inspect(manual,688,464,'수공구들이 제자리에 걸린 작업대입니다.');work.inspect(anvil,824,464,'모루와 작업용 도구가 놓여 있습니다.')
work.add(barrel,880,432);work.add(chest,880,480)
work.inspect(manual,624,552,'조립과 손질에 쓰는 작업대입니다.');work.inspect(saw,840,552,'손톱과 나무 그루터기가 놓인 작은 목공 자리입니다.')
work.add(logs,840,600);work.add(basket,880,608)
work.inspect(reading,592,616,'작업을 멈추고 쉬는 자리에는 책과 잔이 놓여 있습니다.');work.add(chair,576,648);work.add(chair_small,608,648)
work.add(water_bucket,648,616);work.add(plant,552,640);work.add(bench,800,648)
work.zone('fire_tools','화로와 모루',(544,400,352,96));work.zone('manual_work','손작업과 목공',(584,512,288,64));work.zone('materials','목재와 재료 보관',(800,576,96,48));work.zone('rest','휴식과 기록',(552,592,128,64))
for key,x,y in [('furnace',592,496),('north_workbench',688,496),('anvil',824,496),('workbench',624,584),('sawing',808,568),('materials',808,624),('rest',640,640)]:work.point(key,x,y)
work.blocked['furnace_body']={'x':592,'y':452,'expectedReason':'object'};finish(work)

# INN: two small north sleeping rooms with separate door gaps; shared tables,
# hearth, service counter and a kitchen occupy one connected public room.
inn=Scene('oakvalley_inn_interior','오크밸리 여관',31,20,28,22,'village_inn')
for aid,x in [(window,552),(window,720),(window_open,856)]:inn.add(aid,x,329,solid=False,state='terrain-boundary')
inn.vwall(688,336,448);inn.vwall(736,336,448)
inn.hwall(512,688,448,gaps=[(592,640)]);inn.hwall(752,944,448,gaps=[(784,832)])
inn.inspect(bed,552,400,'잠시 묵어 갈 수 있도록 침구를 정리한 작은 방입니다.');inn.add(chest,648,384);inn.add(rug,584,432,solid=False);inn.add(reading,648,432)
inn.inspect(bed,856,400,'두 번째 작은 침실에도 침구와 보관함이 준비되어 있습니다.');inn.add(chest,792,384);inn.add(plant,912,384);inn.add(rug,856,432,solid=False)
inn.inspect(hearth,536,552,'돌로 만든 화덕 곁에 머물며 쉬는 공용 공간입니다.')
inn.inspect(dining,624,552,'손님들이 함께 쓰는 식탁입니다.');inn.add(chair,608,584);inn.add(chair_small,640,584)
inn.inspect(reading,800,568,'책과 잔을 놓아 둔 여관의 작은 기록 책상입니다.')
inn.inspect(sink,872,496,'공용 식사에 쓸 그릇을 정리하는 조리대입니다.');inn.add(cookpot,920,544);inn.add(pantry,872,552)
inn.add(bench,552,624);inn.add(plant,520,640);inn.add(chest,872,624);inn.add(water_bucket,920,624)
inn.zone('guest_room_west','작은 침실 하나',(512,336,176,112));inn.zone('guest_room_east','작은 침실 둘',(752,336,176,112));inn.zone('common_dining','공용 식사와 휴식',(512,472,176,176));inn.zone('service','기록과 서비스 자리',(768,528,128,64));inn.zone('kitchen','조리 공간',(824,464,112,104))
for key,x,y in [('west_guest_room',584,424),('east_guest_room',856,424),('west_room_desk',616,440),('common_table',672,568),('hearth',568,568),('service_counter',800,600),('kitchen',816,512)]:inn.point(key,x,y)
inn.blocked['guest_bed_body']={'x':552,'y':376,'expectedReason':'object'};finish(inn)

manifest={'taskId':'OAKVALLEY-V3-LIVING-INTERIORS','sceneCount':5,'bundles':{},'reports':{},'portalContract':{},'sourceReceipt':'oakvalley_v3_interiors/source-receipt.json','sourceValidation':'oakvalley_v3_interiors/source-pixel-validation.json',
 'characterReuse':CHARACTER_SOURCES,'officialEditorCompatible':False,'productionIntegration':False,'runtimeVerified':False,'userApproved':False,'commercialQualityApproved':False}
for s in SCENES:
 folder=OUT/s.rid;qa=json.loads((folder/'geometry-qa.json').read_text());manifest['bundles'][s.rid]=str((folder/'bundle.json').relative_to(ROOT))
 manifest['reports'][s.rid]={'bundleSha256':sha((folder/'bundle.json').read_bytes()),'roomSizeTiles':{'w':s.cols,'h':s.rows},'objectCount':len(s.objects),'furnitureCount':sum(o['state']!='terrain-boundary'for o in s.objects),'cameraBounds':s.camera,'allRoutesReachable':qa['allRoutesReachable'],'allBlockedChecksMatch':qa['allBlockedChecksMatch'],'allInspectsReachableAndSelectable':qa['allInspectsReachableAndSelectable']}
 manifest['portalContract'][s.rid]={'externalInstanceId':s.exterior,'externalPortalId':s.exterior+'_door','spawn':{'x':720,'y':616},'exit':{'id':s.rid+'_exit','x':720,'y':680,'radiusPx':26},'exitDoorInstanceId':s.rid+'_door','exitDoorFoot':{'x':720,'y':696},'exitPortalOffset':{'x':0,'y':-16},'targetRegionId':'oakvalley_village','targetPortalId':s.exterior+'_door','targetSpawnPendingFinalExternalDoor':True}
dump(OUT/'interior-manifest.json',manifest)
dump(OUT/'qa-waypoints.json',{s.rid:{'waypoints':s.points,'blockedPoints':s.blocked,'viewpoint':{'x':720,'y':528}}for s in SCENES})
print(json.dumps({'completedScenes':len(SCENES),'output':str(OUT),'actualRuntime':'pending','userApproval':False},ensure_ascii=False))
