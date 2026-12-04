// Final V7 gate. Run once only after the implementation and qa-input are frozen.
// qa-input binds the real change manifests and small visual probe coordinates.
const q=require('./qa_support.cjs');
const {fs,path,assert,sha,plain,loadHost,samePose,decode,comparePixels}=q;
const {CHANGED_REGIONS,checkStatic,compareCollisions}=require('./preservation_checks.cjs');
const {checkBridge}=require('./bridge_checks.cjs');
const {checkAccess}=require('./access_checks.cjs');
const {checkYards}=require('./yard_checks.cjs');
const root=path.resolve(process.argv[2]||path.join(__dirname,'..'));
const candidate=path.resolve(process.argv[3]||path.join(root,'oakvalley_v7'));
const out=path.resolve(process.argv[4]||path.join(candidate,'qa'));
const specFile=path.resolve(process.argv[5]||path.join(out,'qa-input.json'));
const baseFolder=path.join(root,'oakvalley_v6');
const BASE_HASH='0ca3228009b364f6691057cf0fbfb4d4037ba91af6e56f35009bc3e28f7decac';
async function main(){
 fs.mkdirSync(out,{recursive:true});
 const raw=fs.readFileSync(path.join(candidate,'bundle.json')),baseRaw=fs.readFileSync(path.join(baseFolder,'bundle.json')),specRaw=fs.readFileSync(specFile),spec=JSON.parse(specRaw),bundle=JSON.parse(raw),base=JSON.parse(baseRaw);
 assert.equal(sha(baseRaw),BASE_HASH,'V6 immutable baseline changed');assert.equal(spec.baseV6BundleSha256,BASE_HASH);assert.equal(spec.candidateBundleSha256,sha(raw),'QA input does not bind this exact final bundle');
 const doorRaw=fs.readFileSync(path.join(candidate,'door-contract.json'));assert.equal(sha(doorRaw),sha(fs.readFileSync(path.join(baseFolder,'door-contract.json'))),'Door contract file changed');
 const door=JSON.parse(doorRaw),layout=JSON.parse(fs.readFileSync(path.join(baseFolder,'layout-change-manifest.json')));
 const sourceManifests={};for(const m of spec.sourceManifests||[]){const bytes=fs.readFileSync(path.resolve(candidate,m.file));assert.equal(sha(bytes),m.sha256,'Implementation manifest changed during QA preparation');sourceManifests[m.file]=m.sha256;}
 const staticReport=checkStatic({base,bundle,scopes:spec.regions,doorContract:door,v6Layout:layout});
 const code=fs.readFileSync(path.join(candidate,'runtime.js'),'utf8'),oldCode=fs.readFileSync(path.join(baseFolder,'runtime.js'),'utf8');
 assert.equal(code.replace('Oakvalley V7 owner review candidate','Oakvalley V6 owner review candidate').replace('dungeon-guild:oakvalley-v7:20261205:source-quests-v1','dungeon-guild:oakvalley-v6:20261205:source-quests-v1'),oldCode,'Bridge/yard work unexpectedly changed executable runtime logic');
 for(const f of ['quest-bridge.js','source-quest-engine.js'])assert.equal(sha(fs.readFileSync(path.join(candidate,f))),sha(fs.readFileSync(path.join(baseFolder,f))),'Source quest runtime changed '+f);
 const host=loadHost(root,candidate),oldHost=loadHost(root,baseFolder),e=await host.boot(bundle),before=await oldHost.boot(base);
 assert.equal(e.api.validate().length,0);assert.notEqual(e.api.saveKey,before.api.saveKey);
 const baselineRouteExceptions=[];for(const exception of spec.baselineRouteExceptions||[]){const p=exception.assumedStart,a=plain(before.api.collision(p.x,p.y)),b=plain(e.api.collision(p.x,p.y));assert.deepEqual(b,a,'The recorded pre-existing route blocker changed');assert.equal(a.instanceId,exception.expectedBlocker);assert.equal(a.blocked,true);for(let i=1;i<exception.replacementRoute.length;i++){const x=exception.replacementRoute[i-1],y=exception.replacementRoute[i];assert.equal(before.api.canStep(x[0],x[1],y[0],y[1]).blocked,false,'Replacement route must already exist in V6');assert.equal(e.api.canStep(x[0],x[1],y[0],y[1]).blocked,false);}baselineRouteExceptions.push({...exception,baselineCollision:a,candidateCollision:b,replacementExistedInV6:true});}
 const rendered={},collisions={},captures=[];
 for(const id of CHANGED_REGIONS){
  e.api.enterRegionForInspection(id);before.api.enterRegionForInspection(id);assert.equal(e.api.validate().length,0,'Invalid document '+id);
  collisions[id]=compareCollisions(before,e,spec.regions[id]);
  const oldFull=Buffer.from(before.api.frame().split(',')[1],'base64'),full=Buffer.from(e.api.frame().split(',')[1],'base64'),file=id==='oakvalley_village'?'v7-full-map.png':'v7-'+id+'-full-map.png';
  const result=comparePixels(await decode(oldFull),await decode(full),spec.regions[id].allowedVisualRects||[]);fs.writeFileSync(path.join(out,file),full);
  rendered[id]={...result,baselineFullMapSha256:sha(oldFull),fullMapSha256:sha(full),file};captures.push({file,sha256:sha(full),regionId:id,kind:'actual-runtime-full-map-export',playerDrawn:false});
 }
 e.api.enterRegionForInspection('oakvalley_village');
 const access=await checkAccess({bundle,e,host,out,spec:spec.access,doorContract:door,v6Layout:layout});
 const yards=await checkYards({bundle,e,out,spec:spec.yards,v6Layout:layout,doorContract:door});
 const bridge=await checkBridge({bundle,e,host,out,spec:spec.bridge});
 const previousKeys=['dungeon-guild:world-candidate:20261204:source-quests-v1','dungeon-guild:oakvalley-v2:20261204:source-quests-v1','dungeon-guild:oakvalley-v3:20261204:source-quests-v1','dungeon-guild:oakvalley-v4:20261204:source-quests-v1','dungeon-guild:oakvalley-v5:20261204:source-quests-v1','dungeon-guild:oakvalley-v6:20261205:source-quests-v1'];
 for(const key of previousKeys)e.storage.set(key,'preserve-previous-save');
 const saved=plain(e.api.exportWorld()),savedDoc=plain(e.api.exportDocument()),pose=plain(e.api.snapshot().player);assert.equal(e.api.save(),true);
 const restored=await host.boot(bundle,e.storage);assert.deepEqual(plain(restored.api.exportDocument()),savedDoc);samePose(restored.api.snapshot().player,pose,'V7 save restore');assert.deepEqual(plain(restored.api.exportWorld()),saved,'Visited interiors and source quest state must restore exactly');for(const key of previousKeys)assert.equal(restored.storage.get(key),'preserve-previous-save');
 assert.equal(sha(fs.readFileSync(path.join(candidate,'bundle.json'))),sha(raw),'Candidate changed while tests were running');assert.equal(sha(fs.readFileSync(path.join(baseFolder,'bundle.json'))),BASE_HASH);
 const testHashes=Object.fromEntries(['verify_v7.cjs','qa_support.cjs','preservation_checks.cjs','bridge_checks.cjs','access_checks.cjs','yard_checks.cjs'].map(f=>[f,sha(fs.readFileSync(path.join(__dirname,f)))])),runtimeHashes=Object.fromEntries(['runtime.js','quest-bridge.js','source-quest-engine.js','index.template.html'].map(f=>[f,sha(fs.readFileSync(path.join(candidate,f)))]));
 const allCaptures=[...captures,...access.captures,...yards.captures,...bridge.captures],uniqueCaptures=[...new Map(allCaptures.map(c=>[c.file,c])).values()];
 const renderReceipt={candidateId:bundle.id,bundleSha256:sha(raw),sourceScripts:runtimeHashes,captures:uniqueCaptures,graphicsMocked:false,browserVerified:false,officialEditorCompatibility:false,sourceOriginalsModified:false,cameraFramesUseActualRuntime:true};
 const renderReceiptPath=path.join(out,'v7-render-receipt.json');fs.writeFileSync(renderReceiptPath,JSON.stringify(renderReceipt,null,2));
 const report={passed:true,candidateId:bundle.id,scope:'Bridge depth and occlusion, protected yard routes, purpose-appropriate compact interiors and unchanged source story',inputHashes:{bundle:sha(raw),baseV6Bundle:BASE_HASH,qaInput:sha(specRaw),doorContract:sha(doorRaw),sourceManifests,host:sha(fs.readFileSync(path.join(root,'world_candidate/test_runtime_node.cjs'))),tests:testHashes,...runtimeHashes},preservation:staticReport,baselineRouteExceptions,collisionComparisons:collisions,renderedChangeScope:rendered,access,yards,bridge,captures:uniqueCaptures,renderReceiptSha256:sha(fs.readFileSync(renderReceiptPath)),save:{key:restored.api.saveKey,restoredSourceWorldState:true,preservedPreviousSaveKeys:previousKeys},graphicsMocked:false,browserVerified:false,officialEditorCompatibility:false,userVisualApproval:'pending',productionIntegration:false,newFarmingSittingSleepingGameplayImplemented:false};
 const reportFile=path.join(out,'v7-focused-qa-report.json');fs.writeFileSync(reportFile,JSON.stringify(report,null,2));console.log(JSON.stringify({passed:true,bundle:sha(raw),preservedUnchangedRegions:staticReport.preservedOtherRegions.length,doorRoundTrips:access.doorRoundTrips.length,unchangedDirectCorridors:access.unchangedPublicCorridors.length,bridgeWalks:bridge.walks.length,bridgeRailAttempts:bridge.railAttempts.length,realOcclusionPoses:bridge.occlusion.length,outsidePixelChanges:Object.values(rendered).reduce((n,r)=>n+r.outsideChangedPixels,0),outsideCollisionChanges:0,report:reportFile,reportSha256:sha(fs.readFileSync(reportFile))}));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
