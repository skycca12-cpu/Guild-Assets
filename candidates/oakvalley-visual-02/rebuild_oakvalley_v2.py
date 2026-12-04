"""Owner-private, asset-based Oakvalley composition study. Existing world is read-only.

No external reference screenshot pixels are read by this builder. Only owner A01–A04
source sprites and the already delivered candidate are used. Final art remains unapproved.
"""
from pathlib import Path
from PIL import Image
from collections import Counter
import base64,copy,hashlib,io,json,math,random

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'oakvalley_v2';OUT.mkdir(exist_ok=True)
BASE=ROOT/'world_candidate/bundle.json'
EXPECTED='382c472297e5be0f90e51d52d5841edebed6c5d6d6ea1bcf66e4022aeedd5d29'
assert hashlib.sha256(BASE.read_bytes()).hexdigest()==EXPECTED
world=json.loads(BASE.read_text());old=copy.deepcopy(world['regions']['oakvalley_village'])
allassets={a['id']:copy.deepcopy(a) for r in world['regions'].values() for a in r['assets']}
images=world['images'];rng=random.Random(24021204)
W,H,T=1440,1008,16;COLS,ROWS=90,63
provenance=[]
def imagefile(key,path):
    data=Path(path).read_bytes();images[key]='data:image/png;base64,'+base64.b64encode(data).decode()
    return hashlib.sha256(data).hexdigest()
GRASS='oakv2/terrain/cainos-grass.png';STONE='oakv2/terrain/cainos-stone.png'
for key,name in [(GRASS,'TX Tileset Grass.png'),(STONE,'TX Tileset Stone Ground.png')]:
    p=ROOT/'sources/A01/Texture'/name
    provenance.append({'id':key,'pack':'A01','file':'Texture/'+name,'sha256':imagefile(key,p),'transform':'none; exact original source sheet; 32 native px per 16 logical px'})

# A selection manifest may be extended while this isolated candidate is being authored.
extra=ROOT/'oakvalley_v2_assets/asset-registry.json'
if extra.exists():
    e=json.loads(extra.read_text());defs=e if isinstance(e,list) else e['assets']
    for a in defs:
        a=copy.deepcopy(a);p=ROOT/'oakvalley_v2_assets'/a.get('file',Path(a['source']['url']).name)
        if not p.exists():p=ROOT/'oakvalley_v2_assets'/a['source']['url']
        key='oakv2/props/'+p.name;imagefile(key,p);a['source']['url']=key
        for d in a.get('directionalSprites',{}).values():d['url']=key
        allassets[a['id']]=a
    provenance.extend(e.get('provenance',[]) if isinstance(e,dict) else [])

objects=[];interactions={};draws=[];water=['none']*(COLS*ROWS);ground=['meadow_grass']*(COLS*ROWS);paths=['none']*(COLS*ROWS)
reserved=[];qa={};exclusion=[]
def inside(x,y,poly):
    value=False;j=len(poly)-1
    for i,(a,b) in enumerate(poly):
        c,d=poly[j]
        if ((b>y)!=(d>y)) and x<(c-a)*(y-b)/(d-b)+a:value=not value
        j=i
    return value
def distance(x,y,line):
    best=1e9
    for (ax,ay),(bx,by) in zip(line,line[1:]):
        dx,dy=bx-ax,by-ay;u=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy or 1)))
        best=min(best,math.hypot(x-ax-u*dx,y-ay-u*dy))
    return best
def inrect(x,y,r,pad=0):
    a,b,w,h=r;return a-pad<=x<=a+w+pad and b-pad<=y<=b+h+pad
def draw(key,rect,x,y,w,h):draws.append({'image':key,'rect':dict(zip(('x','y','w','h'),rect)),'x':int(x),'y':int(y),'w':w,'h':h})
def add(aid,x,y,iid=None,label=None,interaction=None,solid=True,state='candidate'):
    assert aid in allassets,aid
    a=allassets[aid];iid=iid or f'oakv2_{aid}_{len(objects):04d}'
    o={'instanceId':iid,'assetId':aid,'assetVersion':a.get('version',1),'x':round(x),'y':round(y),'z':0,'direction':'S','layerGroup':a.get('layerGroup','foliage_props'),'label':label or a['name'],'solid':solid,'state':state}
    objects.append(o)
    if interaction:interactions[iid]=copy.deepcopy(interaction)
    return o
