"""Reproduce GUILD-ESTATE-STORY-01 from the user's locally supplied source packs.

Only atlas placement/cropping. No generated art, recolouring or new world lore.
Original ZIPs and the private review build must never be published in Git.
"""
from pathlib import Path
from PIL import Image
import base64, json, math, random, hashlib, shutil, os
from datetime import datetime, timezone

ROOT = Path(os.environ.get('GUILD_ESTATE_WORKSPACE', str(Path(__file__).resolve().parent))).resolve()
OUT = ROOT / 'candidate'
SPRITES = OUT / 'sprites'
SPRITES.mkdir(parents=True, exist_ok=True)
RNG = random.Random(12042026)
W, H, TILE = 1440, 1008, 16
DOC_DATE = datetime.now(timezone.utc).isoformat(timespec='seconds')
PACK_SHA = {
    'A01': '1307ddf193b5d6b1f0ff93c78dce2d793b4fa471d805eaa2164d072ce449afde',
    'A02': '844756ba8c456caa4d3fe3e4431768771021b053ad21424720d723323c570b59',
    'A04': 'd704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b',
}
images, image_files, assets, provenance, objects, interactions, terrain = {}, {}, [], [], [], {}, []

def imgref(path, key=None):
    path = Path(path)
    key = key or ('sprites/' + path.name)
    images[key] = 'data:image/png;base64,' + base64.b64encode(path.read_bytes()).decode()
    image_files[key] = path
    return key

def asset_crop(id, name, file, rect, pivot, collision=None, category='nature', function='decor', original_id=None):
    source = ROOT / 'sources' / 'A01' / file
    x,y,w,h=rect
    im=Image.open(source).convert('RGBA').crop((x,y,x+w,y+h))
    path=SPRITES/(id+'.png');im.save(path)
    key=imgref(path)
    a=dict(id=id,version=1,name=name,category=category,tags=['길드 부지','원본 재사용','후보'],
           source=dict(pack='A01',file='sprites/'+path.name,url=key,hash=hashlib.sha256(path.read_bytes()).hexdigest()),
           licenseStatus='local_allowed',approvalStatus='unverified',
           logicalSize=dict(w=w/2,h=h/2),originalSize=dict(w=w,h=h),pivot=dict(x=pivot[0],y=pivot[1]),
           supportedDirections=['S'],allowFlipX=False,directionalSprites={'S':dict(url=key)},
           collisionByDirection={'S':collision or []},elevationPolicy=dict(blocksMovement=bool(collision),minElevation=0,maxElevation=0),
           renderPass='ySort',layerGroup='foliage_props',functionType=function,implementationStatus='pending')
    assets.append(a)
    provenance.append(dict(id=id,reusesRegisteredSource=original_id,pack='A01',zipSha256=PACK_SHA['A01'],file=file,
                           sourceRect=dict(x=x,y=y,w=w,h=h),scale={'numerator':1,'denominator':2},
                           transform='crop only; native PNG retained; nearest-neighbor draw at 1/2',approval='candidate, not user approved'))
    return id

def box(x,y,w,h): return dict(offsetX=x,offsetY=y,w=w,h=h)

tree_ids=[]
for i,(rect,pivot) in enumerate([((16,0,128,160),(32,76)),((144,0,128,160),(32,76)),((288,16,96,144),(25,67))]):
    tree_ids.append(asset_crop(f'estate_a01_tree_{i+1}',f'활엽수 {i+1}','Texture/Extra/TX Plant with Shadow.png',rect,pivot,[box(-6,-8,12,12)],function='tree',original_id=f'a01_plant_0{i+1}'))
bush_ids=[]
for i,(rect,piv) in enumerate([((32,192,32,32),(8,14)),((96,192,32,32),(8,14)),((152,184,48,48),(12,20)),((208,176,64,64),(16,27)),((280,176,48,64),(12,27)),((344,184,48,56),(12,23))]):
    bush_ids.append(asset_crop(f'estate_a01_bush_{i+1}',f'낮은 수풀 {i+1}','Texture/Extra/TX Plant with Shadow.png',rect,piv,[box(-6,-4,12,7)]))
