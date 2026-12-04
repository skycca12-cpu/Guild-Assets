"""WORLD-STORY-14-01 — owner-local, source-pixel world candidate.

14 authored exterior regions and two separate story interiors.  All terrain is
drawn from the owner's supplied original atlases.  This is not a generated
illustration or a production-map replacement.  Public reproducible code must
never be accompanied by its private source PNGs / embedded-image bundles.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import base64, copy, hashlib, io, json, math, os, random, shutil

ROOT=Path(os.environ.get('WORLD_STORY_WORKSPACE',Path(__file__).resolve().parent)).resolve()
OUT=ROOT/'world_candidate'; OUT.mkdir(exist_ok=True)
SPR=OUT/'sprites';SPR.mkdir(exist_ok=True)
MAPS=OUT/'maps';MAPS.mkdir(exist_ok=True)
VIEWS=OUT/'views';VIEWS.mkdir(exist_ok=True)
T=16;W=1440;H=1008;COLS=90;ROWS=63
STAMP='2026-12-04T21:00:00+09:00'
images={};assets={};provenance=[];regions={}
PACK_ROOT={'A01':ROOT/'sources/A01','A02':ROOT/'building_work/A02','A03':ROOT/'sources/A03','A04':ROOT/'building_work/A04','USER_GAME':ROOT/'project'}
PACK_SHA={'A01':'1307ddf193b5d6b1f0ff93c78dce2d793b4fa471d805eaa2164d072ce449afde','A02':'844756ba8c456caa4d3fe3e4431768771021b053ad21424720d723323c570b59','A03':'d9c829c02df3096bdc876e9865d5e95f79593c25b642de47aa869dcf844c5a5f','A04':'d704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b'}
A04='Pixel Crawler - Free Pack/Environment/'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,d):Path(p).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8')
def b64(p):return 'data:image/png;base64,'+base64.b64encode(Path(p).read_bytes()).decode()
def box(x,y,w,h):return {'offsetX':x,'offsetY':y,'w':w,'h':h}
def inside(x,y,p):
    hit=False
    for (ax,ay),(bx,by) in zip(p,p[1:]+p[:1]):
        if (ay>y)!=(by>y) and x<(bx-ax)*(y-ay)/(by-ay)+ax:hit=not hit
    return hit
def distance(x,y,p):
    best=1e9
    for (ax,ay),(bx,by) in zip(p,p[1:]):
        dx=bx-ax;dy=by-ay;den=dx*dx+dy*dy
        u=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/den)) if den else 0
        best=min(best,math.hypot(x-ax-u*dx,y-ay-u*dy))
    return best
def ellipse(x,y,e,pad=0):
    cx,cy,rx,ry=e
    return ((x-cx)/(rx+pad))**2+((y-cy)/(ry+pad))**2<1

def merge_bundle(b,region_id=None,prefix=''):
    b=copy.deepcopy(b);mapping={}
    for key,value in b.pop('images',{}).items():
        new=key
        if new in images and images[new]!=value:new=prefix+'/'+key
        images[new]=value;mapping[key]=new
    for a in b['assets']:
        a['source']['url']=mapping.get(a['source']['url'],a['source']['url'])
        for s in a.get('directionalSprites',{}).values():s['url']=mapping.get(s['url'],s['url'])
        if a['id'] in assets:assert assets[a['id']]==a,'Asset ID collision: '+a['id']
        assets[a['id']]=copy.deepcopy(a)
    for d in b['terrainDraws']:d['image']=mapping.get(d['image'],d['image'])
    b['player']['image']=mapping.get(b['player']['image'],b['player']['image'])
    rid=region_id or b['document']['regionId'];b['document']['regionId']=rid
    b['rendering']={'elevationVisualOffsetPx':0}
    b['candidateInfo']={'id':'WORLD-STORY-14-01','approved':False,'actualGameIntegration':False,'reusedCandidate':prefix or None}
    regions[rid]=b
    return b

estate=merge_bundle(json.loads((ROOT/'candidate/bundle.json').read_text()),'guild_estate','GUILD-ESTATE-STORY-01')
meadow=merge_bundle(json.loads((ROOT/'meadow_candidate/bundle.json').read_text()),'sunlit_meadow','SUNLIT-MEADOW-STORY-01')
PLAYER=copy.deepcopy(meadow['player'])
TILE='terrain/bluexel-tileset.png';SOIL='terrain/pixel-crawler-floors.png';GRASS_EDGE='terrain/original-grass-edges.png';SHORE='terrain/original-shore-edges.png'
for key in [TILE,SOIL,GRASS_EDGE,SHORE]:assert key in images,key

def crop(aid,name,pack,file,rect,logical=None,pivot=None,collision=None,function='decor',category='props',render='ySort'):
    original=PACK_ROOT[pack]/file
    src=Image.open(original).convert('RGBA');x,y,w,h=rect
    assert 0<=x<x+w<=src.width and 0<=y<y+h<=src.height,(aid,rect,src.size)
    im=src.crop((x,y,x+w,y+h));assert im.getbbox(),aid
    dest=SPR/(aid+'.png');im.save(dest);key='world/sprites/'+dest.name;images[key]=b64(dest)
    divisor=1 if pack in ['A04','USER_GAME'] else 2
    lw,lh=logical or (w/divisor,h/divisor);px,py=pivot or (lw/2,lh-2)
    a={'id':aid,'version':1,'name':name,'category':category,'tags':['원본 재사용','세계 후보'],
       'source':{'pack':pack,'file':file,'url':key,'hash':sha(dest)},'licenseStatus':'local_allowed','approvalStatus':'unverified',
       'logicalSize':{'w':lw,'h':lh},'originalSize':{'w':w,'h':h},'pivot':{'x':px,'y':py},
       'supportedDirections':['S'],'allowFlipX':False,'directionalSprites':{'S':{'url':key}},
       'collisionByDirection':{'S':collision or []},'elevationPolicy':{'blocksMovement':bool(collision),'minElevation':0,'maxElevation':3},
       'renderPass':render,'layerGroup':'structures' if function in ['building','fence','stair'] else 'foliage_props',
       'functionType':function,'implementationStatus':'pending'}
    assets[aid]=a
    provenance.append({'id':aid,'pack':pack,'zipSha256':PACK_SHA.get(pack),'file':file,'fileSha256':sha(original),
       'sourceRect':dict(zip(('x','y','w','h'),rect)),'logicalSize':a['logicalSize'],'transform':'exact unchanged source crop; nearest-neighbor logical scale','approvalStatus':'unverified'})
    return aid

# Genuine original structural states, not recolour variants invented by this builder.
PINE=crop('world_pine_a04','산악 침엽수','A04',A04+'Props/Static/Trees/Model_02/Size_03.png',(0,0,48,80),pivot=(24,76),collision=[box(-5,-7,10,10)],function='tree',category='nature')
PINE2=crop('world_pine_young_a04','작은 침엽수','A04',A04+'Props/Static/Trees/Model_02/Size_02.png',(0,0,32,48),pivot=(16,45),collision=[box(-4,-6,8,9)],function='tree',category='nature')
BARE=crop('world_bare_tree_a04','잎이 떨어진 고목','A04',A04+'Props/Static/Trees/Model_01/Size_03.png',(96,0,48,96),pivot=(24,92),collision=[box(-6,-7,12,10)],function='tree',category='nature')
WILTED=crop('world_wilted_tree_a04','잎이 마르는 나무','A04',A04+'Props/Static/Trees/Model_03/Size_03.png',(64,0,64,144),pivot=(32,139),collision=[box(-5,-8,10,11)],function='tree',category='nature')
ANCIENT=crop('world_old_tree_a04','오래 자란 큰 나무','A04',A04+'Props/Static/Trees/Model_03/Size_03.png',(0,0,64,144),pivot=(32,139),collision=[box(-6,-8,12,11)],function='tree',category='nature')
GUARDIAN=crop('world_stone_guardian_a01','수호 골렘의 원본 석상 임시 표현','A01','Texture/TX Props.png',(440,16,48,80),pivot=(12,39),collision=[box(-8,-7,16,10)],function='monster',category='story')
PILLAR=crop('world_stone_pillar_a01','옛 석주','A01','Texture/TX Props.png',(352,172,32,80),pivot=(8,39),collision=[box(-6,-9,12,12)],category='ruins')
BROKEN=crop('world_broken_pillar_a01','부러진 석주','A01','Texture/TX Props.png',(416,192,32,64),pivot=(8,30),collision=[box(-6,-7,12,10)],category='ruins')
TABLET=crop('world_stone_record_a01','오래된 돌 기록','A01','Texture/TX Props.png',(224,176,32,48),pivot=(8,23),collision=[box(-6,-5,12,7)],category='ruins')
RUBBLE=crop('world_stone_rubble_a01','풍화된 바위무더기','A01','Texture/TX Props.png',(0,424,64,56),pivot=(16,24),collision=[box(-12,-9,24,12)],category='ruins')
ARCH=crop('world_old_arch_a01','무너진 길의 석문','A01','Texture/TX Struct.png',(408,24,80,72),pivot=(20,35),collision=[box(-18,-30,8,32),box(10,-30,8,32)],category='ruins')
VINE=crop('world_vines_bramble_a02','덩굴 장애의 원본 덤불 임시 표현','A02','Textures/TX Village Props.png',(352,568,64,40),pivot=(16,19),collision=[box(-14,-6,28,9)],category='nature')
DRY_GRASS=crop('world_dry_grass_a04','마른 고사리','A04',A04+'Props/Static/Vegetation.png',(96,272,16,16),pivot=(8,14),category='nature')
CRYSTAL=crop('world_rock_crystal_a04','원본 푸른 수정','A04',A04+'Props/Static/Rocks.png',(144,272,16,32),pivot=(8,31),collision=[box(-5,-5,10,8)],category='resources')
REDROCK=crop('world_canyon_boulder_a04','붉은 암석','A04',A04+'Props/Static/Rocks.png',(32,16,32,32),pivot=(16,30),collision=[box(-11,-10,22,13)],category='nature')
GREYROCK=crop('world_slate_boulder_a04','회색 암석','A04',A04+'Props/Static/Rocks.png',(128,16,32,32),pivot=(16,30),collision=[box(-11,-10,22,13)],category='nature')
HERB=crop('world_herb_a03','신선한 약초','A03','TopDownEnvironments/Decorations.png',(160,384,16,16),pivot=(4,7),category='gatherable',function='resource')
CLOVER=crop('world_clover_a03','양지 클로버 · 원본 작은 잎','A03','TopDownEnvironments/Decorations.png',(144,384,16,16),pivot=(4,7),category='gatherable',function='resource')
ELENA=crop('world_npc_elena_existing','엘레나 · 승인 시트 재사용','USER_GAME','public/assets/sd_v2/elena_v2_sheet.png',(0,0,96,96),logical=(32,32),pivot=(16,31),collision=[box(-4,-5,8,7)],function='npc',category='npc')
KAREN=crop('world_npc_karen_existing','카렌 · 기존 게임 시트','USER_GAME','public/assets/sd_sprites/npc_scouter.png',(0,0,96,96),logical=(32,32),pivot=(16,31),collision=[box(-4,-5,8,7)],function='npc',category='npc')
LILITH=crop('world_npc_lilith_existing','리리스 · 기존 게임 시트','USER_GAME','public/assets/sd_sprites/npc_receptionist_c.png',(0,0,96,96),logical=(32,32),pivot=(16,31),collision=[box(-4,-5,8,7)],function='npc',category='npc')
DWARF=crop('world_npc_dwarf_existing_mapping','보린 · 원본 게임의 임시 팔라딘 매핑','USER_GAME','public/assets/sd_sprites/adv_paladin.png',(0,0,96,96),logical=(32,32),pivot=(16,31),collision=[box(-4,-5,8,7)],function='npc',category='npc')
SMITH=crop('world_npc_smith_existing_mapping','작업장 주민 · 기존 전사 시트','USER_GAME','public/assets/sd_sprites/adv_warrior.png',(0,0,96,96),logical=(32,32),pivot=(16,31),collision=[box(-4,-5,8,7)],function='npc',category='npc')
FARMER=crop('world_npc_farmer_existing_mapping','하롤드 · 기존 농부 매핑','USER_GAME','public/assets/sd_sprites/adv_archer.png',(0,0,96,96),logical=(32,32),pivot=(16,31),collision=[box(-4,-5,8,7)],function='npc',category='npc')
ELDER=crop('world_npc_elder_existing_mapping','마렌 · 기존 마을 주민 매핑','USER_GAME','public/assets/sd_sprites/adv_cleric.png',(0,0,96,96),logical=(32,32),pivot=(16,31),collision=[box(-4,-5,8,7)],function='npc',category='npc')
TREES=[f'meadow_tree_a01_{i}' for i in (1,2,3)]
BUSHES=[f'meadow_bush_a01_{i}' for i in range(1,7)]
GRASSES=[f'meadow_grass_a03_{i}' for i in range(1,5)]
FLOWERS=[f'meadow_flower_a03_{i}' for i in range(1,5)]
ROCKS=[f'meadow_moss_rock_a03_{i}' for i in range(1,4)]

structure_defs=[]
structure_file=OUT/'structure-assets/structure-assets.json'
if structure_file.exists():
    structure_defs=json.loads(structure_file.read_text())
    if isinstance(structure_defs,dict):structure_defs=structure_defs.get('assets',structure_defs.get('structures',[]))
    shadow_file=structure_file.parent/'ground-shadow-assets.json'
    if shadow_file.exists():structure_defs+=json.loads(shadow_file.read_text())
    for a in structure_defs:
        p=structure_file.parent/a['file'];key='world/structures/'+p.name;images[key]=b64(p)
        lw,lh=a['logicalSize']['w'],a['logicalSize']['h']
        obj={'id':a['id'],'version':1,'name':a['name'],'category':'architecture','tags':['원본 모듈 조립','후보'],
             'source':{'pack':a['sourceParts'][0]['pack'],'file':a['file'],'url':key,'hash':sha(p)},
             'licenseStatus':'local_allowed','approvalStatus':'unverified','logicalSize':a['logicalSize'],'originalSize':dict(zip(('w','h'),Image.open(p).size)),
             'pivot':a['pivot'],'supportedDirections':['S'],'allowFlipX':False,'directionalSprites':{'S':{'url':key}},
             'collisionByDirection':a['collisionByDirection'],'elevationPolicy':{'blocksMovement':bool(a['collisionByDirection']['S']),'minElevation':0,'maxElevation':3},
             'renderPass':a.get('renderPass','ySort'),'layerGroup':'structures','functionType':a.get('functionType','building'),'implementationStatus':'pending'}
        if a.get('door'):
            dx=a['door']['x']-a['pivot']['x'];dy=a['door']['y']-a['pivot']['y'];obj['anchorsByDirection']={'S':{'door':{'x':dx,'y':dy},'interact':{'x':dx,'y':dy+8}}}
        assets[a['id']]=obj;provenance.append(a)
def structure(part):
    result=[a['id'] for a in structure_defs if part in a['id'] and not a.get('shadowForAssetId')]
    if not result:raise ValueError('Required original structure not built: '+part)
    return result[0]

WANG={0:(0,0),1:(256,32),2:(288,32),3:(64,64),4:(288,64),6:(32,32),7:(320,32),8:(256,64),9:(96,32),11:(224,32),12:(64,0),13:(224,64),14:(320,64),15:(64,32)}
WATER_WANG={0:(64,320),1:(256,352),2:(288,352),3:(64,288),4:(288,384),6:(96,320),7:(320,352),8:(256,384),9:(32,320),11:(224,352),12:(64,352),13:(224,384),14:(320,384)}
GRASS_TILES=[(64,32),(64,96),(64,832)]
SOIL_TILES=[(176,160),(192,160),(208,160),(176,176),(192,176),(208,176)]
STONE_TILES=[(96,160),(112,160),(128,160),(96,176),(112,176),(128,176)]
# Alpha-only isolation of the original A03 dirt side of its own grass/dirt
# autotiles. Reuse these unchanged dirt pixels over mountain stone.
road_original=Image.open(PACK_ROOT['A03']/'TopDownEnvironments/Tileset.png').convert('RGBA').crop((0,0,352,128))
road_removed=0
for yy in range(road_original.height):
    for xx in range(road_original.width):
        rr,gg,bb,aa=road_original.getpixel((xx,yy))
        if aa and gg>rr+12 and gg>bb+20:road_original.putpixel((xx,yy),(rr,gg,bb,0));road_removed+=1
road_original.save(SPR/'world_original_dirt_edges.png');DIRT_EDGE='world/terrain/original-dirt-edges.png';images[DIRT_EDGE]=b64(SPR/'world_original_dirt_edges.png')
provenance.append({'id':'world_original_dirt_edges','pack':'A03','file':'TopDownEnvironments/Tileset.png','sourceRect':{'x':0,'y':0,'w':352,'h':128},'transform':'alpha-only isolation of original grass pixels, RGB unchanged; exact original dirt border','alphaRemovedPixels':road_removed,'approvalStatus':'unverified'})

class Region:
    def __init__(self,rid,name,theme,spawn,routes,hills=None,lakes=None,clearings=None):
        self.id=rid;self.name=name;self.theme=theme;self.spawn=spawn;self.routes=routes;self.hills=hills or [];self.lakes=lakes or [];self.clearings=clearings or []
        self.rng=random.Random(int(hashlib.sha256(rid.encode()).hexdigest()[:12],16))
        self.ground=['meadow_grass']*(COLS*ROWS);self.elev=[0]*(COLS*ROWS);self.water=['none']*(COLS*ROWS);self.path=['none']*(COLS*ROWS)
        self.draws=[];self.objects=[];self.interactions={};self.portals=[];self.transitions=[];self.reserved=[];self.qa={};self.cliffs=set();self.stairs=[];self.ambiguous=[]
        self.guardians=[];self.guardianChallenge=None
        for z,poly in self.hills:
            for ty in range(ROWS):
                for tx in range(COLS):
                    if inside(tx*T+8,ty*T+8,poly):self.elev[ty*COLS+tx]=max(z,self.elev[ty*COLS+tx])
    def level(self,x,y):return self.elev[max(0,min(ROWS-1,int(y//T)))*COLS+max(0,min(COLS-1,int(x//T)))]
    def route_dist(self,x,y):return min((distance(x,y,p) for p,r in self.routes),default=1e9)
    def road(self,x,y):return any(distance(x,y,p)<r for p,r in self.routes)
    def lake(self,x,y,pad=0):return any(ellipse(x,y,e,pad) for e in self.lakes)
    def reserve(self,x,y,w,h):self.reserved.append((x,y,w,h))
    def protected(self,x,y,pad=0):
        return self.route_dist(x,y)<38+pad or self.lake(x,y,20+pad) or any(a-pad<x<a+w+pad and b-pad<y<b+h+pad for a,b,w,h in self.reserved) or (int(x//T),int(y//T)) in self.cliffs
    def draw(self,rect,x,y,w=16,h=16,key=TILE):self.draws.append({'image':key,'rect':dict(zip(('x','y','w','h'),rect)),'x':int(x),'y':int(y),'w':w,'h':h})
    def add(self,aid,x,y,iid=None,label=None,interaction=None,solid=True,state='candidate',z=None):
        a=assets[aid];iid=iid or f'{self.id}__{aid}_{len(self.objects):04d}'
        o={'instanceId':iid,'assetId':aid,'assetVersion':1,'x':round(x),'y':round(y),'z':self.level(x,y) if z is None else z,'direction':'S','layerGroup':a['layerGroup'],'label':label or a['name'],'solid':solid,'state':state}
        self.objects.append(o)
        if interaction:self.interactions[iid]=interaction
        return o
    def mark(self,name,x,y):self.qa[name]={'x':x,'y':y}
    def sign(self,x,y,label,text,iid=None):return self.add('meadow_sign_a02',x,y,iid,label,{'kind':'sign','text':text})
    def building(self,aid,x,y,iid,label,text):
        o=self.add(aid,x,y,iid,label,{'kind':'door','text':text})
        a=assets[aid];sz=a['logicalSize'];p=a['pivot'];self.reserve(x-p['x']-18,y-p['y']-12,sz['w']+36,sz['h']+44)
        self.mark(iid+'_approach',x+assets[aid].get('anchorsByDirection',{}).get('S',{}).get('door',{}).get('x',0),y+24)
        for shadow in structure_defs:
            if shadow.get('shadowForAssetId')==aid:self.add(shadow['id'],x,y,iid+'_shadow',solid=False,state='attached:'+iid)
        for group in meadow.get('attachmentGroups',[]):
            if group['parentAssetId']==aid:self.add(group['childAssetId'],x,y,iid+'_shadow',solid=False,state='attached:'+iid)
        return o
    def stair(self,x,edge_y,from_z=0):
        tx=x//T;cy=edge_y//T
        for col in [tx,tx+1]:
            for row in range(cy-3,cy):self.elev[row*COLS+col]=from_z+1
            for row in [cy,cy+1]:self.elev[row*COLS+col]=from_z
            self.transitions.append({'id':f'{self.id}_stair_{col}_{cy}','from':from_z,'to':from_z+1,'cellX':col,'cellY':cy,'direction':'N','kind':'stairs'})
        self.stairs.append((x,edge_y,from_z));self.mark(f'stair_{x}_{edge_y}_low',x+16,edge_y+24);self.mark(f'stair_{x}_{edge_y}_high',x+16,edge_y-32)
    def terrain(self):
        grasssrc=Image.open(io.BytesIO(base64.b64decode(images[TILE].split(',')[1]))).convert('RGBA')
        plain=[]
        for sy in range(0,1088,32):
            for sx in range(0,352,32):
                pix=list(grasssrc.crop((sx,sy,sx+32,sy+32)).get_flattened_data())
                if pix.count((97,165,63,255))>=800 and all(a==255 and g>r+12 and g>b+20 for r,g,b,a in pix):plain.append((sx,sy))
        # Original grass edges also wrap broad clearings; this keeps every path connected.
        def exposed(x,y):
            if self.road(x,y):return True
            if self.theme in ['mountain','mine','dwarf']:
                return (x>320 and y<830) if self.theme=='mountain' else (180<x<1280 and 100<y<850)
            if self.theme=='dying':return x>680+66*math.sin(y/150)
            if self.theme=='tower':return ellipse(x,y,(720,440,390,330))
            return any(ellipse(x,y,e) for e in self.clearings)
        for ty in range(ROWS):
            for tx in range(COLS):
                x=tx*T;y=ty*T;i=ty*COLS+tx
                mask=sum(bit for bit,px,py in [(1,x,y),(2,x+T,y),(4,x+T,y+T),(8,x,y+T)] if not exposed(px,py))
                if mask not in WANG:self.ambiguous.append((tx,ty,'soil'));mask=15
                if mask==15:
                    sx,sy=self.rng.choice(plain);self.draw((sx,sy,32,32),x,y)
                else:
                    if self.theme in ['mountain','mine','dwarf']:sx,sy=self.rng.choice(STONE_TILES);self.ground[i]='mountain_rock'
                    elif self.theme=='tower':sx,sy=self.rng.choice(STONE_TILES);self.ground[i]='stone_floor'
                    else:sx,sy=self.rng.choice(SOIL_TILES);self.ground[i]='dirt' if self.theme!='dying' else 'cursed_soil'
                    self.draw((sx,sy,16,16),x,y,key=SOIL)
                    if mask:
                        gx,gy=WANG[mask];self.draw((gx,gy,32,32),x,y,key=GRASS_EDGE)
                if self.road(x+8,y+8):self.path[i]='forest_trail' if self.theme in ['forest','deep','altar','dying'] else 'dirt_path'
                if self.theme in ['mountain','mine','dwarf','dying','tower']:
                    rm=sum(bit for bit,px,py in [(1,x,y),(2,x+T,y),(4,x+T,y+T),(8,x,y+T)] if not self.road(px,py))
                    if rm not in WANG:rm=0 if self.road(x+8,y+8) else 15
                    if rm!=15:
                        dx,dy=WANG[rm];self.draw((dx,dy,32,32),x,y,key=DIRT_EDGE)
        # True original-water shore atlas, globally phased and corner-connected.
        for ty in range(ROWS):
            for tx in range(COLS):
                x=tx*T;y=ty*T
                gm=sum(bit for bit,px,py in [(1,x,y),(2,x+T,y),(4,x+T,y+T),(8,x,y+T)] if not self.lake(px,py))
                if gm==15:continue
                if gm not in WATER_WANG:self.ambiguous.append((tx,ty,'water'));continue
                sx,sy=WATER_WANG[gm];self.draw((64,320,32,32),x,y)
                if gm:self.draw((sx,sy-288,32,32),x,y,key=SHORE)
                if self.lake(x+8,y+8):self.water[ty*COLS+tx]='shallow_water' if gm else 'deep_water';self.path[ty*COLS+tx]='none'
        # Native stone/grass cliff lips and solid south faces. Exact stair edge is the only height connection.
        for ty in range(ROWS):
            for tx in range(COLS):
                z=self.elev[ty*COLS+tx]
                if not z:continue
                def lo(xx,yy):return 0<=xx<COLS and 0<=yy<ROWS and self.elev[yy*COLS+xx]<z
                n=lo(tx,ty-1);s=lo(tx,ty+1);w=lo(tx-1,ty);e=lo(tx+1,ty)
                side=('n' if n else 's' if s else '')+('w' if w else 'e' if e else '')
                if side:
                    side=side if 'terrain/hill-edge-'+side+'.png' in images else 's' if s else 'n' if n else 'w' if w else 'e'
                    self.draw((0,0,32,32),tx*T,ty*T,key='terrain/hill-edge-'+side+'.png')
                if s and ty+1<ROWS:
                    if any(tx in [sx//T,sx//T+1] and ty+1==edge//T and z==low+1 for sx,edge,low in self.stairs):continue
                    suffix='sw' if w else 'se' if e else 's';self.cliffs.add((tx,ty+1));self.path[(ty+1)*COLS+tx]='none'
                    self.add('meadow_cliff_'+suffix,tx*T,(ty+1)*T,f'{self.id}_cliff_{tx}_{ty+1}',z=z-1,state='terrain-boundary')
        for x,edge,low in self.stairs:self.add('meadow_stair_stone_n',x,edge-32,f'{self.id}_stairs_{x}_{edge}',z=low,state='terrain-connection')
    def paving(self,poly,kind='cobble'):
        # Reuse a real original full stone tile; no painted polygons.
        for ty in range(ROWS):
            for tx in range(COLS):
                x=tx*T+8;y=ty*T+8
                if inside(x,y,poly) and not self.lake(x,y):
                    self.draw((96+(tx+ty)%3*16,160,16,16),tx*T,ty*T,key=SOIL);self.ground[ty*COLS+tx]='stone_floor';self.path[ty*COLS+tx]='cobble_path'
    def field(self,x,y,w,h):
        self.reserve(x-24,y-36,w+48,h+60)
        for yy in range(y,y+h,T):
            for xx in range(x,x+w,T):self.draw((0,0,32,32),xx,yy);self.ground[(yy//T)*COLS+xx//T]='farmland'
        for j,yy in enumerate(range(y+14,y+h,24)):
            for i,xx in enumerate(range(x+12,x+w-4,24)):self.add(['meadow_carrot_a04','meadow_beet_a04','meadow_cabbage_a04'][(i//3+j//3)%3],xx,yy,solid=False)
        for xx in range(x,x+w+1,36):self.add('meadow_fence_horizontal_a04',xx,y-8)
        for yy in range(y+24,y+h,32):self.add('meadow_fence_vertical_a04',x-10,yy);self.add('meadow_fence_vertical_a04',x+w+8,yy)
    def populate(self,density=1):
        rng=self.rng;points=[]
        def wooded(x,y):
            margin=x<112+25*math.sin(y/90) or x>1328+22*math.sin(y/108) or y<102+26*math.cos(x/105) or y>936+23*math.sin(x/137)
            if self.theme in ['forest','deep']:return margin or self.route_dist(x,y)>100 and not any(ellipse(x,y,e,24) for e in self.clearings)
            if self.theme in ['dying','tower']:return margin or self.route_dist(x,y)>130 and not any(ellipse(x,y,e,30) for e in self.clearings)
            if self.theme in ['mountain','mine','dwarf']:return margin or x<310 and self.route_dist(x,y)>90
            return margin
        attempts=19000 if self.theme in ['forest','deep','dying'] else 13000
        for _ in range(attempts):
            x=rng.randint(5,W-5);y=rng.randint(20,H-4)
            if not wooded(x,y) or self.protected(x,y,8):continue
            spacing=32 if self.theme in ['forest','deep'] else 52 if self.theme in ['dying','tower'] else 36
            if any((x-a)**2+(y-b)**2<spacing**2 for a,b in points):continue
            points.append((x,y))
            if self.theme in ['mountain','mine','dwarf']:aid=rng.choice([PINE,PINE,PINE2])
            elif self.theme in ['dying','tower']:
                aid=rng.choice(TREES) if self.theme=='dying' and x<430 else WILTED if self.theme=='dying' and x<800 else BARE
            elif self.theme=='deep' and rng.random()<.13:aid=ANCIENT
            else:aid=rng.choice(TREES)
            self.add(aid,x,y,state='protected')
        # Deliberate clumps, separated from all approach rectangles and paths.
        for _ in range(int(700*density)):
            x=rng.randint(100,W-100);y=rng.randint(110,H-65)
            if self.protected(x,y,-14):continue
            if self.theme in ['mountain','mine','dwarf'] and x>320:
                if rng.random()<.23:self.add(rng.choice([REDROCK if self.id=='mountain_foothills' else GREYROCK]+ROCKS),x,y)
                continue
            patch=(math.sin(x/78)+math.cos(y/64)+math.sin((x+y)/113))>1.05
            if not patch and rng.random()>.12:continue
            dry=self.theme=='tower' or self.theme=='dying' and x>700
            if rng.random()<.18:self.add(rng.choice(BUSHES) if not dry else rng.choice([BARE,ROCKS[0]]),x,y,state='protected')
            else:self.add(DRY_GRASS if dry else rng.choice(GRASSES+FLOWERS),x,y,solid=False)
        for e in self.lakes:
            cx,cy,rx,ry=e
            for _ in range(80):
                a=rng.random()*math.tau;x=cx+math.cos(a)*(rx+rng.uniform(-2,16));y=cy+math.sin(a)*(ry+rng.uniform(-2,12))
                if self.route_dist(x,y)<30:continue
                self.add(rng.choice(GRASSES[:2]),x,y,solid=False,z=0)
            for _ in range(12):
                a=rng.random()*math.tau;r=rng.uniform(.65,.91);self.add('meadow_lily_a03',cx+math.cos(a)*rx*r,cy+math.sin(a)*ry*r,solid=False,z=0)
    def finish(self):
        used={o['assetId'] for o in self.objects}
        doc={'schemaVersion':2,'regionId':self.id,'revision':1,'status':'candidate','width':COLS,'height':ROWS,'tileSize':T,
             'ground':self.ground,'elevation':self.elev,'water':self.water,'path':self.path,'transitions':self.transitions,'objects':self.objects,'portals':self.portals,
             'spawn':{'x':self.spawn[0],'y':self.spawn[1]},'settings':{'name':self.name,'environment':self.theme,'bgm':'','defaultSeason':'spring','defaultWeather':'clear','ambientLight':1},
             'requiredAssetVersions':{x:1 for x in sorted(used)},'updatedAt':STAMP,
             'notes':'WORLD-STORY-14-01 private candidate. Authored layout from region-plan + V3 topology. Original source pixels. Candidate spatial bindings do not grant production/user approval.'}
        attachment_groups=copy.deepcopy(meadow.get('attachmentGroups',[]))
        for a in structure_defs:
            if a.get('shadowForAssetId'):attachment_groups.append({'parentAssetId':a['shadowForAssetId'],'childAssetId':a['id'],'offset':{'x':0,'y':0},'role':'shadow'})
        b={'document':doc,'assets':[assets[x] for x in sorted(used)],'terrainDraws':self.draws,'player':PLAYER,'interactions':self.interactions,
           'attachmentGroups':attachment_groups,'portalBindings':[],'rendering':{'elevationVisualOffsetPx':0},'qa':{'waypoints':self.qa,'ambiguousCorners':self.ambiguous},
           'candidateInfo':{'id':'WORLD-STORY-14-01','approved':False,'actualGameIntegration':False}}
        if self.guardians:b['guardians']=self.guardians;b['guardianChallenge']=self.guardianChallenge
        regions[self.id]=b;return b

def trail(points,width=16):return (points,width)
def grove(r,center,n=7,pine=False):
    cx,cy,rx,ry=center;placed=[]
    for _ in range(n*70):
        if len(placed)>=n:break
        a=r.rng.random()*math.tau;s=math.sqrt(r.rng.random());x=cx+rx*math.cos(a)*s;y=cy+ry*math.sin(a)*s
        if r.protected(x,y,0) or any(math.hypot(x-xx,y-yy)<34 for xx,yy in placed):continue
        placed.append((x,y));r.add(PINE if pine else r.rng.choice(TREES),x,y,state='protected')
def ruin_cluster(r,x,y,full=False):
    r.reserve(x-60,y-55,130,110)
    r.add(PILLAR,x-44,y-12);r.add(BROKEN,x+42,y+12);r.add(ROCKS[2],x+16,y+26)
    if full:r.add(structure('ruined_stone_gateway'),x,y-36)
    for j in range(12):r.add(r.rng.choice(GRASSES+FLOWERS),x+r.rng.randint(-48,56),y+r.rng.randint(-10,45),solid=False)

# OAKVALLEY — a small inhabited square with back gardens and four visible roads.
r=Region('oakvalley_village','오크밸리 마을 · 길과 생활의 중심','village',(320,136),[
    trail([(320,0),(320,208),(400,320),(560,448),(720,496)],23),
    trail([(0,704),(192,704),(352,624),(528,560),(720,496)],21),
    trail([(720,496),(928,432),(1120,352),(1280,288),(1440,288)],21),
    trail([(720,496),(832,624),(1024,752),(1120,848),(1120,1008)],20),
    trail([(456,400),(528,432),(624,456)],12),trail([(880,344),(880,416)],12),
    trail([(1040,600),(928,608),(832,624)],13),trail([(384,720),(528,720),(624,640),(720,496)],12),
    trail([(880,824),(928,784),(1024,752)],12)],clearings=[(720,496,120,90)])
r.terrain();r.paving([(592,432),(720,400),(832,432),(864,528),(784,592),(656,592),(576,528)])
r.building(structure('village_inn'),432,376,'village_inn','마을 여관','광장 옆 여관. 간판과 화분은 실제 원본 소품입니다. 실내 영업은 이번 후보 범위 밖입니다.')
r.building(structure('village_shop'),848,328,'village_shop','오크밸리 가게','현재는 원본 소품으로 구성한 가게 외관입니다. 최종 상점 종류와 상품 수는 확정하지 않았어요.')
r.building(structure('stone_workshop'),1056,576,'village_workshop','마을 작업장','길 아래 작은 작업장. 새 거래나 제작 보상은 추가하지 않았어요.')
r.building('meadow_farmhouse_a04',368,696,'village_home_west','서쪽 집','마을 주민의 작은 집. 낮은 울타리 안에 생활 소품이 남아 있어요.')
r.building('meadow_farmhouse_a04',864,800,'village_home_south','남쪽 집','남쪽 길가의 집. 옛 전쟁터로 향하는 길이 창가 아래로 이어집니다.')
r.add('meadow_roofed_well_a02',720,480,'village_well','광장 우물',{'kind':'inspect','text':'여관과 가게 사이, 주민들이 모이는 공동 우물입니다.'});r.reserve(680,418,80,90)
r.add('meadow_bank_bench_a01',624,552);r.add('meadow_bank_bench_a01',804,552)
r.add('meadow_notice_a02',672,426,'village_notice','마을 소문 게시판',{'kind':'action','storyFlag':'villagerCluesHeard','text':'예전엔 서쪽 외곽 숲으로 사냥꾼과 약초꾼이 다녔지만, 굵은 가시 덩굴이 길을 덮었대요. 오래된 유적도 남아 있지요. 도끼나 철검 같은 날붙이로 덩굴을 쳐낼 수 있을 거예요.'})
r.add(ELENA,790,470,'village_elena','엘레나',{'kind':'npc','npcId':'receptionist_a','questIds':['q_g03_rescue_lost_child','q_g03_recruit_lich'],'text':'초원 연못 주변을 살펴봐 주세요. 그리고 숲길에 관한 이야기는 광장 게시판에서 들을 수 있어요.','onTalk':{'storyFlag':'villagerCluesHeard'}})
r.add(SMITH,1024,616,'village_tool_seller','작업장 도구 판매인',{'kind':'npc','npcId':'settler_plot_blacksmith_stall','questIds':[],'text':'막힌 덩굴을 치우려면 도끼가 필요합니다. 도끼 가격 15G는 기존 기획의 잠정값을 사용했어요.','shopItems':[{'itemId':'tool_axe','quantity':1,'priceGold':15,'label':'도끼','source':'project/src/game/economyBalanceConfig.ts:111','balanceStatus':'provisional'}]})
r.add(ELDER,600,566,'village_maren','마렌',{'kind':'npc','npcId':'vil_maren','questIds':[],'text':'예전엔 외곽 숲으로 약초꾼이 자주 드나들었지. 이제 굵은 덩굴이 길을 덮었어. 작업장 도끼로 쳐낼 수 있을 걸세.','onTalk':{'storyFlag':'villagerCluesHeard'}})
for aid,x,y in [('meadow_cart_a02',944,372),('estate_a01_crate',965,351),('estate_barrel_a02',976,365),('meadow_bucket_a02',742,495),('meadow_logs_a02',1120,598),('meadow_hay_bale_a02',316,726)]:r.add(aid,x,y)
for x in range(300,445,36):r.add('meadow_fence_horizontal_a04',x,740)
for cx,cy in [(480,412),(868,364),(368,752),(840,832)]:
    for i in range(10):r.add(FLOWERS[i%4],cx+r.rng.randint(-20,20),cy+r.rng.randint(-8,8),solid=False)
r.sign(284,170,'길드 부지','북서쪽 길 → 길드 부지');r.sign(170,738,'햇살 초원','서쪽 들길 → 햇살 초원');r.sign(1232,328,'산기슭','북동쪽 길 → 산기슭');r.sign(1152,858,'옛 전쟁터','남동쪽 길 → 옛 전쟁터')
for p in [(520,740,65,60),(992,244,65,52),(1216,672,55,70),(224,456,65,70)]:grove(r,p,6)
r.mark('town_square',720,552);r.mark('elena',790,496);r.mark('tool_seller',1024,642);r.mark('rumor_board',672,450);r.populate(.8);r.finish()

# FARM / RANCH / LAKE — a broad shore rather than a duplicated meadow hill.
r=Region('meadow_farm_lake','농장·목장·호수 · 넓은 물가의 하루','farm_lake',(1264,376),[
    trail([(1440,376),(1200,376),(1040,400),(848,400),(704,352),(496,352),(400,304)],20),
    trail([(496,352),(384,464),(288,528),(272,704),(368,800)],16),
    trail([(704,352),(736,448),(768,480),(784,496)],13),trail([(384,464),(240,432)],12),
    trail([(704,352),(704,256)],12)],lakes=[(980,720,342,225)])
r.terrain();r.building('meadow_farmhouse_a04',384,280,'lake_farmhouse','호숫가 농가','햇살 초원 남서쪽의 큰 농가. 플레이어 길드 부지와는 별도 지역입니다.')
r.building('meadow_barn_a04',240,408,'lake_barn','큰 목장 축사','원본 축사와 목초지를 재사용했습니다. 양·소·닭 원본 아트는 확보되지 않아 동물처럼 꾸민 대체 도형은 배치하지 않았어요.')
r.field(576,192,256,112)
r.add('meadow_scarecrow_a04',800,226);r.add('meadow_roofed_well_a02',472,304)
for x in range(160,521,36):
    if not 232<x<304:r.add('meadow_fence_horizontal_a04',x,704)
    r.add('meadow_fence_horizontal_a04',x,528)
for y in range(560,704,32):r.add('meadow_fence_vertical_a04',146,y);r.add('meadow_fence_vertical_a04',530,y)
r.reserve(128,510,426,222)
for i,(x,y) in enumerate([(192,490),(224,498),(272,472),(520,344),(536,358)]):r.add('meadow_hay_stack_a02' if i%2 else 'meadow_hay_bale_a02',x,y)
r.add('meadow_cart_a02',448,392);r.add('meadow_bucket_a02',492,320)
r.add('meadow_bank_bench_a01',748,510,'lake_bench','호숫가 쉼터',{'kind':'inspect','text':'물가와 먼 축사가 한 화면에 들어오는 자리입니다. 이 지역의 물고기 표는 기획상 아직 미정이라 새 어종 보상은 만들지 않았어요.'})
r.sign(816,482,'넓은 호수','햇살 초원의 작은 연못과 다른, 목장 옆 넓은 호수입니다.');r.sign(1280,412,'햇살 초원으로','동쪽 길 → 햇살 초원')
for x,y in [(188,248),(248,218),(192,322),(528,816),(432,848),(340,852),(604,136)]:
    if not r.protected(x,y):r.add(r.rng.choice(TREES),x,y,state='protected')
for i,(x,y) in enumerate([(585,548),(602,650),(644,832),(1318,708),(1200,937)]):r.add('meadow_shore_boulder_a01',x,y)
r.mark('pasture_gate',272,732);r.mark('lake_view',784,512);r.mark('farm_path',496,368);r.populate(1.15);r.finish()

# OUTER FOREST — living green forest, only a few old walls, no seal/Lilith reveal.
r=Region('outer_forest','외곽 숲 · 다시 열린 약초꾼의 길','forest',(720,896),[
    trail([(720,1008),(720,848),(592,728),(528,608),(624,488),(560,352),(672,224),(720,96),(720,0)],15),
    trail([(528,608),(400,536),(320,400),(368,320),(560,352)],11),
    trail([(624,488),(800,528),(896,656),(960,752),(848,816),(720,848)],11)],
    lakes=[(1128,376,100,70)],clearings=[(624,488,100,90),(336,392,90,80),(960,744,85,75)])
r.terrain();ruin_cluster(r,336,364)
r.add(BROKEN,376,416,'outer_old_wall','덩굴에 묻힌 돌벽',{'kind':'action','storyFlag':'outerRuinsObserved','once':True,'text':'오래된 돌벽과 녹슨 장비의 흔적입니다. 숲이 옛 싸움의 자리를 덮고 있어요. 봉인의 이름이나 문양은 아직 보이지 않습니다.'})
r.add('meadow_fallen_log_a03',864,740);r.add('meadow_existing_wild_berry',968,772,'outer_berry','숲의 열매',{'kind':'resource','resourceId':'wild_berry','amount':1,'cooldownSeconds':24,'action':{'type':'forage','targetId':'north_forest_trail','amount':1},'text':'길 옆에서 열매를 채집했어요. 이 숲에서는 벌목하지 않습니다.'})
for i,(x,y) in enumerate([(632,532),(396,456),(858,644)]):r.add(HERB,x,y,f'outer_herb_{i}','숲 약초',{'kind':'resource','resourceId':'ing_herb_leaf','amount':1,'cooldownSeconds':24,'action':{'type':'forage','targetId':'north_forest_trail','amount':1},'text':'신선한 약초 잎을 얻었어요.'},solid=False)
r.sign(752,866,'햇살 초원','남쪽 길 → 두 언덕 사이의 햇살 초원');r.sign(752,130,'깊은 숲','북쪽 → 깊은 숲. 쓰러진 돌벽 사이로 오래된 길이 이어집니다.')
r.mark('outer_ruins',376,442);r.mark('hidden_berry',960,800);r.mark('forest_crossing',624,488);r.populate(1.7);r.finish()

# DEEP FOREST — tall old trees, an overgrown arch and an indirect seal record.
r=Region('deep_forest','깊은 숲 · 나무 아래 남은 기록','deep',(720,896),[
    trail([(720,1008),(720,880),(608,816),(480,688),(480,560),(640,496),(816,384),(752,288),(576,240),(432,160),(320,96),(320,0)],14),
    trail([(480,688),(320,672),(240,560),(304,448),(480,432),(640,496)],10),
    trail([(816,384),(960,400),(1040,528),(960,624),(816,656),(720,736),(608,816)],11)],
    lakes=[(1104,768,150,98),(192,256,90,66)],clearings=[(640,496,150,115),(304,520,75,90),(960,528,90,90)])
r.terrain();ruin_cluster(r,648,456,True);ruin_cluster(r,976,518)
r.add(TABLET,704,476,'deep_seal_record','이끼 아래 돌 기록',{'kind':'action','storyFlag':'deepForestClue','once':True,'text':'풍화된 기록에는 숲 안쪽의 봉인 장치가 암시되어 있습니다. 전쟁의 흔적 사이로 제단에 이르는 길을 읽었어요.'})
r.add(ANCIENT,560,416,state='protected');r.add(ANCIENT,848,296,state='protected');r.reserve(520,280,84,144)
r.add('meadow_fallen_log_a03',280,568);r.add('meadow_bank_bench_a01',336,536,'deep_rest','폐허의 쉼터',{'kind':'inspect','text':'나무뿌리가 오래된 의자를 감싸고 있습니다. 숲을 조사하되, 불필요한 전투나 벌목을 강요하지 않는 우회로예요.'})
for i,(x,y) in enumerate([(384,512),(904,572),(744,448)]):r.add(HERB,x,y,f'deep_herb_{i}','깊은 숲 약초',{'kind':'resource','resourceId':'ing_herb_leaf','amount':1,'cooldownSeconds':24,'action':{'type':'forage','targetId':'deep_forest','amount':1},'text':'제단에서 쓸 수 있을 만큼 신선한 약초입니다.'},solid=False)
r.sign(352,144,'숲 안쪽 돌길','북서쪽 돌길 → 부서진 제단');r.mark('deep_record',704,502);r.mark('ruin_arch',648,496);r.mark('western_hideaway',336,560);r.populate(1.9);r.finish()

# BROKEN ALTAR — two routes, two actual statue-based sentries, physical cover.
altar_poly=[(352,160),(480,96),(928,96),(1088,192),(1088,448),(1024,560),(864,560),(720,544),(592,560),(416,560),(352,480)]
r=Region('broken_lilith_altar','부서진 리리스의 제단 · 두 수호자의 사이','altar',(720,896),[
    trail([(720,1008),(720,848),(624,752),(496,688),(496,608),(496,528),(560,448),(624,352),(720,320)],12),
    trail([(720,848),(848,752),(960,672),(960,608),(960,528),(880,448),(816,352),(720,320)],12),
    trail([(496,640),(720,672),(960,640)],10)],hills=[(1,altar_poly)],clearings=[(720,352,230,170),(720,752,90,75)])
r.stair(480,560);r.stair(944,560);r.terrain();r.paving([(544,240),(896,240),(944,352),(864,464),(576,464),(512,352)])
r.add(structure('ancient_seal_platform'),720,288,'altar_seal','봉인 장치',{'kind':'seal','requiresStoryFlags':['deepForestClue'],'action':{'type':'talk_npc','targetId':'broken_altar_clue','amount':1},'text':'수호자들을 피해 봉인 장치에 도달했어요. 봉인과 이어진 리리스의 흔적을 확인합니다.'})
r.reserve(480,224,512,336)
for x,y in [(560,416),(640,392),(800,392),(880,416),(608,304),(832,304)]:r.add(PILLAR,x,y)
for x,y in [(424,368),(1016,368),(416,512),(1024,512)]:r.add(BROKEN,x,y)
r.add(GUARDIAN,640,464,'altar_guardian_west','서쪽 수호 골렘 · 원본 석상 임시 표현');r.add(GUARDIAN,832,352,'altar_guardian_east','동쪽 수호 골렘 · 원본 석상 임시 표현')
r.guardians=[{'instanceId':'altar_guardian_west','path':[{'x':608,'y':464},{'x':816,'y':464}],'speed':19,'detectRadius':82},
             {'instanceId':'altar_guardian_east','path':[{'x':848,'y':352},{'x':688,'y':352}],'speed':16,'detectRadius':78}]
r.guardianChallenge={'sealInstanceId':'altar_seal','minApproachDistance':180,'requiresStoryFlags':['deepForestClue'],'artStatus':'Two unchanged A01 stone-statue PNGs represent candidate guardians; walking animation and unique golem art unapproved.'}
r.add(LILITH,772,270,'altar_lilith','리리스',{'kind':'npc','npcId':'receptionist_c','questIds':['q_g03_lilith_broken_altar'],'requiresStoryFlags':['altarSealDisarmed'],'text':'으음… 약초가 있으면 일어날 수 있을 것 같아.'})
r.sign(752,818,'싸우지 말고 돌아가기','수호 골렘은 두 기입니다. 기둥을 엄폐물로 삼아 봉인 장치에 다가가세요. 들키면 입구로 물러납니다.');r.mark('seal_approach',720,318);r.mark('lilith_approach',772,300);r.mark('west_cover',528,432);r.mark('east_cover',912,432);r.populate(.9);r.finish()

# MOUNTAIN FOOTHILLS — one broad ledge, red rocks and a waterside detour.
foothill_poly=[(768,0),(1440,0),(1440,480),(1264,496),(1136,480),(960,480),(864,448),(784,384),(736,224)]
r=Region('mountain_foothills','산기슭 · 붉은 돌과 첫 오르막','foothills',(144,704),[
    trail([(0,704),(208,704),(400,656),(592,624),(752,608),(928,560),(928,464),(1008,368),(1120,224),(1120,0)],20),
    trail([(592,624),(528,496),(448,400),(352,400)],12),trail([(928,560),(1104,624),(1200,752)],11)],
    hills=[(1,foothill_poly)],lakes=[(592,832,184,82)],clearings=[(448,400,125,90)])
r.stair(912,480);r.terrain()
for x,y in [(336,368),(472,432),(832,408),(1008,504),(1200,528),(1296,752),(1040,184),(1216,272)]:r.add(REDROCK,x,y)
r.add('meadow_bank_bench_a01',736,768,'foothill_water_view','산 아래 물가',{'kind':'inspect','text':'초원의 풀이 붉은 암석과 자갈로 바뀌는 경계예요. 광맥과 물고기 수치는 본편 시스템의 결정을 기다립니다.'})
r.sign(224,736,'오크밸리','서쪽 → 오크밸리 마을');r.sign(1160,184,'산길','계단 위 북쪽 → 산길');r.sign(368,432,'산 아래 쉼터','드워프 광부들이 쉬어 갔던 작은 자리입니다.')
for e in [(336,264,80,72),(1216,608,62,62),(1040,128,55,48)]:grove(r,e,6,True)
r.mark('resting_rock',368,456);r.mark('foothill_lake',752,748);r.populate(.9);r.finish()

# MOUNTAIN PASS — a genuine three-level switchback, not a road through cliffs.
pass_l1=[(192,96),(736,96),(736,0),(1440,0),(1440,480),(1328,672),(1168,752),(928,720),(800,688),(736,640),(640,640),(640,736),(400,736),(272,672),(192,544)]
pass_l2=[(800,0),(1280,0),(1280,176),(1264,352),(1200,400),(1072,432),(800,416),(736,368),(736,240)]
r=Region('mountain_pass','산길 · 세 높이의 굽은 능선','mountain',(720,896),[
    trail([(720,1008),(720,896),(576,848),(528,784),(528,704),(528,592),(704,528),(896,520),(1040,480),(1040,400),(1120,288),(1120,0)],18),
    trail([(528,592),(384,544),(320,400),(416,320)],11),trail([(1120,288),(1200,256)],10)],hills=[(1,pass_l1),(2,pass_l2)])
r.stair(512,736,0);r.stair(1024,432,1);r.terrain()
for x,y in [(432,640),(592,640),(704,576),(928,584),(1184,480),(1200,216),(320,368),(1280,624),(816,320)]:r.add(GREYROCK,x,y)
for x,y in [(336,480),(384,288),(768,608),(960,208),(1232,320),(864,784),(160,784)]:
    if not r.protected(x,y):r.add(PINE,x,y,state='protected')
r.add('meadow_bank_bench_a01',432,320,'pass_overlook','능선 쉼터',{'kind':'inspect','text':'길 아래 산기슭이 내려다보이는 쉼터입니다. 능선을 건너뛰지 않고 두 돌계단으로 높이를 바꿉니다.'})
r.sign(752,884,'산기슭','남쪽 → 산기슭');r.sign(1152,160,'드워프 폐광촌','높은 능선 북쪽 → 드워프 폐광촌');r.mark('ridge_overlook',432,344);r.populate(.65);r.finish()

# DWARF SETTLEMENT — partly abandoned stone dwellings around a cold workshop.
dwarf_poly=[(160,0),(1440,0),(1440,432),(1264,512),(1152,576),(960,624),(736,640),(496,640),(352,608),(224,512),(160,352)]
r=Region('dwarf_ruin_village','드워프 폐광촌 · 불 꺼진 용광로','dwarf',(384,896),[
    trail([(384,1008),(384,848),(448,768),(528,704),(528,608),(640,544),(816,496),(1040,432),(1216,320),(1440,320)],19),
    trail([(640,544),(512,464),(400,384)],12),trail([(816,496),(816,384),(896,320)],12),
    trail([(1040,432),(1104,536)],12)],hills=[(1,dwarf_poly)])
r.stair(512,640);r.terrain();r.paving([(560,448),(784,400),(928,432),(944,544),(736,608),(576,576)])
r.building(structure('stone_workshop'),672,448,'dwarf_workshop','불 꺼진 대장간','광산이 막힌 뒤 불을 끈 작업장입니다. 복원·생산 경제는 이번 후보에서 새 보상으로 확정하지 않았어요.')
r.building(structure('stone_workshop'),400,360,'dwarf_empty_house','비어 있는 석조 집','문 앞에 광부의 짐이 남아 있습니다. 주민들은 대부분 이곳을 떠났어요.')
r.building('meadow_barn_a04',896,296,'dwarf_storehouse','광석 창고','광부들이 함께 쓰던 창고입니다. 외관과 원본 도구만 재사용했어요.')
r.add(DWARF,768,552,'dwarf_borin','드워프 보린',{'kind':'npc','npcId':'npc_dwarf_father','questIds':[],'text':'막힌 갱도 안쪽은 위험하네. 리리스의 봉인을 풀었다 해도 우리 가족의 경고부터 들어 주게.','onTalk':{'storyFlag':'dwarfFamilyWarningSeen'}})
r.add('meadow_cart_a02',1000,468);r.add('estate_a01_crate',936,332);r.add('estate_barrel_a02',920,336);r.add('meadow_logs_a02',748,444)
ruin_cluster(r,1120,576)
for x,y in [(304,528),(1008,272),(1232,544),(1200,224),(736,208)]:r.add(GREYROCK,x,y)
r.sign(416,832,'산길','남쪽 계단 → 산길');r.sign(1272,354,'막힌 광산','동쪽 → 광산 입구. 이곳의 경고와 리리스의 해금은 별개 상태로 보존됩니다.')
r.mark('borin',768,578);r.mark('empty_forge',656,480);r.populate(.55);r.finish()

# MINE ENTRANCE — exterior shaft and physical access, without fake 50-floor progress.
mine_poly=[(272,0),(1440,0),(1440,448),(1264,496),(1120,480),(928,480),(800,448),(592,448),(384,384),(272,240)]
r=Region('mine_entrance','광산 입구 · 잠든 갱도의 문','mine',(144,704),[
    trail([(0,704),(224,704),(384,672),(560,640),(736,608),(960,560),(960,448),(960,368)],22),
    trail([(560,640),(512,528),(400,480)],12),trail([(736,608),(848,704),(1040,752)],11)],hills=[(1,mine_poly)])
r.stair(944,480);r.terrain();r.paving([(880,304),(1040,304),(1072,400),(1008,448),(912,448),(864,400)])
r.building(structure('mine_entrance'),960,352,'mine_shaft','봉인된 광산 입구','실제 갱도 원본입니다. 리리스 영입과 드워프 경고는 검사하지만, 이 파일에는 본편 50층 전투·채광 엔진이 포함되어 있지 않습니다.')
r.interactions['mine_shaft']={'kind':'inspect','requiresStoryFlags':['underground_mine_unlocked','dwarfFamilyWarningSeen'],'text':'리리스의 해금과 드워프의 경고를 확인했습니다. 광산 입구까지의 동선이 연결되었습니다. 50층 내부 탐험은 본편 광산 엔진 연결 전이며, 방문만으로 깊이·처치 보상을 지급하지 않습니다.'}
for x,y in [(368,496),(432,512),(592,480),(736,456),(816,336),(1104,352),(1184,464),(1296,608),(1136,776),(1024,816)]:r.add(GREYROCK,x,y)
for x,y in [(904,396),(1040,392),(1080,424)]:r.add('estate_a01_crate',x,y)
r.add('meadow_cart_a02',544,558);r.add('meadow_logs_a02',432,528)
r.sign(256,736,'폐광촌으로','서쪽 → 드워프 폐광촌');r.sign(1000,544,'갱도 경고','리리스의 해금과 드워프 가족의 경고를 모두 확인하세요. 내부 50층을 이 입구 방문으로 완료 처리하지 않습니다.')
r.mark('shaft_approach',960,384);r.mark('old_camp',528,592);r.populate(.55);r.finish()

# OLD BATTLEFIELD — eroded fortifications swallowed by small plants, not fresh war.
r=Region('ancient_battlefield','옛 전쟁터 · 풀에 묻힌 성벽','battlefield',(320,136),[
    trail([(320,0),(320,192),(448,304),(592,416),(720,512),(896,592),(1120,688),(1440,704)],17),
    trail([(448,304),(304,416),(272,576),(416,704),(640,720),(720,512)],11),
    trail([(896,592),(1008,464),(1104,304)],11)],
    lakes=[(720,816,120,58)],clearings=[(592,416,185,110),(1104,304,110,85),(320,576,100,80)])
r.terrain();ruin_cluster(r,600,384,True);ruin_cluster(r,312,544);ruin_cluster(r,1096,280,True)
r.add(TABLET,680,456,'battlefield_record','풍화된 전쟁 기록',{'kind':'inspect','text':'전투가 끝난 지 오래된 자리입니다. 풀과 이끼가 성벽의 틈을 메웠고, 남동쪽에는 서서히 죽어가는 숲이 이어집니다.'})
r.add('meadow_cart_a02',432,672,'battlefield_cart','버려진 수레',{'kind':'inspect','text':'수레 곁의 오래된 짐은 전쟁이 아주 오래전 일임을 보여 줍니다. 새 유물 보상은 기획에 없으므로 지급하지 않아요.'})
for x,y in [(520,376),(560,360),(648,376),(736,400),(1128,328),(1152,352),(296,608),(360,608)]:r.add(BROKEN,x,y)
for x,y in [(480,352),(784,440),(1024,344),(480,744),(896,832)]:r.add('meadow_fallen_log_a03',x,y)
r.sign(352,170,'오크밸리','북서쪽 → 오크밸리 마을');r.sign(1248,738,'죽어가는 숲','동쪽 → 점차 죽어가는 숲. 먼 곳에서 탑의 지붕이 보일 때가 있습니다.')
for e in [(216,736,72,50),(976,784,70,56),(856,288,76,52)]:grove(r,e,6)
r.mark('old_record',680,480);r.mark('overgrown_court',312,576);r.mark('forgotten_cart',432,704);r.populate(1.3);r.finish()

# DYING FOREST — original leafy / sparse / bare structures, no palette filter.
r=Region('dying_forest','점차 죽어가는 숲 · 잎이 사라지는 길','dying',(144,704),[
    trail([(0,704),(256,704),(432,624),(576,544),(768,512),(960,432),(1120,288),(1120,0)],15),
    trail([(432,624),(400,464),(528,352),(704,336),(768,512)],10),
    trail([(960,432),(1088,528),(1184,672),(1120,784),(960,800),(832,672),(768,512)],11)],
    clearings=[(576,544,110,80),(1120,752,100,85)])
r.terrain();ruin_cluster(r,1056,744)
r.add(TABLET,960,752,'dying_trace','마력이 남은 돌',{'kind':'inspect','text':'서쪽의 건강한 나무에서 동쪽의 마른 가지까지, 숲의 변화가 길을 따라 이어집니다. 정화 방법이나 새로운 치료 보상은 아직 정해져 있지 않습니다.'})
for x,y in [(928,544),(1152,704),(1200,736),(1072,304),(960,272)]:r.add(CRYSTAL,x,y)
for x,y in [(672,384),(744,608),(824,384)]:r.add(WILTED,x,y,state='protected')
r.add('meadow_fallen_log_a03',376,464);r.sign(216,736,'옛 전쟁터','서쪽 → 옛 전쟁터');r.sign(1152,160,'리치의 탑','북쪽 → 리치의 탑. 탑 안에는 아직 누군가 살고 있습니다.')
r.mark('forest_gradient',576,544);r.mark('magic_trace',960,778);r.populate(1.4);r.finish()

# LICH TOWER — tall silhouette, stone approach, signs of its eccentric resident.
tower_poly=[(384,112),(512,64),(912,64),(1056,144),(1088,400),(1024,496),(880,560),(688,560),(512,528),(400,432)]
r=Region('lich_tower','리치의 탑 · 불 켜진 서재','tower',(1120,896),[
    trail([(1120,1008),(1120,864),(992,784),(848,704),(720,640),(720,528),(720,448)],18),
    trail([(848,704),(1008,608),(1168,576)],10),trail([(720,640),(544,704),(416,672)],10)],hills=[(1,tower_poly)],clearings=[(720,440,160,110)])
r.stair(704,560);r.terrain();r.paving([(608,368),(832,368),(880,480),(816,528),(624,528),(576,448)])
r.building(structure('lich_tower'),720,416,'lich_tower_door','모르드레드의 탑','닫힌 것 같던 탑의 문 안쪽에서 책장이 넘어가는 소리가 들립니다. 문으로 들어가 서재를 둘러볼 수 있어요.')
r.add('meadow_bank_bench_a01',1152,576,'tower_outside_seat','탑 바깥 휴식 자리',{'kind':'inspect','text':'위압적인 탑 아래 의자가 놓여 있어요. 탑 주인도 가끔 책을 들고 밖에 나오는 모양입니다.'})
r.add('estate_a01_crate',816,452);r.add('estate_barrel_a02',840,460)
for x,y in [(480,384),(944,368),(576,528),(976,496),(352,672)]:r.add(BROKEN,x,y)
for x,y in [(416,336),(1008,304),(1200,624)]:r.add(CRYSTAL,x,y)
r.sign(1152,856,'죽어가는 숲','남쪽 → 점차 죽어가는 숲');r.mark('tower_door',720,448);r.mark('tower_living_trace',1152,600);r.populate(.85);r.finish()

# Bind every planned edge in both directions, plus separately authored interiors.
def pair(a,aid,ax,ay,ad,b,bid,bx,by,bd,asafe,bsafe,label_a,label_b,gate=None):
    pa={'id':aid,'label':label_a,'x':ax,'y':ay,'radiusPx':27,'targetRegionId':b,'targetPortalId':bid,'targetSpawnX':bsafe[0],'targetSpawnY':bsafe[1],'direction':ad}
    pb={'id':bid,'label':label_b,'x':bx,'y':by,'radiusPx':27,'targetRegionId':a,'targetPortalId':aid,'targetSpawnX':asafe[0],'targetSpawnY':asafe[1],'direction':bd}
    if gate:pa['requireStoryFlag']=gate
    regions[a]['document']['portals'].append(pa);regions[b]['document']['portals'].append(pb)
for b in regions.values():b['document']['portals']=[]
estate['interactions']['estate_village_sign']['text']='오른쪽 길 → 오크밸리 마을. 출구에서 E를 누르면 이동할 수 있어요.'
estate_object_map={o['instanceId']:o for o in estate['document']['objects']}
for iid,it in estate['interactions'].items():
    if it.get('kind')=='clear':
        it['removeOnCollect']=True
        o=estate_object_map.get(iid)
        if o and assets[o['assetId']]['functionType']=='tree':it['requiresAnyItem']=['tool_axe']
pair('guild_estate','estate_to_village',1384,520,'E','oakvalley_village','village_to_estate',320,64,'N',(1304,520),(320,136),'오크밸리 마을','길드 부지')
pair('oakvalley_village','village_to_meadow',80,704,'W','sunlit_meadow','meadow_to_village',1360,376,'E',(160,704),(1264,376),'햇살 초원','오크밸리 마을')
pair('sunlit_meadow','meadow_to_farm_lake',80,704,'W','meadow_farm_lake','farm_lake_to_meadow',1360,376,'E',(160,704),(1264,376),'농장·목장·호수','햇살 초원')
pair('sunlit_meadow','meadow_to_outer',688,24,'N','outer_forest','outer_to_meadow',720,944,'S',(688,96),(720,896),'외곽 숲','햇살 초원','vinesClearedFlag')
pair('outer_forest','outer_to_deep',720,48,'N','deep_forest','deep_to_outer',720,944,'S',(720,128),(720,896),'깊은 숲','외곽 숲')
pair('deep_forest','deep_to_altar',320,48,'N','broken_lilith_altar','altar_to_deep',720,944,'S',(320,128),(720,896),'부서진 리리스의 제단','깊은 숲')
pair('oakvalley_village','village_to_foothills',1360,288,'E','mountain_foothills','foothills_to_village',80,704,'W',(1264,288),(144,704),'산기슭','오크밸리 마을')
pair('mountain_foothills','foothills_to_pass',1120,48,'N','mountain_pass','pass_to_foothills',720,944,'S',(1120,128),(720,896),'산길','산기슭')
pair('mountain_pass','pass_to_dwarf',1120,48,'N','dwarf_ruin_village','dwarf_to_pass',384,944,'S',(1120,128),(384,896),'드워프 폐광촌','산길')
pair('dwarf_ruin_village','dwarf_to_mine',1360,320,'E','mine_entrance','mine_to_dwarf',80,704,'W',(1264,320),(144,704),'광산 입구','드워프 폐광촌')
pair('oakvalley_village','village_to_battlefield',1120,944,'S','ancient_battlefield','battlefield_to_village',320,64,'N',(1120,864),(320,136),'옛 전쟁터','오크밸리 마을')
pair('ancient_battlefield','battlefield_to_dying',1360,704,'E','dying_forest','dying_to_battlefield',80,704,'W',(1264,704),(144,704),'죽어가는 숲','옛 전쟁터')
pair('dying_forest','dying_to_tower',1120,48,'N','lich_tower','tower_to_dying',1120,944,'S',(1120,128),(1120,896),'리치의 탑','죽어가는 숲')

# Source quests attach to real actors / resources on the copied meadow only.
def extra(rid,aid,x,y,iid,label,interaction,solid=True):
    b=regions[rid];a=assets[aid];idx=max(0,min(ROWS-1,int(y//16)))*COLS+max(0,min(COLS-1,int(x//16)))
    b['document']['objects'].append({'instanceId':iid,'assetId':aid,'assetVersion':1,'x':x,'y':y,'z':b['document']['elevation'][idx],'direction':'S','layerGroup':a['layerGroup'],'solid':solid,'state':'candidate','label':label})
    b['interactions'][iid]=interaction
    if not any(v['id']==aid for v in b['assets']):b['assets'].append(a)
    b['document']['requiredAssetVersions'][aid]=1
extra('sunlit_meadow',KAREN,780,576,'meadow_karen','발을 다친 카렌',{'kind':'npc','npcId':'scouter','questIds':['q_g03_rescue_beastkin'],'text':'초원의 양지 클로버가 있으면 회복할 수 있어요.'})
extra('sunlit_meadow',ELENA,816,802,'meadow_elena','아이를 찾는 엘레나',{'kind':'npc','npcId':'receptionist_a','questIds':['q_g03_rescue_lost_child','q_g03_recruit_lich'],'text':'연못 주변 풀숲을 살펴보고 열매와 약초를 챙겨 주세요.'})
extra('sunlit_meadow',FARMER,584,328,'world_meadow_harold','농부 하롤드',{'kind':'npc','npcId':'npc_meadow_farmer','questIds':[],'text':'언덕 위 밭을 돌보는 하롤드입니다. 멧돼지 의뢰는 원본 보어 이미지가 없어 이번 실행 후보에서 아직 시작할 수 없습니다.'})
for i,(x,y) in enumerate([(738,600),(946,328),(1128,600)]):extra('sunlit_meadow',CLOVER,x,y,'world_sun_clover_'+str(i),'양지 클로버',{'kind':'resource','resourceId':'sun_clover','amount':1,'cooldownSeconds':24,'action':{'type':'forage','targetId':'sunlit_meadow','amount':1},'text':'양지 클로버 1개를 채집했어요.'},False)
for i,(x,y) in enumerate([(688,672),(1168,632)]):extra('sunlit_meadow',HERB,x,y,'world_meadow_herb_'+str(i),'초원 약초',{'kind':'resource','resourceId':'ing_herb_leaf','amount':1,'cooldownSeconds':24,'action':{'type':'forage','targetId':'sunlit_meadow','amount':1},'text':'신선한 약초 잎 1개를 채집했어요.'},False)
for iid,it in meadow['interactions'].items():
    if it['kind']=='forage':it.update(kind='resource',resourceId='wild_berry',amount=1,cooldownSeconds=24,action={'type':'forage','targetId':'sunlit_meadow','amount':1},text='초원에서 야생 열매를 채집했어요.')
meadow['interactions']['meadow_fishing_bank']={'kind':'fishing','castSeconds':.55,'fishPool':[{'itemId':'fish_meadow_crucian','weight':60},{'itemId':'fish_meadow_carp','weight':48}],'action':{'type':'forage','targetId':'sunlit_meadow','amount':1},'text':'찌를 드리우고 입질을 기다립니다. 원본 봄·맑음·낮 낚시표를 사용해요.'}
for iid,text in [('meadow_oakvalley_sign','동쪽 길 → 오크밸리 마을. E로 지역을 오갈 수 있어요.'),('meadow_farm_route_sign','남서쪽 길 → 농장·목장·호수. E로 지역을 오갈 수 있어요.'),('meadow_outer_forest_sign','마을에서 덩굴을 치우는 방법을 듣고, 도끼로 길을 여세요. 후보 진입은 정식 그래픽 승인을 뜻하지 않습니다.')]:meadow['interactions'][iid]['text']=text
meadow['interactions']['meadow_quest_board']['text']='하롤드의 멧돼지 의뢰는 원본 보어 PNG 미확보로 보류되어 있습니다. 다른 몬스터 그림으로 멧돼지를 대신 표시하지 않았어요.'
vine_ids=[]
for i,x in enumerate([668,684,700,716]):
    iid='world_meadow_vine_'+str(i);vine_ids.append(iid)
    extra('sunlit_meadow',VINE,x,64,iid,'숲길의 덩굴',{'kind':'inspect','text':'마을 사람들에게 덩굴을 치우는 방법을 물어보세요.'})
for iid in vine_ids:meadow['interactions'][iid]={'kind':'vine','hitsRequired':3,'setStoryFlag':'vinesClearedFlag','requiresStoryFlags':['villagerCluesHeard'],'requiresAnyItem':['tool_axe','wpn_iron_blade','wpn_silver_dagger'],'removeInstanceIds':vine_ids,'text':'도끼로 덩굴을 쳐냅니다.'}
meadow['qa']['waypoints'].update({'karen':{'x':780,'y':602},'elena':{'x':816,'y':824},'vine_approach':{'x':688,'y':92}})

# Interiors are independently built with the same private bundle contract.
interiors_present=[]
for rid in ['guild_hall','lich_tower_interior']:
    p=ROOT/'world_interiors'/rid/'bundle.json'
    if p.exists():merge_bundle(json.loads(p.read_text()),rid,'INTERIOR-'+rid);interiors_present.append(rid)
if 'guild_hall' in regions:
    regions['guild_hall']['document']['portals']=[]
    pair('guild_estate','estate_hall_door',720,299,'N','guild_hall','hall_exit',720,704,'S',(720,340),(720,656),'길드 홀 안으로','길드 부지')
    estate['interactions']['estate_guild_hall']={'kind':'door','portalId':'estate_hall_door','text':'길드 홀 안으로 들어갑니다.'}
    estate['attachmentGroups']=[{'parentAssetId':'estate_guild_hall_a04','childAssetId':'estate_hall_ground_shadow_a04','offset':{'x':0,'y':0},'role':'shadow'}]
    estate['portalBindings']=[{'parentInstanceId':'estate_guild_hall','portalId':'estate_hall_door','offset':{'x':0,'y':11}}]
    for it in regions['guild_hall']['interactions'].values():
        if it.get('portalId'):it['portalId']='hall_exit'
if 'lich_tower_interior' in regions:
    regions['lich_tower_interior']['document']['portals']=[]
    pair('lich_tower','tower_inside',720,432,'N','lich_tower_interior','tower_interior_exit',720,704,'S',(720,464),(720,656),'모르드레드의 서재','탑 밖으로')
    regions['lich_tower']['interactions']['lich_tower_door']['portalId']='tower_inside'
    regions['lich_tower']['portalBindings']=[{'parentInstanceId':'lich_tower_door','portalId':'tower_inside','offset':{'x':0,'y':16}}]
    for it in regions['lich_tower_interior']['interactions'].values():
        if it.get('portalId'):it['portalId']='tower_interior_exit'

audit=json.loads((ROOT/'world_research/quest-region-audit.json').read_text())
quests=audit['registeredQuests']
if quests and 'spec' in quests[0]:quests=[q['spec'] for q in quests]
bundle={'id':'WORLD-STORY-14-01','revision':1,'startRegion':'guild_estate','regions':regions,'images':images,'quests':quests,
        'autoAcceptQuestIds':['q_g02_guild_cleanup_opening'],'initialInventory':{},
        'itemNames':{'tool_axe':'도끼','wild_berry':'야생 열매','sun_clover':'양지 클로버','ing_herb_leaf':'신선한 약초 잎','fish_meadow_crucian':'초원 붕어','fish_meadow_carp':'초원 잉어','wood':'목재','stone':'돌','fiber':'섬유'},
        'initialContext':{'day':1,'restoredPlots':0,'maxMineFloor':0,'season':'spring','weather':'clear','timeOfDay':'day'},
        'questBindings':{
          'q_g02_guild_cleanup_opening':{'regionId':'guild_hall','giverInstanceId':'hall_belpina','turnInNpcIds':['caretaker_b']},
          'q_g03_rescue_beastkin':{'regionId':'guild_hall','giverInstanceId':'hall_belpina','turnInRegionId':'sunlit_meadow','turnInInstanceId':'meadow_karen','turnInNpcIds':['scouter','caretaker_b']},
          'q_g03_rescue_lost_child':{'regionId':'guild_hall','giverInstanceId':'hall_belpina','turnInRegionId':'sunlit_meadow','turnInInstanceId':'meadow_elena','turnInNpcIds':['receptionist_a','caretaker_b']},
          'q_g03_lilith_broken_altar':{'regionId':'guild_hall','giverInstanceId':'hall_belpina','turnInRegionId':'broken_lilith_altar','turnInInstanceId':'altar_lilith','turnInNpcIds':['receptionist_c']},
          'q_g03_recruit_lich':{'regionId':'oakvalley_village','giverInstanceId':'village_elena','turnInRegionId':'lich_tower_interior','turnInInstanceId':'tower_mordred','turnInNpcIds':['lich_enchanter','receptionist_a']}},
        'sourceStory':{'plan':'project/data/region-plan.json','topology':'project/data/world-topology-v3.json','exteriorRegionCount':14,'interiorSceneCount':len(interiors_present),
                       'unimplemented':['G17 boar quest art/combat: original boar PNG unavailable','50-floor mine combat/mining engine integration','production editor and main integration'],
                       'originalGamePreserved':True,'userApproval':False,'graphicsApproval':False,'privateAssets':True,
                       'candidateChanges':['13 reciprocal candidate region links','2 separately staged story interiors','physical inventory consumption and once-only declared rewards','G19 real statue-guardian evasion replaces original unconditional success hook','G18 candidate-only vine passage without production approval flag']}}

# Deduplicate identical image bytes without changing source pixels or object IDs.
image_by_hash={};replacement={};dedup={}
for k,v in images.items():
    h=hashlib.sha256(v.encode()).hexdigest()
    if h in image_by_hash:replacement[k]=image_by_hash[h]
    else:image_by_hash[h]=k;dedup[k]=v
for b in regions.values():
    for a in b['assets']:
        a['source']['url']=replacement.get(a['source']['url'],a['source']['url'])
        for s in a.get('directionalSprites',{}).values():s['url']=replacement.get(s['url'],s['url'])
    for d in b['terrainDraws']:d['image']=replacement.get(d['image'],d['image'])
    b['player']['image']=replacement.get(b['player']['image'],b['player']['image'])
bundle['images']=dedup
dump(OUT/'bundle.json',bundle)
dump(OUT/'source-provenance.json',provenance)
dump(OUT/'world-map-index.json',{'exteriorRegions':[k for k in regions if k not in interiors_present],'interiorScenes':interiors_present,'dimensions':{'width':COLS,'height':ROWS,'tileSize':16},'officialIntegration':False,'approval':'pending'})
for rid,b in regions.items():
    (MAPS/rid).mkdir(exist_ok=True);dump(MAPS/rid/'map.json',b['document']);dump(MAPS/rid/'interactions.json',b['interactions']);dump(MAPS/rid/'terrain-draws.json',b['terrainDraws']);dump(MAPS/rid/'qa-waypoints.json',b.get('qa',{}))

def reference_render(b):
    cache={k:Image.open(io.BytesIO(base64.b64decode(v.split(',')[1]))).convert('RGBA') for k,v in dedup.items()}
    canvas=Image.new('RGBA',(W,H));amap={a['id']:a for a in b['assets']}
    for d in b['terrainDraws']:
        rr=d['rect'];im=cache[d['image']].crop((rr['x'],rr['y'],rr['x']+rr['w'],rr['y']+rr['h']))
        canvas.alpha_composite(im.resize((round(d['w']),round(d['h'])),Image.Resampling.NEAREST),(round(d['x']),round(d['y'])))
    for o in sorted(b['document']['objects'],key=lambda o:(0 if amap[o['assetId']]['renderPass']=='ground' else 2 if amap[o['assetId']]['renderPass']=='foreground' else 1,o['y'],o['z'])):
        a=amap[o['assetId']];spr=a.get('directionalSprites',{}).get(o['direction'],{'url':a['source']['url']});im=cache[spr['url']]
        if spr.get('rect'):
            rr=spr['rect'];im=im.crop((rr['x'],rr['y'],rr['x']+rr['w'],rr['y']+rr['h']))
        sz=a['logicalSize'];p=a['pivot'];im=im.resize((round(sz['w']),round(sz['h'])),Image.Resampling.NEAREST)
        canvas.alpha_composite(im,(round(o['x']-p['x']),round(o['y']-p['y'])))
    return canvas.convert('RGB')
if os.environ.get('WORLD_RENDER','1')=='1':
    for rid,b in regions.items():reference_render(b).save(VIEWS/(rid+'.png'))
print(json.dumps({'regions':len(regions),'exteriorRegions':14,'interiorScenes':len(interiors_present),'images':len(dedup),'objects':sum(len(b['document']['objects']) for b in regions.values()),'terrainDraws':sum(len(b['terrainDraws']) for b in regions.values()),'out':str(OUT)},ensure_ascii=False))

