// Local execution of the staged, actual project renderer with real Skia canvases.
// This does not open a browser, run App.tsx, activate a map, or test game saves.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('node:assert/strict'),crypto=require('crypto');
const {stripTypeScriptTypes}=require('node:module');
const {createCanvas,Image}=require(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES+'/@napi-rs/canvas');
const root=path.resolve(__dirname,'../..'),project=path.resolve(process.argv[2]||path.join(root,'project')),staged=path.resolve(process.argv[3]||path.join(__dirname,'staged'));
const manifestPath=path.join(staged,'data/world-editor/candidates/sunlit-meadow-story/manifest.json');
const manifest=JSON.parse(fs.readFileSync(manifestPath,'utf8'));
const source=(p)=>fs.readFileSync(p,'utf8');
function loadModule(file,context,extra=[]){
  const raw=source(file),js=stripTypeScriptTypes(raw,{mode:'strip'}).replace(/^import[^;]*;\s*/gm,'');
  const names=[...js.matchAll(/^export\s+(?:async\s+)?(?:const|let|var|function|class)\s+(\w+)/gm)].map(m=>m[1]);
  return vm.runInNewContext(js.replace(/^export /gm,'')+';({'+[...new Set([...names,...extra])].join(',')+'})',context,{filename:file});
}
const registry=source(path.join(project,'src/game/exteriorRegionRegistry.ts'));
const start=registry.indexOf('export const WORLD_ROUTE_NODES:'),end=registry.indexOf('export const SUNLIT_MEADOW_CANDIDATE_SPECIES');
const routeJs=stripTypeScriptTypes(registry.slice(start,end),{mode:'strip'}).replace(/^export /gm,'');
const routes=vm.runInNewContext(routeJs+';({WORLD_ROUTE_NODES,WORLD_ROUTE_EDGES})',{});
const base={...routes,rawSunlitMeadow:JSON.parse(source(path.join(project,'data/sunlit-meadow-layout.json'))),Map,Set,console,Date};
const contract=loadModule(path.join(staged,'src/game/worldEditorContract.ts'),base);
const catalog=loadModule(path.join(project,'src/game/worldEditorAssets.ts'),{...base,...contract});
const requests=[],failures=[];
class LocalSourceImage extends Image{
  set src(url){
    requests.push(url);assert.ok(typeof url==='string'&&url.startsWith('/assets/'),'Only local candidate/source assets may load.');
    const rel=url.slice(1),candidate=path.join(staged,'public',rel),original=path.join(project,'public',rel);
    const file=fs.existsSync(candidate)?candidate:original;
    if(!fs.existsSync(file)){failures.push(url);this.onerror?.(new Error('Missing local source PNG'));return;}
    super.src=fs.readFileSync(file);
  }
}
const document={createElement:tag=>{assert.equal(tag,'canvas');return createCanvas(1,1);}};
const runtime=loadModule(path.join(staged,'src/game/worldEditorRuntime.ts'),{...base,...contract,...catalog,document,Image:LocalSourceImage},['buildTerrainCanvas']);
const layerVisibility={ground:true,elevation:true,water_path:true,structures:true,foliage_props:true};
const qa=path.join(__dirname,'../qa');fs.mkdirSync(qa,{recursive:true});
const hash=x=>crypto.createHash('sha256').update(x).digest('hex');
(async()=>{
  const assetsById=new Map(manifest.assets.map(a=>[a.id,a]));
  const validation=contract.validateRegionDocument(manifest.document,assetsById,{targetPublishStatus:'candidate'});
  assert.equal(validation.valid,true,JSON.stringify(validation.errors));
  const originalRegistry=JSON.parse(source(path.join(project,'data/world-editor/assets/registry.json'))),mergedRegistry=JSON.parse(source(path.join(staged,'data/world-editor/assets/registry.json')));
  const mergedById=new Map(mergedRegistry.assets.map(a=>[a.id,a]));assert.equal(mergedById.size,mergedRegistry.assets.length);
  for(const a of originalRegistry.assets)assert.equal(JSON.stringify(mergedById.get(a.id)),JSON.stringify(a));
  const keys=new Set([manifest.document.baseGroundImageUrl]);
  for(const a of manifest.assets){keys.add(a.source.url);for(const sprite of Object.values(a.directionalSprites||{}))keys.add(sprite.url);}
  for(const key of keys)runtime.getCachedEditorImage(key);
  const deadline=Date.now()+15000;
  while([...keys].some(key=>!runtime.getCachedEditorImage(key))&&Date.now()<deadline&&!failures.length)await new Promise(r=>setTimeout(r,10));
  assert.deepEqual(failures,[]);
  for(const key of keys){const img=runtime.getCachedEditorImage(key);assert.ok(img&&img.complete&&img.naturalWidth>0,`Source image did not decode: ${key}`);}
  const terrain=runtime.buildTerrainCanvas(manifest.document,layerVisibility);
  const actualPixels=Buffer.from(terrain.getContext('2d').getImageData(0,0,terrain.width,terrain.height).data);
  const expected=createCanvas(1440,1008),ex=expected.getContext('2d');ex.drawImage(runtime.getCachedEditorImage(manifest.document.baseGroundImageUrl),0,0);
  const expectedPixels=Buffer.from(ex.getImageData(0,0,1440,1008).data);
  assert.equal(hash(actualPixels),hash(expectedPixels),'Actual editor terrain code must preserve the complete source-atlas composite.');
  const canvas=createCanvas(1440,1008),ctx=canvas.getContext('2d');ctx.imageSmoothingEnabled=false;
  const first=runtime.renderWorldEditorScene(ctx,manifest.document,{assetsById,layerVisibility,playState:null,animTime:0,timeOfDay:'day',season:'spring',weather:'clear'});
  assert.ok(first.terrainCache?.key.includes('true'),'Terrain cache must include loaded atlas readiness.');
  const rendered=canvas.toBuffer('image/png'),capture=path.join(qa,'actual-source-editor-render.png');fs.writeFileSync(capture,rendered);
  const report={passed:true,method:'Executed staged actual worldEditorContract.ts + actual worldEditorAssets.ts + patched actual worldEditorRuntime.ts via Node TypeScript erasure with @napi-rs/canvas real PNG decoding/canvas',graphicsMocked:false,loadedSourceImages:keys.size,candidateObjects:manifest.document.objects.length,candidateAssets:manifest.assets.length,sourceAtlasTerrainPixelsMatch:true,originalAssetDefinitionsPreserved:originalRegistry.assets.length,mergedAssetCount:mergedRegistry.assets.length,render:{file:'actual-source-editor-render.png',width:1440,height:1008,sha256:hash(rendered)},manifestSha256:hash(fs.readFileSync(manifestPath)),sourceRuntimeSha256:hash(source(path.join(staged,'src/game/worldEditorRuntime.ts'))),documentValid:true,validationWarnings:validation.warnings.length,regionCatalogChanged:false,activeRegionWritten:false,existingRegionDraftWritten:false,browserUiVerified:false,productionGameIntegrationVerified:false,sourceEditorGameplayVerified:false,userApproved:false,limitations:['Node/Skia renderer execution, not browser/App.tsx playtesting.','Adapter is candidate rendering only: source editor terrain tools, fixed-terrain selection, attachment synchronization, exact stair movement, player image, and interactions need separate integration.','No changes to the original project, original region drafts, active maps, or production saves.']};
  fs.writeFileSync(path.join(qa,'actual-source-render-report.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1;});