grass_ids=[]
for i,(x,y) in enumerate([(0,384),(32,384),(64,384),(96,384),(0,416),(32,416),(64,416),(96,416),(0,448),(32,448),(64,448)]):
    grass_ids.append(asset_crop(f'estate_a01_weeds_{i+1}',f'잡초 {i+1}','Texture/Extra/TX Plant with Shadow.png',(x,y,32,32),(8,12),[box(-4,-3,8,5)],category='gatherable',function='resource'))
stone_ids=[]
for i,(x,y,w,h) in enumerate([(0,416,64,64),(64,480,32,32),(96,480,32,32),(128,480,32,32),(160,480,32,32),(288,480,32,32)]):
    stone_ids.append(asset_crop(f'estate_a01_stone_{i+1}',f'부지 돌 {i+1}','Texture/Extra/TX Props with Shadow.png',(x,y,w,h),(w/4,h/2-3),[box(-w/5,-6,w*2/5,9)],category='gatherable',function='resource'))
bench=asset_crop('estate_a01_stone_bench','풀에 묻힌 돌 의자','Texture/Extra/TX Props with Shadow.png',(288,16,80,48),(20,21),[box(-17,-10,34,11)],category='props',original_id='a01_prop_05')
crate=asset_crop('estate_a01_crate','남겨진 나무상자','Texture/Extra/TX Props with Shadow.png',(160,16,48,48),(12,23),[box(-8,-10,16,11)],category='props',original_id='a01_prop_03')

building_meta=json.loads((OUT/'building-assets/building-assets.json').read_text())
undergrowth=json.loads((OUT/'building-assets/undergrowth-assets.json').read_text())
building_meta += [a for a in undergrowth if a['source']['pack']=='A02']
shadow_meta=OUT/'building-assets/shadow-assets.json'
if shadow_meta.exists():building_meta += json.loads(shadow_meta.read_text())
for b in building_meta:
    p=OUT/'building-assets'/b['file'];target=SPRITES/p.name;shutil.copy2(p,target);key=imgref(target)
    func=b.get('functionType','decor')
    pack=b.get('source',{}).get('pack') or ('A04' if func=='building' else 'A02')
    a=dict(id=b['id'],version=1,name=b['name'],category='architecture' if func in ['building','fishing'] else 'props',
           tags=['길드 부지','원본 모듈 조립' if func=='building' else '원본 재사용','후보'],
           source=dict(pack=pack,file='sprites/'+target.name,url=key,hash=hashlib.sha256(target.read_bytes()).hexdigest()),
           licenseStatus='local_allowed',approvalStatus='unverified',logicalSize=b['logicalSize'],originalSize=b['originalSize'],pivot=b['pivot'],
           supportedDirections=['S'],allowFlipX=False,directionalSprites={'S':dict(url=key)},
           collisionByDirection=b['collisionByDirection'],elevationPolicy=dict(blocksMovement=bool(b['collisionByDirection'].get('S')),minElevation=0,maxElevation=0),
           renderPass=b.get('renderPass','ySort'),layerGroup='structures' if func=='building' else 'foliage_props',functionType=func,implementationStatus='pending',
           anchorsByDirection={'S':{'interact':{'x':0,'y':8}}})
    if func=='building':a['anchorsByDirection']['S']['door']={'x':0,'y':4}
    assets.append(a);provenance.append(b)
AMAP={a['id']:a for a in assets}

def add(aid,x,y,instance=None,label=None,clear=None,permanent=False,kind=None,text=None,solid=True):
    a=AMAP[aid];id=instance or f'ges1_{aid}_{len(objects):04}'
    o=dict(instanceId=id,assetId=aid,assetVersion=a['version'],x=round(x),y=round(y),z=0,direction='S',layerGroup=a['layerGroup'],label=label or a['name'],solid=solid)
    if clear:
        o.update(state='clearable',behaviorRef='estate_clearable',resourceRef='candidate:'+clear)
        interactions[id]={'kind':'clear','resource':clear,'amount':1,'text':o['label']}
    elif permanent:o['state']='protected'
    else:o['state']='candidate'
    if kind:interactions[id]={'kind':kind,'text':text or o['label']}
    objects.append(o)
    return o