def existing(iid,x,y):
    o=next(o for o in old['document']['objects'] if o['instanceId']==iid)
    return add(o['assetId'],x,y,iid,o.get('label'),old['interactions'].get(iid),o.get('solid',True),o.get('state','candidate'))
def building(iid,x,y):
    o=existing(iid,x,y);a=allassets[o['assetId']];p=a['pivot'];sz=a['logicalSize']
    reserved.append((x-p['x']-12,y-p['y']-8,sz['w']+24,sz['h']+32))
    for group in old.get('attachmentGroups',[]):
        if group['parentAssetId']==o['assetId']:
            add(group['childAssetId'],x+group['offset']['x'],y+group['offset']['y'],iid+'_shadow',solid=False,state='attached:'+iid)
    qa[iid+'_approach']={'x':x,'y':y+28}
    return o

# Deliberately authored routes between compounds; no radial spoke template.
routes=[
 ([(320,0),(320,136),(304,224),(328,296),(368,368),(424,432),(632,448),(848,432)],18),
 ([(0,704),(160,704),(256,704),(352,672),(448,656),(528,608),(584,560)],18),
 ([(848,432),(976,416),(1088,368),(1152,320),(1280,320),(1328,288),(1440,288)],20),
 ([(768,568),(816,624),(880,688),(1008,768),(1104,848),(1120,944),(1120,1008)],19),
 ([(520,352),(520,400),(520,432)],12),
 ([(736,352),(736,400),(736,432)],12),
 ([(960,608),(960,664),(880,688)],13),
 ([(384,608),(384,640),(352,672)],11),
 ([(624,752),(624,800),(720,816),(816,768),(880,688)],12),
 ([(568,432),(608,384),(624,320),(672,304),(688,352)],10),
 ([(384,704),(384,752),(328,800),(304,816)],10),
 ([(816,464),(848,536),(864,608),(880,688)],11),
 ([(880,416),(1008,432),(1040,336),(1040,248),(976,248)],9),
 ([(632,448),(632,488),(640,544)],17),
]
courts={
 'shared_terrace':[(424,344),(800,344),(848,400),(824,448),(568,448),(488,464),(424,432)],
 'square':[(568,480),(704,480),(704,464),(800,464),(800,560),(768,560),(768,600),(608,600),(608,568),(568,568)],
 'workshop':[(864,576),(1024,552),(1104,592),(1104,704),(960,704),(864,664)],
}
def road(x,y,pad=0):return any(distance(x,y,p)<w+pad for p,w in routes)
def courtyard(x,y):return next((k for k,p in courts.items() if inside(x,y,p)),None)
river=[(1096,-64),(1112,32),(1144,128),(1184,224),(1200,352),(1232,480),(1264,576),(1264,672),(1200,784),(1216,888),(1280,1072)]
def pond(x,y,pad=0):
    # The V3 region description explicitly includes a riverbank and clear water.
    return (((x-206)/(96+pad))**2+((y-850)/(60+pad))**2<1 or
            ((x-270)/(64+pad))**2+((y-872)/(46+pad))**2<1 or
            distance(x,y,river)<27+5*math.sin(y/91)+pad)

# Cainos ground has the same original olive palette as the canopy and bushes.
plain=[(0,0),(0,0),(0,0),(0,0),(0,0),(32,32),(0,32),(64,64),(32,96),(64,32)]
floral=[(128,0),(128,32),(160,64),(192,64),(224,64),(160,96)]
for ty in range(ROWS):
 for tx in range(COLS):
    x,y=tx*T,ty*T
    garden=(math.sin(x/93)+math.cos(y/111))>1.3 and not road(x,y,20)
    sx,sy=rng.choice(floral if garden and rng.random()<.28 else plain)
    draw(GRASS,(sx,sy,32,32),x,y,16,16)

