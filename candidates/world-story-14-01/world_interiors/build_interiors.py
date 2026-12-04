"""Two private, source-sprite interior subscenes for WORLD-STORY-14-01.

No generated art, recolouring, production edits or new quest rewards. Exact
source PNG/frame references are retained. The playable room is surrounded by
explicit candidate collisionZones, not fake water or elevation.
"""
from pathlib import Path
from PIL import Image
from collections import deque
import base64, hashlib, json, os, shutil, zipfile

ROOT=Path(os.environ.get('GUILD_WORLD_WORKSPACE',Path(__file__).resolve().parents[1])).resolve()
OUT=ROOT/'world_interiors'
OUT.mkdir(parents=True,exist_ok=True)
ASSETDIR=OUT/'source_png'
ASSETDIR.mkdir(exist_ok=True)
W,H,T=1440,1008,16
COLS,ROWS=90,63
DATE='2026-12-04T23:00:00+09:00'
ENV=ROOT/'project/public/assets/godot_sprites/environment'
A04ROOT=ROOT/'building_work/A04/Pixel Crawler - Free Pack'
A04SHA='d704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b'
ASSETS={};IMAGES={};IMAGE_PATHS={};IMAGE_PROVENANCE={};PROVENANCE=[];SOURCE_ORIGINS={}
A04_MEMBERS={
 'Environment/Props/Static/Furniture.png':'a9455be5f7d67a63ddf78b6126a63b9a8ac410d725d5cb8f9c4fb289956af5bd',
 'Environment/Props/Static/Esoteric.png':'a45dfec687b0030f0c7c556b4ee5b78972bf43f17144d337b4ed25a1c3b260b6',
 'Environment/Structures/Stations/Alchemy/Alchemy_Table_01-Sheet.png':'8607f4d7ae32ad19c1498d9b5cb1e2c54d6f0a0c33bb86f440db8f060a62e662',
}

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,obj):Path(p).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def rect(x,y,w,h):return {'x':x,'y':y,'w':w,'h':h}
def box(x,y,w,h):return {'offsetX':x,'offsetY':y,'w':w,'h':h}

def a04(member):
    if member not in A04_MEMBERS:raise ValueError('A04 source not in verified member allowlist: '+member)
    p=A04ROOT/member
    if not p.is_file():
        archives=list((ROOT/'project/local-only').glob('*.zip'))
        zpath=next((q for q in archives if sha(q)==A04SHA),None)
        if not zpath:raise FileNotFoundError('A04 original ZIP/sheet not available: '+member)
        with zipfile.ZipFile(zpath) as z:data=z.read('Pixel Crawler - Free Pack/'+member)
        p=OUT/'source_cache'/member;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    if sha(p)!=A04_MEMBERS[member]:raise ValueError('A04 source member hash mismatch: '+member)
    SOURCE_ORIGINS[str(p.resolve())]={'sourceFile':'A04/Pixel Crawler - Free Pack/'+member,'pack':'A04'}
    return p

def image(p):
    p=Path(p);digest=sha(p);key='world-interiors/'+digest[:12]+'-'+p.name
    if key not in IMAGES:
        dest=ASSETDIR/(digest[:12]+'-'+p.name)
        if not dest.exists():shutil.copy2(p,dest)
        if sha(dest)!=digest:raise ValueError('Copy changed original PNG')
        IMAGES[key]='data:image/png;base64,'+base64.b64encode(dest.read_bytes()).decode()
        IMAGE_PATHS[key]=dest
        original=Image.open(p)
        origin=SOURCE_ORIGINS.get(str(p.resolve()),{'sourceFile':str(p.relative_to(ROOT)),'pack':'existing_project'})
        IMAGE_PROVENANCE[key]={'key':key,'sourceFile':origin['sourceFile'],'sourceSha256':digest,
          'copiedFile':str(dest.relative_to(ROOT)),'copiedSha256':sha(dest),'byteIdentical':True,
          'width':original.width,'height':original.height,'transform':'none; unchanged complete original PNG',
          'privateOnly':True,'pack':origin['pack']}
    return key

