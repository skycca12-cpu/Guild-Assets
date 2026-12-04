"""Private V4 map: exact supplied originals, authored terrain and compact rooms.

No reference-game pixels, global palette filters, production save or source writes.
The immutable V3 file is retained as evidence of the rejected visual candidate.
"""
from pathlib import Path
from PIL import Image
import argparse, base64, copy, hashlib, io, json, math, random

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'oakvalley_v4'; OUT.mkdir(exist_ok=True)
SPR=OUT/'selected-private'; SPR.mkdir(exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
parser=argparse.ArgumentParser();parser.add_argument('--exterior-only',action='store_true');args=parser.parse_args()
base=ROOT/'oakvalley_v3/bundle.json'
assert sha(base.read_bytes())=='cc09c262e6f025b6d0ad4153970d4510b983f530cf72d388f6867aa4d9b24aa1'
world=json.loads(base.read_text());before=copy.deepcopy(world)
v2=json.loads((ROOT/'oakvalley_v2/bundle.json').read_text())
old=copy.deepcopy(v2['regions']['oakvalley_village'])
r=copy.deepcopy(world['regions']['oakvalley_village']);doc=r['document']
bank={a['id']:copy.deepcopy(a) for a in old['assets']}
images=world['images']; provenance=[];newassets=[];rng=random.Random(4120426)
W,H,T=1440,1008,16;COLS,ROWS=90,63
A04=ROOT/'building_work/A04/Pixel Crawler - Free Pack/Environment'
A04_SHA='d704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b'

def embed(key,path):
    raw=Path(path).read_bytes(); images[key]='data:image/png;base64,'+base64.b64encode(raw).decode();return sha(raw)
def select(aid,name,rel,rect,pivot,collision=(),role='decor'):
    source=A04/rel;im=Image.open(source).convert('RGBA');x,y,w,h=rect
    crop=im.crop((x,y,x+w,y+h));assert crop.getbbox()
    # Native A04 16px is the logical grid; the independent PNG is exact 2x export.
    p=SPR/(aid+'.png');crop.resize((w*2,h*2),Image.Resampling.NEAREST).save(p)
    key='oakv4/selected/'+p.name;digest=embed(key,p)
    a={'id':aid,'version':1,'name':name,'category':'nature','tags':['원본 재사용','오크밸리 V4 후보'],
       'source':{'pack':'A04','file':p.name,'url':key,'hash':digest},
       'logicalSize':{'w':w,'h':h},'originalSize':{'w':w*2,'h':h*2},'pivot':dict(zip(('x','y'),pivot)),
       'pixelScale':{'sourceNativeTilePx':16,'logicalTilePx':16,'exportedTilePx':32,'resampling':'nearest_integer_2x_only'},
       'supportedDirections':['S'],'allowFlipX':False,'directionalSprites':{'S':{'url':key}},
       'collisionByDirection':{'S':[dict(zip(('offsetX','offsetY','w','h'),c)) for c in collision]},
       'elevationPolicy':{'blocksMovement':bool(collision),'minElevation':0,'maxElevation':1},
       'renderPass':'ySort','layerGroup':'foliage_props','height':pivot[1],
       'functionType':role,'implementationStatus':'candidate_static_original','approvalStatus':'unverified',
       'licenseStatus':'local_allowed','distribution':'private_only','newOriginalArtCount':0,
       'connectionRules':{'type':'individual sprite','overlap':'tree crowns may overlap; trunks and traversable paths remain separate'},
       'sourceParts':[{'pack':'A04','file':str(source.relative_to(A04.parent)), 'archiveSha256':A04_SHA,
                       'fileSha256':sha(source.read_bytes()),'rect':dict(zip(('x','y','w','h'),rect)),
                       'cropRgbaSha256':sha(crop.tobytes()),'rgbRecolored':False,'scale':1}]}
    bank[aid]=a;newassets.append(a);return aid

leaf=select('ov4_leaf_tree_a04','마을 활엽수','Props/Static/Trees/Model_01/Size_04.png',(0,0,80,128),(40,125),[(-7,-9,14,12)],'tree')
sapling=select('ov4_young_tree_a04','어린 활엽수','Props/Static/Trees/Model_01/Size_03.png',(0,0,48,96),(24,93),[(-5,-7,10,10)],'tree')
pine=select('ov4_pine_tree_a04','숲 침엽수','Props/Static/Trees/Model_02/Size_03.png',(0,80,48,80),(24,77),[(-5,-7,10,10)],'tree')
bush=select('ov4_round_bush_a04','길가 둥근 수풀','Props/Static/Vegetation.png',(0,32,48,32),(24,29),[(-14,-5,28,7)])
lowbush=select('ov4_low_bush_a04','마당 낮은 수풀','Props/Static/Vegetation.png',(0,0,48,32),(24,29),[(-12,-4,24,6)])
fern=select('ov4_fern_a04','숲 풀잎','Props/Static/Vegetation.png',(80,144,32,32),(16,29))
reeds=select('ov4_reeds_a04','물가 갈대','Props/Static/Vegetation.png',(128,160,32,32),(16,29))
flower=select('ov4_pink_flower_a04','정원 분홍꽃','Props/Static/Vegetation.png',(192,160,32,32),(16,29))
sprig=select('ov4_small_sprig_a04','작은 풀','Props/Static/Vegetation.png',(32,144,16,16),(8,13))

woodbench=select('ov4_wood_bench_a04','마을 목재 긴 의자','Structures/Buildings/Interior/Interior_Props_01.png',(128,288,48,32),(24,28),[(-23,-11,46,11)])
woodtable=select('ov4_wood_table_a04','여관 앞 나무 식탁','Structures/Buildings/Interior/Interior_Props_01.png',(0,0,64,32),(32,26),[(-30,-18,60,18)])
for a in (bank[woodbench],bank[woodtable]):a['category']='props'

buildingmap=json.loads((ROOT/'oakvalley_v4_assets/building-instance-map.json').read_text())
for a in json.loads((ROOT/'oakvalley_v4_assets/asset-registry.json').read_text()):
    a=copy.deepcopy(a);embed(a['source']['url'],ROOT/'oakvalley_v4_assets'/a['file']);bank[a['id']]=a
structuremap={q['instanceId']:q for q in buildingmap}
objects=[];interactions=copy.deepcopy(r['interactions'])
# Start from the prior exact-source exterior, removing the prior palette-only
# derivatives, oversized door rugs and sparse additions that did not define rooms.
for o0 in old['document']['objects']:
    o=copy.deepcopy(o0);aid=o['assetId'];iid=o['instanceId']
    if iid in structuremap:o['assetId']=structuremap[iid]['assetId']
    elif iid.endswith('_shadow') and iid[:-7] in structuremap:o['assetId']=structuremap[iid[:-7]]['shadowAssetId']
    elif aid.startswith('meadow_tree_a01_'):continue
    elif aid.startswith('meadow_bush_a01_'):continue
    elif aid.startswith('meadow_grass_a03_'):o['assetId']=sprig
    elif aid.startswith('meadow_flower_a03_'):continue
    elif aid in ['oak_wood_bench_a02','meadow_bank_bench_a01']:o['assetId']=woodbench
    elif aid in ['oak_table_set_a02','oak_market_stall_a02']:o['assetId']=woodtable
    # Move outdoor tables together with benches, each beside the inn facade.
    if iid=='village_notice':o['x'],o['y']=660,464
    if iid=='village_maren':o['x'],o['y']=640,544
    if iid=='village_elena':o['x'],o['y']=752,568
    if aid=='oak_market_stall_a02':o['x'],o['y']=824,376
    # Sawing and log stacks must not read as improvised stairs.
    if aid=='meadow_logs_a02' and o['x']==1084:continue
    if aid=='meadow_logs_a02' and o['x']==1064:o['x'],o['y']=1072,592
    if aid=='oak_sawing_station_a04':o['x'],o['y']=1056,656
    o['assetVersion']=bank[o['assetId']].get('version',1);objects.append(o)

def add(aid,x,y,label=None,solid=True,interaction=None):
    if not(0<=x<=W and 0<=y<=H):return None
    a=bank[aid];iid='ov4_'+aid+'_'+str(len(objects));o={'instanceId':iid,'assetId':aid,'assetVersion':a.get('version',1),
      'x':round(x),'y':round(y),'z':0,'direction':'S','layerGroup':a.get('layerGroup','foliage_props'),
      'label':label or a['name'],'solid':solid,'state':'fixed_town_scenery'}
    objects.append(o)
    if interaction:interactions[iid]=interaction
    return o
def dist(x,y,line):
    result=1e9
    for (ax,ay),(bx,by) in zip(line,line[1:]):
        dx,dy=bx-ax,by-ay;t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy or 1)))
        result=min(result,math.hypot(x-ax-t*dx,y-ay-t*dy))
    return result