# A native-soil / original-autotile-mask adapter keeps the grass palette unified.
# RGB comes exclusively from the A04 soil, alpha from A03's existing grass border.
# These are technical connection tiles, not counted as newly drawn props.
WANG={0:(0,0),1:(256,32),2:(288,32),3:(64,64),4:(288,64),6:(32,32),7:(320,32),8:(256,64),9:(96,32),11:(224,32),12:(64,0),13:(224,64),14:(320,64)}
terrain=OUT/'terrain';terrain.mkdir(exist_ok=True)
edge_source=Image.open(ROOT/'sources/A03/TopDownEnvironments/Tileset.png').convert('RGBA')
soil_source=Image.open(ROOT/'building_work/A04/Pixel Crawler - Free Pack/Environment/Tilesets/Floors_Tiles.png').convert('RGBA')
soil=soil_source.crop((176,160,192,176)).resize((32,32),Image.Resampling.NEAREST)
soil_atlas=Image.new('RGBA',(32*15,32))
for m,(sx,sy) in WANG.items():
    im=soil.copy();mask=edge_source.crop((sx,sy,sx+32,sy+32))
    for py in range(32):
      for px in range(32):
        rr,gg,bb,aa=mask.getpixel((px,py))
        if not aa or (gg>rr+12 and gg>bb+20 and rr>bb+20):im.putpixel((px,py),(*im.getpixel((px,py))[:3],0))
    soil_atlas.alpha_composite(im,(m*32,0))
soilpath=terrain/'original-warm-path-mask.png';soil_atlas.save(soilpath)
SOIL='oakv2/terrain/original-warm-path-mask.png';imagefile(SOIL,soilpath)
provenance.append({'id':SOIL,'rgbSource':{'pack':'A04','file':'Pixel Crawler - Free Pack/Environment/Tilesets/Floors_Tiles.png','rect':[176,160,16,16]},'alphaSource':{'pack':'A03','file':'TopDownEnvironments/Tileset.png','wangOrigins':WANG},'transform':'nearest-neighbor expansion and original grass-mask alpha; no RGB recolour','role':'technical connected terrain, not new art count'})
def is_paved(x,y):return road(x,y) or courtyard(x,y) is not None
for ty in range(ROWS):
 for tx in range(COLS):
    x,y=tx*T,ty*T
    m=sum(v for v,xx,yy in [(1,x,y),(2,x+16,y),(4,x+16,y+16),(8,x,y+16)] if not is_paved(xx,yy))
    if m==15:continue
    if m not in WANG:m=0 if is_paved(x+8,y+8) else 15
    if m==15 or pond(x+8,y+8,8):continue
    draw(SOIL,(m*32,0,32,32),x,y,16,16);ground[ty*COLS+tx]='dirt'

# Stone accent tiles keep their original RGB, with olive background made alpha.
# Their use is restricted to doorsteps and the shared well court, not every road.
stone_sprites=Image.open(ROOT/'sources/A01/Texture/TX Tileset Grass.png').convert('RGBA')
for py in range(stone_sprites.height):
 for px in range(stone_sprites.width):
    rr,gg,bb,aa=stone_sprites.getpixel((px,py))
    if aa and gg>bb+27 and rr>bb+18:stone_sprites.putpixel((px,py),(rr,gg,bb,0))
stonepath=terrain/'original-worn-stones.png';stone_sprites.save(stonepath)
SLABS='oakv2/terrain/original-worn-stones.png';imagefile(SLABS,stonepath)
provenance.append({'id':SLABS,'pack':'A01','file':'Texture/TX Tileset Grass.png','transform':'alpha-only grass removal; retained stone RGB unchanged','role':'technical paving overlay'})
slabs=[(0,128),(16,128),(0,144),(16,144),(32,128),(48,128),(32,144),(48,144),
       (0,160),(16,160),(32,160),(48,160),(0,176),(16,176),(32,176),(48,176),
       (0,192),(16,192),(32,192),(48,192),(0,208),(16,208),(32,208),(48,208)]
