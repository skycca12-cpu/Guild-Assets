"""Build one private map revision from frozen V4 and the owner's A04 originals.

Original discrete stones are terrain placements, not generated texture or new art.
No source pixels, previous candidates, characters, interiors or game saves are edited.
"""
from pathlib import Path
from PIL import Image
import argparse, base64, copy, hashlib, io, json, math, random, shutil
import numpy as np

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--root', type=Path, default=ROOT)
args = parser.parse_args()
ROOT = args.root.resolve()
BASE = ROOT / 'oakvalley_v4'
OUT = ROOT / 'oakvalley_v5'
PNG = OUT / 'terrain-private'
PNG.mkdir(parents=True, exist_ok=True)
sha = lambda b: hashlib.sha256(b).hexdigest()
jwrite = lambda p, x: p.write_text(json.dumps(x, ensure_ascii=False, indent=2), encoding='utf8')
BASE_SHA = '58f63c8e769a2b91f362427946f5951bdf7d99ecf330d35fc8480f2bcc91a173'
assert sha((BASE / 'bundle.json').read_bytes()) == BASE_SHA
world = json.loads((BASE / 'bundle.json').read_text())
before = copy.deepcopy(world)
r = world['regions']['oakvalley_village']
doc = r['document']
images = world['images']
W, H, T = 1440, 1008, 16
A04 = ROOT / 'building_work/A04/Pixel Crawler - Free Pack/Environment'
PACK_SHA = 'd704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b'
SOURCE_HASHES = {
    'Tilesets/Floors_Tiles.png': '9c30bb02ff1f776ed6a036270af63d9ad2e369c37c68440f28b1a87ad0d44891',
    'Props/Static/Rocks.png': '37b0e1bd023f945099f30cf79d37a8098a5acbb5c616a4c2482bc0cb3c923464',
    'Props/Static/Vegetation.png': '44259a988c5f5b83ca0f15fb980a30d2f44e50e86f486df0b8ae6e68ed8bb65b',
}
source_images = {}
for rel, digest in SOURCE_HASHES.items():
    p = A04 / rel
    assert sha(p.read_bytes()) == digest, rel
    source_images[rel] = Image.open(p).convert('RGBA')
terms = A04.parent / 'Terms.txt'
assert sha(terms.read_bytes()) == '1d3e08e2ded4b14b716d8fdd60270ce653deac35e8e3231c7b15d46d4a1822b0'

def decoded(key):
    return Image.open(io.BytesIO(base64.b64decode(images[key].split(',', 1)[1]))).convert('RGBA')

def embed(key, p):
    assert key not in before['images'], key
    b = p.read_bytes()
    images[key] = 'data:image/png;base64,' + base64.b64encode(b).decode()
    return sha(b)

registry = []
native_sprites = {}
checks = []

def original(aid, name, rel, box):
    x, y, w, h = box
    p = PNG / (aid + '.png')
    crop = source_images[rel].crop((x, y, x+w, y+h))
    assert crop.getbbox()
    exported = crop.resize((w*2, h*2), Image.Resampling.NEAREST)
    exported.save(p)
    key = 'oakv5/terrain/' + p.name
    a = {
        'id': aid, 'version': 1, 'name': name, 'category': 'terrain',
        'source': {'pack': 'A04', 'file': p.name, 'url': key, 'hash': embed(key, p)},
        'logicalSize': {'w': w, 'h': h}, 'originalSize': {'w': w*2, 'h': h*2},
        'pivot': {'x': w/2, 'y': h}, 'pixelScale': {'sourceNativeTilePx':16, 'logicalTilePx':16, 'exportedTilePx':32, 'resampling':'nearest_integer_2x_only'},
        'supportedDirections':['S'], 'allowFlipX':False, 'directionalSprites': {'S': {'url':key}},
        'collisionByDirection': {'S':[]}, 'height':0, 'elevationPolicy': {'blocksMovement':False},
        'renderPass':'ground', 'layerGroup':'ground', 'ySort':False, 'foreground':False,
        'connectionRules':{'type':'ground decoration' if w<16 else 'source terrain tile', 'walkable':True, 'height':0, 'preserveOriginalScale':True},
        'status':'candidate_original_reuse', 'approvalStatus':'pending', 'licenseStatus':'local_allowed',
        'distribution':'private_only', 'newOriginalArtCount':0,
        'sourceParts':[{'pack':'A04','archiveSha256':PACK_SHA,'file':'Environment/'+rel,
                        'fileSha256':SOURCE_HASHES[rel], 'rect':dict(zip(('x','y','w','h'),box)),
                        'cropRgbaSha256':sha(crop.tobytes()), 'rgbRecolored':False, 'alphaChanged':False}],
    }
    registry.append(a)
    native_sprites[aid] = crop
    checks.append({'id':aid,'originalRgbaExact':exported.resize(crop.size,Image.Resampling.NEAREST).tobytes()==crop.tobytes(),
                   'logicalSize':[w,h], 'originalCropRgbaSha256':sha(crop.tobytes()), 'independentPngSha256':a['source']['hash']})
    return a

