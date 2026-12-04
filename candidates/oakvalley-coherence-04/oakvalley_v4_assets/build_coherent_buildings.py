"""Five private building assemblies from the owner's unchanged A04 sources.

Native A04 16px pixels are assembled without deformation or RGB changes, then
exported exactly 2x nearest for a 32px-file / 16px-logical contract. No new art
is claimed for repeated wall modules or the technical shadow attachments.
"""
from pathlib import Path
from collections import deque
from io import BytesIO
import hashlib, json, os, zipfile
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(os.environ.get('OAKVALLEY_V4_WORKSPACE', Path(__file__).resolve().parents[1])).resolve()
OUT = ROOT / 'oakvalley_v4_assets'
for name in ['png', 'native-private', 'previews']:
    (OUT/name).mkdir(parents=True, exist_ok=True)
ARCHIVES = {'A04': 'd704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b'}
P = 'Pixel Crawler - Free Pack/Environment/'
FILES = {'roofs': ('A04', P+'Structures/Buildings/Roofs.png'),
         'walls': ('A04', P+'Structures/Buildings/Walls.png'),
         'props': ('A04', P+'Structures/Buildings/Props.png'),
         'shadows': ('A04', P+'Structures/Buildings/Shadows.png'),
         'furnace': ('A04', P+'Structures/Stations/Furnace/Furnace.png'),
         'tools': ('A04', P+'Props/Static/Tools.png')}
sha = lambda data: hashlib.sha256(data).hexdigest()
archives = {sha(path.read_bytes()): path for path in sorted((ROOT/'project/local-only').glob('*.zip'))}
images, sources = {}, {}
for key, (pack, member) in FILES.items():
    archive = archives.get(ARCHIVES[pack])
    if archive is None:
        raise FileNotFoundError('Missing owner-provided original '+pack+' with SHA '+ARCHIVES[pack])
    with zipfile.ZipFile(archive) as z:
        data = z.read(member)
    images[key] = Image.open(BytesIO(data)).convert('RGBA')
    sources[key] = {'pack': pack, 'file': member, 'archiveSha256': ARCHIVES[pack],
                    'fileSha256': sha(data), 'nativeTilePx': 16 if pack=='A04' else 32,
                    'sourceSize': list(images[key].size)}

def component(key, seed):
    im = images[key]; seen = {seed}; q = deque([seed]); alpha = Image.new('L', im.size)
    assert im.getpixel(seed)[3], 'Component seed must select a real source pixel.'
    while q:
        x, y = q.popleft(); alpha.putpixel((x,y), im.getpixel((x,y))[3])
        for p in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
            if 0<=p[0]<im.width and 0<=p[1]<im.height and p not in seen and im.getpixel(p)[3]:
                seen.add(p); q.append(p)
    result = im.copy(); result.putalpha(alpha); return result

