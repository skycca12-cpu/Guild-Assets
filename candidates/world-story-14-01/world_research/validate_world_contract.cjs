// Execute the owner's actual, unchanged TypeScript validator on each world scene.
// Keep candidate-only region IDs visible as explicit catalog exceptions; do not
// mutate the source catalog or claim these scenes are production-integrated.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('node:assert/strict'),crypto=require('crypto');
const {stripTypeScriptTypes}=require('node:module');
const root=path.resolve(process.argv[2]||path.join(__dirname,'..'));
const project=path.join(root,'project');
const bundlePath=path.resolve(process.argv[3]||path.join(root,'world_candidate/bundle.json'));
const out=path.resolve(process.argv[4]||path.join(root,'world_research/actual-world-editor-contract-report.json'));
const registryPath=path.join(project,'src/game/exteriorRegionRegistry.ts');
const contractPath=path.join(project,'src/game/worldEditorContract.ts');
const registry=fs.readFileSync(registryPath,'utf8'),raw=fs.readFileSync(contractPath,'utf8');
const start=registry.indexOf('export const WORLD_ROUTE_NODES:'),end=registry.indexOf('export const SUNLIT_MEADOW_CANDIDATE_SPECIES');
assert.ok(start>0&&end>start,'Actual source route catalog anchors were not found.');
const routes=vm.runInNewContext(stripTypeScriptTypes(registry.slice(start,end),{mode:'strip'}).replace(/^export /gm,'')+';({WORLD_ROUTE_NODES,WORLD_ROUTE_EDGES})',{});
const rawSunlitMeadow=JSON.parse(fs.readFileSync(path.join(project,'data/sunlit-meadow-layout.json'),'utf8'));
const js=stripTypeScriptTypes(raw,{mode:'strip'}).replace(/^import[^;]*;\s*/gm,'').replace(/^export /gm,'');
const contract=vm.runInNewContext(js+';({validateRegionDocument,validateAssetDefinition,VALID_14_REGION_IDS})',{...routes,rawSunlitMeadow,Map,Set,console});
const bundleBytes=fs.readFileSync(bundlePath),bundle=JSON.parse(bundleBytes);
const extensions=new Map([
  ['guild_estate','Candidate exterior alias of the original adventurer_guild region; registration/alias adapter still required.'],
  ['guild_hall','Candidate separate interior scene, outside the original 14 exterior-region catalog.'],
  ['lich_tower_interior','Candidate separate interior scene, outside the original 14 exterior-region catalog.'],
]);
const priorRegistry=JSON.parse(fs.readFileSync(path.join(project,'data/world-editor/assets/registry.json'),'utf8'));
const priorAssets=new Map(priorRegistry.assets.map(a=>[a.id,a]));
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const peerDocs=new Map(Object.entries(bundle.regions).map(([rid,b])=>[rid,b.document]));
const allAssets=new Map(),conflicts=[],results=[];
for(const [rid,b] of Object.entries(bundle.regions)){
  const assets=new Map(b.assets.map(a=>[a.id,a]));
  assert.equal(assets.size,b.assets.length,`Duplicate asset IDs in ${rid}.`);
  assert.equal(b.document.regionId,rid,`Scene/document ID mismatch for ${rid}.`);
  for(const a of b.assets){
    if(allAssets.has(a.id)&&JSON.stringify(allAssets.get(a.id))!==JSON.stringify(a))conflicts.push({id:a.id,regionId:rid,kind:'cross_scene_definition_conflict'});
    if(priorAssets.has(a.id)&&JSON.stringify(priorAssets.get(a.id))!==JSON.stringify(a))conflicts.push({id:a.id,regionId:rid,kind:'original_registry_definition_conflict'});
    allAssets.set(a.id,a);
  }
  const actual=contract.validateRegionDocument(b.document,assets,{targetPublishStatus:'candidate',peerActiveDocs:peerDocs});
  const knownCandidateExtensions=[],remainingErrors=[];
  for(const issue of actual.errors){
    let ext=null;
    if(issue.code==='INVALID_REGION_ID'&&extensions.has(rid))ext=rid;
    if(issue.code==='INVALID_PORTAL_TARGET'){
      const p=b.document.portals.find(p=>p.id===issue.portalId);
      if(p&&extensions.has(p.targetRegionId))ext=p.targetRegionId;
    }
    if(ext)knownCandidateExtensions.push({...issue,extensionRegionId:ext,reason:extensions.get(ext)});
    else remainingErrors.push(issue);
  }
  results.push({regionId:rid,sourceCatalogContainsRegion:contract.VALID_14_REGION_IDS.has(rid),sourceValidatorRaw:actual,knownCandidateExtensions,remainingErrors,sourceFormatValidApartFromExplicitExtensions:remainingErrors.length===0,assetCount:b.assets.length,objectCount:b.document.objects.length,portalCount:b.document.portals.length,collisionZonesAreCandidateBundleExtension:!!b.collisionZones?.length});
}
const assetResults=[...allAssets.values()].map(a=>({id:a.id,...contract.validateAssetDefinition(a)}));
const assetErrors=assetResults.filter(r=>!r.valid);
const registeredResults=results.filter(r=>r.sourceCatalogContainsRegion);
const report={task:'WORLD-STORY-14-01',method:'Actual project validateRegionDocument and validateAssetDefinition functions executed through Node TypeScript erasure; original region catalog unmodified.',sourceHashes:{contractSha256:sha(raw),routeRegistrySha256:sha(registry),bundleSha256:sha(bundleBytes)},sceneCount:results.length,registeredExteriorCount:registeredResults.length,candidateExtensions:Object.fromEntries(extensions),results,uniqueAssetCount:assetResults.length,assetResults,conflictingAssetDefinitions:conflicts,allSourceFormatsValidApartFromExplicitExtensions:results.every(r=>r.remainingErrors.length===0)&&!assetErrors.length&&!conflicts.length,sourceCatalogAndSourceFilesModified:false,activeRegionWritten:false,sourceEditorUIVerified:false,productionIntegrationVerified:false,userApproved:false};
fs.mkdirSync(path.dirname(out),{recursive:true});fs.writeFileSync(out,JSON.stringify(report,null,2));
console.log(JSON.stringify({sceneCount:results.length,registeredExteriorCount:registeredResults.length,uniqueAssets:assetResults.length,registeredRawValid:registeredResults.filter(r=>r.sourceValidatorRaw.valid).length,explicitCatalogExceptions:results.reduce((n,r)=>n+r.knownCandidateExtensions.length,0),unhandledErrors:results.flatMap(r=>r.remainingErrors.map(e=>({regionId:r.regionId,...e}))),assetErrors,conflicts,warningCounts:Object.fromEntries(results.map(r=>[r.regionId,r.sourceValidatorRaw.warnings.length])),formatValid:report.allSourceFormatsValidApartFromExplicitExtensions,report:out}));
process.exitCode=report.allSourceFormatsValidApartFromExplicitExtensions?0:1;