def reg(aid,name,p,r=None,logical=None,collision=None,pivot=None,category='props',function='decor',render='ySort',pack='existing_project',anchors=None):
    p=Path(p);im=Image.open(p);r=r or rect(0,0,im.width,im.height)
    assert r['x']>=0 and r['y']>=0 and r['x']+r['w']<=im.width and r['y']+r['h']<=im.height,(aid,r,im.size)
    logical=logical or (r['w'],r['h']);pivot=pivot or (logical[0]/2,logical[1]-1)
    k=image(p)
    a={'id':aid,'version':1,'name':name,'category':category,'tags':['실내','기존 원본 재사용','후보'],
       'source':{'pack':pack,'file':str(IMAGE_PATHS[k].relative_to(OUT)),'url':k,'hash':sha(p),'rect':r},
       'licenseStatus':'local_allowed','approvalStatus':'unverified','logicalSize':dict(zip(('w','h'),logical)),
       'originalSize':{'w':r['w'],'h':r['h']},'pivot':dict(zip(('x','y'),pivot)),
       'supportedDirections':['S'],'allowFlipX':False,'directionalSprites':{'S':{'url':k,'rect':r}},
       'collisionByDirection':{'S':collision or []},'elevationPolicy':{'blocksMovement':bool(collision),'minElevation':0,'maxElevation':0},
       'renderPass':render,'layerGroup':'structures' if category=='architecture' else 'foliage_props',
       'functionType':function,'implementationStatus':'pending'}
    if anchors:a['anchorsByDirection']={'S':anchors}
    ASSETS[aid]=a
    origin=SOURCE_ORIGINS.get(str(p.resolve()),{'sourceFile':str(p.relative_to(ROOT))})
    PROVENANCE.append({'assetId':aid,'pack':pack,'sourceFile':origin['sourceFile'],'sourceSha256':sha(p),'sourceSheetSize':{'w':im.width,'h':im.height},
      'sourceRect':r,'logicalSize':a['logicalSize'],'transform':'exact original PNG/frame; unchanged RGBA; nearest-neighbor rendering only',
      'archiveSha256':A04SHA if pack=='A04' else None,'sourceStatus':'existing original reused; candidate placement not user-approved','publicUploadAllowed':False})
    return aid

def env(stem,name=None,collision=None,category='props',function='decor',pivot=None,render='ySort'):
    return reg('wi_'+stem,name or stem,ENV/(stem+'.png'),collision=collision,category=category,function=function,pivot=pivot,render=render)