def inside(x,y,p):
    hit=False;j=len(p)-1
    for i,(ax,ay) in enumerate(p):
        bx,by=p[j]
        if (ay>y)!=(by>y) and x<(bx-ax)*(y-ay)/(by-ay)+ax:hit=not hit
        j=i
    return hit
def rect(x,y,b,pad=0):return b[0]-pad<=x<=b[0]+b[2]+pad and b[1]-pad<=y<=b[1]+b[3]+pad
routes=[
 ([(320,-16),(320,136),(312,240),(344,328),(408,408),(488,424)],22),
 ([(0,704),(160,704),(272,688),(368,672),(464,640),(560,576),(608,544)],22),
 ([(784,424),(944,424),(1056,384),(1144,328),(1280,328),(1344,288),(1456,288)],24),
 ([(784,576),(832,640),(896,704),(1008,776),(1104,848),(1120,944),(1120,1024)],22),
 ([(400,608),(400,656),(368,672)],16),
 ([(640,752),(640,800),(720,816),(816,768),(896,704)],16),
 ([(944,608),(944,656),(896,704)],18),
 ([(384,704),(384,752),(328,800),(304,816)],12),
 ([(840,400),(1008,400),(1040,336),(1040,248),(976,248)],11),
]
# The former separate rectangular patches are one connected, irregular public
# frontage. Small grass pockets are enclosed deliberately, not checkerboard fill.
plaza=[(424,344),(800,344),(832,376),(848,424),(816,464),(800,560),
       (768,608),(608,608),(560,576),(560,472),(480,464),(416,432)]
