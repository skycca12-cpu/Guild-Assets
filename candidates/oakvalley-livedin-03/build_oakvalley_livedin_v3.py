"""One village + five real interiors, privately rendered from owner assets.

The preceding candidate is a fixed read-only input. Only the revised village and
new interior scenes receive the material palette. No source/game/character/save
files are overwritten. New interior IDs remain a provisional editor extension.
"""
from pathlib import Path
from PIL import Image
from collections import Counter
import argparse,base64,copy,hashlib,importlib.util,io,json

ROOT=Path(__file__).resolve().parent;OUT=ROOT/'oakvalley_v3';OUT.mkdir(exist_ok=True)
BASE=ROOT/'oakvalley_v2/bundle.json'
BASE_SHA='82177126a7b640519626b19852d68fdddb4d1b73716d9f1d4d9e63e232d73379'
hashbytes=lambda b:hashlib.sha256(b).hexdigest()
assert hashbytes(BASE.read_bytes())==BASE_SHA,'Do not alter the previous candidate'
parser=argparse.ArgumentParser();parser.add_argument('--exterior-preview',action='store_true');args=parser.parse_args()
world=json.loads(BASE.read_text());original=copy.deepcopy(world)
spec=importlib.util.spec_from_file_location('oak_style',OUT/'style_recipe.py');style=importlib.util.module_from_spec(spec);spec.loader.exec_module(style)
r=world['regions']['oakvalley_village'];doc=r['document'];objs=doc['objects']
assetbank={a['id']:copy.deepcopy(a)for rr in world['regions'].values()for a in rr['assets']}
registry={a['id']:a for a in r['assets']};density_receipt=[]
# Separate the source log pile from the sawing station; the former two stacked
# piles read like a staircase and obscured the different work areas.
removed_ids=set()
for o in objs:
    if o['assetId']=='meadow_logs_a02' and o['x']==1064 and o['y']==640:o['x'],o['y']=1072,592
    elif o['assetId']=='meadow_logs_a02' and o['x']==1084 and o['y']==666:removed_ids.add(o['instanceId'])
    elif o['assetId']=='oak_tied_sack_a02' and o['x']==1072 and o['y']==700:removed_ids.add(o['instanceId'])
    elif o['assetId']=='oak_sawing_station_a04' and o['x']==1048 and o['y']==664:o['x'],o['y']=1060,656
objs[:]=[o for o in objs if o['instanceId'] not in removed_ids]
def add(aid,x,y,label=None,interaction=None,solid=True):
    if aid not in registry:
        assert aid in assetbank,aid;registry[aid]=copy.deepcopy(assetbank[aid])
    a=registry[aid];iid='oakv3_'+aid+'_'+str(len(objs))
    o={'instanceId':iid,'assetId':aid,'assetVersion':a.get('version',1),'x':x,'y':y,'z':0,'direction':'S',
       'layerGroup':a.get('layerGroup','foliage_props'),'label':label or a['name'],'solid':solid,'state':'candidate'}
    objs.append(o)
    if interaction:r['interactions'][iid]=interaction
    density_receipt.append({'instanceId':iid,'assetId':aid,'x':x,'y':y,'role':label or a['name']})
    return o

