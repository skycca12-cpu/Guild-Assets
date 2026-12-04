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
project=a.project.resolve(); bundle_bytes=a.bundle.read_bytes(); bundle=json.loads(bundle_bytes)
out=Path(__file__).resolve().parent/'staged'
out.mkdir(parents=True,exist_ok=True)
if out==project or project in out.parents and out.name!='staged':
    raise RuntimeError('Output must be an isolated staging directory.')
manifest=copy.deepcopy(bundle)
png_dir=out/'public/assets/sunlit-meadow-candidate'
png_dir.mkdir(parents=True,exist_ok=True)
images={}; paths={}
for key,data_uri in bundle['images'].items():
    if not data_uri.startswith('data:image/png;base64,'):
        raise ValueError(f'Only embedded PNG sources accepted: {key}')
    raw=base64.b64decode(data_uri.split(',',1)[1],validate=True)
    im=Image.open(io.BytesIO(raw)); im.load(); images[key]=im.convert('RGBA')
    name=hashlib.sha256(raw).hexdigest()[:20]+'.png'
    (png_dir/name).write_bytes(raw)
    paths[key]='/assets/sunlit-meadow-candidate/'+name

# Remove only obsolete, generated candidate PNG copies from previous staging runs.
# Original source files and the supplied project are outside this directory.
expected_png_names={Path(v).name for v in paths.values()}|{'terrain.png'}
for stale in png_dir.glob('*.png'):
    if stale.name not in expected_png_names:stale.unlink()

# Compose the atlas draw list, not a newly drawn approximation.
terrain=Image.new('RGBA',(1440,1008),(0,0,0,0))
for t in bundle['terrainDraws']:
    im=images[t['image']]; r=t.get('rect',{'x':0,'y':0,'w':im.width,'h':im.height})
    crop=im.crop((r['x'],r['y'],r['x']+r['w'],r['y']+r['h']))
    if crop.size!=(t['w'],t['h']):crop=crop.resize((t['w'],t['h']),Image.Resampling.NEAREST)
    terrain.alpha_composite(crop,(round(t['x']),round(t['y'])))
terrain.save(png_dir/'terrain.png')
doc=copy.deepcopy(bundle['document']);doc['status']='candidate'
doc['baseGroundImageUrl']='/assets/sunlit-meadow-candidate/terrain.png'
doc['sourceAtlasRendering']=True
doc['sourceAtlasElevationOffsetPx']=bundle.get('rendering',{}).get('elevationVisualOffsetPx',0)
for asset in manifest['assets']:
    asset['source']['url']=paths[asset['source']['url']]
    for sprite in asset['directionalSprites'].values():sprite['url']=paths[sprite['url']]
