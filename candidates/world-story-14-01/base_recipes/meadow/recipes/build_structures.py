"""Reproduce private Sunlit Meadow structures from the user's verified originals.

No source sheet is resized, repainted or generated. A04 stays at native16;
A02 PNGs stay at native32 and declare the mandated 1:2 logical scale.
"""
from pathlib import Path
from collections import deque
import hashlib
import json
import os
import zipfile
from PIL import Image, ImageDraw

ROOT = Path(os.environ.get('GUILD_MEADOW_WORKSPACE', Path(__file__).resolve().parents[1])).resolve()
OUT = ROOT / 'meadow_candidate' / 'structure-assets'
OUT.mkdir(parents=True, exist_ok=True)
WORK = ROOT / 'meadow_assets'
PACKS = {'A02': '844756ba8c456caa4d3fe3e4431768771021b053ad21424720d723323c570b59',
         'A04': 'd704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b'}
BUILDING = 'Pixel Crawler - Free Pack/Environment/Structures/Buildings/'
STATIC = 'Pixel Crawler - Free Pack/Environment/Props/Static/'
FILES = {'roof': ('A04', BUILDING+'Roofs.png'), 'wall': ('A04', BUILDING+'Walls.png'),
         'props': ('A04', BUILDING+'Props.png'), 'farm': ('A04', STATIC+'Farm.png'),
         'shadow': ('A04', BUILDING+'Shadows.png'), 'village': ('A02', 'Textures/TX Village Props.png')}

def digest(data):
    return hashlib.sha256(data).hexdigest()

archive_index = {}
for path in sorted((ROOT / 'project' / 'local-only').glob('*.zip')):
    archive_index[digest(path.read_bytes())] = path
images = {}; sources = {}
for key, (pack, member) in FILES.items():
    archive = archive_index.get(PACKS[pack])
    if archive is None:
        raise FileNotFoundError(f'{pack} verified original archive unavailable; required SHA256 {PACKS[pack]}')
    with zipfile.ZipFile(archive) as bundle:
        data = bundle.read(member)
    import io
    images[key] = Image.open(io.BytesIO(data)).convert('RGBA')
    sources[key] = {'pack': pack, 'file': member, 'archiveSha256': PACKS[pack], 'fileSha256': digest(data)}

def component(im, seed):
    seen={seed}; q=deque([seed]); mask=Image.new('L', im.size)
    while q:
        x,y=q.popleft();mask.putpixel((x,y), im.getpixel((x,y))[3])
        for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if 0<=p[0]<im.width and 0<=p[1]<im.height and p not in seen and im.getpixel(p)[3]:
                seen.add(p);q.append(p)
    out=im.copy();out.putalpha(mask);return out

items=[]
def save(id, name, im, pivot, collisions, parts, function='decor', scale=1, height=16, extra=None):
    file=id+'.png';im.save(OUT/file)
    item={'id':id,'name':name,'file':file,'version':1,'logicalSize':{'w':im.width/scale,'h':im.height/scale},
          'originalSize':{'w':im.width,'h':im.height},'pixelScale':{'nativeTilePx':16*scale,'logicalTilePx':16},
          'pivot':{'x':pivot[0]/scale,'y':pivot[1]/scale},
          'collisionByDirection':{'S':[{'offsetX':c[0]/scale,'offsetY':c[1]/scale,'w':c[2]/scale,'h':c[3]/scale} for c in collisions]},
          'supportedDirections':['S'],'allowFlipX':False,'renderPass':'ySort','height':height,
          'functionType':function,'category':'buildings' if function=='building' else 'props','layerGroup':'structures',
          'elevationPolicy':{'blocksMovement':bool(collisions)},'state':'static_candidate','status':'candidate',
          'licenseStatus':'local_allowed','approvalStatus':'unverified','implementationStatus':'pending',
          'distribution':'private_only','sourceParts':parts,'sha256':digest((OUT/file).read_bytes()),
          'note':'Original supplied sprite pixels only. Runtime/editor visual and functional approval remain separate.'}
    if extra:item.update(extra)
    items.append(item);return item