# Complete original PNGs are copied byte-for-byte; crops are draw-time rects.
floor_warm=image(ENV/'floor_brick_warm.png');floor_terra=image(ENV/'floor_brick_terra.png')
floor_cobble=image(ENV/'floor_cobble_tan.png');floor_dark=image(ENV/'floor_dungeon_dark.png')
wall_cream=env('wall_cream_16x16','길드 회벽',collision=[box(-8,-16,16,16)],category='architecture',pivot=(8,16))
wall_timber=env('wall_timber_16x16','길드 목재 벽 하단',collision=[box(-8,-16,16,16)],category='architecture',pivot=(8,16))
wall_stone=env('wall_purple_stone_16x16','탑의 오래된 석벽',collision=[box(-8,-16,16,16)],category='architecture',pivot=(8,16))
wall_dark=env('wall_dungeon_dark_16x16','탑의 어두운 석벽 하단',collision=[box(-8,-16,16,16)],category='architecture',pivot=(8,16))
bookshelf=env('bookshelf_filled_32x32','책이 가득한 책장',collision=[box(-16,-12,32,12)])
empty_shelf=env('bookshelf_empty_32x32','낡은 빈 책장',collision=[box(-16,-12,32,12)])
counter=env('reception_counter_48x16','길드 접수대',collision=[box(-24,-15,48,16)])
notice=env('quest_board_pair','기존 의뢰 게시판',collision=[])
cabinet=env('drawer_cabinet_32x32','서류 서랍장',collision=[box(-16,-12,32,12)])
locker=env('locker_wood_16x32','개인 사물함',collision=[box(-8,-12,16,12)])
desk=env('desk_wood_48x16','나무 작업 책상',collision=[box(-24,-14,48,14)])
kitchen=env('kitchen_counter_48x32','작은 부엌',collision=[box(-24,-16,48,16)])
prep=env('kitchen_prep_32x20','부엌 준비대',collision=[box(-16,-12,32,12)])
pots=env('kitchen_pots_32x32','생활용 솥과 그릇',collision=[box(-12,-12,24,12)])
plant=env('potted_plant_16x32','실내 화분',collision=[box(-6,-8,12,8)])
barrel=env('barrel_16x16','작은 보관 통',collision=[box(-7,-10,14,10)])
crate=env('crate_16x16','나무 상자',collision=[box(-8,-12,16,12)])
bed_blue=env('bed_blue_16x32','여분의 파란 침상',collision=[box(-8,-24,16,24)])
bed_yellow=env('bed_yellow_16x32','모르드레드의 노란 침상',collision=[box(-8,-24,16,24)])
pillar=env('stone_pillar_16x48','길드 기둥',collision=[box(-7,-12,14,12)])
pillar_dark=env('stone_pillar_dark_16x48','탑의 기둥',collision=[box(-7,-12,14,12)])
banner_gold=env('banner_gold_16x32','길드 깃발',collision=[])
banner_purple=env('banner_purple_16x32','탑의 깃발',collision=[])
crystal=env('crystal_blue_16x16','기존 청색 수정 장식',collision=[box(-6,-7,12,7)])
weaponrack=env('weapon_rack_32x20','손님 장비 보관대',collision=[box(-16,-9,32,9)])

furn=a04('Environment/Props/Static/Furniture.png')
eso=a04('Environment/Props/Static/Esoteric.png')
woodtable=reg('wi_a04_wood_table','낡은 널판 탁자',furn,rect(0,16,48,32),collision=[box(-22,-15,44,15)],pack='A04')
bench=reg('wi_a04_bench','목재 긴 의자',furn,rect(96,464,48,16),collision=[box(-22,-8,44,8)],pack='A04')
chair=reg('wi_a04_chair','기존 목재 의자',furn,rect(112,480,16,32),collision=[box(-7,-9,14,9)],pack='A04')
window=reg('wi_a04_window','닫힌 작은 창',furn,rect(64,320,32,32),collision=[],pack='A04')
lantern=reg('wi_a04_lantern','기존 걸이 등불',furn,rect(176,448,16,32),collision=[],pack='A04')
door=reg('wi_a04_door','출입문',furn,rect(160,272,32,48),collision=[],category='architecture',function='building',pack='A04',anchors={'door':{'x':0,'y':-12},'interact':{'x':0,'y':-12}})
debris_a=reg('wi_a04_broken_planks','부서진 목재 잔해',furn,rect(80,592,32,32),collision=[],category='portal_event',pack='A04')
debris_b=reg('wi_a04_broken_beam','쓰러진 목재 조각',furn,rect(144,560,32,32),collision=[],category='portal_event',pack='A04')
alchemy=reg('wi_a04_alchemy','기존 연금술 실험대',a04('Environment/Structures/Stations/Alchemy/Alchemy_Table_01-Sheet.png'),rect(0,32,32,32),collision=[box(-15,-12,30,12)],pack='A04')
book_open=reg('wi_a04_open_book','바닥에 펼친 고서',eso,rect(0,160,16,16),collision=[],pack='A04',render='ground')
book_blue=reg('wi_a04_blue_book','두꺼운 푸른 고서',eso,rect(16,160,16,32),collision=[],pack='A04',render='ground')
scroll=reg('wi_a04_scroll','돌돌 말린 기록',eso,rect(0,128,16,16),collision=[],pack='A04',render='ground')
vials=reg('wi_a04_vial_rack','보관된 작은 유리병',eso,rect(80,16,32,16),collision=[box(-12,-6,24,6)],pack='A04')
belpina=reg('wi_existing_belpina_s','벨피나',ROOT/'project/public/assets/sd_sprites/npc_caretaker_b.png',rect(0,0,96,96),logical=(32,32),pivot=(16,32),collision=[box(-5,-6,10,6)],category='npc',function='npc',anchors={'interact':{'x':0,'y':28}})
adventurer=reg('wi_existing_first_adventurer_s','첫 모험가',ROOT/'project/public/assets/sd_sprites/adv_warrior.png',rect(0,0,96,96),logical=(32,32),pivot=(16,32),collision=[box(-5,-6,10,6)],category='npc',function='npc')
mordred=reg('wi_existing_mordred_s','모르드레드 · 기존 리치 원본',ROOT/'project/public/assets/godot_sprites/monsters/mon_lich.png',rect(0,0,16,16),logical=(32,32),pivot=(16,32),collision=[box(-6,-6,12,6)],category='npc',function='npc')
player_source=ROOT/'project/public/assets/sd_sprites/npc_manager.png'
player_key=image(player_source)
player={'image':player_key,'frameW':96,'frameH':96,'cols':4,'rows':1,'drawW':32,'drawH':32,'directions':{'S':0,'W':1,'N':2,'E':3}}

