"""Seven distinct world facilities composed only from supplied original PNGs.

WORLD_STORY_WORKSPACE defaults to the current working directory. Source ZIPs
are located by SHA, never by a translated filename. No original is changed.
"""
from pathlib import Path
from collections import deque
from io import BytesIO
import os,json,hashlib,zipfile
from PIL import Image,ImageDraw

ROOT=Path(os.environ.get('WORLD_STORY_WORKSPACE',Path.cwd())).resolve()
OUT=ROOT/'world_candidate/structure-assets';OUT.mkdir(parents=True,exist_ok=True)
WORK=ROOT/'world_assets';WORK.mkdir(parents=True,exist_ok=True)
ARCHIVES={'A01':'1307ddf193b5d6b1f0ff93c78dce2d793b4fa471d805eaa2164d072ce449afde',
 'A02':'844756ba8c456caa4d3fe3e4431768771021b053ad21424720d723323c570b59',
 'A03':'d9c829c02df3096bdc876e9865d5e95f79593c25b642de47aa869dcf844c5a5f',
 'A04':'d704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b'}
P='Pixel Crawler - Free Pack/Environment/'
FILES={'roofs':('A04',P+'Structures/Buildings/Roofs.png'),
 'walls':('A04',P+'Structures/Buildings/Walls.png'),
 'props':('A04',P+'Structures/Buildings/Props.png'),
 'shadows':('A04',P+'Structures/Buildings/Shadows.png'),
 'dungeon':('A04',P+'Tilesets/Dungeon_Tiles.png'),
 'mine':('A04',P+'Tilesets/Wall_Variations.png'),
 'furnace':('A04',P+'Structures/Stations/Furnace/Furnace.png'),
 'village':('A02','Textures/TX Village Props.png'),
 'cainos_struct':('A01','Texture/TX Struct.png'),
 'cainos_props':('A01','Texture/TX Props.png')}
def sha(data):return hashlib.sha256(data).hexdigest()
archive_index={sha(p.read_bytes()):p for p in (ROOT/'project/local-only').glob('*.zip')}
images={};sources={}
for key,(pack,member) in FILES.items():
 archive=archive_index.get(ARCHIVES[pack])
 if archive is None:raise FileNotFoundError(f'Missing verified original {pack}: {ARCHIVES[pack]}')
 with zipfile.ZipFile(archive) as bundle:data=bundle.read(member)
 images[key]=Image.open(BytesIO(data)).convert('RGBA')
 sources[key]={'pack':pack,'file':member,'archiveSha256':ARCHIVES[pack],'fileSha256':sha(data),'nativeTilePx':16 if pack=='A04' else 32,'logicalTilePx':16}

def isolate(im,seed):
 seen={seed};q=deque([seed]);mask=Image.new('L',im.size)
 while q:
  x,y=q.popleft();mask.putpixel((x,y),im.getpixel((x,y))[3])
  for p in [(x+1,y),(x-1,y),(x,y+1),(x,y-1)]:
   if 0<=p[0]<im.width and 0<=p[1]<im.height and p not in seen and im.getpixel(p)[3]:seen.add(p);q.append(p)
 out=im.copy();out.putalpha(mask);return out

class Assembly:
 def __init__(self,size,scale=1):self.im=Image.new('RGBA',size);self.parts=[];self.scale=scale
 def put(self,key,rect,xy,label,component=None,normalize=False):
  x,y,w,h=rect;raw=images[key].crop((x,y,x+w,y+h));source=isolate(images[key],component) if component else images[key]
  piece=source.crop((x,y,x+w,y+h));factor=1
  if normalize:
   factor=self.scale/(sources[key]['nativeTilePx']/16)
   piece=piece.resize((round(w*factor),round(h*factor)),Image.Resampling.NEAREST)
  self.im.alpha_composite(piece,xy)
  part={**sources[key],'rect':{'x':x,'y':y,'w':w,'h':h},'destination':list(xy),'label':label,'cropPixelSha256':sha(raw.tobytes()),'compositionScale':factor}
  if component:part['alphaIsolation']={'method':'original_4_neighbor_alpha_component','seed':list(component),'rgbChanged':False}
  self.parts.append(part)