def part(key, box, destination, label, isolation=None):
    raw=images[key].crop(box)
    result={**sources[key],'rect':{'x':box[0],'y':box[1],'w':box[2]-box[0],'h':box[3]-box[1]},
            'destination':list(destination),'label':label,'unmaskedCropSha256':digest(raw.tobytes())}
    if isolation:result['alphaIsolation']={'method':'4_neighbor_original_alpha_component','seed':list(isolation)}
    return result

def build_house():
    im=Image.new('RGBA',(128,138));parts=[]
    def put(key, box, xy, label, isolate=None):
        src=component(images[key],isolate) if isolate else images[key]
        im.alpha_composite(src.crop(box),xy);parts.append(part(key,box,xy,label,isolate))
    # A narrow cottage uses the unextended original shallow roof, a chimney,
    # one side window and an offset front door; no old guild hall sprite reused.
    put('props',(0,72,24,128),(88,0),'stone_chimney')
    for y in (40,88):
        for x in (16,48,80):put('wall',(384,192,416,240),(x,y),'cream_half_timber_wall')
    put('roof',(0,0,128,96),(0,8),'single_cottage_roof',(64,10))
    put('props',(96,16,128,64),(64,88),'cottage_closed_door')
    put('props',(32,96,64,128),(24,96),'cottage_window')
    put('props',(48,152,80,168),(24,110),'window_planter_original_foliage')
    put('props',(16,156,48,170),(24,118),'window_planter_original_wooden_box')
    save('meadow_farmhouse_a04','언덕 농가',im,(64,134),[(-48,-57,96,57)],parts,'building',height=100,
         extra={'door':{'x':80,'y':134},'interiorStatus':'not_implemented','connectionRules':{'entrance':'south doorstep; reserve two walkable cells'}})

def build_barn():
    im=Image.new('RGBA',(96,130));parts=[]
    def put(key, box, xy, label, isolate=None):
        src=component(images[key],isolate) if isolate else images[key]
        im.alpha_composite(src.crop(box),xy);parts.append(part(key,box,xy,label,isolate))
    for y in (32,80):
        for x in (16,48):put('wall',(192,192,224,240),(x,y),'barn_vertical_plank_wall')
    put('roof',(16,80,112,176),(0,0),'steep_barn_roof',(64,82))
    # Real separate door modules, without mirroring the asymmetric lighting.
    put('props',(96,16,128,64),(16,80),'barn_door_left')
    put('props',(96,16,128,64),(48,80),'barn_door_right')
    put('props',(96,96,128,128),(32,52),'barn_vent_lattice')
    save('meadow_barn_a04','작은 목조 축사',im,(48,126),[(-32,-48,64,48)],parts,'building',height=98,
         extra={'door':{'x':48,'y':126},'interiorStatus':'not_implemented','connectionRules':{'entrance':'south; actual livestock sprites unavailable in approved active packs'}})

def crop(id,name,key,box,pivot,collisions,scale=1,height=16,extra=None):
    im=images[key].crop(box)
    return save(id,name,im,pivot,collisions,[part(key,box,(0,0),'original_independent_sprite')],scale=scale,height=height,extra=extra)

build_house();build_barn()
crop('meadow_fence_horizontal_a04','나무 울타리 가로','props',(22,176,58,192),(18,15),[(-18,-5,36,5)],height=16,
     extra={'connectionRules':{'repeatStride':{'x':36,'y':0},'gate':'reserve an open gap; no fabricated gate animation'}})
crop('meadow_fence_vertical_a04','나무 울타리 세로','props',(6,192,26,240),(10,46),[(-10,-46,20,46)],height=16,
     extra={'connectionRules':{'repeatStride':{'x':0,'y':32},'orientation':'native original vertical fence; no rotated sprite'}})
crop('meadow_scarecrow_a04','밭의 허수아비','farm',(240,32,272,80),(16,46),[(-3,-5,6,5)],height=42)
crop('meadow_carrot_a04','자라는 당근 포기','farm',(48,16,64,32),(8,13),[],height=8,
     extra={'state':'growing_decor_only','growthStage':'young_original','connectionRules':{'placement':'single existing farm plot only; no new harvest rewards'}})