for yy in range(0,H,8):
 for xx in range(0,W,8):
    x,y=xx+4,yy+4;c=courtyard(x,y);r=road(x,y)
    if not c and not r:continue
    porch=any(abs(x-bx)<36 and by+2<y<by+32 for bx,by in [(520,352),(736,352),(384,608),(624,752),(960,608)])
    centre=c=='square'
    chance=1 if porch else .025 if not centre else 0
    if pond(x,y,7):continue
    if rng.random()>chance:continue
    sx,sy=rng.choice(slabs);draw(SLABS,(sx,sy,16,16),xx,yy,8,8)
COBBLE='terrain/pixel-crawler-floors.png'
for ty in range(ROWS):
 for tx in range(COLS):
    x,y=tx*T+8,ty*T+8
    if courtyard(x,y)=='square' or (424<x<824 and 408<y<448):
        sx=96+(tx+ty)%3*16
        draw(COBBLE,(sx,160,16,16),tx*T,ty*T,16,16)
        ground[ty*COLS+tx]='stone_floor'
for ty in range(ROWS):
 for tx in range(COLS):
    if road(tx*T+8,ty*T+8) or courtyard(tx*T+8,ty*T+8):paths[ty*COLS+tx]='stone_path' if ground[ty*COLS+tx]=='stone_floor' else 'dirt_path'

# Small village water pocket. Shore alpha is isolated from the original A03 sheet
# without recolouring RGB, so its old bright-green grass cannot overwrite Cainos.
src=Image.open(ROOT/'sources/A03/TopDownEnvironments/Tileset.png').convert('RGBA')
shore=src.crop((0,288,352,416))
for py in range(shore.height):
 for px in range(shore.width):
    r,g,b,a=shore.getpixel((px,py))
    # Grass has a warm red/blue balance; the turquoise water highlights do not.
    # Testing green alone incorrectly punched holes into original water ripples.
    if a and g>r+12 and g>b+20 and r>b+20:shore.putpixel((px,py),(r,g,b,0))
terrain=OUT/'terrain';terrain.mkdir(exist_ok=True);shorepath=terrain/'original-shore-rgb.png';shore.save(shorepath)
SHORE='oakv2/terrain/original-shore-rgb.png';imagefile(SHORE,shorepath)
provenance.append({'id':SHORE,'pack':'A03','file':'TopDownEnvironments/Tileset.png','sourceRect':{'x':0,'y':288,'w':352,'h':128},'transform':'alpha-only removal of original bright-green grass; all retained RGB unchanged','status':'candidate'})
WATER='terrain/bluexel-tileset.png'
WM={0:(64,320),1:(256,352),2:(288,352),3:(64,288),4:(288,384),6:(96,320),7:(320,352),8:(256,384),9:(32,320),11:(224,352),12:(64,352),13:(224,384),14:(320,384)}
for ty in range(ROWS):
 for tx in range(COLS):
    x,y=tx*T,ty*T;mask=sum(v for v,px,py in [(1,x,y),(2,x+16,y),(4,x+16,y+16),(8,x,y+16)] if not pond(px,py))
    if mask==15:continue
    if mask not in WM:continue
    sx,sy=WM[mask]
    if mask==0:draw(WATER,(64,320,32,32),x,y,16,16)
    else:draw(SHORE,(sx,sy-288,32,32),x,y,16,16)
    if pond(x+8,y+8):water[ty*COLS+tx]='deep_water' if mask==0 else 'shallow_water';paths[ty*COLS+tx]='none'