items=[]
def save(id,name,a,pivot,collision,door,regions,height,extra=None):
 file=id+'.png';a.im.save(OUT/file);s=a.scale
 item={'id':id,'name':name,'file':file,'version':1,'originalSize':{'w':a.im.width,'h':a.im.height},
  'logicalSize':{'w':a.im.width/s,'h':a.im.height/s},'pixelScale':{'nativeTilePx':16*s,'logicalTilePx':16},
  'pivot':{'x':pivot[0]/s,'y':pivot[1]/s},'collisionByDirection':{'S':[{'offsetX':x/s,'offsetY':y/s,'w':w/s,'h':h/s} for x,y,w,h in collision]},
  'supportedDirections':['S'],'allowFlipX':False,'renderPass':'ySort','height':height,'functionType':'building',
  'category':'buildings','layerGroup':'structures','elevationPolicy':{'blocksMovement':bool(collision)},
  'state':'static_candidate','status':'candidate','licenseStatus':'local_allowed','approvalStatus':'unverified',
  'implementationStatus':'pending_existing_game_binding','distribution':'private_only','sourceParts':a.parts,
  'sha256':sha((OUT/file).read_bytes()),'suggestedRegions':regions,'interiorStatus':'not_created',
  'note':'Original source pixels only. Candidate facility roles do not fix shop counts, introduce new lore, or approve a new quest.'}
 if door:
  item['door']={'x':door[0]/s,'y':door[1]/s}
  item['actionAnchors']=[{'id':'existing_game_interaction','offsetX':(door[0]-pivot[0])/s,'offsetY':(door[1]-pivot[1])/s+12,'purpose':'bind existing region action or quest only','requiresGameBinding':True}]
 if extra:item.update(extra)
 items.append(item)

# 1. Tall, two-storey brown-roof inn: original half-timber modules, two floors
# of differing original windows, an original wooden door, no painted sign text.
a=Assembly((128,194))
a.put('props',(0,72,24,56),(88,0),'original_chimney')
for y in [48,96,144]:
 for x in [16,48,80]:a.put('walls',(384,192,32,48),(x,y),'cream_half_timber_wall')
a.put('roofs',(0,0,128,96),(0,8),'single_original_shallow_roof',(64,10))
for rect,xy,label in [((32,96,32,32),(24,104),'upper_east_window'),((64,96,32,32),(72,104),'upper_shutters'),((128,96,32,32),(24,152),'ground_window'),((96,16,32,48),(72,144),'entry_door'),((48,152,32,16),(24,168),'original_window_foliage'),((16,156,32,14),(24,176),'original_window_box')]:a.put('props',rect,xy,label)
save('world_village_inn_a04','두 층 목조 여관 후보',a,(64,190),[(-48,-57,96,57)],(88,190),['oakvalley_village'],172)

# 2. One-storey shop: native teal roof, glass storefront and source cloth awning.
a=Assembly((128,138))
for y in [40,88]:
 for x in [16,48,80]:a.put('walls',(384,192,32,48),(x,y),'shop_timber_frame')
for x in [16,48]:a.put('walls',(192,624,32,48),(x,88),'original_glass_shopfront')
a.put('roofs',(128,0,128,96),(0,0),'original_teal_roof_not_recolored',(191,10))
a.put('props',(96,16,32,48),(80,88),'shop_entry')
a.put('village',(384,320,96,32),(24,88),'original_cloth_awning_native32_to_logical16',normalize=True)
save('world_village_shop_a04','유리창과 차양의 소형 점포 후보',a,(64,134),[(-48,-50,96,50)],(96,134),['oakvalley_village'],118,
 extra={'note':'Shop type and count remain candidates. Original teal roof and original Cainos cloth awning; no recoloring. Only required native32 to logical16 normalization applied to the awning.'})

# 3. Compact stone workshop with an original unlit stone forge. The attached
# forge makes this silhouette functional and distinct from the farm buildings.
a=Assembly((152,138))
for y in range(48,128,16):
 for x in range(16,80,16):a.put('dungeon',(16,16,16,16),(x,y),'original_blue_slate_masonry')
