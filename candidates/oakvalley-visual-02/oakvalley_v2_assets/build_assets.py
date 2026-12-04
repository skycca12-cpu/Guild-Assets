"""Private original-pixel props for the rejected-v1 Oakvalley replacement.

No source resizing, recoloring, painting, character edits, or downloads.
Run from a workspace containing the unchanged supplied original ZIPs.
"""
from pathlib import Path
from PIL import Image, ImageDraw
import hashlib, io, json, os, zipfile

ROOT = Path(os.environ.get('OAKVALLEY_V2_WORKSPACE', Path(__file__).resolve().parents[1])).resolve()
OUT = ROOT / 'oakvalley_v2_assets'
SPRITES = OUT / 'sprites'
SPRITES.mkdir(parents=True, exist_ok=True)
PACKS = {
 'A01': {'sha':'1307ddf193b5d6b1f0ff93c78dce2d793b4fa471d805eaa2164d072ce449afde','url':'https://cainos.itch.io/pixel-art-top-down-basic','native':32},
 'A02': {'sha':'844756ba8c456caa4d3fe3e4431768771021b053ad21424720d723323c570b59','url':'https://cainos.itch.io/pixel-art-platformer-village-props','native':32},
 'A04': {'sha':'d704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b','url':'https://anokolisa.itch.io/free-pixel-art-asset-pack-topdown-tileset-rpg-16x16-sprites','native':16},
}
def sha(data): return hashlib.sha256(data).hexdigest()
archives={sha(p.read_bytes()):p for p in (ROOT/'project/local-only').glob('*.zip')}
BASE='Pixel Crawler - Free Pack/Environment/'
FILES={
 'village':('A02','Textures/TX Village Props.png'),
 'interior':('A04',BASE+'Structures/Buildings/Interior/Interior_Props_01.png'),
 'building':('A04',BASE+'Structures/Buildings/Props.png'),
 'workbench':('A04',BASE+'Structures/Stations/Workbench/Workbench.png'),
 'sawmill':('A04',BASE+'Structures/Stations/Sawmill/Level_1.png'),
}
images={};sources={}
for key,(pack,member) in FILES.items():
 archive=archives.get(PACKS[pack]['sha'])
 if not archive: raise FileNotFoundError(f'{pack} verified unchanged supplied ZIP unavailable')
 with zipfile.ZipFile(archive) as z: data=z.read(member)
 images[key]=Image.open(io.BytesIO(data)).convert('RGBA')
 sources[key]={'pack':pack,'file':member,'archiveSha256':PACKS[pack]['sha'],'fileSha256':sha(data),'sourceUrl':PACKS[pack]['url'],'nativeTilePx':PACKS[pack]['native'],'logicalTilePx':16}

assets=[]
ROLES={'oak_table_set_a02':'table','oak_wood_bench_a02':'bench','oak_tied_sack_a02':'sack',
 'oak_open_grain_sack_a02':'sack','oak_ceramic_water_jar_a02':'amphora','oak_chopping_stump_a02':'stump',
 'oak_small_anvil_a02':'anvil','oak_fence_rail_a02':'fence','oak_round_table_a04':'table',
 'oak_flower_floor_pot_a04':'pot','oak_leaf_floor_pot_a04':'pot','oak_manual_workbench_a04':'tools',
 'oak_sawing_station_a04':'tools','oak_window_planter_a04':'window_attachment','oak_clothesline_a02':'laundry',
 'oak_market_stall_a02':'market','oak_garden_pumpkin_a02':'pumpkin'}
def extract(key,rect,dest=(0,0),label='complete_original_sprite'):
 x,y,w,h=rect;im=images[key].crop((x,y,x+w,y+h))
 if not im.getchannel('A').getbbox(): raise ValueError(f'Empty crop {key} {rect}')
 return im,{**sources[key],'rect':{'x':x,'y':y,'w':w,'h':h},'destination':list(dest),'cropPixelSha256':sha(im.tobytes()),'compositionScale':1,'compositionMode':'overwrite_nontransparent_original_rgba','label':label,'pixelEdits':'none'}

def paste_original(canvas,part,dest):
 # Preserve exact RGBA, including partially transparent edge pixels. A normal
 # alpha composite would create new RGB mixtures where two native props touch.
 canvas.paste(part,dest,part.getchannel('A').point(lambda a:255 if a else 0))