class Scene:
    def __init__(self,rid,name,floor_cells,spawn):
        self.rid=rid;self.floor=set(floor_cells);self.objects=[];self.interactions={};self.terrain=[];self.portals=[];self.waypoints={'entry':dict(zip(('x','y'),spawn))}
        self.doc={'schemaVersion':2,'regionId':rid,'revision':1,'status':'candidate','width':COLS,'height':ROWS,'tileSize':T,
          'ground':['stone_floor']*(COLS*ROWS),'elevation':[0]*(COLS*ROWS),'water':['none']*(COLS*ROWS),'path':['none']*(COLS*ROWS),
          'objects':self.objects,'transitions':[],'portals':self.portals,'spawn':dict(zip(('x','y'),spawn)),
          'settings':{'name':name,'environment':'interior','bgm':'','defaultSeason':'spring','defaultWeather':'clear','ambientLight':1},
          'requiredAssetVersions':{},'updatedAt':DATE,
          'notes':'WORLD-STORY-14-01 private interior subscene. Exact existing PNG reuse. Candidate collisionZones explicitly block the void; not water/height. Existing characters and official saves untouched. Source editor/game integration and user approval pending.'}
    def add(self,aid,x,y,iid=None,interaction=None,solid=True,state='candidate',label=None):
        aid=str(aid);a=ASSETS[aid];iid=iid or self.rid+'_'+aid+'_'+str(len(self.objects))
        o={'instanceId':iid,'assetId':aid,'assetVersion':1,'x':x,'y':y,'z':0,'direction':'S','layerGroup':a['layerGroup'],'label':label or a['name'],'solid':solid,'state':state}
        self.objects.append(o)
        if interaction:self.interactions[iid]=interaction
        return o
    def tile(self,key,tx,ty):self.terrain.append({'image':key,'rect':rect(0,0,16,16),'x':tx*T,'y':ty*T,'w':T,'h':T})
    def boundaries(self,top,bottom):
        walls=set()
        for x,y in self.floor:
            for dx,dy in [(0,-1),(0,1),(-1,0),(1,0)]:
                if (x+dx,y+dy) not in self.floor:walls.add((x+dx,y+dy))
        for x,y in sorted(walls,key=lambda p:(p[1],p[0])):
            # The exit alcove ends at a visible closed original door. No void passage.
            self.add(bottom,x*T+8,y*T+16,state='terrain-boundary')
            if (x,y+1) in self.floor:
                self.add(top,x*T+8,y*T,state='terrain-boundary')
    def void_zones(self):
        # Merge matching horizontal runs vertically; source contract has no void enum.
        runs=[]
        for y in range(ROWS):
            x=0
            while x<COLS:
                if (x,y) in self.floor:x+=1;continue
                a=x
                while x<COLS and (x,y) not in self.floor:x+=1
                runs.append((a,y,x-a))
        merged=[];active={}
        for y in range(ROWS):
            now={}
            for x,yy,w in runs:
                if yy!=y:continue
                key=(x,w)
                if key in active:
                    z=active[key];z['h']+=T
                else:
                    z={'id':self.rid+'_void_'+str(len(merged)),'x':x*T,'y':y*T,'w':w*T,'h':T,'z':0,'reason':'interior_void'};merged.append(z)
                now[key]=z
            active=now
        return merged
    def bundle(self):
        used={o['assetId'] for o in self.objects};aset=[ASSETS[x] for x in ASSETS if x in used]
        self.doc['requiredAssetVersions']={a['id']:a['version'] for a in aset}
        keys={a['source']['url'] for a in aset}|{t['image'] for t in self.terrain}|{player_key}
        return {'document':self.doc,'assets':aset,'images':{k:IMAGES[k] for k in IMAGES if k in keys},'terrainDraws':self.terrain,
          'interactions':self.interactions,'player':player,'collisionZones':self.void_zones(),'attachmentGroups':[],'portalBindings':[],
          'rendering':{'elevationVisualOffsetPx':0,'candidateCollisionExtension':'collisionZones world-pixel AABBs block outside interior; not part of source editor schema-v2'},
          'qa':{'waypoints':self.waypoints},'provenance':[p for p in PROVENANCE if p['assetId'] in used],
          'imageProvenance':[IMAGE_PROVENANCE[k] for k in IMAGES if k in keys],
          'candidateInfo':{'task':'WORLD-STORY-14-01','subscene':True,'originalArtReused':True,'newArtGenerated':False,'sourceGameIntegrationVerified':False,'browserPlayVerified':False,'userApproved':False,
            'originalQuestIdsPreserved':True,'characterArtStatus':'existing original frame reuse; no new character approval','currencyRewardDefinedHere':False}}