# The river is crossed only on a complete stone deck with actual walkable cells.
WALL='oakv2/terrain/cainos-wall.png';imagefile(WALL,ROOT/'sources/A01/Texture/TX Tileset Wall.png')
for yy in range(304,352,16):
 for xx in range(1136,1296,16):
    draw(COBBLE,(96+((xx+yy)//16)%3*16,160,16,16),xx,yy,16,16)
    paths[(yy//16)*COLS+xx//16]='stone_bridge'
for xx in range(1136,1296,16):
    draw(WALL,(32,192,32,32),xx,288,16,16)
    draw(WALL,(32,192,32,32),xx,344,16,16)
bridge_zones=[{'id':'oakv2_bridge_north_rail','x':1136,'y':298,'w':160,'h':6,'z':0,'reason':'stone bridge north rail'},
              {'id':'oakv2_bridge_south_rail','x':1136,'y':344,'w':160,'h':5,'z':0,'reason':'stone bridge south rail'}]
qa.update({'bridge_west':{'x':1120,'y':328},'bridge_middle':{'x':1216,'y':328},'bridge_east':{'x':1312,'y':328}})
provenance.append({'id':'oakv2_stone_bridge','sources':[{'pack':'A04','file':'Pixel Crawler - Free Pack/Environment/Tilesets/Floors_Tiles.png','rects':[[96,160,16,16],[112,160,16,16],[128,160,16,16]]},{'pack':'A01','file':'Texture/TX Tileset Wall.png','rect':[32,192,32,32]}],'transform':'original cobble deck 16->16 and horizontal stone cap 32->16; no RGB changes','collision':'stone_bridge path plus two physical rail zones'})

# Purposeful household plots. Exact native crop pixels are reused in compact beds;
# the service lane ends at a tended herb garden instead of an empty spur.
garden_beds=[('west_kitchen',272,592,64,64,'meadow_carrot_a04'),
             ('south_kitchen',520,768,64,64,'meadow_cabbage_a04'),
             ('shop_herbs',928,192,80,64,'meadow_beet_a04')]
for name,x,y,w,h,cropid in garden_beds:
    reserved.append((x-12,y-12,w+24,h+24))
    for yy in range(y,y+h,16):
      for xx in range(x,x+w,16):
        draw(COBBLE,(176,176,16,16),xx,yy,16,16)
        ground[(yy//16)*COLS+xx//16]='tilled_soil'
    for row in range(3):
      for col in range(w//16):
        add(cropid,x+8+col*16,y+16+row*16,solid=False,state='protected')
qa['herb_garden']={'x':976,'y':272}
provenance.append({'id':'oakv2_kitchen_gardens','pack':'A04','file':'Pixel Crawler - Free Pack/Environment/Tilesets/Floors_Tiles.png','rect':[176,176,16,16],'cropAssetIds':sorted({b[-1] for b in garden_beds}),'transform':'exact native dark soil and existing cropped farm plants; no RGB changes','status':'visual set dressing; harvesting not implemented'})

# Five existing building identities, grouped around two streets and a shared court.
building('village_inn',520,352)
building('village_shop',736,352)
building('village_workshop',960,608)
building('village_home_west',384,608)
building('village_home_south',624,752)
existing('village_well',704,528)
existing('village_notice',584,492)
existing('village_elena',744,568)
existing('village_tool_seller',936,664)
existing('village_maren',624,552)
qa.update({'town_square':{'x':696,'y':576},'elena':{'x':744,'y':600},'tool_seller':{'x':936,'y':696},'rumor_board':{'x':584,'y':520}})
for iid in ['village_well','village_notice','village_elena','village_tool_seller','village_maren']:
 o=next(o for o in objects if o['instanceId']==iid);exclusion.append((o['x']-28,o['y']-12,56,56))
add('meadow_bank_bench_a01',664,604,'oakv2_square_bench',interaction={'kind':'inspect','text':'우물 곁 벤치. 마을 길과 여관 앞마당이 함께 보입니다.'})
add('meadow_bank_bench_a01',344,804,'oakv2_water_bench',interaction={'kind':'inspect','text':'집들 사이에서 한 걸음 물러난 작은 물가입니다.'})
add('meadow_bucket_a02',732,540)
add('meadow_cart_a02',872,392)
add('estate_a01_crate',848,368);add('estate_a01_crate',832,386);add('estate_barrel_a02',896,392)
add('meadow_logs_a02',1064,640);add('meadow_logs_a02',1084,666)
add('estate_barrel_a02',1026,704);add('meadow_bucket_a02',1044,716)
add('meadow_hay_bale_a02',276,666)

# Warm plot boundaries. Gates remain physically open and never obstruct a road.
fenceH='oak_fence_rail_a02' if 'oak_fence_rail_a02' in allassets else 'meadow_fence_horizontal_a04';fenceV='meadow_fence_vertical_a04'
def fence_line(x1,y1,x2,y2,gaps=None):
    gaps=gaps or [];horizontal=y1==y2;length=abs(x2-x1 if horizontal else y2-y1)
    stride=28 if horizontal and fenceH=='oak_fence_rail_a02' else 32 if horizontal else 24
    for d in range(0,int(length)+1,stride):
        x=x1+(d if horizontal else 0);y=y1+(0 if horizontal else d)
        if any(inrect(x,y,g,6) for g in gaps) or road(x,y,6):continue
        if horizontal:add(fenceH,x,y,state='protected')
        else:add('meadow_bush_a01_4' if d%48==0 else 'meadow_bush_a01_3',x+(2 if d%48 else 0),y,state='protected')
fence_line(264,480,432,480);fence_line(248,516,248,684);fence_line(280,720,424,720,[(320,680,72,60)])
fence_line(500,640,700,640);fence_line(488,684,488,828);fence_line(528,848,720,848,[(592,824,80,60)])
fence_line(920,288,1016,288,[(944,264,64,48)]);fence_line(1016,324,1016,400)
fence_line(1104,552,1104,728);fence_line(992,752,1088,752)

# Semantic gardens use existing native crop sprites and Cainos leaf/flower clumps.
smallflowers=['meadow_flower_a03_1','meadow_flower_a03_2','meadow_flower_a03_3','meadow_flower_a03_4']
grasses=[f'meadow_grass_a03_{i}' for i in range(1,5)]
bushes=[f'meadow_bush_a01_{i}' for i in range(1,7)]
trees=[f'meadow_tree_a01_{i}' for i in [1,2,3]]
rocks=[f'meadow_moss_rock_a03_{i}' for i in range(1,4)]

# Exact slots for the independently inspected additional source props are filled
# only when their manifest exists. Missing original art is not drawn as a shape.
prop_slots={
 'table':[(560,400),(448,400)], 'bench':[(560,424),(448,424)],
 'pot':[(472,368),(564,368),(688,368),(784,368),(340,624),(428,624),(580,768),(668,768)],
 'garden_flower':[(274,574),(292,576),(526,752),(546,750),(932,176),(950,174),(972,176)],
 'sack':[(800,400),(824,404),(1072,700)],
 'amphora':[(868,456),(524,808)],
 'market':[(816,416)], 'anvil':[(1016,652)],'stump':[(1060,690)],
 'laundry':[(300,544)],'tools':[(888,624),(1048,664)],'log':[(1068,664)],
 'pumpkin':[(700,776),(720,784)],
}

# Find roles from the selected source metadata instead of guessing crop identities.
extraids=[a for a in allassets.values() if a['id'].startswith(('oakv2_','oak_','oakvalley_'))]
selected_roles={}
for a in extraids:
    role=a.get('compositionRole') or a.get('usageRole')
    if role:selected_roles.setdefault(role,[]).append(a['id'])
for role,slots in prop_slots.items():
    choices=selected_roles.get(role,[])
    if not choices:continue
    for j,(x,y) in enumerate(slots):add(choices[j%len(choices)],x,y,solid=role not in ['flower','garden_flower'])

# Garden borders are clustered, unlike the old evenly peppered flower field.
for cx,cy,rx,ry in [(324,664,20,8),(560,832,40,8),(916,304,32,18),(560,456,32,10),(424,472,38,10),(748,816,10,24)]:
 for i in range(10):
    x=cx+rng.uniform(-rx,rx);y=cy+rng.uniform(-ry,ry)
    if road(x,y,5) or any(inrect(x,y,r) for r in exclusion):continue
    add(smallflowers[i%4],x,y,solid=False)
for aid,x,y in [(trees[0],880,484),(trees[1],608,280),(trees[0],288,512),(trees[2],1024,160),(trees[1],1168,728),(trees[2],1136,776),(trees[0],464,712),(trees[2],752,744),(trees[0],136,788),(trees[1],408,256),(trees[2],832,264),(trees[0],568,216)]:
    add(aid,x,y,state='protected')

# Keep the eastern bridge landing visually open as well as physically walkable.
exclusion.append((1272,272,112,144))
def blocked_for_grove(x,y):
    return road(x,y,22) or courtyard(x,y) or pond(x,y,22) or any(inrect(x,y,r,16) for r in reserved+exclusion)
# Different masses and openings; no rectangular ring of equally spaced trees.
groves=[(100,110,190,150,22),(660,35,330,105,26),(1010,90,145,160,17),
        (1376,528,88,280,18),(38,380,120,210,20),(98,991,240,120,24),
        (424,982,120,90,10),(1352,954,120,120,12),(208,318,90,126,10),
        (892,100,100,100,8),(1112,512,58,78,5),(816,880,70,90,6)]
treepts=[(o['x'],o['y']) for o in objects if o['assetId'] in trees]
for cx,cy,rx,ry,n in groves:
 count=0
 for attempt in range(n*90):
    if count>=n:break
    ang=rng.random()*math.tau;rr=math.sqrt(rng.random());x=cx+math.cos(ang)*rr*rx;y=cy+math.sin(ang)*rr*ry
    if not (6<x<W-6 and 24<y<H-4) or blocked_for_grove(x,y):continue
    if any(math.hypot(x-a,y-b)<27 for a,b in treepts):continue
    treepts.append((x,y));add(rng.choice(trees),x,y,state='protected');count+=1

# Understory hugs trunks and edges, with clear visual breathing room on footpaths.
for i,(tx,ty) in enumerate(treepts):
 if i%2:continue
 for j in range(rng.randrange(1,4)):
    x=tx+rng.uniform(-26,26);y=ty+rng.uniform(2,22)
    if blocked_for_grove(x,y) or not(8<x<W-8 and 8<y<H-8):continue
    add(rng.choice(bushes),x,y,state='protected')
for cx,cy,rx,ry in [(176,420,70,90),(1232,448,70,85),(816,712,46,24),(400,856,54,55),(1232,832,75,45),(448,104,55,35)]:
 for _ in range(24):
    x=cx+rng.uniform(-rx,rx);y=cy+rng.uniform(-ry,ry)
    if blocked_for_grove(x,y):continue
    add(rng.choice(grasses if rng.random()<.8 else rocks),x,y,solid=False)
for i in range(24):
    a=i/24*math.tau;x=206+math.cos(a)*108;y=850+math.sin(a)*68
    if not pond(x,y) and not road(x,y,12):add(grasses[i%2],x,y,solid=False)
for x,y in [(176,842),(232,862),(272,884)]:add('meadow_lily_a03',x,y,solid=False)

# Keep four original travel destinations and the exact incoming arrival positions.
for iid,x,y,label,text in [
 ('oakv2_sign_guild',356,156,'길드 부지','북쪽 숲길 → 길드 부지'),
 ('oakv2_sign_meadow',192,744,'햇살 초원','서쪽 들길 → 햇살 초원'),
 ('oakv2_sign_mountain',1328,352,'산기슭','동쪽 오르막 → 산기슭'),
 ('oakv2_sign_battlefield',1160,872,'옛 전쟁터','남쪽 옛길 → 옛 전쟁터')]:
    add('meadow_sign_a02',x,y,iid,label,{'kind':'sign','text':text})
qa.update({'arrival_north':{'x':320,'y':136},'arrival_west':{'x':160,'y':704},'arrival_east':{'x':1264,'y':288},'arrival_south':{'x':1120,'y':864},'water_seat':{'x':344,'y':832},'inn_terrace':{'x':520,'y':424},'shop_goods':{'x':816,'y':448},'back_lane':{'x':624,'y':344},'garden_lane':{'x':720,'y':816}})

used=sorted({o['assetId'] for o in objects})
doc=copy.deepcopy(old['document']);doc.update({'revision':2,'ground':ground,'elevation':[0]*(COLS*ROWS),'water':water,'path':paths,'transitions':[],'objects':objects,'spawn':{'x':320,'y':136},'requiredAssetVersions':{i:allassets[i].get('version',1) for i in used},'updatedAt':'2026-12-04T22:00:00+09:00','notes':'WORLD-OAKVALLEY-VISUAL-02: revised composition after user visual rejection. Exact original asset pixels; candidate only, not commercial quality approval.'})
doc['settings']['name']='오크밸리 · 마당과 골목이 이어지는 마을'
r=copy.deepcopy(old);r.update({'document':doc,'assets':[allassets[i] for i in used],'terrainDraws':draws,'interactions':interactions,'collisionZones':bridge_zones,'qa':{'waypoints':qa,'ambiguousCorners':[]},'candidateInfo':{'id':'WORLD-OAKVALLEY-VISUAL-02','approved':False,'actualGameIntegration':False,'previousVisualReview':'rejected_by_user'}})
world['regions']['oakvalley_village']=r
world['id']='WORLD-OAKVALLEY-VISUAL-02';world['revision']=2;world['startRegion']='oakvalley_village'
(OUT/'bundle.json').write_text(json.dumps(world,ensure_ascii=False,indent=2))
(OUT/'map.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2))
(OUT/'asset-registry.json').write_text(json.dumps({'schemaVersion':2,'assets':r['assets']},ensure_ascii=False,indent=2))
(OUT/'source-provenance.json').write_text(json.dumps({'baseBundleSha256':EXPECTED,'newSourceInputs':provenance,'externalGamePixelsUsed':False,'sourcePngModified':False},ensure_ascii=False,indent=2))
(OUT/'composition-report.json').write_text(json.dumps({'candidateId':world['id'],'objects':len(objects),'uniqueAssets':len(used),'newSelectedProps':sum(o['assetId'] in {a['id'] for a in extraids} for o in objects),'assetsByUse':Counter(o['assetId'] for o in objects),'portals':len(doc['portals']),'interactions':len(interactions),'logicalSize':[W,H],'sourcePixelRule':'A01/A02/A03 native32->logical16, A04 native16->logical16; no source RGB edits','approval':'pending'},ensure_ascii=False,indent=2))

# Deterministic overview for immediate visual review. Runtime renders are separate.
decoded={k:Image.open(io.BytesIO(base64.b64decode(v.split(',',1)[1]))).convert('RGBA') for k,v in images.items()}
canvas=Image.new('RGBA',(W,H),(0,0,0,255))
for d in draws:
    rr=d['rect'];im=decoded[d['image']].crop((rr['x'],rr['y'],rr['x']+rr['w'],rr['y']+rr['h'])).resize((int(d['w']),int(d['h'])),Image.Resampling.NEAREST)
    canvas.alpha_composite(im,(int(d['x']),int(d['y'])))
def rank(o):
    a=allassets[o['assetId']];rp=a.get('renderPass','ySort');return (-1e6 if rp=='ground' else 1e6 if rp=='foreground' else o['y'],o['instanceId'])
for o in sorted(objects,key=rank):
    a=allassets[o['assetId']];im=decoded[a['source']['url']];sz=a['logicalSize'];p=a['pivot']
    im=im.resize((int(sz['w']),int(sz['h'])),Image.Resampling.NEAREST);canvas.alpha_composite(im,(round(o['x']-p['x']),round(o['y']-p['y'])))
canvas.convert('RGB').save(OUT/'oakvalley-overview.png')
print(json.dumps({'bundleSha256':hashlib.sha256((OUT/'bundle.json').read_bytes()).hexdigest(),'objects':len(objects),'uniqueAssets':len(used),'draws':len(draws),'selectedRoleCounts':{k:len(v) for k,v in selected_roles.items()},'overview':str(OUT/'oakvalley-overview.png')},ensure_ascii=False))