# Purposeful small outdoor rooms rather than evenly distributed decoration.
# Keep door approaches, the village's quest actors and four travel routes clear.
placements=[
 ('oak_ceramic_water_jar_a02',592,386,'여관에서 쓰는 물단지'),
 ('estate_barrel_a02',610,400,'여관 식재료 보관 통'),
 ('oak_tied_sack_a02',594,418,'배달된 식재료 자루'),
 ('meadow_logs_a02',422,324,'여관 난방용 장작'),
 ('oak_garden_sunflower_a02',436,348,'여관 담장 옆 꽃'),
 ('oak_garden_sunflower_a02',448,350,'여관 담장 옆 꽃'),
 ('oak_open_grain_sack_a02',858,402,'상점 곡물 진열'),
 ('oak_ceramic_water_jar_a02',904,376,'상점 생활용품'),
 ('estate_a01_crate',872,358,'상점 뒤편 물품 상자'),
 ('estate_barrel_a02',918,396,'반입 대기 물품'),
 ('oak_flower_floor_pot_a04',768,466,'상점 골목 꽃화분'),
 ('oak_leaf_floor_pot_a04',756,454,'상점 골목 잎화분'),
 ('meadow_bucket_a02',724,536,'우물 물받이'),
 ('oak_ceramic_water_jar_a02',744,532,'우물 옆 물단지'),
 ('oak_leaf_floor_pot_a04',596,598,'광장 벤치 옆 화분'),
 ('oak_flower_floor_pot_a04',720,600,'광장 가장자리 화분'),
 ('meadow_logs_a02',468,548,'서쪽 집 겨울 장작'),
 ('meadow_bucket_a02',324,584,'텃밭 물주기 양동이'),
 ('estate_barrel_a02',284,550,'서쪽 집 보관 통'),
 ('oak_ceramic_water_jar_a02',300,562,'빨래 자리 물단지'),
 ('oak_wood_bench_a02',464,624,'서쪽 집 앞 쉬는 자리'),
 ('meadow_logs_a02',716,696,'남쪽 집 장작 보관'),
 ('oak_ceramic_water_jar_a02',674,760,'남쪽 집 물단지'),
 ('oak_wood_bench_a02',664,824,'텃밭을 보는 자리'),
 ('meadow_bucket_a02',504,804,'남쪽 텃밭 물받이'),
 ('oak_garden_sunflower_a02',680,840,'남쪽 담장 꽃'),
 ('oak_garden_sunflower_a02',696,840,'남쪽 담장 꽃'),
 ('estate_a01_crate',1080,708,'공방 원재료 상자'),
 ('oak_ceramic_water_jar_a02',1008,690,'공방 물통'),
 ('oak_wood_bench_a02',1056,732,'작업장 휴식 의자'),
 ('oak_leaf_floor_pot_a04',1010,760,'공방 입구 화분'),
 ('meadow_bank_bench_a01',1096,424,'다리 아래 강을 보는 자리'),
]
for aid,x,y,label in placements:add(aid,x,y,label,solid=not 'sunflower' in aid)

# Flowering/leafy borders form short groups beside yards. They leave full-sized
# openings and never create walls through the road or door return point.
hedges=[(392,456),(412,452),(604,454),(624,458),(648,454),
        (292,746),(316,748),(400,746),(424,742),
        (556,870),(580,866),(604,872),(724,862),(748,858),
        (920,284),(940,286),(980,284),(996,280),
        (1088,440),(1108,446),(1128,452)]
for i,(x,y) in enumerate(hedges):add('meadow_bush_a01_'+str([3,4,5][i%3]),x,y,'마당 가장자리 수풀')

doc['revision']=3;doc['notes']='Lived-in Oakvalley candidate; material-specific derivative palette and five independently enterable interiors. Original source and official saves unchanged.'
doc['settings']['name']='오크밸리 · 오늘도 문을 여는 마을'
r['subtitle']='열린 문, 작은 정원, 일상으로 이어지는 골목'
r['interactions']['village_tool_seller']['text']='막힌 덩굴을 치우려면 도끼가 필요합니다. 한 자루에 15G예요.'
building_labels={'village_inn':'마을 여관','village_shop':'잡화 상점','village_workshop':'목재와 수리 공방',
                 'village_home_west':'밭가 주택','village_home_south':'골목 주택'}
for o in objs:
    if o['instanceId'] in building_labels:o['label']=building_labels[o['instanceId']]