# GUILD HALL: central reception, west waiting tables, east domestic/work rooms.
hall_cells={(x,y) for y in range(20,44) for x in range(29,61)}|{(44,44),(45,44)}
hall=Scene('guild_hall','모험가 길드 · 첫 영업의 홀',hall_cells,(720,656))
for x,y in sorted(hall_cells,key=lambda p:(p[1],p[0])):
    key=floor_warm
    if y>=39 and 42<=x<=47:key=floor_cobble
    elif x>=54 and y<=27:key=floor_terra
    hall.tile(key,x,y)
hall.boundaries(wall_cream,wall_timber)
for x in [472,984]:
    for y in [352,688]:hall.add(pillar,x,y,state='terrain-boundary')
for x in [528,912]:hall.add(window,x,312,solid=False,state='terrain-boundary')
for x in [640,800]:hall.add(banner_gold,x,312,solid=False,state='terrain-boundary')
for x in [488,952]:hall.add(lantern,x,360,solid=False,state='terrain-boundary')
for x in [512,552,592]:hall.add(bookshelf,x,360)
hall.add(cabinet,640,360);hall.add(notice,800,360,solid=False)
hall.add(counter,696,408);hall.add(counter,744,408)
hall.add(belpina,720,372,'hall_belpina',{'kind':'npc','npcId':'caretaker_b','questIds':['q_g02_guild_cleanup_opening','q_g03_rescue_beastkin','q_g03_rescue_lost_child','q_g03_lilith_broken_altar'],
    'text':'벨피나: 홀에 남은 두 곳의 목재 잔해부터 정리하고 첫 모험가를 맞이해요.'})
hall.add(adventurer,760,456,'guild_hall_first_adventurer',{'kind':'npc','npcId':'first_adventurer','text':'첫 모험가: 접수 준비가 끝나면 첫 의뢰를 맡기겠습니다.',
    'onTalk':{'action':{'type':'talk_npc','targetId':'first_adventurer_served','amount':1},'once':True,
      'requiresObjective':{'questId':'q_g02_guild_cleanup_opening','objectiveId':'obj_clean_repair_2','minCount':2}}})
