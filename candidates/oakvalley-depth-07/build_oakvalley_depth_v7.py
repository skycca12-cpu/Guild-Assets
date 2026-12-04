"""V7 private candidate: bridge depth, layered yards and purposeful interiors."""
from pathlib import Path
import argparse, copy, hashlib, json, shutil
from build_v7_bridge import apply_bridge

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parent)
parser.add_argument('--out',type=Path)
parser.add_argument('--bridge-only',action='store_true')
args=parser.parse_args();ROOT=args.root.resolve();BASE=ROOT/'oakvalley_v6'
OUT=(args.out or ROOT/'oakvalley_v7').resolve();OUT.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
BASE_SHA='0ca3228009b364f6691057cf0fbfb4d4037ba91af6e56f35009bc3e28f7decac'
assert sha(BASE/'bundle.json')==BASE_SHA
world=json.loads((BASE/'bundle.json').read_text());before=copy.deepcopy(world)
bridge=apply_bridge(world,ROOT,OUT);yards=None;interiors=None
if not args.bridge_only:
    from build_v7_yards import apply_yards
    from build_v7_interiors import apply_interiors
    yards=apply_yards(world,ROOT,OUT)
    interiors=apply_interiors(world,ROOT,OUT)

def spr(o,bank):
    a=bank[o['assetId']];return {'x':o['x']-a['pivot']['x'],'y':o['y']-a['pivot']['y'],'w':a['logicalSize']['w'],'h':a['logicalSize']['h']}
def cols(o,bank):
    if not o.get('solid',True):return []
    return [{'x':o['x']+c['offsetX'],'y':o['y']+c['offsetY'],'w':c['w'],'h':c['h']} for c in bank[o['assetId']].get('collisionByDirection',{}).get(o.get('direction','S'),[])]

changed={};unchanged=[]
for rid,r in world['regions'].items():
    old=before['regions'][rid]
    if r==old:unchanged.append(rid);continue
    olda={a['id']:a for a in old['assets']};newa={a['id']:a for a in r['assets']}
    oldo={o['instanceId']:o for o in old['document']['objects']};newo={o['instanceId']:o for o in r['document']['objects']}
    deltas=[];visual=[];collision=[]
    for iid in sorted(set(oldo)|set(newo)):
        a,b=oldo.get(iid),newo.get(iid)
        if a==b:continue
        d={'instanceId':iid,'kind':'added' if a is None else 'removed' if b is None else 'updated','old':a,'new':b}
        for label,o,bank in [('old',a,olda),('new',b,newa)]:
            if o is not None:
                d[label+'SpriteRect']=spr(o,bank);d[label+'CollisionRects']=cols(o,bank)
                visual.append(d[label+'SpriteRect']);collision+=d[label+'CollisionRects']
        deltas.append(d)
    if rid=='oakvalley_village':
        visual+=bridge['allowedVisualRects']
        if yards:visual+=yards.get('allowedVisualRects',[]);collision+=yards.get('allowedCollisionRects',[])
    else:
        # Helpers may additionally declare floor/wall changes that are not props.
        per=(interiors or {}).get('regions',{}).get(rid,{})
        if isinstance(per,dict):visual+=per.get('allowedVisualRects',[]);collision+=per.get('allowedCollisionRects',[])
    changed[rid]={'objectDeltas':deltas,'allowedVisualRects':visual,'allowedCollisionRects':collision,
      'changedGroundCells':[i for i,(a,b) in enumerate(zip(old['document']['ground'],r['document']['ground'])) if a!=b]}
    r['document']['revision']=7
    r['document']['requiredAssetVersions']={a['id']:a.get('version',1) for a in r['assets']}

r=world['regions']['oakvalley_village']
r['document']['settings']['name']='오크밸리 · 돌다리와 마당, 생활에 맞춘 실내'
r['document']['notes']='V7 source-asset candidate: stone bridge front, layered yard vegetation, functional furniture arrangement and open lower entrances. Official editor import and user approval pending.'
r['subtitle']='아치 아래로 물이 흐르고, 집의 쓰임이 읽히는 마을'
r['candidateInfo']={'id':'WORLD-OAKVALLEY-DEPTH-07','userApproval':'pending','actualGameIntegration':False,
 'sourceEditorCompatibility':'provisional_extension','scope':'bridge, yards, five compact Oakvalley interiors','newOriginalArtCount':0,
 'originalSourceFilesOverwritten':False}