workyard=[(864,576),(1008,552),(1104,584),(1104,704),(976,720),(864,672)]
def road(x,y,pad=0):return any(dist(x,y,line)<width+pad for line,width in routes)
def court(x,y):
    # Narrow shopfront street, a 64px connector and a small well court.
    frontage=[(424,344),(800,344),(832,376),(848,416),(816,440),(600,432),(480,440),(416,416)]
    wellcourt=[(640,480),(768,480),(800,512),(800,560),(768,600),(640,600),(624,568),(624,512)]
    return inside(x,y,frontage) or inside(x,y,wellcourt) or rect(x,y,(656,416,64,96))

def paved(x,y):return road(x,y) or court(x,y) or inside(x,y,workyard)
water=copy.deepcopy(old['document']['water'])
def wet(x,y,pad=0):
    if not(0<=x<W and 0<=y<H):return False
    for yy in range(max(0,int((y-pad)//16)),min(ROWS,int((y+pad)//16)+1)):
        for xx in range(max(0,int((x-pad)//16)),min(COLS,int((x+pad)//16)+1)):
            if water[yy*COLS+xx]!='none':return True
    return False

draws=[];ground=['meadow_grass']*(COLS*ROWS);paths=['none']*(COLS*ROWS)
FLOOR='oakv4/terrain/a04-floors-original.png';floorpath=A04/'Tilesets/Floors_Tiles.png';embed(FLOOR,floorpath)
def draw(key,box,x,y,w=16,h=16):draws.append({'image':key,'rect':dict(zip(('x','y','w','h'),box)),'x':int(x),'y':int(y),'w':w,'h':h})
for yy in range(0,H,16):
    for xx in range(0,W,16):draw(FLOOR,(16,160,16,16),xx,yy)

# Existing tested alpha connectivity masks, with exact A04 native tile RGB.
# This is a technical adapter, not a count of new art or recolored variants.
maskfile=ROOT/'oakvalley_v2/terrain/original-warm-path-mask.png';maskatlas=Image.open(maskfile).convert('RGBA')
floors=Image.open(floorpath).convert('RGBA');valid={0,1,2,3,4,6,7,8,9,11,12,13,14}
for name,sx in [('soil',176),('cobble',96)]:
    a=Image.new('RGBA',(15*16,16));rgb=floors.crop((sx,160,sx+16,176))
    for m in sorted(valid):
        tile=rgb.copy();tile.putalpha(maskatlas.crop((m*32,0,m*32+32,32)).resize((16,16),Image.Resampling.NEAREST).getchannel('A'));a.alpha_composite(tile,(m*16,0))
    p=SPR/('connected-'+name+'.png');a.save(p);embed('oakv4/terrain/connected-'+name+'.png',p)
    provenance.append({'key':'oakv4/terrain/connected-'+name+'.png','rgbSource':str(floorpath.relative_to(ROOT)),
        'rgbRect':[sx,160,16,16],'alphaSource':str(maskfile.relative_to(ROOT)),'rgbRecolored':False,'newArtCount':0})
for ty in range(ROWS):
 for tx in range(COLS):
    x,y=tx*16,ty*16
    for material,test in [('soil',paved),('cobble',court)]:
        m=sum(v for v,xx,yy in [(1,x,y),(2,x+16,y),(4,x+16,y+16),(8,x,y+16)] if not test(xx,yy))
        if m==15:continue
        if m not in valid:m=0 if test(x+8,y+8) else 15
        if m==15 or wet(x+8,y+8):continue
        draw('oakv4/terrain/connected-'+material+'.png',(m*16,0,16,16),x,y)
        ground[ty*COLS+tx]='stone_floor' if material=='cobble' else 'dirt'
        paths[ty*COLS+tx]='stone_path' if material=='cobble' else 'dirt_path'

# Same continuous shoreline geometry, now original A04 native16 water and bank.
WATER4='oakv4/terrain/a04-water-original.png';embed(WATER4,A04/'Tilesets/Water_tiles.png')
river=[(1096,-64),(1112,32),(1144,128),(1184,224),(1200,352),(1232,480),(1264,576),(1264,672),(1200,784),(1216,888),(1280,1072)]
def water_shape(x,y):
    return ((x-206)/96)**2+((y-850)/60)**2<1 or ((x-270)/64)**2+((y-872)/46)**2<1 or dist(x,y,river)<27+5*math.sin(y/91)
WM4={0:(0,0),1:(48,64),2:(16,64),3:(32,64),4:(16,0),6:(0,32),7:(16,48),8:(48,0),9:(64,32),11:(48,48),12:(32,0),13:(48,16),14:(16,16)}
for ty in range(ROWS):
 for tx in range(COLS):
    x,y=tx*16,ty*16
    m=sum(v for v,xx,yy in [(1,x,y),(2,x+16,y),(4,x+16,y+16),(8,x,y+16)] if not water_shape(xx,yy))
    if m in WM4:
        sx,sy=WM4[m];draw(WATER4,(sx,sy,16,16),x,y)
provenance.append({'key':WATER4,'source':'A04 Environment/Tilesets/Water_tiles.png','nativeTilePx':16,'rgbRecolored':False,'cornerMaskOrigins':WM4,'collisionGeometry':'V2 preserved, visual bank now native16'})
for yy in range(304,352,16):
 for xx in range(1136,1296,16):
    draw(FLOOR,(96,160,16,16),xx,yy);paths[(yy//16)*COLS+xx//16]='stone_bridge'
for d in old['terrainDraws']:
    if d['image']=='oakv2/terrain/cainos-wall.png':draws.append(copy.deepcopy(d))
for x,y,w,h in [(272,592,64,64),(520,768,64,64),(928,192,80,64)]:
 for yy in range(y,y+h,16):
  for xx in range(x,x+w,16):
    draw(FLOOR,(176,176,16,16),xx,yy);ground[(yy//16)*COLS+xx//16]='tilled_soil'

# Dense backdrop is authored in groves; original tree shapes remain at their
# actual native pixel scale. Nearest roads/courts/doors exclude trunks and crowns.
reserved=[(444,146,152,230),(660,206,160,170),(872,458,240,180),(308,462,156,180),(548,606,156,180),
          (240,472,100,220),(488,752,108,96),(900,160,136,144),
          (1272,264,128,168),(548,448,280,192)]
def blocked(x,y):return road(x,y,34) or court(x,y) or inside(x,y,workyard) or wet(x,y,36) or any(rect(x,y,b,18) for b in reserved)
groves=[(104,100,184,158,18),(664,28,316,106,22),(1010,108,126,148,13),
        (1394,532,72,270,12),(36,386,132,192,18),(112,994,236,124,18),
        (440,992,140,86,8),(1360,980,100,134,10),(184,300,88,110,8),
        (1088,512,52,70,3),(824,904,68,82,4)]
treepoints=[]
for cx,cy,rx,ry,n in groves:
    count=0
    for _ in range(n*80):
        if count==n:break
        t=rng.random()*math.tau;f=math.sqrt(rng.random());x=cx+math.cos(t)*f*rx;y=cy+math.sin(t)*f*ry
        if not(4<x<W-4 and 32<y<H-4) or blocked(x,y) or any(math.hypot(x-a,y-b)<38 for a,b in treepoints):continue
        treepoints.append((x,y));add(pine if count%7==0 else leaf if count%4 else sapling,x,y);count+=1
for x,y in [(592,520),(632,224),(696,192),(752,216),(280,512),(880,492),(452,724),(760,748),(140,804),(844,256),(1072,184),(1120,800)]:
    if not wet(x,y,20):add(sapling if x<900 else leaf,x,y);treepoints.append((x,y))
for i,(x,y) in enumerate(treepoints):
    if i%3==0 and not blocked(x+22,y+16):add(bush,x+22,y+16)
    if i%4==0 and not blocked(x-20,y+18):add(fern,x-20,y+18,solid=False)
# Defined short garden edges, open gate widths, and paired clusters near walls.
for x,y in [(248,528),(248,564),(248,676),(288,720),(420,724),
            (488,700),(488,736),(488,828),(544,864),(568,866),(720,864),(744,860),
            (420,456),(444,460),(596,460),(916,288),(1016,376),
            (1104,568),(1104,604),(1104,688),(1080,752)]:
    if not road(x,y,10):add(lowbush,x,y)
for x,y in [(436,352),(448,352),(452,456),(584,460),(272,576),(288,576),(528,752),(544,752),(680,848),(696,848)]:
    add(flower,x,y,solid=False)
for x,y in [(104,820),(112,832),(128,804),(176,776),(186,772),(280,804),(302,816),(312,824),(184,928),(200,930)]:
    if not wet(x,y) and not road(x,y,15):add(reeds,x,y,solid=False)

used={o['assetId'] for o in objects};r['assets']=[bank[aid] for aid in sorted(used)]
doc.update({'objects':objects,'ground':ground,'path':paths,'water':water,'revision':4,
            'requiredAssetVersions':{a['id']:a.get('version',1) for a in r['assets']},
            'notes':'V4 candidate: native A04 material family, connected town frontage, quarter-area interiors; originals and production saves untouched.'})
doc['settings']['name']='오크밸리 · 작은 집과 이어지는 골목'
r.update({'terrainDraws':draws,'interactions':{k:v for k,v in interactions.items() if k in {o['instanceId'] for o in objects}},
          'subtitle':'골목과 현관이 이어지고, 작은 집 안에 살림이 모이는 마을',
          'attachmentGroups':[{'parentAssetId':q['assetId'],'childAssetId':q['shadowAssetId'],'offset':{'x':0,'y':0},'role':'shadow'} for q in buildingmap],
          'candidateInfo':{'id':'WORLD-OAKVALLEY-COHERENCE-04','userApproval':'pending','previousVisualReview':'rejected_by_user',
                           'actualGameIntegration':False,'sourceEditorCompatibility':'provisional_extension','candidateEnvironmentRGBChanged':False}})
r['qa']['waypoints'].update({'rumor_board':{'x':660,'y':496},'elena':{'x':752,'y':600}})
world['regions']['oakvalley_village']=r
world.update({'id':'WORLD-OAKVALLEY-COHERENCE-04','revision':4,'startRegion':'oakvalley_village'})
if not args.exterior_only:
    indoors=ROOT/'oakvalley_v4_interiors'
    contract=json.loads((indoors/'door-contract.json').read_text()) if (indoors/'door-contract.json').exists() else json.loads((OUT/'door-contract.json').read_text())
    for q in contract['doors'].values():
        rid=q['interiorRegionId'];data=json.loads((indoors/rid/'bundle.json').read_text())
        rr=copy.deepcopy(data.get('region',data));ims=data.get('images',{});rr.pop('images',None)
        world['regions'][rid]=rr;images.update(ims)
        # Preserve exterior binding and actual door offset; interior authors may
        # adjust spawn/exit to keep the room genuinely compact.
        ex=next(p for p in doc['portals'] if p['id']==q['portal']['id']);ex.update(q['portal'])
        r['interactions'][q['portalBinding']['parentInstanceId']]=q['interaction']
        ir=world['regions'][rid];ir['document']['portals']=[copy.deepcopy(q['returnPortal']) if p['id']==q['returnPortal']['id'] else p for p in ir['document']['portals']]
    (OUT/'door-contract.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2))

for key,val in before['images'].items():assert images[key]==val,key
unchanged=[rid for rid in before['regions'] if rid!='oakvalley_village' and '_interior' not in rid]
# The other 15 original scenes are a strict comparison with V2, including all
# unrelated interior scenes. Only this village and its five V3 rooms may change.
for rid in v2['regions']:
    if rid!='oakvalley_village':assert world['regions'][rid]==v2['regions'][rid],rid
for key in ('quests','questBindings','autoAcceptQuestIds','initialContext','initialInventory','itemNames'):
    assert world.get(key)==before.get(key),key
suffix='exterior-preview-' if args.exterior_only else ''
(OUT/(suffix+'bundle.json')).write_text(json.dumps(world,ensure_ascii=False,indent=2))
(OUT/'selected-asset-registry.json').write_text(json.dumps(newassets,ensure_ascii=False,indent=2))
(OUT/'source-provenance.json').write_text(json.dumps({'candidateId':world['id'],'baseV3Sha256':sha(base.read_bytes()),
  'sourcePngFilesOverwritten':False,'externalReferencePixelsUsed':False,'globalRgbFilter':False,
  'oldImageKeysPreserved':len(before['images']),'unchangedOriginalScenes':15,'newOriginalArtCount':0,
  'terrainAdapters':provenance,'vegetationAssets':len(newassets),'buildingRegistry':'oakvalley_v4_assets/asset-registry.json'},ensure_ascii=False,indent=2))

decoded={}
def image(key):
    if key not in decoded:decoded[key]=Image.open(io.BytesIO(base64.b64decode(images[key].split(',',1)[1]))).convert('RGBA')
    return decoded[key]
def raster(rr):
    im=Image.new('RGBA',(W,H),(26,29,27,255));ab={a['id']:a for a in rr['assets']}
    for d in rr['terrainDraws']:
        z=d.get('rect');p=image(d['image']);p=p.crop((z['x'],z['y'],z['x']+z['w'],z['y']+z['h'])) if z else p
        im.alpha_composite(p.resize((int(d['w']),int(d['h'])),Image.Resampling.NEAREST),(int(d['x']),int(d['y'])))
    def order(o):
        rp=ab[o['assetId']].get('renderPass','ySort');return (-1e6 if rp=='ground' else 1e6 if rp=='foreground' else o['y'],o['instanceId'])
    for o in sorted(rr['document']['objects'],key=order):
        a=ab[o['assetId']];s=a.get('directionalSprites',{}).get(o.get('direction','S'),a['source']);p=image(s.get('url',a['source']['url']));z=s.get('rect',a['source'].get('rect'))
        if z:p=p.crop((z['x'],z['y'],z['x']+z['w'],z['y']+z['h']))
        p=p.resize((int(a['logicalSize']['w']),int(a['logicalSize']['h'])),Image.Resampling.NEAREST)
        im.alpha_composite(p,(round(o['x']-a['pivot']['x']),round(o['y']-a['pivot']['y'])))
    return im.convert('RGB')
raster(r).save(OUT/(suffix+'oakvalley_village.png'))
raster(r).crop((400,288,856,632)).resize((912,688),Image.Resampling.NEAREST).save(OUT/'frontage-review.png')
print(json.dumps({'candidate':world['id'],'exteriorOnly':args.exterior_only,'objects':len(objects),'assets':len(used),'terrainDraws':len(draws),'newOriginalArtCount':0},ensure_ascii=False))