a.put('roofs',(16,80,96,96),(0,0),'original_steep_timber_roof',(64,82))
a.put('props',(96,16,32,48),(32,80),'workshop_door')
a.put('furnace',(48,256,48,64),(96,64),'original_unlit_brick_furnace')
save('world_stone_workshop_a04','석조 작업장과 식은 벽돌 용광로',a,(64,126),[(-48,-48,64,48),(32,-30,48,30)],(48,126),['dwarf_ruin_village','oakvalley_village'],116,
 extra={'state':'unlit_original_candidate','functionStatus':'smithing_and_restoration_not_implemented','connectionRules':{'forge':'Original stationary furnace; no claim of an active production system.'}})

# 4. The supplied sheet already contains a complete timber-supported mine mouth.
a=Assembly((80,80));a.put('mine',(176,240,80,80),(0,0),'original_complete_grey_mine_entrance')
save('world_mine_entrance_a04','원본 목재 지지 갱도 입구',a,(40,78),[(-40,-78,24,78),(16,-78,24,78),(-16,-78,32,32)],(40,76),['mine_entrance','dwarf_ruin_village'],76,
 extra={'connectionRules':{'backdrop':'Place within A04 slate-grey cliff, not as a freestanding rectangle in flat grass. Original grass foot remains.', 'opening':'Safe navigation x24..56,y32..76; the original timber frame is excluded from walkable width.','unlock':'Use existing game mine unlock flag; this PNG itself represents the original open mouth.'},'unsupportedStates':['bespoke sealed mine barrier artwork','50-floor mine production']})

# 5. Real Cainos ruined columns and an original stone arch, at native32 scale.
a=Assembly((144,80),2)
a.put('cainos_props',(352,172,32,80),(0,0),'original_complete_stone_column')
a.put('cainos_props',(416,192,32,64),(112,16),'original_broken_stone_column')
a.put('cainos_struct',(408,24,80,72),(32,8),'original_stone_arch')
save('world_ruined_stone_gateway_a01','고대 석문과 무너진 기둥',a,(72,78),[(-72,-78,56,78),(16,-78,56,78),(-40,-70,80,20)],(72,76),['outer_forest','deep_forest','ancient_battlefield'],38,
 extra={'connectionRules':{'passage':'Keep the central 16 logical px corridor clear; use a wider route beside the ruin if character collision cannot fit.','lore':'No Lilith emblem or seal mark is added to outer forest.'}})

# 6. Direct reuse of the actual round inscribed stone platform. The chosen crop
# includes the entire component (bbox353,269,447,341), including the upper slab.
a=Assembly((96,80),2);a.put('cainos_props',(352,264,96,80),(0,0),'original_round_inscribed_stone_platform')
save('world_ancient_seal_platform_a01','오래된 원형 석제 봉인 기반',a,(48,74),[(-44,-56,88,56)],(48,74),['broken_lilith_altar'],12,
 extra={'state':'original_stone_platform_candidate','functionType':'decor','category':'props','unsupportedStates':['Lilith-specific seal emblem','release animation','Golem character production'],'note':'The original round inscribed platform is reused directly. It is a visual candidate for the existing seal location; no new symbol or release-state image is invented.'})

# 7. A narrow old masonry tower, assembled from original dungeon wall, cap,
# window and arched-door modules. No fictional emblem or painted geometry.
a=Assembly((96,242))
for y in range(32,240,16):
 for x in range(16,80,16):
  rect=(0,16,16,16) if x==16 else (48,16,16,16) if x==64 else (16,16,16,16)
  a.put('dungeon',rect,(x,y),'tower_original_masonry_module')
a.put('roofs',(144,80,96,96),(0,0),'original_steep_teal_tower_roof',(191,82))
for y in [112,152]:a.put('dungeon',(16,96,16,16),(40,y),'original_barred_arch_window')
a.put('dungeon',(0,112,32,48),(32,192),'original_tower_arched_wooden_door')
save('world_lich_tower_a04','가파른 지붕의 낡은 석조 마탑 후보',a,(48,238),[(-32,-64,64,64)],(48,238),['lich_tower'],224,
 extra={'state':'old_original_masonry_candidate','unsupportedStates':['custom magical barrier artwork','new interior furniture','Mordred animation or replacement'],'connectionRules':{'entry':'Reserve the original staircase asset separately in ground pass if an elevated approach is needed; do not bake stairs into ySort tower and hide the walking actor.'}})