r['assets']=list(registry.values())
scene_ids=['oakvalley_village']
interior_ids=['oakvalley_inn_interior','oakvalley_shop_interior','oakvalley_workshop_interior','oakvalley_home_west_interior','oakvalley_home_south_interior']
if not args.exterior_preview:
    contract=json.loads((OUT/'door-contract.json').read_text())
    for rid in interior_ids:
        p=ROOT/'oakvalley_v3_interiors'/rid/'bundle.json'
        if not p.is_file():raise FileNotFoundError('Required actual interior is not built: '+str(p))
        q=json.loads(p.read_text())
        # Interior builder exports a standalone scene object plus private images.
        rr=q.get('region',q);ims=q.get('images',{})
        if 'images' in rr:rr=copy.deepcopy(rr);rr.pop('images')
        world['regions'][rid]=rr;world['images'].update(ims);scene_ids.append(rid)
        assetbank.update({a['id']:a for a in rr['assets']})
    for building_id,row in contract['doors'].items():
        doc['portals'].append(copy.deepcopy(row['portal']))
        r.setdefault('portalBindings',[]).append(copy.deepcopy(row['portalBinding']))
        r['interactions'][building_id]=copy.deepcopy(row['interaction'])
        indoor=world['regions'][row['interiorRegionId']]
        exit_id=row['returnPortal']['id']
        assert any(p['id']==exit_id for p in indoor['document']['portals']),exit_id
        indoor['document']['portals']=[copy.deepcopy(row['returnPortal'])if p['id']==exit_id else p for p in indoor['document']['portals']]
        # The original woven rug makes the actual wooden door readable beside
        # the shop's large blue display window. No invented doorway rectangle.
        add('ovi3_rug_small',row['portal']['x'],row['portal']['y']+32,building_labels[building_id]+' 문 앞 매트',solid=False)
    r['assets']=list(registry.values())

# Characters and their source image bytes are globally protected, including the
# old world's existing character sheets that are shared with new indoor scenes.
protected=set()
for rr in world['regions'].values():
    if rr.get('player',{}).get('image'):protected.add(rr['player']['image'])
    for a in rr['assets']:
        if a.get('category')=='npc' or a.get('functionType')=='npc':
            protected.add(a['source']['url']);protected.update(s['url']for s in a.get('directionalSprites',{}).values()if 'url'in s)
derived={};derivative_receipt=[];image_dir=OUT/'styled-private';image_dir.mkdir(exist_ok=True)
def derived_url(key,material='environment'):
    if key in protected:return key
    token=(key,material)
    if token in derived:return derived[token]
    raw=base64.b64decode(world['images'][key].split(',',1)[1]);im=Image.open(io.BytesIO(raw)).convert('RGBA')
    styled=style.apply(im,material);buf=io.BytesIO();styled.save(buf,format='PNG');b=buf.getvalue()
    new='oakv3/style/'+hashbytes(b)[:16]+'-'+Path(key).name
    world['images'][new]='data:image/png;base64,'+base64.b64encode(b).decode()
    (image_dir/Path(new).name).write_bytes(b);derived[token]=new
    derivative_receipt.append({'originalImageKey':key,'originalPngSha256':hashbytes(raw),'derivedImageKey':new,'derivedPngSha256':hashbytes(b),
      'styleRecipe':style.STYLE_ID,'material':material,'originalSize':list(im.size),'alphaPreserved':True,'sourceUnmodified':True,'newArtCount':0})
    return new

for rid in scene_ids:
    rr=world['regions'][rid]
    for d in rr.get('terrainDraws',[]):
        water_material=rid=='oakvalley_village' and ('shore' in d['image'] or (d['image']=='terrain/bluexel-tileset.png' and 288<=d.get('rect',{}).get('y',0)<=416))
        d['image']=derived_url(d['image'],'water' if water_material else 'environment')
    for a in rr['assets']:
        key=a['source']['url']
        if key in protected or 'shadow' in a['id'].lower():continue
        a['originalSource']=copy.deepcopy(a['source']);a['source']['url']=derived_url(key)
        a['source']['hash']=hashbytes(base64.b64decode(world['images'][a['source']['url']].split(',',1)[1]))
        if 'sha256'in a:a['sha256']=a['source']['hash']
        for direction,s in a.get('directionalSprites',{}).items():
            if s.get('url'):s['url']=derived_url(s['url'])
        a['version']=a.get('version',1)+1
        a['styleDerivation']={'recipe':style.STYLE_ID,'geometryAndAlpha':'unchanged','approval':'pending','newArtCount':0}
        a['approvalStatus']='unverified'
    versions={a['id']:a.get('version',1)for a in rr['assets']}
    for o in rr['document']['objects']:o['assetVersion']=versions[o['assetId']]
    rr['document']['requiredAssetVersions']=versions
    rr.setdefault('candidateInfo',{}).update({'id':'WORLD-OAKVALLEY-LIVEDIN-03','userApproval':'pending',
      'sourceEditorCompatibility':'provisional_extension','actualGameIntegration':False,'styledDerivativeIncluded':True,
      'candidateEnvironmentRGBChanged':True,'sourcePngFilesOverwritten':False,'externalDoorPlacementPendingRoot':False})
    if rid in interior_ids:
        rr['document']['notes']='Owner-private lived-in room candidate; exact source shape/alpha and separate environment RGB style derivatives. Original character bytes preserved. Five-room portal/catalog support is a provisional extension, not production editor compatibility.'