crop('meadow_beet_a04','자라는 비트 포기','farm',(48,48,64,64),(8,13),[],height=8,
     extra={'state':'growing_decor_only','growthStage':'young_original','connectionRules':{'placement':'single existing farm plot only'}})
crop('meadow_cabbage_a04','자라는 양배추 포기','farm',(64,80,80,96),(8,13),[],height=8,
     extra={'state':'growing_decor_only','growthStage':'middle_original','connectionRules':{'placement':'single existing farm plot only'}})
crop('meadow_roofed_well_a02','농가 돌 우물','village',(40,160,120,256),(40,92),[(-28,-22,56,22)],scale=2,height=44)
crop('meadow_logs_a02','농가 장작 더미','village',(160,336,264,388),(52,48),[(-47,-27,94,27)],scale=2,height=22)
crop('meadow_hay_bale_a02','축사 건초 꾸러미','village',(280,256,328,288),(24,30),[(-22,-14,44,14)],scale=2,height=14)
crop('meadow_hay_stack_a02','축사 건초 더미','village',(192,256,256,288),(32,30),[(-30,-12,60,12)],scale=2,height=14)
crop('meadow_bucket_a02','농가 물동이','village',(128,224,160,256),(16,30),[(-10,-10,20,10)],scale=2,height=14)
crop('meadow_cart_a02','농가 손수레','village',(32,300,128,352),(48,44),[(-43,-20,86,20)],scale=2,height=24)

for id,owner,w,h,pivot,grid,start in [
    ('meadow_farmhouse_shadow_a04','meadow_farmhouse_a04',144,146,(64,134),(6,4),(24,80)),
    ('meadow_barn_shadow_a04','meadow_barn_a04',112,138,(48,126),(4,3),(24,88))]:
    im=Image.new('RGBA',(w,h));parts=[]
    for gy in range(grid[1]):
        for gx in range(grid[0]):
            sx=80+(0 if gx==0 else 32 if gx==grid[0]-1 else 16)
            sy=0 if gy==0 else 32 if gy==grid[1]-1 else 16
            box=(sx,sy,sx+16,sy+16);xy=(start[0]+gx*16,start[1]+gy*16)
            im.alpha_composite(images['shadow'].crop(box),xy);parts.append(part('shadow',box,xy,'original_ground_shadow_module'))
    save(id,'건물 바닥 그림자',im,pivot,[],parts,height=0,
         extra={'renderPass':'ground','layerGroup':'ground','shadowForAssetId':owner,'category':'decoration','connectionRules':{'placement':'share owning building pivot; keep shadow below all sprites'}})

(OUT/'structure-assets.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf-8')
manifest={'version':1,'mapId':'sunlit_meadow','sources':sources,'approvalStatus':'unverified',
          'unavailable':['approved active original packs contain no sheep/chicken/duck sprites','no original red roof in A04; brown timber roof used','farmhouse/barn interiors not included'],
          'assets':[x['id'] for x in items]}
(OUT/'source-receipt.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')

sheet=Image.new('RGBA',(640,320),'#7b934f');d=ImageDraw.Draw(sheet)
positions=[(20,20),(180,20),(300,20),(370,20),(430,20),(490,20),(530,20),(570,20),(300,100),(360,120),(430,120),(480,120),(540,120),(300,180)]
for item,xy in zip(items[:14],positions):
    im=Image.open(OUT/item['file']).convert('RGBA');s=item['logicalSize'];im=im.resize((int(s['w']),int(s['h'])),Image.Resampling.NEAREST)
    sheet.alpha_composite(im,xy);d.text((xy[0],xy[1]+im.height+4),item['id'].replace('meadow_','').replace('_a04','').replace('_a02',''),fill='white')
sheet.resize((1280,640),Image.Resampling.NEAREST).save(WORK/'structures-contact-sheet.png')
print(f'Created {len(items)} original-source candidate PNGs. User approval unverified.')