pebble_specs = [
    ('rock_flat_a','Rocks.png',(101,72,5,2),1),
    ('rock_flat_b','Rocks.png',(117,71,5,3),1),
    ('rock_flat_c','Rocks.png',(117,86,5,3),1),
    ('rock_small_d','Rocks.png',(133,71,6,4),.5),
    ('grit_01','Vegetation.png',(227,403,1,2),32),
    ('grit_02','Vegetation.png',(235,402,3,4),12),
    ('grit_03','Vegetation.png',(235,410,3,4),18),
    ('grit_04','Vegetation.png',(252,401,3,3),8),
    ('grit_05','Vegetation.png',(237,418,2,3),26.5),
]
pebbles = [original('ov5_'+aid, '원본 잔자갈 '+aid, 'Props/Static/'+fn, box) for aid,fn,box,weight in pebble_specs]
assert len({native_sprites[a['id']].tobytes() for a in pebbles}) == 9
soils = [original('ov5_soil_'+str(i), '원본 흙 '+str(i), 'Tilesets/Floors_Tiles.png',(x,160,16,16)) for i,x in enumerate([176,192,208])]
assert len({native_sprites[a['id']].tobytes() for a in soils}) == 3

# Preserve the tested V4 path footprint, including original transparent grass edges.
# RGB comes from three genuine same-row soil variations, never brightness filters.
old_soil_key = 'oakv4/terrain/connected-soil.png'
old_cobble_key = 'oakv4/terrain/connected-cobble.png'
alpha_atlas = decoded(old_soil_key).getchannel('A')
valid = [0,1,2,3,4,6,7,8,9,11,12,13,14]
atlas_keys = []
for i,a in enumerate(soils):
    atlas = Image.new('RGBA',(240,16))
    tile = native_sprites[a['id']]
    for m in valid:
        c = tile.copy()
        c.putalpha(alpha_atlas.crop((m*16,0,m*16+16,16)))
        atlas.alpha_composite(c,(m*16,0))
    p = PNG / ('ov5_connected_soil_'+str(i)+'.png')
    atlas.resize((480,32),Image.Resampling.NEAREST).save(p)
    key = 'oakv5/terrain/'+p.name
    digest = embed(key,p)
    atlas_keys.append(key)
    registry.append({'id':'ov5_connected_soil_'+str(i),'version':1,'category':'terrain',
        'source':{'file':p.name,'url':key,'hash':digest}, 'logicalSize':{'w':240,'h':16},'originalSize':{'w':480,'h':32},
        'pivot':{'x':0,'y':0},'collisionByDirection':{'S':[]},'height':0,'renderPass':'ground','layerGroup':'ground',
        'ySort':False,'foreground':False,'status':'candidate_technical_adapter','approvalStatus':'pending','newOriginalArtCount':0,
        'sourceAssetId':a['id'],'sourceAlphaKey':old_soil_key,'rgbRecolored':False,
        'connectionRules':{'mask':'1 NW + 2 NE + 4 SE + 8 SW outside path','validMasks':valid,'tileLogicalPx':16,'tilePngPx':32,
                           'collision':'preserve V4 geometry','rotation':0}, 'distribution':'private_only'})