core_items=list(items)
# These four original-shadow helpers are technical attachments, not four more
# claimed world facilities. Keep their metadata separate from the seven assets.
for parent,size,pivot,rectangles in [
 ('world_village_inn_a04',(128,202),(64,190),[(24,152,6,3)]),
 ('world_village_shop_a04',(128,146),(64,134),[(24,96,6,3)]),
 ('world_stone_workshop_a04',(152,146),(64,126),[(24,104,4,2),(104,104,3,2)]),
 ('world_lich_tower_a04',(96,250),(48,238),[(24,200,4,3)])]:
 a=Assembly(size)
 for dx,dy,nx,ny in rectangles:
  for gy in range(ny):
   for gx in range(nx):
    sx=80+(0 if gx==0 else 32 if gx==nx-1 else 16);sy=0 if gy==0 else 32 if gy==ny-1 else 16
    a.put('shadows',(sx,sy,16,16),(dx+gx*16,dy+gy*16),'original_124_alpha_ground_shadow_module')
 save(parent.replace('_a04','_shadow_a04'),'구조물 원본 바닥 그림자',a,pivot,[],None,[],0,
  extra={'technicalOnly':True,'shadowForAssetId':parent,'renderPass':'ground','layerGroup':'ground','category':'decoration','functionType':'decor','connectionRules':{'attachmentOffset':{'x':0,'y':0},'rendering':'Ground pass before actors and buildings; same world pivot as owner.'}})
shadow_items=[it for it in items if it.get('technicalOnly')]
(OUT/'structure-assets.json').write_text(json.dumps(core_items,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'ground-shadow-assets.json').write_text(json.dumps(shadow_items,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'source-receipt.json').write_text(json.dumps({'version':1,'sources':sources,'assetCount':len(core_items),'technicalShadowCount':len(shadow_items),'sourceOnly':True,'userApproval':'unverified','supportedRegionsRead':14,'reusedWithoutDuplication':['existing guild hall','existing meadow farmhouse','existing meadow barn'],'notCreated':['windmill','new sheep/cow/pig/chicken/duck art','Lilith-specific seal state art','new Golem/monster/character art','redrawn magical symbols','50 mine floors','new tower interior furniture']},ensure_ascii=False,indent=2),encoding='utf-8')
sheet=Image.new('RGBA',(800,500),'#758957');d=ImageDraw.Draw(sheet)
positions=[(20,20),(180,70),(340,60),(540,100),(20,300),(220,300),(660,24)]
shadow_by_parent={it['shadowForAssetId']:it for it in shadow_items}
for it,xy in zip(core_items,positions):
 if it['id'] in shadow_by_parent:
  shadow=shadow_by_parent[it['id']];sheet.alpha_composite(Image.open(OUT/shadow['file']).convert('RGBA'),xy)
 im=Image.open(OUT/it['file']).convert('RGBA');z=it['logicalSize'];im=im.resize((int(z['w']),int(z['h'])),Image.Resampling.NEAREST);sheet.alpha_composite(im,xy)
 d.text((xy[0],xy[1]+im.height+6),it['id'].replace('world_','').replace('_a01','').replace('_a04',''),fill='white')
sheet.resize((1600,1000),Image.Resampling.NEAREST).save(WORK/'world-structures-contact-sheet.png')
validation=[]
for it in items:
 im=Image.open(OUT/it['file']);s=it['pixelScale']['nativeTilePx']/16
 assert im.width==it['logicalSize']['w']*s and im.height==it['logicalSize']['h']*s
 assert sha((OUT/it['file']).read_bytes())==it['sha256']
 assert all(p['pack'] in ARCHIVES for p in it['sourceParts'])
 validation.append({'id':it['id'],'sourceParts':len(it['sourceParts']),'scaleAndHashVerified':True,'visualReview':'pending','runtimeReview':'unverified','userApproval':'unverified'})
(WORK/'structure-validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding='utf-8')
print('Produced',len(core_items),'distinct original-source world facilities and',len(shadow_items),'technical ground-shadow attachments.')