for x,y in [(544,472),(544,576)]:
    hall.add(woodtable,x,y);hall.add(bench,x,y+32);hall.add(chair,x-40,y-2);hall.add(chair,x+40,y-2)
hall.add(plant,488,424);hall.add(plant,616,632)
for x in [888,936]:hall.add(kitchen,x,360)
hall.add(prep,920,408);hall.add(pots,872,408)
hall.add(barrel,968,408);hall.add(crate,968,432);hall.add(crate,944,448)
for y in range(448,593,16):hall.add(wall_timber,856,y,state='terrain-boundary')
hall.add(bed_blue,904,556);hall.add(bed_blue,936,556);hall.add(cabinet,912,608);hall.add(locker,968,556)
hall.add(weaponrack,864,656);hall.add(plant,952,656)
hall.add(debris_a,632,544,'spot_wood_scrap_1',{'kind':'action','action':{'type':'restore_building','targetId':'guild_restoration','amount':1},'once':True,'removeOnCollect':True,'text':'홀의 부서진 목재 잔해를 정리했습니다.'},solid=False)
hall.add(debris_b,800,552,'spot_wood_scrap_2',{'kind':'action','action':{'type':'restore_building','targetId':'guild_restoration','amount':1},'once':True,'removeOnCollect':True,'text':'통로에 쓰러진 목재 조각을 정리했습니다.'},solid=False)
hall.add(door,720,716,'guild_hall_exit_door',{'kind':'door','portalId':'portal_guild_hall_to_estate','text':'길드 부지로 나갑니다.'},solid=False,state='terrain-boundary')
hall.portals.append({'id':'portal_guild_hall_to_estate','label':'길드 부지로','x':720,'y':704,'radiusPx':26,'targetRegionId':'guild_estate','targetSpawnX':720,'targetSpawnY':340,'direction':'S'})
hall.waypoints.update({'belpina_reception':{'x':720,'y':432},'first_adventurer':{'x':760,'y':480},'debris_1':{'x':640,'y':560},'debris_2':{'x':800,'y':576},'waiting_tables':{'x':600,'y':496},'kitchen':{'x':912,'y':440},'resting_nook':{'x':912,'y':624},'exit':{'x':720,'y':696}})

# LICH TOWER: stepped stone envelope, lived-in study, alchemy corner and bed nook.
def tower_span(y):
    if y in [17,18,43]:return (35,54)
    if y in [19,20,41,42]:return (33,56)
    return (31,58)
tower_cells={(x,y) for y in range(17,44) for x in range(*tower_span(y))}|{(44,44),(45,44)}
tower=Scene('lich_tower_interior','리치의 탑 · 모르드레드의 서재',tower_cells,(720,656))
for x,y in sorted(tower_cells,key=lambda p:(p[1],p[0])):
    key=floor_dark
    if 39<=x<=49 and 24<=y<=34:key=floor_cobble
    elif x<=36 and y>=34:key=floor_terra
    tower.tile(key,x,y)
tower.boundaries(wall_stone,wall_dark)
for x,y in [(544,352),(896,352),(528,656),(912,656)]:tower.add(pillar_dark,x,y,state='terrain-boundary')
for x in [592,640,688,736,784,832]:tower.add(bookshelf,x,336)
tower.add(empty_shelf,560,400);tower.add(bookshelf,560,448);tower.add(bookshelf,560,496)
for x in [640,784]:tower.add(banner_purple,x,280,solid=False,state='terrain-boundary')
tower.add(window,720,280,solid=False,state='terrain-boundary')
for x,y in [(576,352),(864,352),(520,608),(920,608)]:tower.add(lantern,x,y,solid=False,state='terrain-boundary')
tower.add(woodtable,720,432);tower.add(chair,672,432);tower.add(chair,768,432)
tower.add(mordred,720,480,'tower_mordred',{'kind':'npc','npcId':'lich_enchanter','questIds':['q_g03_recruit_lich'],
    'text':'모르드레드: 초원 연못에서 낚은 신선한 잉어가 필요하네. 엘레나의 의뢰를 가지고 왔나?'})