rng = random.Random(5120426)
coverage = Image.new('L',(W,H))
new_draws = []
soil_tiles = []
removed_cobble = 0
for d in r['terrainDraws']:
    if d['image'] == old_cobble_key:
        removed_cobble += 1
        continue
    nd = copy.deepcopy(d)
    if d['image'] == old_soil_key:
        # Variation changes source texels only, with no square brightness patchwork.
        v = rng.randrange(3)
        nd['image'] = atlas_keys[v]
        nd['rect'] = {k:d['rect'][k]*2 for k in ('x','y','w','h')}
        z = d['rect']
        coverage.paste(alpha_atlas.crop((z['x'],z['y'],z['x']+16,z['y']+16)),(d['x'],d['y']))
        soil_tiles.append({'x':d['x'],'y':d['y'],'variant':v,'mask':z['x']//16})
    new_draws.append(nd)

soil = np.asarray(coverage) == 255
# Water and bridge retain their existing visual and collision geometry. Do not
# put apparent gravel under a water bank, crop bed, rail or deck drawn later.
for d in r['terrainDraws']:
    is_water = d['image']=='oakv4/terrain/a04-water-original.png'
    is_bridge = d['image']=='oakv4/terrain/a04-floors-original.png' and d.get('rect',{}).get('x')==96
    is_crop = d['image']=='oakv4/terrain/a04-floors-original.png' and d.get('rect',{}).get('y')==176
    if is_water or is_bridge or is_crop:
        x,y,w,h = int(d['x']),int(d['y']),int(d['w']),int(d['h'])
        soil[max(0,y):min(H,y+h),max(0,x):min(W,x+w)] = False

yy,xx = np.mgrid[:H,:W].astype(np.float32)
def line_distance(points):
    ds = np.full((H,W),1e9,dtype=np.float32)
    for (ax,ay),(bx,by) in zip(points,points[1:]):
        dx,dy = bx-ax,by-ay
        t = np.clip(((xx-ax)*dx+(yy-ay)*dy)/(dx*dx+dy*dy or 1),0,1)
        ds = np.minimum(ds,np.hypot(xx-ax-t*dx,yy-ay-t*dy))
    return ds

def smooth(a):
    a = np.clip(a,0,1)
    return a*a*(3-2*a)

# These are lanes through the existing dirt footprint, not a new street grid.
lanes = [
    ('north_forest',[(320,-16),(320,136),(312,240),(344,328),(408,408),(488,424)],22,.12),
    ('west_arrival',[(0,704),(160,704),(272,688),(368,672),(464,640),(560,576),(608,544),(654,536)],22,.25),
    ('east_arrival',[(784,424),(944,424),(1056,384),(1144,328),(1280,328),(1344,288),(1456,288)],24,.26),
    ('south_arrival',[(784,576),(832,640),(896,704),(1008,776),(1104,848),(1120,944),(1120,1024)],22,.25),
    ('shopfront',[(424,408),(496,394),(590,394),(672,408),(754,406),(828,410)],23,.32),
    ('inn_door',[(544,352),(544,396)],12,.09),
    ('shop_door',[(768,352),(768,404)],12,.11),
    ('well_approach',[(687,413),(692,472),(680,520),(704,567),(784,576)],21,.22),
    ('west_home',[(400,608),(400,656),(368,672)],16,.055),
    ('south_home',[(640,752),(640,800),(720,816),(816,768),(896,704)],16,.065),
    ('workshop_door',[(944,608),(944,656),(896,704)],18,.22),
    ('pond_path',[(384,704),(384,752),(328,800),(304,816)],12,.035),
    ('garden_path',[(840,400),(1008,400),(1040,336),(1040,248),(976,248)],11,.035),
]
density = np.full((H,W),.016,dtype=np.float32)
route_distances = {}
for name,points,width,peak in lanes:
    ds = line_distance(points)
    route_distances[name] = ds
    profile = smooth(1-ds/(width*.92))
    value = peak*(.10+.90*profile)
    if name=='north_forest':
        value *= .30+.70*smooth((yy-176)/230)
    if name=='west_arrival':
        value *= .30+.70*smooth((xx-96)/350)
    if name=='south_arrival':
        value *= .34+.66*smooth((992-yy)/240)
    density = np.maximum(density,np.where(ds<width,value,0))

# A working yard receives more grit locally, while its margins and households
# retain visible earth. Low-frequency variation breaks a uniform spotted carpet.
yard = np.exp(-(((xx-1015)/66)**2+((yy-649)/40)**2)/2)
density = np.maximum(density,.19*yard)
variation = np.clip(.90+.20*np.sin(xx/31+np.sin(yy/79))+.14*np.cos(yy/23-xx/41),.58,1.22)
density *= variation
# Grass-edge coverage is already the original connected alpha. Stones fade
# within those edge tiles, instead of all ending on the same rectangle.
edge = np.zeros((H,W),dtype=np.float32)
for t in soil_tiles:
    x,y=t['x'],t['y']
    edge[y:y+16,x:x+16] = .42 if t['mask'] else 1.0
density *= edge
density *= soil
desired_pixels = int(density.sum())
eligible = np.flatnonzero(density)
weights = density.ravel()[eligible].astype(np.float64)
weights /= weights.sum()
np_rng = np.random.default_rng(5120426)
occupied = np.zeros((H,W),dtype=bool)
placements = []
pebble_draws = []
actual = 0
for batch in range(16):
    if actual >= desired_pixels:
        break
    samples = np_rng.choice(eligible,size=max(2048,(desired_pixels-actual)//3),p=weights)
    for q in samples:
        if actual>=desired_pixels:
            break
        a = rng.choices(pebbles,weights=[s[3] for s in pebble_specs],k=1)[0]
        im = native_sprites[a['id']]
        w,h = im.size
        x,y = int(q%W-w//2),int(q//W-h//2)
        if x<0 or y<0 or x+w>W or y+h>H:
            continue
        alpha = np.asarray(im)[:,:,3]>0
        if not np.all(soil[y:y+h,x:x+w][alpha]) or np.any(occupied[y:y+h,x:x+w][alpha]):
            continue
        occupied[y:y+h,x:x+w] |= alpha
        n = int(alpha.sum())
        actual += n
        dd = {'image':a['source']['url'],'rect':{'x':0,'y':0,'w':w*2,'h':h*2},'x':x,'y':y,'w':w,'h':h}
        pebble_draws.append(dd)
        placements.append({'assetId':a['id'],'x':x,'y':y,'w':w,'h':h,'sourceAlphaPixels':n})
assert actual>=desired_pixels
assert not np.any(occupied & ~soil)

# Sparse original grass tips cross dirt margins only. They have no collision or
# story role and are drawn beneath the unchanged objects/characters.
grass_key = 'oakv4/selected/ov4_small_sprig_a04.png'
grass_draws = []
grass_centers = []
grass_groups = [(300,256,2),(346,330,3),(396,424,2),(180,728,2),
                (344,696,3),(444,640,2),(624,574,2),(792,596,2),
                (836,434,2),(1008,400,3),(1040,256,2),(1132,362,2),
                (1096,700,2),(1100,820,2),(644,788,3),(784,806,3)]
edge_tiles = [t for t in soil_tiles if t['mask']]
for cx,cy,count in grass_groups:
    nearby = sorted(edge_tiles,key=lambda t:(t['x']+8-cx)**2+(t['y']+8-cy)**2)[:6]
    made = 0
    for _ in range(60):
        if made==count:
            break
        t = rng.choice(nearby)
        x,y=t['x']+rng.randint(3,12),t['y']+rng.randint(3,12)
        if (x-cx)**2+(y-cy)**2>35**2 or not(16<x<W-16 and 16<y<H-16):
            continue
        if min(route_distances[n][y,x] for n in ['inn_door','shop_door','workshop_door'])<18:
            continue
        if any((x-px)**2+(y-py)**2<10**2 for px,py in grass_centers):
            continue
        if not soil[max(0,y-2):y+3,max(0,x-2):x+3].any():
            continue
        grass_centers.append((x,y));made+=1
        grass_draws.append({'image':grass_key,'rect':{'x':0,'y':0,'w':32,'h':32},'x':x-8,'y':y-13,'w':16,'h':16})

insert_at = next(i for i,d in enumerate(new_draws) if d['image']=='oakv4/terrain/a04-water-original.png')
r['terrainDraws'] = new_draws[:insert_at]+pebble_draws+grass_draws+new_draws[insert_at:]
doc['ground'] = ['dirt' if q=='stone_floor' else q for q in doc['ground']]
doc['path'] = ['dirt_path' if q=='stone_path' else q for q in doc['path']]
doc['revision'] = 5
doc['settings']['name'] = '오크밸리 · 흙과 잔자갈 골목'
doc['notes'] = 'V5 candidate: original fine pebbles over connected earth; density follows travel lanes. V4 objects, collision, water, stone bridge, interiors, quests and previous saves preserved.'
r['subtitle'] = '작은 자갈이 모이는 골목과 흙이 드러나는 집 앞마당'
r['candidateInfo'] = {
    'id':'WORLD-OAKVALLEY-GRAVEL-05','userApproval':'pending','previousVisualReview':'path_revision_requested_by_user',
    'actualGameIntegration':False,'sourceEditorCompatibility':'provisional_extension','candidateEnvironmentRGBChanged':False,
    'sourceReuse':'A04 original soil and 9 unique original small stones; zero new original art',
}
world.update({'id':'WORLD-OAKVALLEY-GRAVEL-05','revision':5,'startRegion':'oakvalley_village'})
for rid,old in before['regions'].items():
    if rid!='oakvalley_village':
        assert world['regions'][rid]==old,rid
for key in ['assets','player','interactions','attachmentGroups','portalBindings','rendering','qa','collisionZones']:
    assert r[key]==before['regions']['oakvalley_village'][key],key
for key in ['objects','portals','spawn','water','elevation','transitions','requiredAssetVersions']:
    assert doc[key]==before['regions']['oakvalley_village']['document'][key],key
for k,v in before['images'].items():
    assert images[k]==v,k
for k in ['quests','autoAcceptQuestIds','initialInventory','itemNames','initialContext','questBindings','sourceStory']:
    assert world.get(k)==before.get(k),k
jwrite(OUT/'bundle.json',world)
jwrite(OUT/'terrain-asset-registry.json',{'candidateId':world['id'],'status':'candidate_original_reuse','newOriginalArtCount':0,
    'uniqueReusedStoneShapes':9,'uniqueReusedSoilTiles':3,'technicalConnectionAdapters':3,
    'editorContract':'existing candidate terrainDraws; official terrain import unverified','assets':registry})
jwrite(OUT/'terrain-placement-manifest.json',{'candidateId':world['id'],'coordinateSpace':'logical 16 px tiles',
    'pebbles':placements,'grassTips':grass_centers,'soilTiles':soil_tiles,
    'sourceReuseNotNewArtCount':True,'gravelDoesNotChangeCollision':True})
zones = [
    ('shopfront',(580,380,160,40)),('well_approach',(668,448,48,64)),('workshop_yard',(992,616,72,64)),
    ('west_home_yard',(380,612,40,48)),('south_home_path',(628,764,40,40)),('north_forest',(296,80,48,112)),
    ('west_woodland',(64,684,112,40)),('pond_footpath',(354,744,48,40)),
]
stats=[]
for name,(x,y,w,h) in zones:
    area=int(soil[y:y+h,x:x+w].sum())
    filled=int(occupied[y:y+h,x:x+w].sum())
    stats.append({'zone':name,'rect':[x,y,w,h],'eligibleEarthPixels':area,'actualStoneAlphaPixels':filled,'actualStoneCoverage':round(filled/area,4) if area else 0})
oldbridge=[d for d in before['regions']['oakvalley_village']['terrainDraws'] if d['image']=='oakv4/terrain/a04-floors-original.png' and d.get('rect',{}).get('x')==96]
newbridge=[d for d in r['terrainDraws'] if d['image']=='oakv4/terrain/a04-floors-original.png' and d.get('rect',{}).get('x')==96]
assert oldbridge==newbridge
jwrite(OUT/'source-provenance.json',{'candidateId':world['id'],'baseV4BundleSha256':BASE_SHA,'sourceArchiveSha256':PACK_SHA,
    'sourceFiles':SOURCE_HASHES,'sourceTermsSha256':sha(terms.read_bytes()),'sourcePngFilesOverwritten':False,
    'referenceGamePixelsUsed':False,'globalRgbFilter':False,'pebbleRotationOrReflection':False,
    'newOriginalArtCount':0,'uniqueReusedStoneShapes':9,'duplicateSourceRectsNotCounted':[[101,88,5,2],[101,103,5,3],[117,103,6,4]],
    'oldImageKeysPreserved':len(before['images']),'otherScenesPreserved':20,'fiveInteriorsPreserved':True,
    'originalVillageObjectsPreserved':len(doc['objects']),'originalBridgeTilesPreserved':len(newbridge),
    'removedCourtCobbleDraws':removed_cobble,'soilTiles':len(soil_tiles),'pebblePlacements':len(placements),'grassTips':len(grass_draws),
    'stoneAlphaCoverageOfEarth':round(actual/int(soil.sum()),5),'allStonesWithinEarthMask':True,'noStoneAlphaOverlap':True,
    'zones':stats,'visualReview':'pending','actualBrowserVerified':False,'userVisualApproval':'pending','productionIntegration':False,
    'limitations':['No finished gravel tile exists in inspected sources; discrete original stone sprites are used.',
                   'Terrain relief, broad empty lawn and mixed prop outlines remain separate art tasks.']})
jwrite(OUT/'source-pixel-validation.json',{'passed':all(q['originalRgbaExact'] for q in checks),'checks':checks,
    'newOriginalArtCount':0,'sourcePixelChanges':0,'sourcePngFilesOverwritten':False})
for fn in ['quest-bridge.js','source-quest-engine.js','door-contract.json']:
    shutil.copy2(BASE/fn,OUT/fn)
runtime=(BASE/'runtime.js').read_text().replace('Oakvalley V4 owner review candidate','Oakvalley V5 owner review candidate')
assert runtime.count('dungeon-guild:oakvalley-v4:20261204:source-quests-v1')==1
runtime=runtime.replace('dungeon-guild:oakvalley-v4:20261204:source-quests-v1','dungeon-guild:oakvalley-v5:20261204:source-quests-v1')
(OUT/'runtime.js').write_text(runtime,encoding='utf8')
template=(BASE/'index.template.html').read_text().replace('오크밸리 V4 검수본','오크밸리 V5 검수본').replace('V4 전용 저장','V5 전용 저장')
template=template.replace('작은 집과 중세 골목','흙과 잔자갈 골목')
template=template.replace('여관과 광장, 작업장이 이어지는 마을','흙과 잔자갈 길이 집 앞마당으로 이어지는 마을')
(OUT/'index.template.html').write_text(template,encoding='utf8')
print(json.dumps({'candidate':world['id'],'bundleSha256':sha((OUT/'bundle.json').read_bytes()),'removedCobbleTiles':removed_cobble,
    'pebblePlacements':len(placements),'uniqueReusedStones':9,'newOriginalArtCount':0,'zones':stats},ensure_ascii=False))
