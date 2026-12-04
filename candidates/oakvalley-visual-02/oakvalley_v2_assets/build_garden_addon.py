"""Revision 2: one genuine sunflower; preserve the frozen 17-prop revision.

No medium flowering shrub/clump was found in the active supplied sources.
Do not replace that missing art with a composite or color-variant count.
"""
from pathlib import Path
from PIL import Image
import hashlib,io,json,os,shutil,zipfile

ROOT=Path(os.environ.get('OAKVALLEY_V2_WORKSPACE',Path(__file__).resolve().parents[1])).resolve()
OUT=ROOT/'oakvalley_v2_assets'
def sha(b):return hashlib.sha256(b).hexdigest()
for name in ['asset-registry.json','source-receipt.json','source-pixel-validation.json']:
 frozen=OUT/(name[:-5]+'.revision-1.json')
 if not frozen.exists():shutil.copy2(OUT/name,frozen)
registry=json.loads((OUT/'asset-registry.revision-1.json').read_text())
assert len(registry['assets'])==17,'The frozen initial source list must contain exactly 17 props.'
archive_sha='844756ba8c456caa4d3fe3e4431768771021b053ad21424720d723323c570b59'
archive=next((p for p in (ROOT/'project/local-only').glob('*.zip')if sha(p.read_bytes())==archive_sha),None)
if archive is None:raise FileNotFoundError('Verified unchanged user-supplied A02 ZIP is unavailable.')
member='Textures/TX Village Props.png'
with zipfile.ZipFile(archive)as z:data=z.read(member)
source=Image.open(io.BytesIO(data)).convert('RGBA');rect={'x':864,'y':256,'w':32,'h':64}
im=source.crop((864,256,896,320));id='oak_garden_sunflower_a02';file=f'sprites/{id}.png';im.save(OUT/file)
assert not source.crop((864,320,896,328)).getchannel('A').getbbox(),'Sunflower source crop would cut off its stem.'
digest=sha((OUT/file).read_bytes())
a={'id':id,'version':1,'name':'정원의 황갈색 해바라기','category':'nature','compositionRole':'garden_flower','file':file,
 'tags':['오크밸리 v2','실제 원본 재사용','추가 정원 후보'],
 'source':{'pack':'A02','file':file,'url':file,'hash':digest,'creatorUrl':'https://cainos.itch.io/pixel-art-platformer-village-props'},
 'sourceParts':[{'pack':'A02','file':member,'archiveSha256':archive_sha,'fileSha256':sha(data),'sourceUrl':'https://cainos.itch.io/pixel-art-platformer-village-props','nativeTilePx':32,'logicalTilePx':16,'rect':rect,'destination':[0,0],'cropPixelSha256':sha(im.tobytes()),'compositionScale':1,'compositionMode':'overwrite_nontransparent_original_rgba','label':'one_complete_original_sunflower','pixelEdits':'none'}],
 'sourceRect':rect,'originalSize':{'w':32,'h':64},'logicalSize':{'w':16,'h':32},'pixelScale':{'nativeTilePx':32,'logicalTilePx':16},
 'pivot':{'x':8,'y':32},'supportedDirections':['S'],'allowFlipX':False,'directionalSprites':{'S':{'url':file}},
 'collisionByDirection':{'S':[]},'elevationPolicy':{'blocksMovement':False,'minElevation':0,'maxElevation':1},'renderPass':'ySort','layerGroup':'foliage_props','height':29,
 'functionType':'decor','implementationStatus':'candidate_visual_prop_only','state':'static_original_candidate','status':'candidate','approvalStatus':'unverified','licenseStatus':'local_allowed','distribution':'private_only',
 'licenseEvidence':'project/asset-catalog/ASSET-LICENSES.md; original user-supplied A02 archive; no new license review',
 'connectionRules':{'placement':'small cultivated garden or fence edge; unchanged single source sunflower','rotation':'one fixed native view only','quantity':'one original form; other source sunflower poses/colors not added to inflate count'},
 'placementUse':'중간 높이의 단일 해바라기. 꽃 관목/꽃무더기를 확보했다고 주장하지 않음.',
 'reviewStatus':{'sourcePixels':'exact original crop; complete stem verified against following source rows','visual':'individual source crop reviewed at native and 2x logical camera','runtime':'unverified','user':'unapproved'},'sha256':digest}
registry.update({'revision':2,'frozenBaseAssetCount':17,'gardenAddonCount':1,'gardenLimitation':'No medium flowering shrub/clump found; one original sunflower only.'});registry['assets'].append(a)
(OUT/'asset-registry.json').write_text(json.dumps(registry,ensure_ascii=False,indent=2))
(OUT/'asset-registry.revision-2.json').write_text(json.dumps(registry,ensure_ascii=False,indent=2))
receipt=json.loads((OUT/'source-receipt.revision-1.json').read_text());receipt.update({'revision':2,'frozenBaseAssetCount':17,'gardenAddonCount':1,'gardenAddon':a['sourceParts'][0],'gardenLimitation':registry['gardenLimitation']});receipt['assets'].append(id)
(OUT/'source-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2))
(OUT/'source-receipt.revision-2.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2))
print(json.dumps({'frozenBase':17,'revision':2,'added':1,'total':18,'id':id},ensure_ascii=False))