world['id']='WORLD-OAKVALLEY-LIVEDIN-03';world['revision']=3;world['startRegion']='oakvalley_village'
unchanged=[rid for rid in original['regions']if rid!='oakvalley_village']
for rid in unchanged:assert world['regions'][rid]==original['regions'][rid],rid
for k,v in original['images'].items():assert world['images'][k]==v,k
for key in protected:
    if key in original['images']:assert world['images'][key]==original['images'][key]
for k in original:
    if k not in ['id','revision','startRegion','regions','images']:assert world[k]==original[k],k

suffix='exterior-preview-'if args.exterior_preview else ''
(OUT/(suffix+'bundle.json')).write_text(json.dumps(world,ensure_ascii=False,indent=2))
(OUT/(suffix+'source-provenance.json')).write_text(json.dumps({'candidateId':world['id'],'baseSha256':BASE_SHA,'style':style.STYLE_SPEC,
 'imageDerivatives':derivative_receipt,'protectedCharacterKeys':sorted(protected),'originalImageKeysUnchanged':len(original['images']),
 'unchangedExistingScenes':unchanged,'sourcePngFilesOverwritten':False,'publicImageUploadAllowed':False},ensure_ascii=False,indent=2))
(OUT/(suffix+'composition-report.json')).write_text(json.dumps({'candidateId':world['id'],'newPurposefulPlacements':density_receipt,'styleRecipe':style.STYLE_ID,
 'newInteriorCount':len(scene_ids)-1,'changedExistingScenes':['oakvalley_village'],'userApproval':'pending'},ensure_ascii=False,indent=2))

# Reproducible review raster; actual runtime captures are taken separately.
decoded={}
def image(key):
    if key not in decoded:decoded[key]=Image.open(io.BytesIO(base64.b64decode(world['images'][key].split(',',1)[1]))).convert('RGBA')
    return decoded[key]
def raster(rr):
    canvas=Image.new('RGBA',(1440,1008),(26,29,27,255));ab={a['id']:a for a in rr['assets']}
    for d in rr['terrainDraws']:
        a=image(d['image']);z=d.get('rect',{'x':0,'y':0,'w':a.width,'h':a.height});piece=a.crop((z['x'],z['y'],z['x']+z['w'],z['y']+z['h'])).resize((int(d['w']),int(d['h'])),Image.Resampling.NEAREST)
        canvas.alpha_composite(piece,(int(d['x']),int(d['y'])))
    def rank(o):
        rp=ab[o['assetId']].get('renderPass','ySort');return(-1e6 if rp=='ground' else 1e6 if rp=='foreground'else o['y'],o['instanceId'])
    for o in sorted(rr['document']['objects'],key=rank):
        a=ab[o['assetId']];s=a.get('directionalSprites',{}).get(o.get('direction','S'),a['source']);im=image(s.get('url',a['source']['url']))
        z=s.get('rect',a['source'].get('rect'))
        if z:im=im.crop((z['x'],z['y'],z['x']+z['w'],z['y']+z['h']))
        size=a['logicalSize'];pivot=a['pivot'];im=im.resize((int(size['w']),int(size['h'])),Image.Resampling.NEAREST)
        canvas.alpha_composite(im,(round(o['x']-pivot['x']),round(o['y']-pivot['y'])))
    return canvas.convert('RGB')
for rid in scene_ids:raster(world['regions'][rid]).save(OUT/(suffix+rid+'.png'))
print(json.dumps({'candidate':world['id'],'previewOnly':args.exterior_preview,'bundleSha256':hashbytes((OUT/(suffix+'bundle.json')).read_bytes()),
 'newInteriorCount':len(scene_ids)-1,'newDensityPlacements':len(density_receipt),'paletteImageDerivatives':len(derivative_receipt),'protectedCharacterImages':len(protected)},ensure_ascii=False))