def poly_dist(x,y,points):
    result=1e10
    for (x1,y1),(x2,y2) in zip(points,points[1:]):
        dx,dy=x2-x1,y2-y1;t=max(0,min(1,((x-x1)*dx+(y-y1)*dy)/(dx*dx+dy*dy)))
        result=min(result,math.hypot(x-x1-dx*t,y-y1-dy*t))
    return result

road=[(1440,520),(1360,520),(1280,504),(1184,496),(1088,488),(1008,472),(928,448),(856,424),(800,392),(752,352),(720,312),(720,284)]
well_path=[(744,352),(712,392),(680,424),(640,444)]
old_path=[(696,336),(592,352),(520,376),(448,404),(388,444),(352,472)]
def road_dist(x,y):return min(poly_dist(x,y,road),poly_dist(x,y,well_path))
def house_area(x,y,pad=0):return 620-pad<=x<=820+pad and 128-pad<=y<=300+pad

def north_line(x):
    return 126+26*math.sin(x/105)+12*math.sin(x/43)+62*math.exp(-((x-310)/200)**2)+35*math.exp(-((x-1130)/120)**2)
def left_line(y):
    return 90+24*math.sin(y/109)+17*math.cos(y/37)+115*math.exp(-((y-366)/123)**2)+60*math.exp(-((y-765)/110)**2)
def right_line(y):return 1340+20*math.sin(y/91)+13*math.cos(y/37)-82*math.exp(-((y-725)/110)**2)
def south_line(x):return 968+19*math.sin(x/132)+14*math.cos(x/53)-115*math.exp(-((x-785)/167)**2)-70*math.exp(-((x-1220)/155)**2)
def is_forest(x,y):
    return (y<north_line(x) or x<left_line(y) or (x>right_line(y) and not 463<y<577) or y>south_line(x))

# Ground remains an editable 90x63 semantic grid; the draw list records each real atlas tile.
grass_key=imgref(ROOT/'sources/A01/Texture/TX Tileset Grass.png','terrain/cainos-grass.png')
ground=['grass']*(90*63);path=['none']*(90*63);elevation=[0]*(90*63);water=['none']*(90*63)
plain=[(x,y) for y in range(0,128,32) for x in range(0,128,32)]
flowers=[(x,y) for y in range(0,128,32) for x in range(128,256,32)]
for ty in range(63):
    for tx in range(90):
        x,y=tx*16,ty*16
        flower_patch=max(0,1-math.hypot((x-1035)/180,(y-655)/110))+max(0,1-math.hypot((x-370)/170,(y-685)/105))
        flower_chance=.09+flower_patch*.57
        sx,sy=RNG.choice(flowers if RNG.random()<flower_chance and road_dist(x+8,y+8)>40 else plain)
        terrain.append(dict(image=grass_key,rect=dict(x=sx,y=sy,w=32,h=32),x=x,y=y,w=16,h=16))
        if is_forest(x+8,y+8):ground[ty*90+tx]='forest_floor'