def save(id,name,im,parts,pivot,collisions,*,category='props',use='',height=None,connection=None,ground=False,attachment=False):
 pack=parts[0]['pack'];factor=PACKS[pack]['native']/16
 assert all(PACKS[p['pack']]['native']/16==factor for p in parts)
 file='sprites/'+id+'.png';im.save(OUT/file)
 logical={'w':im.width/factor,'h':im.height/factor};piv={'x':pivot[0]/factor,'y':pivot[1]/factor}
 boxes=[{'offsetX':x/factor,'offsetY':y/factor,'w':w/factor,'h':h/factor} for x,y,w,h in collisions]
 item={'id':id,'version':1,'name':name,'category':category,'compositionRole':ROLES.get(id,'decor'),'tags':['오크밸리 v2','실제 원본 재사용','미승인 후보'],
  'file':file,'source':{'pack':pack,'file':file,'url':file,'hash':sha((OUT/file).read_bytes()),'creatorUrl':PACKS[pack]['url']},
  'sourceParts':parts,'sourceRect':parts[0]['rect'] if len(parts)==1 else None,
  'logicalSize':logical,'originalSize':{'w':im.width,'h':im.height},'pixelScale':{'nativeTilePx':PACKS[pack]['native'],'logicalTilePx':16},
  'pivot':piv,'supportedDirections':['S'],'allowFlipX':False,'directionalSprites':{'S':{'url':file}},
  'collisionByDirection':{'S':boxes},'elevationPolicy':{'blocksMovement':bool(boxes),'minElevation':0,'maxElevation':1},
  'renderPass':'ground' if ground else 'ySort','layerGroup':'ground' if ground else 'foliage_props','height':height if height is not None else logical['h'],
  'functionType':'decor','implementationStatus':'candidate_visual_prop_only','state':'static_original_candidate','status':'candidate','approvalStatus':'unverified','licenseStatus':'local_allowed',
  'distribution':'private_only','licenseEvidence':'project/asset-catalog/ASSET-LICENSES.md; A04 supplied Terms.txt; no new independent legal review',
  'connectionRules':connection or {'placement':use,'rotation':'fixed original view only; no synthetic directions'},
  'placementUse':use,'requiresBuildingAttachment':attachment,'sha256':sha((OUT/file).read_bytes()),
  'reviewStatus':{'sourcePixels':'exact original rectangles; composition only when sourceParts has multiple entries','visual':'source crop and same-scale contact sheet reviewed; map composition pending','runtime':'unverified','user':'unapproved'}}
 assets.append(item)
 return item

def crop(id,name,key,rect,pivot,collisions,**kwargs):
 im,p=extract(key,rect);return save(id,name,im,[p],pivot,collisions,**kwargs)

crop('oak_table_set_a02','빵과 잔이 놓인 여관 식탁','village',(312,168,80,60),(40,56),[(-34,-16,68,16)],use='여관 남쪽 테라스. 원본 식탁 위에 실제 시트의 빵·잔·병이 놓인 상태. 측면 회전 불가.')
crop('oak_wood_bench_a02','등받이 나무 벤치','village',(448,88,96,44),(48,40),[(-40,-12,80,12)],use='공동 광장 또는 여관 외벽 앞 남향 좌석. 가로 상판과 앉는 면이 원본에 보임.')
crop('oak_tied_sack_a02','묶어 둔 저장 자루','village',(448,216,32,48),(16,40),[(-11,-10,22,10)],use='가게·창고 벽 옆 저장 소품.')
crop('oak_open_grain_sack_a02','입구가 열린 곡물 자루','village',(512,216,32,48),(16,40),[(-13,-10,26,10)],use='시장 곡물 진열. 묶인 자루의 색 변형이 아니라 다른 원본 형태.')
crop('oak_ceramic_water_jar_a02','둥근 도자기 물단지','village',(320,24,32,48),(17,40),[(-8,-8,16,8)],use='우물·부엌·정원 벽 가까운 저장 용기.')
crop('oak_chopping_stump_a02','톱질 작업용 나무 그루터기','village',(800,160,32,32),(16,32),[(-14,-11,28,11)],use='작업장 옆 낮은 그루터기. 도끼나 기능은 별도 존재하지 않음.')
crop('oak_small_anvil_a02','작업장 모루','village',(856,160,48,40),(24,32),[(-14,-7,28,7)],use='작업장 마당. 작은 원본 모루의 탑면이 읽힘.')
crop('oak_fence_rail_a02','넓은 간격 두 줄 목재 울타리','village',(252,88,72,48),(36,40),[(-33,-6,66,6)],use='남향 마당 경계. 출입구는 배치를 비워 표현.',connection={'orientation':'east-west only; original frontal low rail','repeatStride':{'x':28,'y':0},'join':'align source post centers; inspect overlaps in actual map','gate':'leave at least 32 logical px clear; no fabricated gate animation'})
crop('oak_round_table_a04','원형 목재 탁자','interior',(80,0,32,48),(16,42),[(-14,-18,28,18)],use='여관 야외 식사 자리. 원본 타원 상판이 보이는 원형 탁자.')
crop('oak_flower_floor_pot_a04','바닥용 꽃 화분','interior',(16,352,16,32),(8,32),[(-5,-7,10,7)],use='바닥에 놓는 독립 화분. 창가 부착형 화분과 구분.')
crop('oak_leaf_floor_pot_a04','바닥용 잎 화분','interior',(32,352,16,32),(8,32),[(-5,-7,10,7)],use='문 옆 바닥에 놓는 독립 잎 화분. 꽃 화분의 단순 색 변형 아님.')
crop('oak_manual_workbench_a04','수공구 목재 작업대','workbench',(48,64,48,48),(24,47),[(-21,-17,42,17)],use='작업장 마당. 실제 원본 수공구 작업대. 현대식 상위 티어는 쓰지 않음.')
crop('oak_sawing_station_a04','손톱 작업 그루터기','sawmill',(0,0,32,32),(16,31),[(-13,-12,26,12)],use='목공 마당. 원본 손톱·그루터기·목재 조합, 정지 소품만 제공.')

