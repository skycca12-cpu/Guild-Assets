"""V6: natural material joins and a clear public route through the village.

Frozen V5 and original source files are read-only. All changes remain a private
candidate. Surface art, actual movement and user approval are separate states.
"""
from pathlib import Path
import argparse, base64, copy, hashlib, io, json, shutil
from PIL import Image
from build_v6_terrain_edges import apply_terrain_edges, add_soil_patch

P=argparse.ArgumentParser();P.add_argument('--root',type=Path,default=Path(__file__).resolve().parent)
P.add_argument('--props-registry',type=Path)
args=P.parse_args();ROOT=args.root.resolve();BASE=ROOT/'oakvalley_v5';OUT=ROOT/'oakvalley_v6';OUT.mkdir(exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
jwrite=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
BASE_SHA='0d9f60ec600ed036698962f9fe99c93333d9aeb441a763a1b8782f8bb14d6561'
assert sha((BASE/'bundle.json').read_bytes())==BASE_SHA
world=json.loads((BASE/'bundle.json').read_text());before=copy.deepcopy(world)
r=world['regions']['oakvalley_village'];doc=r['document'];oldr=before['regions']['oakvalley_village']
assets={a['id']:a for a in r['assets']}
terrain=apply_terrain_edges(world,ROOT,OUT)

removed={
 'oakv2_oak_table_set_a02_0113',
 'oakv2_oak_round_table_a04_0114',
 'oakv2_oak_market_stall_a02_0137',
}
moves={
 'oakv2_water_bench':(312,768),
 'oakv2_oak_wood_bench_a02_0116':(432,384),
 'oakv2_oak_wood_bench_a02_0115':(600,384),
 'village_notice':(640,456),
 # Delivery goods belong beside the shop wall, off the shared street.
 'oakv2_estate_a01_crate_0058':(824,336),
 'oakv2_estate_a01_crate_0059':(848,352),
 'oakv2_oak_tied_sack_a02_0132':(824,368),
 'oakv2_oak_open_grain_sack_a02_0133':(848,376),
 'oakv2_meadow_cart_a02_0057':(880,360),
 'oakv2_estate_barrel_a02_0060':(916,356),
}
labels={
 'oakv2_water_bench':'연못 곁 나무 벤치',
 'oakv2_square_bench':'우물가 나무 벤치',
 'oakv2_oak_wood_bench_a02_0115':'여관 오른쪽 쉼터 벤치',
 'oakv2_oak_wood_bench_a02_0116':'여관 왼쪽 쉼터 벤치',
}
objects=[]
for old in doc['objects']:
    if old['instanceId'] in removed:
        assert old['instanceId'] not in r['interactions']
        continue
    o=copy.deepcopy(old);iid=o['instanceId']
    if iid in moves:o['x'],o['y']=moves[iid]
    if iid in labels:o['label']=labels[iid]
    objects.append(o)
doc['objects']=objects

# The bench is in a small recess beside the path, facing the pond. Its approach
# joins the original trail; it does not replace or narrow the trail itself.
patch=add_soil_patch(world,ROOT,OUT,
 [(280,752),(310,744),(336,752),(340,764),(360,780),(344,792),(318,792),(284,784),(274,768)],
 seed=60605,name='pond_seating_recess')
terrain['allowedVisualRects']+=patch['allowedVisualRects']

palette_info=None
if args.props_registry:
    # Only an explicitly reviewed private adaptation can be installed. Original
    # image keys and asset definitions remain unchanged in the image bank.
    entry=json.loads(args.props_registry.read_text())
    for a0 in entry['assets']:
        a=copy.deepcopy(a0)
        private=(args.props_registry.parent/a['file']).resolve()
        raw=private.read_bytes();assert sha(raw)==a['source']['hash']
        key=a['source']['url'];assert key not in world['images']
        dest=OUT/'props-private'/Path(a['file']).name;dest.parent.mkdir(exist_ok=True);dest.write_bytes(raw)
        world['images'][key]='data:image/png;base64,'+base64.b64encode(raw).decode()
        r['assets'].append(a);assets[a['id']]=a
    for iid,new_aid in entry['instanceMappings'].items():
        o=next(o for o in objects if o['instanceId']==iid);o['assetId']=new_aid;o['assetVersion']=assets[new_aid]['version']
    palette_info={k:v for k,v in entry.items() if k!='assets'}
    jwrite(OUT/'props-adaptation-registry.json',entry)

doc['requiredAssetVersions']={a['id']:a.get('version',1) for a in r['assets']}
doc['revision']=6
doc['settings']['name']='오크밸리 · 자연스러운 경계와 길 옆 쉼터'
doc['notes']='V6 candidate: source-derived natural material boundaries, three outdoor tables removed, seating and delivery goods moved clear of routes. No crop growth, harvesting or sitting animation added.'
r['subtitle']='흙과 잔디가 맞물리고, 쉼터 옆으로 길이 이어지는 마을'
r['qa']['waypoints']['rumor_board']={'x':640,'y':484}
r['qa']['waypoints']['water_seat']={'x':312,'y':788}
r['qa']['waypoints']['shop_goods']={'x':848,'y':392}
r['candidateInfo']={
 'id':'WORLD-OAKVALLEY-FARMS-06','userApproval':'pending','actualGameIntegration':False,
 'sourceEditorCompatibility':'provisional_extension','candidateEnvironmentRGBChanged':bool(palette_info),
 'scope':'farm, road and bridge material boundaries; outdoor furniture layout; two prop material adaptations if selected',
 'newOriginalArtCount':0,'originalSourceFilesOverwritten':False,
}
world.update({'id':'WORLD-OAKVALLEY-FARMS-06','revision':6,'startRegion':'oakvalley_village'})

def sprite_rect(o,bank):
    a=bank[o['assetId']];return {'x':o['x']-a['pivot']['x'],'y':o['y']-a['pivot']['y'],'w':a['logicalSize']['w'],'h':a['logicalSize']['h']}
def colliders(o,bank):
    if not o.get('solid',True):return []
    return [{'x':o['x']+c['offsetX'],'y':o['y']+c['offsetY'],'w':c['w'],'h':c['h']}
            for c in bank[o['assetId']].get('collisionByDirection',{}).get(o.get('direction','S'),[])]
oldbank={a['id']:a for a in oldr['assets']};newbank={a['id']:a for a in r['assets']}
oldobs={o['instanceId']:o for o in oldr['document']['objects']};newobs={o['instanceId']:o for o in objects}
deltas=[];allowed_visual=copy.deepcopy(terrain['allowedVisualRects']);allowed_collision=[]
for iid in sorted(set(oldobs)|set(newobs)):
    old,new=oldobs.get(iid),newobs.get(iid)
    if old==new:continue
    q={'instanceId':iid,'kind':'removed' if new is None else 'updated','old':old,'new':new}
    for which,o,bank in [('old',old,oldbank),('new',new,newbank)]:
        if o is None:continue
        q[which+'SpriteRect']=sprite_rect(o,bank);q[which+'CollisionRects']=colliders(o,bank)
        allowed_visual.append(q[which+'SpriteRect']);allowed_collision+=q[which+'CollisionRects']
    deltas.append(q)

# Broad pathfinding alone can pass by detouring over grass. These routes instead
# describe the public lane itself, and are checked with direct key movement.
corridors=[
 {'id':'inn_street','points':[[424,408],[496,394],[590,394],[672,408],[754,406],[828,410],[944,424]],'halfWidth':9},
 {'id':'inn_door','points':[[544,376],[544,396]],'halfWidth':6},
 {'id':'shop_door','points':[[768,376],[768,406]],'halfWidth':6},
 {'id':'well_connector','points':[[692,416],[692,472],[680,496],[676,536],[700,552],[776,552],[800,576]],'halfWidth':7},
 {'id':'pond_walk','points':[[384,728],[384,752],[328,800],[304,816]],'halfWidth':9},
 {'id':'pond_bench_approach','points':[[352,780],[336,788],[312,788]],'halfWidth':5},
]
manifest={
 'candidateId':world['id'],'baseV5BundleSha256':BASE_SHA,'objectDeltas':deltas,
 'allowedVisualRects':allowed_visual,'allowedCollisionRects':allowed_collision,
 'terrainChangeManifest':'terrain-edge-change-manifest.json','smallEarthRecesses':[patch],
 'changedGroundCells':patch['changedGroundCells'],'corridors':corridors,
 'publicFurnitureIds':['oakv2_water_bench','oakv2_square_bench','oakv2_oak_wood_bench_a02_0115','oakv2_oak_wood_bench_a02_0116','village_notice'],
 'removedOutdoorTableIds':sorted(removed),'preservedUsefulWorkbench':'oakv2_oak_manual_workbench_a04_0141',
 'cropIdsPreserved':[o['instanceId'] for o in objects if o['assetId'] in ['meadow_carrot_a04','meadow_beet_a04','meadow_cabbage_a04']],
 'storyNoticeFlagPreserved':r['interactions']['village_notice']==oldr['interactions']['village_notice'],
 'paletteAdaptation':palette_info,'newOriginalArtCount':0,
 'review':{'visual':'pending','function':'pending','browser':'unverified','user':'pending','mainIntegration':False},
}
assert len(manifest['cropIdsPreserved'])==39
for iid in manifest['cropIdsPreserved']:assert oldobs[iid]==newobs[iid]
assert r['interactions']==oldr['interactions']
for key in ['water','path','elevation','portals','spawn','transitions']:
    assert doc[key]==oldr['document'][key],key
for key in ['quests','questBindings','autoAcceptQuestIds','initialContext','initialInventory','itemNames','sourceStory']:
    assert world.get(key)==before.get(key),key
for rid,reg in before['regions'].items():
    if rid!='oakvalley_village':assert world['regions'][rid]==reg,rid
for key,val in before['images'].items():assert world['images'][key]==val,key
jwrite(OUT/'bundle.json',world);jwrite(OUT/'layout-change-manifest.json',manifest)
for name in ['quest-bridge.js','source-quest-engine.js','door-contract.json']:
    shutil.copy2(BASE/name,OUT/name)
runtime=(BASE/'runtime.js').read_text().replace('Oakvalley V5 owner review candidate','Oakvalley V6 owner review candidate')
assert runtime.count('dungeon-guild:oakvalley-v5:20261204:source-quests-v1')==1
runtime=runtime.replace('dungeon-guild:oakvalley-v5:20261204:source-quests-v1','dungeon-guild:oakvalley-v6:20261205:source-quests-v1')
(OUT/'runtime.js').write_text(runtime,encoding='utf8')
template=(BASE/'index.template.html').read_text().replace('오크밸리 V5 검수본','오크밸리 V6 검수본').replace('V5 전용 저장','V6 전용 저장')
template=template.replace('흙과 잔자갈 골목','자연스러운 경계와 길 옆 쉼터')
(OUT/'index.template.html').write_text(template,encoding='utf8')
print(json.dumps({'candidate':world['id'],'bundleSha256':sha((OUT/'bundle.json').read_bytes()),'objectDeltas':len(deltas),
 'removedTables':len(removed),'terrainEdgeDraws':len(terrain['changedDraws']),'paletteApplied':bool(palette_info),'newOriginalArtCount':0},ensure_ascii=False))
