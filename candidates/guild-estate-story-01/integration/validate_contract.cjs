// Execute the supplied project's ACTUAL TypeScript validator via Node's TS erasure.
// No copied validation rules. Route literals are loaded from the actual region registry.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('node:assert/strict');
const {stripTypeScriptTypes}=require('node:module');
const project=path.resolve(process.argv[2]||path.join(__dirname,'../../project'));
const staged=path.resolve(process.argv[3]||path.join(__dirname,'staged'));
const registry=fs.readFileSync(path.join(project,'src/game/exteriorRegionRegistry.ts'),'utf8');
const start=registry.indexOf('export const WORLD_ROUTE_NODES:');
const end=registry.indexOf('export const SUNLIT_MEADOW_CANDIDATE_SPECIES');
assert.ok(start>0&&end>start,'Expected actual route catalog not found.');
const routeSource=stripTypeScriptTypes(registry.slice(start,end),{mode:'strip'}).replace(/^export /gm,'');
const fixtures=vm.runInNewContext(routeSource+';({WORLD_ROUTE_NODES,WORLD_ROUTE_EDGES})',{});
const rawSunlitMeadow=JSON.parse(fs.readFileSync(path.join(project,'data/sunlit-meadow-layout.json'),'utf8'));
function load(file){
  const raw=fs.readFileSync(file,'utf8');
  const js=stripTypeScriptTypes(raw,{mode:'strip'}).replace(/^import[^;]*;\s*/gm,'').replace(/^export /gm,'');
  const context={...fixtures,rawSunlitMeadow,Map,Set,console};
  return vm.runInNewContext(js+';({validateRegionDocument,validateAssetDefinition,VALID_14_REGION_IDS})',context);
}
const source=load(path.join(project,'src/game/worldEditorContract.ts'));
const patched=load(path.join(staged,'src/game/worldEditorContract.ts'));
const manifest=JSON.parse(fs.readFileSync(path.join(staged,'data/world-editor/candidates/guild-estate-story/manifest.json'),'utf8'));
const assets=new Map(manifest.assets.map(a=>[a.id,a]));
const original=source.validateRegionDocument(manifest.document,assets,{targetPublishStatus:'candidate'});
const candidate=patched.validateRegionDocument(manifest.document,assets,{targetPublishStatus:'candidate'});
const assetResults=manifest.assets.map(a=>({id:a.id,...patched.validateAssetDefinition(a)}));
const badAssets=assetResults.filter(r=>!r.valid);
const priorRegistry=JSON.parse(fs.readFileSync(path.join(project,'data/world-editor/assets/registry.json'),'utf8'));
const mergedRegistry=JSON.parse(fs.readFileSync(path.join(staged,'data/world-editor/assets/registry.json'),'utf8'));
const mergedMap=new Map(mergedRegistry.assets.map(a=>[a.id,a]));
assert.equal(mergedMap.size,mergedRegistry.assets.length,'Merged registry may not contain duplicate IDs.');
for(const prior of priorRegistry.assets)assert.equal(JSON.stringify(mergedMap.get(prior.id)),JSON.stringify(prior),'Original asset definition changed: '+prior.id);
assert.equal(fs.existsSync(path.join(staged,'data/world-editor/regions/guild_estate/active.json')),false,'An active region must not be staged.');
const inputs=JSON.parse(fs.readFileSync(path.join(__dirname,'candidate-inputs.json'),'utf8'));
const report={inputs,validatorSource:'supplied worldEditorContract.ts, actual functions',sourceAcceptsEstate:source.VALID_14_REGION_IDS.has('guild_estate'),patchedAcceptsEstate:patched.VALID_14_REGION_IDS.has('guild_estate'),original,candidate,assets:assetResults,existingAssetDefinitionsPreserved:priorRegistry.assets.length,mergedAssetCount:mergedRegistry.assets.length,activeStaged:false,productionIntegrationVerified:false};
fs.writeFileSync(path.join(__dirname,'contract-validation-report.json'),JSON.stringify(report,null,2));
assert.ok(original.errors.some(e=>e.code==='INVALID_REGION_ID'),'Expected original region-catalog defect must be observed, not silently bypassed.');
assert.equal(candidate.valid,true,JSON.stringify(candidate.errors));
assert.equal(badAssets.length,0,JSON.stringify(badAssets));
console.log(JSON.stringify({candidateValid:true,assetCount:assetResults.length,warnings:candidate.warnings.length,originalBlockedByRegionCatalog:true,report:path.join(__dirname,'contract-validation-report.json')}));