# A window planter is a wall attachment, never a free-standing ground planter.
im=Image.new('RGBA',(32,24));parts=[]
for key,rect,dest,label in [('building',(48,152,32,16),(0,0),'original_window_foliage'),('building',(16,156,32,14),(0,10),'original_window_box')]:
 q,p=extract(key,rect,dest,label);paste_original(im,q,dest);parts.append(p)
save('oak_window_planter_a04','창가에 부착하는 목재 화분',im,parts,(16,24),[],use='기존 창문 아래 벽에만 부착. 바닥 화분과 다름.',attachment=True,height=20)

# Native source poles and sagging rope with two complete hanging garments.
im=Image.new('RGBA',(128,80));parts=[]
for rect,dest,label in [((548,336,12,80),(0,0),'left_original_post'),((560,336,16,80),(112,0),'right_original_post'),((576,360,96,20),(12,18),'original_sagging_rope'),((676,384,24,32),(30,23),'original_green_tunic'),((736,392,36,48),(68,25),'original_bedsheet')]:
 q,p=extract('village',rect,dest,label);paste_original(im,q,dest);parts.append(p)
save('oak_clothesline_a02','두 기둥 사이 생활 빨랫줄',im,parts,(64,80),[(-62,-8,7,8),(51,-8,7,8)],use='집 뒤 생활 마당. 원본 빨랫줄과 빨래의 조합; 몸통 통과 여부는 지도 배치 검수 필요.',connection={'placement':'two fixed poles and sagging cloth; avoid main traversal corridors','footCollision':'posts only','direction':'fixed original frontal view'})

# A deliberately small shop-front stall, not a new freestanding building.
# Native canopy, rail posts, counter and source produce piles retain every RGB.
im=Image.new('RGBA',(112,104));parts=[]
for rect,dest,label in [((496,328,16,88),(0,12),'left_original_post_module'),((496,328,16,88),(96,12),'right_original_post_module'),((384,320,96,32),(4,0),'original_front_cloth_canopy'),((384,384,96,32),(8,68),'original_counter'),((392,356,56,24),(16,51),'original_produce_piles')]:
 q,p=extract('village',rect,dest,label);paste_original(im,q,dest);parts.append(p)
save('oak_market_stall_a02','가게 앞 천막과 농산물 진열대',im,parts,(56,100),[(-55,-10,7,10),(40,-10,7,10),(-41,-14,84,14)],use='상점 남쪽 앞 낮은 소규모 진열대. 천막은 원본 정면 천으로 지붕 깊이 없는 가게 앞 소품; 큰 독립 건물로 사용하지 않음.',connection={'placement':'shop-front foreground only; keep store entrance clear','direction':'fixed south-facing front; do not rotate','solidFootprint':'counter and support feet only'})
crop('oak_garden_pumpkin_a02','마당의 큰 호박','village',(572,88,40,44),(20,40),[(-14,-10,28,10)],use='가게 곁 수확 바구니 주변 또는 작은 채소 정원. 한 원본 상태만 사용.')

(OUT/'asset-defs.json').write_text(json.dumps(assets,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'asset-registry.json').write_text(json.dumps({'schemaVersion':1,'mapId':'oakvalley_village','status':'candidate','assets':assets},ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'source-receipt.json').write_text(json.dumps({'version':1,'purpose':'Oakvalley V2 private prop candidates','sources':sources,'packs':PACKS,'generatedArt':False,'recoloredPixels':0,'originalScalePreserved':True,'approvalStatus':'unverified','assets':[x['id']for x in assets]},ensure_ascii=False,indent=2),encoding='utf-8')

# Contact sheet is evidence only; the native files above are never resized.
cellw,cellh=220,190;sheet=Image.new('RGB',(cellw*4,cellh*((len(assets)+3)//4)),(154,158,113));d=ImageDraw.Draw(sheet)
for i,a in enumerate(assets):
 x=(i%4)*cellw;y=(i//4)*cellh
 im=Image.open(OUT/a['file']).convert('RGBA');factor=PACKS[a['source']['pack']]['native']/16
 # This one preview zoom represents every asset at the same 2x logical camera.
 sw,sh=int(a['logicalSize']['w']*2),int(a['logicalSize']['h']*2)
 im=im.resize((sw,sh),Image.Resampling.NEAREST);sheet.paste(im,(x+(cellw-sw)//2,y+12),im)
 d.text((x+8,y+140),a['id'].replace('oak_',''),fill=(25,31,20));d.text((x+8,y+156),f"{a['logicalSize']['w']:g} x {a['logicalSize']['h']:g} logical | original {a['source']['pack']}",fill=(25,31,20))
sheet.save(OUT/'props-contact-sheet.png')
print(f'{len(assets)} private original-pixel candidate props written. Visual/runtime/user approvals remain separate.')
