"""Stage a PRIVATE candidate adapter from a supplied project; never changes the source project.

Usage: python prepare_adapter.py --project /path/to/source --bundle /path/to/bundle.json
Outputs reviewed patch + candidate-only files next to this script. No git, HTTP, or production saves.
"""
from pathlib import Path
import argparse, base64, copy, difflib, hashlib, io, json
from PIL import Image

p=argparse.ArgumentParser()
p.add_argument('--project',type=Path,required=True)
p.add_argument('--bundle',type=Path,required=True)
a=p.parse_args()
project=a.project.resolve(); bundle=json.loads(a.bundle.read_text())
out=Path(__file__).resolve().parent/'staged'
out.mkdir(parents=True,exist_ok=True)
if out==project or project in out.parents and out.name!='staged':
    raise RuntimeError('Output must be an isolated staging directory.')
manifest=copy.deepcopy(bundle)
png_dir=out/'public/assets/guild-estate-candidate'
png_dir.mkdir(parents=True,exist_ok=True)
images={}; paths={}
for key,data_uri in bundle['images'].items():
    if not data_uri.startswith('data:image/png;base64,'):
        raise ValueError(f'Only embedded PNG sources accepted: {key}')
    raw=base64.b64decode(data_uri.split(',',1)[1],validate=True)
    im=Image.open(io.BytesIO(raw)); im.load(); images[key]=im.convert('RGBA')
    name=hashlib.sha256(raw).hexdigest()[:20]+'.png'
    (png_dir/name).write_bytes(raw)
    paths[key]='/assets/guild-estate-candidate/'+name

# Compose the atlas draw list, not a newly drawn approximation.
terrain=Image.new('RGBA',(1440,1008),(0,0,0,0))
for t in bundle['terrainDraws']:
    im=images[t['image']]; r=t.get('rect',{'x':0,'y':0,'w':im.width,'h':im.height})
    crop=im.crop((r['x'],r['y'],r['x']+r['w'],r['y']+r['h']))
    if crop.size!=(t['w'],t['h']):crop=crop.resize((t['w'],t['h']),Image.Resampling.NEAREST)
    terrain.alpha_composite(crop,(round(t['x']),round(t['y'])))
terrain.save(png_dir/'terrain.png')
doc=copy.deepcopy(bundle['document']);doc['status']='candidate'
doc['baseGroundImageUrl']='/assets/guild-estate-candidate/terrain.png'
doc['sourceAtlasRendering']=True
for asset in manifest['assets']:
    asset['source']['url']=paths[asset['source']['url']]
    for sprite in asset['directionalSprites'].values():sprite['url']=paths[sprite['url']]