world.update({'id':'WORLD-OAKVALLEY-DEPTH-07','revision':7,'startRegion':'oakvalley_village'})
# None of the previous texture keys, actor art, source quests or navigation
# material arrays may silently change during this candidate assembly.
for key,val in before['images'].items():assert world['images'][key]==val,key
for key in ['quests','questBindings','autoAcceptQuestIds','initialContext','initialInventory','itemNames','sourceStory']:
    assert world.get(key)==before.get(key),key
for rid in world['regions']:
    old,new=before['regions'][rid],world['regions'][rid]
    for key in ['portals','spawn','water','path','elevation','transitions']:
        assert new['document'][key]==old['document'][key],(rid,key)
    assert new['player']==old['player'],rid
    for asset in old['assets']:assert asset in new['assets'],(rid,asset['id'])
assert r['collisionZones']==before['regions']['oakvalley_village']['collisionZones']
crops=[o for o in before['regions']['oakvalley_village']['document']['objects'] if o['assetId'] in ['meadow_carrot_a04','meadow_beet_a04','meadow_cabbage_a04']]
assert len(crops)==39 and all(o in r['document']['objects'] for o in crops)
base_manifest=json.loads((BASE/'layout-change-manifest.json').read_text())
manifest={'candidateId':world['id'],'baseV6BundleSha256':BASE_SHA,'regions':changed,
 'objectDeltas':changed['oakvalley_village']['objectDeltas'],
 'allowedVisualRects':changed['oakvalley_village']['allowedVisualRects'],
 'allowedCollisionRects':changed['oakvalley_village']['allowedCollisionRects'],
 'changedGroundCells':changed['oakvalley_village']['changedGroundCells'],
 'corridors':base_manifest['corridors'],'unchangedRegions':unchanged,'preservedCropCount':len(crops),
 'bridge':bridge,'yards':yards,'interiors':interiors,'newOriginalArtCount':0,
 'review':{'visual':'pending','function':'pending','browser':'unverified','officialEditor':'unverified','user':'pending','mainIntegration':False}}
for name,data in [('bundle.json',world),('layout-change-manifest.json',manifest)]:
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
for name in ['quest-bridge.js','source-quest-engine.js','door-contract.json']:shutil.copy2(BASE/name,OUT/name)
runtime=(BASE/'runtime.js').read_text()
assert runtime.count('dungeon-guild:oakvalley-v6:20261205:source-quests-v1')==1
runtime=runtime.replace('dungeon-guild:oakvalley-v6:20261205:source-quests-v1','dungeon-guild:oakvalley-v7:20261205:source-quests-v1')
runtime=runtime.replace('Oakvalley V6 owner review candidate','Oakvalley V7 owner review candidate')
(OUT/'runtime.js').write_text(runtime,encoding='utf8')
template=(BASE/'index.template.html').read_text().replace('오크밸리 V6 검수본','오크밸리 V7 검수본').replace('V6 전용 저장','V7 전용 저장')
template=template.replace('자연스러운 경계와 길 옆 쉼터','돌다리와 마당, 생활에 맞춘 실내')
template=template.replace('문을 열고, 마을 안으로.','마당을 지나, 집 안으로.')
template=template.replace('여관과 가게, 작업장, 두 집의 문 앞에서 E를 누르면 안으로 들어갈 수 있어요. 생활 소품을 살펴보고 같은 문으로 마당에 돌아와 보세요.',
 '여관과 가게, 작업장, 두 집의 문 앞에서 E를 누르면 안으로 들어갈 수 있어요. 실내에서는 아래쪽의 열린 입구에서 E를 눌러 마당으로 돌아옵니다. 집마다 다른 가구 배치와 창가의 생활 소품을 살펴보세요.')
(OUT/'index.template.html').write_text(template,encoding='utf8')
print(json.dumps({'candidate':world['id'],'bundleSha256':sha(OUT/'bundle.json'),'changedRegions':list(changed),
 'unchangedRegions':len(unchanged),'newImages':len(world['images'])-len(before['images']),'out':str(OUT)},ensure_ascii=False))