class Assembly:
    def __init__(self, size):
        self.im = Image.new('RGBA', size); self.parts = []
    def put(self, key, rect, xy, label, seed=None, downsample=1):
        x,y,w,h = rect; raw = images[key].crop((x,y,x+w,y+h))
        piece = (component(key,seed) if seed else images[key]).crop((x,y,x+w,y+h))
        assert downsample in (1,2) and (downsample==1 or key=='awning')
        if downsample==2:
            piece = piece.resize((w//2,h//2), Image.Resampling.NEAREST)
        assert xy[0]>=0 and xy[1]>=0 and xy[0]+piece.width<=self.im.width and xy[1]+piece.height<=self.im.height
        self.im.alpha_composite(piece, xy)
        self.parts.append({**sources[key], 'key':key, 'rect':{'x':x,'y':y,'w':w,'h':h},
            'destinationLogical':list(xy), 'label':label, 'sourceCropRgbaSha256':sha(raw.tobytes()),
            'logicalScale':1/downsample, 'alphaComponentSeed':list(seed) if seed else None,
            'rgbRecolored':False})

def walls(a, width, ground_y, brick=False):
    columns = width//32
    for row, y in enumerate([ground_y-48,ground_y]):
        for col in range(columns):
            sx = (480 if brick and row==1 else 384)+min(col,2)*32
            a.put('walls',(sx,192,32,48),(16+col*32,y),'shared_cream_timber_brick_base' if brick and row==1 else 'shared_cream_timber_wall')

def roof(a, kind, y=0):
    if kind=='shallow': a.put('roofs',(0,0,128,96),(0,y),'original_whole_brown_shallow_roof',(64,10))
    else: a.put('roofs',(16,80,96,96),(0,y),'original_whole_brown_steep_roof',(64,82))

def prop(a, rect, xy, label): a.put('props',rect,xy,label)

def ground_shadow(size, rectangles):
    a = Assembly(size)
    for x,y,nx,ny in rectangles:
        for gy in range(ny):
            for gx in range(nx):
                sx=80+(0 if gx==0 else 32 if gx==nx-1 else 16)
                sy=0 if gy==0 else 32 if gy==ny-1 else 16
                a.put('shadows',(sx,sy,16,16),(x+16*gx,y+16*gy),'original_ground_shadow_module')
    return a

items=[]; native={}; mapping=[]
def save(id, label, a, pivot, collision, door, instance=None, shadow_for=None, details=None):
    a.im.save(OUT/'native-private'/(id+'.png'))
    export = a.im.resize((a.im.width*2,a.im.height*2),Image.Resampling.NEAREST)
    dest=OUT/'png'/(id+'.png'); export.save(dest)
    item={'id':id,'version':2,'name':label,'file':'png/'+id+'.png',
      'source':{'pack':'A04+A02' if any(p['pack']=='A02' for p in a.parts) else 'A04',
                'file':id+'.png','url':'oakv4/structures/'+id+'.png','hash':sha(dest.read_bytes())},
      'originalSize':{'w':export.width,'h':export.height},'logicalSize':{'w':a.im.width,'h':a.im.height},
      'pixelScale':{'logicalTilePx':16,'exportedTilePx':32,'sourceNativeTilePx':16,'exportScale':2,
                    'resampling':'nearest_integer_2x_only','artPixelDensityChanged':False},
      'pivot':{'x':pivot[0],'y':pivot[1]},'supportedDirections':['S'],'allowFlipX':False,
      'directionalSprites':{'S':{'url':'oakv4/structures/'+id+'.png'}},
      'collisionByDirection':{'S':[{'offsetX':x,'offsetY':y,'w':w,'h':h} for x,y,w,h in collision]},
      'category':'architecture' if instance else 'decoration','layerGroup':'structures' if instance else 'ground',
      'renderPass':'ySort' if instance else 'ground','height':pivot[1] if instance else 0,
      'elevationPolicy':{'blocksMovement':bool(collision),'minElevation':0,'maxElevation':3},
      'functionType':'building' if instance else 'decor','state':'static_candidate',
      'implementationStatus':'candidate_existing_portal_binding' if instance else 'decor_only',
      'approvalStatus':'unverified','licenseStatus':'local_allowed','distribution':'private_only',
      'newOriginalArtCount':0,'sourceParts':a.parts,'nativeRgbaSha256':sha(a.im.tobytes()),
      'nativePngSha256':sha((OUT/'native-private'/(id+'.png')).read_bytes()),'sha256':sha(dest.read_bytes()),
      'notes':'Source material selection and structural assembly; no paint, LUT recolor, deformation, new characters or source overwrites.'}
    if instance:
        dx,dy=door[0]-pivot[0],door[1]-pivot[1]
        item.update({'door':{'x':door[0],'y':door[1]},'anchorsByDirection':{'S':{'door':{'x':dx,'y':dy},'interact':{'x':dx,'y':dy+8}}},
                     'connectionRules':{'entrance':'South wooden door; preserve two clear cells beyond the door.','existingScene':'Rebind parent candidate portal by instance ID; this PNG alone does not create or approve an interior.'}})
        mapping.append({'instanceId':instance,'assetId':id,'shadowAssetId':id.replace('_a04','_shadow_a04'),
                        'doorOffset':{'x':dx,'y':dy},'safeReturnOffset':{'x':dx,'y':dy+24}})
    else:
        item.update({'technicalOnly':True,'shadowForAssetId':shadow_for,
                     'connectionRules':{'attachmentOffset':{'x':0,'y':0},'rendering':'Ground pass using the same world pivot as its parent.'}})
    if details: item.update(details)
    items.append(item); native[id]=a.im; return item

# Two-storey inn; same original 128px roof, cream upper floor, brick-ground course.
a=Assembly((128,194)); prop(a,(0,72,24,56),(88,0),'stone_chimney')
walls(a,96,144,brick=True)
for x in [16,48,80]: a.put('walls',(384+(x-16),192,32,48),(x,48),'upper_wall_behind_unstretched_roof')
roof(a,'shallow',8)
for rect,xy,label in [((32,96,32,32),(24,104),'upper_open_window'),((64,96,32,32),(72,104),'upper_closed_shutters'),
 ((96,96,32,32),(24,152),'ground_diamond_lattice_window'),((96,16,32,48),(72,144),'actual_wooden_entry')]:prop(a,rect,xy,label)
save('ov4_inn_a04','마을 여관 · 공통 목재와 회벽',a,(64,190),[(-48,-54,96,54)],(88,190),'village_inn',details={'bakedProps':['chimney'],'roofForm':'shallow_original','storyCount':2})

# Modest merchant front: original opening timber shutters, no glass or striped canopy.
a=Assembly((128,146));walls(a,96,96);roof(a,'shallow',8)
prop(a,(144,128,32,32),(24,104),'original_open_timber_merchant_hatch')
prop(a,(96,16,32,48),(80,96),'actual_wooden_entry')
save('ov4_shop_a04','마을 상점 · 열어둔 목제 판매창',a,(64,142),[(-48,-54,96,54)],(96,142),'village_shop',details={'bakedProps':['timber_merchant_hatch'],'roofForm':'shallow_original','storyCount':1,'removedStyleConflicts':['teal_roof','greenhouse_glass_front','blue_square_window','striped_cloth_canopy']})

# Workshop uses the residential masonry family, identified by actual tools/forge.
a=Assembly((160,146));walls(a,64,88,brick=True);roof(a,'steep')
prop(a,(96,16,32,48),(16,88),'actual_wooden_entry')
prop(a,(96,96,32,32),(48,96),'original_workshop_diamond_lattice')
a.put('tools',(0,64,16,16),(40,64),'original_hammer_as_gable_workshop_marker')
a.put('furnace',(48,256,48,64),(104,72),'original_unlit_brick_furnace')
save('ov4_workshop_a04','마을 공방 · 회벽과 벽돌 화로',a,(48,134),[(-32,-46,64,46),(56,-26,40,28)],(32,134),'village_workshop',details={'bakedProps':['hammer','unlit_furnace'],'roofForm':'steep_original','storyCount':1,'removedStyleConflicts':['dungeon_slate_wall'],'productionFunction':'not_implemented_by_sprite'})

# Wider cottage retains a chimney and a planted window at a different door bay.
a=Assembly((128,146));prop(a,(0,72,24,56),(88,0),'stone_chimney');walls(a,96,96);roof(a,'shallow',8)
prop(a,(96,16,32,48),(64,96),'actual_wooden_entry')
prop(a,(32,96,32,32),(24,104),'framed_cottage_window')
prop(a,(48,152,32,16),(24,118),'original_window_foliage')
prop(a,(16,156,32,14),(24,126),'original_window_box')
save('ov4_home_west_a04','밭가 주택 · 굴뚝과 창가 화분',a,(64,142),[(-48,-54,96,54)],(80,142),'village_home_west',details={'bakedProps':['chimney','window_planter'],'roofForm':'shallow_original','storyCount':1})

# Narrow cottage uses the complete steep roof and another original window bay.
a=Assembly((96,138));walls(a,64,88);roof(a,'steep')
prop(a,(64,96,32,32),(16,96),'original_closed_timber_home_shutters')
prop(a,(96,16,32,48),(48,88),'actual_wooden_entry')
save('ov4_home_south_a04','골목 주택 · 가파른 목재 지붕',a,(48,134),[(-32,-46,64,46)],(64,134),'village_home_south',details={'bakedProps':[],'roofForm':'steep_original','storyCount':1})

buildings=list(items)
for building in buildings:
    w,h=building['logicalSize'].values();p=building['pivot'];rows=[(24,p['y']-38,(96 if w==128 else 64)//16,3)]
    if building['id']=='ov4_workshop_a04':rows.append((112,112,3,2))
    sh=ground_shadow((w+16,h+16),rows)
    save(building['id'].replace('_a04','_shadow_a04'),'원본 접지 그림자',sh,(p['x'],p['y']),[],None,shadow_for=building['id'])

# Honest same-scale review: five roles, two original roof silhouettes and one wall family.
sheet=Image.new('RGBA',(1440,590),'#7c8d62');d=ImageDraw.Draw(sheet)
fontpath='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
font=ImageFont.truetype(fontpath,18,index=1)
positions=[(24,50),(310,162),(592,178),(926,162),(1210,178)]
for building,xy in zip(buildings,positions):
    id=building['id'];sh=native[id.replace('_a04','_shadow_a04')].resize(tuple(v*2 for v in native[id.replace('_a04','_shadow_a04')].size),Image.Resampling.NEAREST)
    im=native[id].resize(tuple(v*2 for v in native[id].size),Image.Resampling.NEAREST)
    sheet.alpha_composite(sh,xy);sheet.alpha_composite(im,xy)
    short=building['name'].split(' · ')[0];d.text((xy[0],475),short,font=font,fill='#f8ecd4')
    d.text((xy[0],507),id,font=ImageFont.load_default(),fill='#f8ecd4')
d.text((24,18),'A04 목제 덧문·격자창 건축 후보 / 실제 논리 크기의 2배 표시 / 원본 RGB 보존',font=font,fill='#f9efd9')
d.text((24,548),'재료 선택과 구조 조립 5개 · 신규 원화 0 · 사용자 시각 승인 및 맵 내 기능 검수 전',font=font,fill='#f8ecd4')
sheet.convert('RGB').save(OUT/'previews/coherent-buildings-contact.png')
(OUT/'asset-registry.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf8')
(OUT/'building-instance-map.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2),encoding='utf8')
receipt={'task':'WORLD-OAKVALLEY-COHERENCE-04','sources':sources,'originalArchivesModified':False,
 'candidateRgbChanged':False,'medievalMaterialPass':{'version':2,'blueSquareWindowsRemoved':True,'stripedCanopyRemoved':True,'originalTimberHatchAndDiamondLatticeSelected':True},'composedBuildingCount':5,'technicalShadowCount':5,'newOriginalArtCount':0,
 'nativeAssemblyTilePx':16,'exportedTilePx':32,'logicalTilePx':16,'exactIntegerNearestExport':True,
 'visualReview':'pending','runtimeReview':'unverified','userApproval':'unverified','publicImageUploadAllowed':False}
(OUT/'source-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'buildings':len(buildings),'shadows':len(items)-len(buildings),'rgbChanged':False,'output':str(OUT)},ensure_ascii=False))