manifest['document']=doc
manifest['images']=paths
for draw in manifest['terrainDraws']:draw['image']=paths[draw['image']]
if manifest.get('player'):manifest['player']['image']=paths[manifest['player']['image']]
manifest['integrationStatus']='private-candidate-render-adapter; not-active; source-editor-interactions-unverified; user-approval-pending'
candidate_data=out/'data/world-editor/candidates/sunlit-meadow-story'
candidate_data.mkdir(parents=True,exist_ok=True)
(candidate_data/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
(candidate_data/'sunlit-meadow-map.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2))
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
# Candidate documents remain under candidates/ only. Existing region drafts and active maps are never staged.

changes={}
contract_path='src/game/worldEditorContract.ts'
original=(project/contract_path).read_text()
# sunlit_meadow is already a valid source region; do not alter its region catalog.
edited=original
anchor='  baseGroundImageUrl?: string | null;'
if edited.count(anchor)!=1:raise RuntimeError('Contract ground URL anchor changed.')
edited=edited.replace(anchor,anchor+'''
  /** Private sunlit-meadow candidate: base image is composed from source atlas cells.
   * Semantic ground/path/elevation arrays remain for collision and handoff.
   * Tile painting requires re-baking this manifest; object editing is independent.
   */
  sourceAtlasRendering?: boolean;
  /** Zero for atlas scenes whose height is already expressed in screen coordinates. */
  sourceAtlasElevationOffsetPx?: number;''')
changes[contract_path]=(original,edited)

runtime_path='src/game/worldEditorRuntime.ts'
original=(project/runtime_path).read_text();edited=original
anchor='''  // 1. Ground layer
  if (layerVisibility.ground) {'''
replacement='''  // Isolated sunlit-meadow candidate: render the exact source-atlas terrain composite.
  // Other regions keep the existing renderer unchanged.
  if (doc.regionId === 'sunlit_meadow' && doc.sourceAtlasRendering && doc.baseGroundImageUrl) {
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
  const candidateTerrainReady = doc.regionId === 'sunlit_meadow' && doc.sourceAtlasRendering && doc.baseGroundImageUrl
    ? Boolean(getCachedEditorImage(doc.baseGroundImageUrl)) : false;
  // Terrain offscreen cache key
  const cacheKey ='''
if edited.count(anchor)!=1:raise RuntimeError('Terrain cache anchor changed; review source.')
edited=edited.replace(anchor,replacement)
anchor="${doc.regionId}:${doc.revision}:${doc.updatedAt}:${doc.baseGroundImageUrl ?? ''}:${"
replacement="${doc.regionId}:${doc.revision}:${doc.updatedAt}:${doc.baseGroundImageUrl ?? ''}:${candidateTerrainReady}:${"
if edited.count(anchor)!=1:raise RuntimeError('Terrain cache key anchor changed; review source.')
edited=edited.replace(anchor,replacement)
# Atlas scenes already contain the visible hill offset. Apply the same foot
# coordinates to objects, player, selection rectangles, and depth order.
def replace_once(old,new):
    global edited
    if edited.count(old)!=1:raise RuntimeError('Source renderer anchor changed: '+old[:90])
    edited=edited.replace(old,new)
replace_once('  alpha = 1\n): void {','  alpha = 1,\n  elevationOffsetPx = 8\n): void {')
replace_once('const elevOffsetY = obj.z * 8;', 'const elevOffsetY = obj.z * elevationOffsetPx;')
replace_once('  const layerVis: Record<EditorLayerGroupId, boolean> = options.layerVisibility ?? {',
    '''  const sourceAtlasCandidate = doc.regionId === 'sunlit_meadow' && doc.sourceAtlasRendering === true;
  const elevationOffsetPx = sourceAtlasCandidate ? (doc.sourceAtlasElevationOffsetPx ?? 0) : 8;
  const layerVis: Record<EditorLayerGroupId, boolean> = options.layerVisibility ?? {''')
replace_once('  // Subtle animated water shimmer\n  if (layerVis.water_path) {',
    '  // Preserve the supplied atlas water pixels for this private candidate.\n  if (layerVis.water_path && !sourceAtlasCandidate) {')
replace_once('drawObjectInstance(ctx, obj, asset, obj.x, obj.y);', 'drawObjectInstance(ctx, obj, asset, obj.x, obj.y, 1, elevationOffsetPx);')
replace_once('drawObjectInstance(ctx, item.obj, item.asset, item.x, item.y);', 'drawObjectInstance(ctx, item.obj, item.asset, item.x, item.y, 1, elevationOffsetPx);')
replace_once('drawObjectInstance(ctx, obj, asset, obj.x, obj.y, 0.72);', 'drawObjectInstance(ctx, obj, asset, obj.x, obj.y, 0.72, elevationOffsetPx);')
replace_once('ySortItems.sort((a, b) => (a.z !== b.z ? a.z - b.z : a.sortY - b.sortY));',
    '''ySortItems.sort((a, b) => sourceAtlasCandidate
    ? a.sortY - b.sortY || a.z - b.z
    : (a.z !== b.z ? a.z - b.z : a.sortY - b.sortY));''')
replace_once('const py = item.y - options.playState.playerZ * 8;', 'const py = item.y - options.playState.playerZ * elevationOffsetPx;')
replace_once('obj.y - py - obj.z * 8 - 2', 'obj.y - py - obj.z * elevationOffsetPx - 2')
changes[runtime_path]=(original,edited)

patch=[];hashes={}
for path,(old,new) in changes.items():
    dest=out/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(new)
    patch+=list(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+path,tofile='b/'+path))
    hashes[path]={'originalSha256':hashlib.sha256(old.encode()).hexdigest(),'candidateSha256':hashlib.sha256(new.encode()).hexdigest()}
(Path(__file__).parent/'sunlit-meadow-candidate.patch').write_text(''.join(patch))
(Path(__file__).parent/'source-hashes.json').write_text(json.dumps(hashes,indent=2))
(Path(__file__).parent/'candidate-inputs.json').write_text(json.dumps({'bundleSha256':hashlib.sha256(bundle_bytes).hexdigest(),'objects':len(doc['objects']),'assets':len(manifest['assets']),'updatedAt':doc['updatedAt']},indent=2))
print(json.dumps({'staged':str(out),'objects':len(doc['objects']),'assets':len(manifest['assets']),'existingAssetsPreserved':len(existing_ids),'sourceProjectUnchanged':True,'activeWritten':False,'draftWritten':False,'regionCatalogChanged':False},ensure_ascii=False))