manifest['document']=doc
manifest['images']=paths
for draw in manifest['terrainDraws']:draw['image']=paths[draw['image']]
if manifest.get('player'):manifest['player']['image']=paths[manifest['player']['image']]
manifest['integrationStatus']='private-candidate-adapter; not-active; user-approval-pending'
candidate_data=out/'data/world-editor/candidates/guild-estate-story'
candidate_data.mkdir(parents=True,exist_ok=True)
(candidate_data/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
(candidate_data/'guild-estate-map.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2))
(candidate_data/'asset-definitions.json').write_text(json.dumps(manifest['assets'],ensure_ascii=False,indent=2))

# Stage an ID-preserving registry merge and a draft in the isolated output only.
# No active.json is ever created. Refuse collisions rather than replace an asset.
registry_rel=Path('data/world-editor/assets/registry.json')
registry=json.loads((project/registry_rel).read_text())
existing_ids={asset['id'] for asset in registry.get('assets',[])}
collisions=existing_ids.intersection(asset['id'] for asset in manifest['assets'])
if collisions:raise RuntimeError('Candidate ID collision; no existing asset may be overwritten: '+', '.join(sorted(collisions)))
registry['assets']+=copy.deepcopy(manifest['assets'])
registry['updatedAt']=doc['updatedAt']
registry_dest=out/registry_rel;registry_dest.parent.mkdir(parents=True,exist_ok=True)
registry_dest.write_text(json.dumps(registry,ensure_ascii=False,indent=2))
draft_dest=out/'data/world-editor/regions/guild_estate/draft.json'
draft_dest.parent.mkdir(parents=True,exist_ok=True)
draft_dest.write_text(json.dumps(doc,ensure_ascii=False,indent=2))

changes={}
contract_path='src/game/worldEditorContract.ts'
original=(project/contract_path).read_text()
old='export const VALID_14_REGION_IDS = new Set<string>(ALL_14_WORLD_REGIONS.map((r) => r.id));'
new='''// Candidate-only estate catalog entry: already present in exteriorRegionRegistry.
// This does not promote the estate to live or modify existing region IDs.
if (!ALL_14_WORLD_REGIONS.some((r) => r.id === 'guild_estate')) {
  ALL_14_WORLD_REGIONS.push({
    id: 'guild_estate', nameKo: '길드 부지', nameEn: 'Guild Estate',
    branch: 'core', mapX: 0, mapY: 0,
    summaryKo: '낡은 길드 건물과 정리할 자유 부지 — 별도 후보 검수',
    gameUnlockStatus: 'planned', environment: 'guild', defaultBgm: 'bgm_guild_day',
    connectedRegionIds: ['adventurer_guild', 'oakvalley_village'],
  });
}

export const VALID_14_REGION_IDS = new Set<string>(ALL_14_WORLD_REGIONS.map((r) => r.id));'''
if original.count(old)!=1:raise RuntimeError('Contract region registration anchor changed; review latest source.')
edited=original.replace(old,new)
anchor='  baseGroundImageUrl?: string | null;'
if edited.count(anchor)!=1:raise RuntimeError('Contract ground URL anchor changed.')
edited=edited.replace(anchor,anchor+'''
  /** Private estate candidate: base image is composed from source atlas cells.
   * Semantic ground/path/elevation arrays remain for collision and handoff.
   * Tile painting requires re-baking this manifest; object editing is independent.
   */
  sourceAtlasRendering?: boolean;''')
changes[contract_path]=(original,edited)

runtime_path='src/game/worldEditorRuntime.ts'
original=(project/runtime_path).read_text();edited=original
anchor='''  // 1. Ground layer
  if (layerVisibility.ground) {'''
replacement='''  // Isolated estate candidate: render the exact source-atlas terrain composite.
  // Other regions keep the existing renderer unchanged.
  if (doc.regionId === 'guild_estate' && doc.sourceAtlasRendering && doc.baseGroundImageUrl) {
    const sourceTerrain = getCachedEditorImage(doc.baseGroundImageUrl);
    ctx.imageSmoothingEnabled = false;
    if (layerVisibility.ground && sourceTerrain) {
      ctx.drawImage(sourceTerrain, 0, 0, WORLD_EDITOR_PIXEL_W, WORLD_EDITOR_PIXEL_H);
    }
    return canvas;
  }

  // 1. Ground layer
  if (layerVisibility.ground) {'''
if edited.count(anchor)!=1:raise RuntimeError('Terrain renderer anchor changed; review source.')
edited=edited.replace(anchor,replacement)
anchor='''  // Terrain offscreen cache key
  const cacheKey ='''
replacement='''  // Include candidate PNG readiness so the first async load cannot cache an empty terrain.
  const candidateTerrainReady = doc.regionId === 'guild_estate' && doc.sourceAtlasRendering && doc.baseGroundImageUrl
    ? Boolean(getCachedEditorImage(doc.baseGroundImageUrl)) : false;
  // Terrain offscreen cache key
  const cacheKey ='''
if edited.count(anchor)!=1:raise RuntimeError('Terrain cache anchor changed; review source.')
edited=edited.replace(anchor,replacement)
anchor="${doc.regionId}:${doc.revision}:${doc.updatedAt}:${doc.baseGroundImageUrl ?? ''}:${"
replacement="${doc.regionId}:${doc.revision}:${doc.updatedAt}:${doc.baseGroundImageUrl ?? ''}:${candidateTerrainReady}:${"
if edited.count(anchor)!=1:raise RuntimeError('Terrain cache key anchor changed; review source.')
edited=edited.replace(anchor,replacement)
changes[runtime_path]=(original,edited)

patch=[];hashes={}
for path,(old,new) in changes.items():
    dest=out/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(new)
    patch+=list(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+path,tofile='b/'+path))
    hashes[path]={'originalSha256':hashlib.sha256(old.encode()).hexdigest(),'candidateSha256':hashlib.sha256(new.encode()).hexdigest()}
(Path(__file__).parent/'guild-estate-candidate.patch').write_text(''.join(patch))
(Path(__file__).parent/'source-hashes.json').write_text(json.dumps(hashes,indent=2))
(Path(__file__).parent/'candidate-inputs.json').write_text(json.dumps({'bundleSha256':hashlib.sha256(a.bundle.read_bytes()).hexdigest(),'objects':len(doc['objects']),'assets':len(manifest['assets']),'updatedAt':doc['updatedAt']},indent=2))
print(json.dumps({'staged':str(out),'objects':len(doc['objects']),'assets':len(manifest['assets']),'existingAssetsPreserved':len(existing_ids),'sourceProjectUnchanged':True,'activeWritten':False},ensure_ascii=False))