tower.add(alchemy,864,400);tower.add(alchemy,904,400);tower.add(cabinet,888,448)
tower.add(vials,888,472);tower.add(crystal,864,520);tower.add(crystal,904,520)
tower.add(book_open,624,416,solid=False);tower.add(book_blue,608,464,solid=False);tower.add(scroll,792,528,solid=False)
tower.add(bed_yellow,560,608);tower.add(cabinet,600,592);tower.add(locker,536,560)
tower.add(plant,616,640);tower.add(kitchen,832,592);tower.add(pots,872,608);tower.add(barrel,904,592)
tower.add(woodtable,792,640);tower.add(bench,792,672);tower.add(chair,840,640)
tower.add(crate,528,512);tower.add(crate,552,528)
tower.add(door,720,716,'lich_tower_interior_exit_door',{'kind':'door','portalId':'portal_lich_interior_to_exterior','text':'탑 바깥으로 나갑니다.'},solid=False,state='terrain-boundary')
target_file=OUT/'portal-targets.json'
targets=json.loads(target_file.read_text()) if target_file.exists() else {}
tower_target=targets.get('lich_tower',{'x':720,'y':432,'pending':True})
tower.portals.append({'id':'portal_lich_interior_to_exterior','label':'탑 바깥으로','x':720,'y':704,'radiusPx':26,'targetRegionId':'lich_tower','targetSpawnX':tower_target['x'],'targetSpawnY':tower_target['y'],'direction':'S'})
tower.waypoints.update({'mordred':{'x':720,'y':512},'bookcase':{'x':720,'y':360},'alchemy':{'x':856,'y':432},'bed_nook':{'x':584,'y':640},'tea_corner':{'x':800,'y':680},'exit':{'x':720,'y':696}})

def collide(bundle,x,y,r=5):
    if not(r<x<W-r and r<y<H-r):return 'bounds'
    for b in bundle['collisionZones']:
        if x+r>b['x'] and x-r<b['x']+b['w'] and y+r>b['y'] and y-r<b['y']+b['h']:return b['id']
    amap={a['id']:a for a in bundle['assets']}
    for o in bundle['document']['objects']:
        if o.get('solid') is False:continue
        for b in amap[o['assetId']]['collisionByDirection']['S']:
            bx=o['x']+b['offsetX'];by=o['y']+b['offsetY']
            if x+r>bx and x-r<bx+b['w'] and y+r>by and y-r<by+b['h']:return o['instanceId']
    return None

def route_qa(bundle):
    # Candidate geometry precheck only. Parent runs the actual world runtime.
    step=8;spawn=bundle['document']['spawn'];start=(round(spawn['x']/step),round(spawn['y']/step))
    reachable={start};q=deque([start]);cache={}
    while q:
        a=q.popleft()
        for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
            b=(a[0]+dx,a[1]+dy)
            if b in reachable:continue
            if b not in cache:cache[b]=collide(bundle,b[0]*step,b[1]*step) is None
            if cache[b]:reachable.add(b);q.append(b)
    routes={}
    for key,p in bundle['qa']['waypoints'].items():
        target=(round(p['x']/step),round(p['y']/step));routes[key]={'point':p,'reachable':target in reachable,'collision':collide(bundle,p['x'],p['y'])}
    blocked=[{'x':100,'y':100},{'x':720,'y':80},{'x':720,'y':800},{'x':300,'y':480},{'x':1200,'y':480}]
    result={'method':'local source-derived collision AABB + player 5px footprint, 8px cardinal BFS; not browser execution','spawnSafe':collide(bundle,spawn['x'],spawn['y']) is None,
      'routes':routes,'outsideVoidBlocked':all(collide(bundle,p['x'],p['y']) for p in blocked),'reachableSamples':len(reachable),'allRoutesReachable':all(x['reachable'] and not x['collision'] for x in routes.values())}
    if not(result['spawnSafe'] and result['outsideVoidBlocked'] and result['allRoutesReachable']):raise AssertionError(json.dumps(result,ensure_ascii=False))
    return result