# Original 16px paving stones (8 logical px) make a worn, connected walkway.
# No clipping masks: every stone is an actual complete source tile.
full_stones=[(0,128),(16,128),(32,128),(48,128),(0,144),(16,144),(32,144),(48,144),(0,160),(16,160),(32,160),(48,160),(0,192),(16,192),(32,192),(48,192)]
for y in range(136,576,8):
    for x in range(272,1440,8):
        d=poly_dist(x+4,y+4,road);wd=poly_dist(x+4,y+4,well_path);od=poly_dist(x+4,y+4,old_path)
        front=((x+4-720)/44)**2+((y+4-310)/24)**2<1 and y>288
        apron=((x+4-640)/26)**2+((y+4-435)/14)**2<1
        use=d<10 or wd<7 or front or apron
        chance=.94
        if not use and d<19:use=True;chance=.46
        if not use and od<12 and x<688:use=True;chance=.38 if x<520 else .62
        if not use:continue
        if RNG.random()>chance:continue
        sx,sy=RNG.choice(full_stones)
        terrain.append(dict(image=grass_key,rect=dict(x=sx,y=sy,w=16,h=16),x=x,y=y,w=8,h=8))
        path[(y//16)*90+x//16]='cobble_path'

# Permanent forest: Poisson-spaced crowns with irregular glades and no repeated rows.
forest_points=[]
for _ in range(22000):
    px=RNG.randint(6,W-6);py=RNG.randint(10,H-3)
    if not is_forest(px,py) or house_area(px,py,30) or road_dist(px,py)<51:continue
    if any((px-a)**2+(py-b)**2<27**2 for a,b in forest_points):continue
    forest_points.append((px,py))
    add(RNG.choice(tree_ids),px,py,permanent=True)

# Intentional landmarks, tied to the existing guild entrance/well/village hooks.
add('estate_guild_hall_a04',720,288,'estate_guild_hall','낡은 길드 본관',permanent=True,kind='door',text='인수한 길드의 정문. 실내 입장 연결점은 유지되어 있습니다. 이 후보는 외부 부지만 둘러볼 수 있어요.')
add('estate_roofed_well_a02',640,420,'by_guild_well','길드의 오래된 우물',permanent=True,kind='well',text='부지의 기본 우물. 정식 게임의 우물 낚시 연결을 위한 위치입니다. 이 후보에서는 물고기나 보상을 지급하지 않아요.')
add('estate_notice_board_a02',814,322,'estate_notice_board','비어 있는 게시판',permanent=True,kind='sign',text='아직 새 의뢰가 붙지 않은 게시판. 길드를 다시 열 준비를 하는 첫날입니다.')
add('estate_cart_a02',592,314,'estate_abandoned_cart','남겨진 손수레',kind='sign',text='사용하던 손수레가 현관 옆에 남아 있습니다.')
add('estate_logs_a02',558,325,'estate_old_logs','남겨진 목재',clear='wood')
add('estate_barrel_a02',834,288,'estate_barrel','낡은 나무통')
add(crate,850,308,'estate_old_crate','남겨진 나무상자')
add('estate_sign_a02',1320,558,'estate_village_sign','마을 방향 표지판',permanent=True,kind='sign',text='오른쪽 길은 오크밸리 마을로 이어집니다. 이 후보의 검수 범위는 길드 부지 안입니다.')
add(bench,344,460,'estate_old_bench','풀에 묻힌 돌 의자',kind='sign',text='풀이 자란 돌 의자. 예전에 이 길드를 쓰던 사람의 흔적입니다.')
for b in building_meta:
    if b.get('renderPass')=='ground':add(b['id'],720,288,instance='estate_guild_ground_shadow',solid=False,permanent=True)

# Border understory: little groups at the crown edge, source sizes never stretched.
for _ in range(1800):
    x=RNG.randint(70,W-65);y=RNG.randint(140,H-65)
    near=(abs(x-left_line(y))<45 or abs(x-right_line(y))<42 or abs(y-south_line(x))<45 or abs(y-north_line(x))<34)
    if near and not house_area(x,y,48) and road_dist(x,y)>53:
        add(RNG.choice(bush_ids),x,y,permanent=True)

# Low brambles conceal the base of the forest without fabricating a new canopy atlas.
for i,(x,y) in enumerate(forest_points):
    edge=not is_forest(x+35,y+22) or not is_forest(x-35,y+22)
    if edge and i%3==0 and road_dist(x,y)>62 and not house_area(x,y,45):
        add('estate_forest_bramble_a02',x+RNG.randint(-9,9),min(H-4,y+6),permanent=True)

# Clearable islands frame several usable open areas without pre-assigning a farm/ranch.
groves=[(332,252,65,40,6),(390,590,87,63,8),(596,718,80,62,7),(988,300,89,50,7),(1168,684,74,75,9),(808,825,112,34,7),(253,738,40,60,4)]
clear_trees=[]
for cx,cy,rx,ry,count in groves:
    attempts=0
    while count>0 and attempts<500:
        attempts+=1;angle=RNG.random()*2*math.pi;rad=math.sqrt(RNG.random());x=cx+math.cos(angle)*rx*rad;y=cy+math.sin(angle)*ry*rad
        if road_dist(x,y)<66 or house_area(x,y,65) or is_forest(x,y):continue
        if any(math.hypot(x-a,y-b)<32 for a,b in clear_trees):continue
        clear_trees.append((x,y));add(RNG.choice(tree_ids),x,y,clear='wood');count-=1

patches=[(478,245,70,35),(946,361,58,34),(1114,370,45,42),(891,624,91,50),(1054,728,78,35),(665,576,88,48),(474,774,61,37),(279,524,50,45),(396,349,65,32),(1222,828,45,30),(497,488,52,29)]
used=[]
for idx,(cx,cy,rx,ry) in enumerate(patches):
    count=RNG.randint(12,20)
    for j in range(count):
        angle=RNG.random()*math.tau;rad=math.sqrt(RNG.random());x=cx+rx*rad*math.cos(angle);y=cy+ry*rad*math.sin(angle)
        if road_dist(x,y)<40 or house_area(x,y,44) or is_forest(x,y):continue
        if any(math.hypot(x-a,y-b)<10 for a,b in used):continue
        used.append((x,y))
        add(RNG.choice(grass_ids),x,y,clear='fiber')
        if j%3==0:add('estate_tall_grass_a02',x+RNG.randint(-12,12),y+RNG.randint(-6,6),clear='fiber')
        # Non-blocking source leaves make patch edges irregular; do not invent new asset variants.
        if j%6==0:add(RNG.choice(bush_ids[:3]),x-13,y-9,clear='fiber')

rock_clusters=[(451,558,45,27),(1056,326,50,30),(1044,800,66,25),(302,676,43,30),(570,670,45,24),(1184,617,39,34)]
for cx,cy,rx,ry in rock_clusters:
    add(stone_ids[0],cx,cy,clear='stone')
    for _ in range(RNG.randint(4,6)):
        x=cx+RNG.randint(-rx,rx);y=cy+RNG.randint(-ry,ry)
        if road_dist(x,y)>45:add(RNG.choice(stone_ids[1:]),x,y,clear='stone')

for i,(x,y) in enumerate([(358,557),(967,297),(625,715),(1110,703),(266,726)]):
    add('estate_fallen_log_a02',x,y,instance=f'estate_fallen_log_{i+1}',clear='wood')

for i,(x,y) in enumerate([(611,407),(615,400),(668,405),(675,407),(614,417),(334,478),(350,476),(362,471),(578,326),(847,315)]):
    add('estate_tall_grass_a02',x,y,solid=False)

# A small, reachable first weed cluster by the arrival route makes clearing discoverable.
for i,(x,y) in enumerate([(903,491),(914,495),(899,505),(922,504),(936,500)]):
    add(grass_ids[i],x,y,instance=f'estate_first_weed_{i+1}',clear='fiber')

# Low source grass around landmarks; these ornaments have no gameplay collision.
for cx,cy,rx,ry,n in [(620,315,55,15,12),(822,304,35,17,9),(640,420,35,28,12),(346,465,48,22,14)]:
    for _ in range(n):
        x=cx+RNG.randint(-rx,rx);y=cy+RNG.randint(-ry,ry)
        if road_dist(x,y)<22 or house_area(x,y):continue
        add(RNG.choice(grass_ids),x,y,solid=False)

doc=dict(schemaVersion=2,regionId='guild_estate',revision=1,status='candidate',width=90,height=63,tileSize=16,
         ground=ground,elevation=elevation,water=water,path=path,transitions=[],objects=objects,
         portals=[dict(id='portal_estate_to_guild_interior',label='길드 정문',x=720,y=299,radiusPx=25,targetRegionId='adventurer_guild',targetSpawnX=12,targetSpawnY=16,direction='N'),
                  dict(id='portal_estate_to_oakvalley',label='오크밸리 방향',x=1384,y=520,radiusPx=36,targetRegionId='oakvalley_village',targetSpawnX=180,targetSpawnY=360,direction='E')],
         spawn=dict(x=800,y=392),settings=dict(name='길드 부지 · 인수한 첫날',environment='guild',bgm='',defaultSeason='spring',defaultWeather='clear',ambientLight=1),
         requiredAssetVersions={a['id']:a['version'] for a in assets if any(o['assetId']==a['id'] for o in objects)},updatedAt=DOC_DATE,
         notes='GUILD-ESTATE-STORY-01: private story-map candidate. No active map/save changes. Forest perimeter protected; interior nature clearable. Terrain atlas draw contract accompanies this document. Portals describe existing hooks; interior target spawn is in interior tile coordinates and requires its existing game adapter. No completed farms/ranches/animals or new quests/rewards.')

player_path=ROOT/'project/public/assets/sd_sprites/npc_manager.png'
player_key=imgref(player_path,'player/npc_manager.png')
bundle=dict(document=doc,assets=assets,images=images,terrainDraws=terrain,
            player=dict(image=player_key,frameW=96,frameH=96,cols=4,rows=1,drawW=32,drawH=32,directions=dict(S=0,W=1,N=2,E=3)),
            interactions=interactions,
            candidateInfo=dict(id='GUILD-ESTATE-STORY-01',approved=False,actualGameIntegration=False,sourceGameZip='file_00000000f6e88211982aaffcf4c13081',terrainPolicy='all zero elevation; no invented slopes; original atlas paving'),
            provenance=provenance)

def save_json(file,data): (OUT/file).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
save_json('guild-estate-map.json',doc)
save_json('asset-registry.json',dict(schemaVersion=2,assets=assets,approvalStatus='unverified'))
save_json('terrain-draws.json',terrain)
save_json('interactions.json',interactions)
save_json('source-provenance.json',provenance)
save_json('bundle.json',bundle)
manifest=dict(id='GUILD-ESTATE-STORY-01',version=1,status='candidate',userApproval='pending',region='guild_estate',grid=[90,63],logicalTilePx=16,
              nativeCainosTilePx=32,sourcePacks=PACK_SHA,excludedPacks=['A05','A07','A08'],
              map='guild-estate-map.json',assets='asset-registry.json',terrain='terrain-draws.json',interactions='interactions.json',provenance='source-provenance.json',
              images={k:dict(file=str(v.relative_to(ROOT)),sha256=hashlib.sha256(v.read_bytes()).hexdigest(),bytes=v.stat().st_size) for k,v in image_files.items()},
              objectCount=len(objects),clearableCount=sum(i['kind']=='clear' for i in interactions.values()),groundDrawCount=len(terrain),
              officialIntegration=False,sourceUploadPolicy='private owner-local only; public Git excludes images, image base64, ZIPs and review HTML')
save_json('manifest.json',manifest)

# The static overview uses exactly the same original images, logical sizes, pivots and draw order as the app.
canvas=Image.new('RGBA',(W,H),(0,0,0,255));cache={k:Image.open(p).convert('RGBA') for k,p in image_files.items()}
for d in terrain:
    r=d['rect'];src=cache[d['image']].crop((r['x'],r['y'],r['x']+r['w'],r['y']+r['h']))
    canvas.alpha_composite(src.resize((d['w'],d['h']),Image.Resampling.NEAREST),(d['x'],d['y']))
ground_only=canvas.copy()
for o in sorted(objects,key=lambda o:(0 if AMAP[o['assetId']]['renderPass']=='ground' else 1,o['z'],o['y'])):
    a=AMAP[o['assetId']];p=a['pivot'];sz=a['logicalSize'];s=a['directionalSprites']['S'];im=cache[s['url']]
    im=im.resize((int(sz['w']),int(sz['h'])),Image.Resampling.NEAREST)
    canvas.alpha_composite(im,(round(o['x']-p['x']),round(o['y']-p['y'])))
canvas.convert('RGB').save(OUT/'guild-estate-overview.png')
ground_only.save(OUT/'ground-atlas-private.png')
canvas.crop((448,128,1088,528)).resize((1280,800),Image.Resampling.NEAREST).convert('RGB').save(OUT/'guild-estate-arrival.png')
print(json.dumps(dict(objects=len(objects),assets=len(assets),terrainDraws=len(terrain),clearable=sum(i['kind']=='clear' for i in interactions.values()),out=str(OUT)),ensure_ascii=False))

if (OUT/'runtime.js').exists() and (OUT/'index.template.html').exists():
    template=(OUT/'index.template.html').read_text()
    data=json.dumps(bundle,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    html=template.replace('/*__ESTATE_BUNDLE__*/','window.ESTATE_BUNDLE='+data+';').replace('/*__ESTATE_RUNTIME__*/',(OUT/'runtime.js').read_text())
    (OUT/'Guild-Estate-First-Day.html').write_text(html,encoding='utf8')