def render(bundle,path,with_player=False):
    dst=Image.new('RGBA',(W,H),(24,21,27,255));imgs={k:Image.open(IMAGE_PATHS[k]).convert('RGBA') for k in bundle['images']};amap={a['id']:a for a in bundle['assets']}
    for t in bundle['terrainDraws']:
        r=t['rect'];im=imgs[t['image']].crop((r['x'],r['y'],r['x']+r['w'],r['y']+r['h'])).resize((t['w'],t['h']),Image.Resampling.NEAREST);dst.alpha_composite(im,(t['x'],t['y']))
    obs=bundle['document']['objects'];ordered=[o for o in obs if amap[o['assetId']]['renderPass']=='ground']+sorted([o for o in obs if amap[o['assetId']]['renderPass'] not in ['ground','foreground']],key=lambda o:o['y'])+[o for o in obs if amap[o['assetId']]['renderPass']=='foreground']
    for o in ordered:
        a=amap[o['assetId']];r=a['source']['rect'];im=imgs[a['source']['url']].crop((r['x'],r['y'],r['x']+r['w'],r['y']+r['h'])).resize((round(a['logicalSize']['w']),round(a['logicalSize']['h'])),Image.Resampling.NEAREST)
        dst.alpha_composite(im,(round(o['x']-a['pivot']['x']),round(o['y']-a['pivot']['y'])))
    if with_player:
        p=bundle['document']['spawn'];im=imgs[player_key].crop((0,0,96,96)).resize((32,32),Image.Resampling.NEAREST);dst.alpha_composite(im,(p['x']-16,p['y']-32))
    dst.convert('RGB').save(path)
    dst.crop((416,224,1024,752)).resize((1216,1056),Image.Resampling.NEAREST).convert('RGB').save(path.with_name(path.stem+'-room.png'))

reports={};outputs={}
for scene in [hall,tower]:
    b=scene.bundle();qa=route_qa(b);b['qa']['geometryPrecheck']=qa
    out=OUT/scene.rid;out.mkdir(exist_ok=True)
    save(out/'bundle.json',b);save(out/'map.json',b['document']);save(out/'asset-registry.json',b['assets']);save(out/'interactions.json',b['interactions']);save(out/'qa.json',qa);save(out/'source-provenance.json',b['provenance']);save(out/'image-provenance.json',b['imageProvenance'])
    render(b,out/(scene.rid+'.png'),True)
    reports[scene.rid]={'assetCount':len(b['assets']),'objectCount':len(b['document']['objects']),'imageCount':len(b['images']),'terrainDrawCount':len(b['terrainDraws']),'collisionZones':len(b['collisionZones']),
        'bundleSha256':sha(out/'bundle.json'),'mapSha256':sha(out/'map.json'),'qa':qa}
    outputs[scene.rid]=str((out/'bundle.json').relative_to(ROOT))
save(OUT/'interior-manifest.json',{'taskId':'WORLD-STORY-14-01','bundles':outputs,'reports':reports,
    'portalContract':{'guild_hall':{'incomingSpawn':{'x':720,'y':656},'exitPortal':{'x':720,'y':704},'outgoingTarget':{'regionId':'guild_estate','x':720,'y':340},'originalEstateDoor':{'x':720,'y':299}},
      'lich_tower_interior':{'incomingSpawn':{'x':720,'y':656},'exitPortal':{'x':720,'y':704},'outgoingTarget':{'regionId':'lich_tower',**tower_target}}},
    'questBindingNeeded':{'q_g03_recruit_lich':{'turnInNpcIds':['lich_enchanter']}},
    'verification':{'geometryPrecheck':True,'actualWorldRuntime':'pending parent test','originalGame':'not integrated','browser':'not tested','userApproval':False},
    'privateOriginalImages':True,'sourceProjectUnmodified':True})
print(json.dumps({'bundles':outputs,'summary':{rid:{k:v for k,v in report.items() if k!='qa'} for rid,report in reports.items()}},ensure_ascii=False,indent=2))
