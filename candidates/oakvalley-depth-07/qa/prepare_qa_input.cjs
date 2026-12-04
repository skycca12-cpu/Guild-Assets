// Bind a final implementation manifest to independent V7 QA scopes.
// The caller supplies the announced final bundle hash; draft candidates fail.
const q=require('./qa_support.cjs');
const {fs,path,assert,sha,plain}=q;
const {CHANGED_REGIONS,INTERIORS}=require('./preservation_checks.cjs');
const root=path.resolve(process.argv[2]),candidate=path.resolve(process.argv[3]),out=path.resolve(process.argv[4]),expectedHash=process.argv[5];
assert.match(expectedHash||'',/^[a-f0-9]{64}$/,'Provide the final announced bundle SHA256');
const raw=fs.readFileSync(path.join(candidate,'bundle.json'));assert.equal(sha(raw),expectedHash);
const bundle=JSON.parse(raw),manifest=JSON.parse(fs.readFileSync(path.join(candidate,'layout-change-manifest.json'))),regions={};assert.equal(manifest.candidateId,bundle.id);
for(const id of CHANGED_REGIONS){const m=manifest.regions[id];assert.ok(m,'Missing final scope '+id);const inside=manifest.interiors?.regions?.[id]||{};regions[id]={...plain(m),removedDoorInstanceIds:inside.removedDoorInstanceIds||[],interactionDeltas:inside.interactionDeltas||[],removedAssetIds:inside.removedAssetIds||[]};}
const interiors={};for(const id of INTERIORS){const data=manifest.interiors.regions[id],r=bundle.regions[id];interiors[id]={approachPoints:Object.entries(data.approachPoints).filter(([key])=>!['entry','exit'].includes(key)).map(([id,p])=>({id,...p})),inspectInstanceIds:Object.entries(r.interactions||{}).filter(([id,v])=>v.kind==='inspect').map(([id])=>id),captureBounds:r.cameraBounds};}
interiors.oakvalley_home_west_interior.requiredFrontApproaches=[{instanceId:'oakvalley_home_west_interior_ovi3_dining_set_035',point:{x:680,y:656},lane:[[664,656],[680,656],[696,656]]}];
interiors.oakvalley_home_south_interior.requiredFrontApproaches=[{instanceId:'oakvalley_home_south_interior_ovi3_reading_desk_034',point:{x:760,y:656},lane:[[744,656],[760,656],[776,656]]}];
const bridge=manifest.bridge;assert.ok(bridge.frontInstanceId);assert.ok(bridge.archOpenings?.length);const probes=bridge.archOpenings.flatMap(r=>[{x:r.x+r.w*.25,y:r.y+r.h*.6},{x:r.x+r.w*.75,y:r.y+r.h*.6}]);
const yardClearance=regions.oakvalley_village.objectDeltas.filter(d=>d.new&&d.instanceId!==bridge.frontInstanceId).map(d=>d.instanceId);
const sourceManifests=['layout-change-manifest.json','bridge-assembly-manifest.json','yards-change-manifest.json','interiors-manifest.json'].filter(f=>fs.existsSync(path.join(candidate,f))).map(file=>({file,sha256:sha(fs.readFileSync(path.join(candidate,file)))}));
assert.equal(sourceManifests.length,4,'All implementation manifests must be present');
const spec={candidateBundleSha256:expectedHash,baseV6BundleSha256:manifest.baseV6BundleSha256,sourceManifests,regions,
 bridge:{frontInstanceIds:[bridge.frontInstanceId],waterOpeningProbes:probes,occlusionPoses:[{id:'front-west',x:1152,y:338},{id:'front-center',x:1200,y:338},{id:'front-east',x:1280,y:338}],frontBankPose:{x:1176,y:380},captureBounds:{x:1104,y:264,w:240,h:144}},
 access:{yardClearanceInstanceIds:yardClearance,interiors},yards:{patches:plain(manifest.yards.patches)},
 baselineRouteExceptions:[{id:'workshop-existing-tool-seller',assumedStart:{x:944,y:664},expectedBlocker:'village_tool_seller',replacementRoute:[[960,664],[960,644],[944,644],[944,632]],reason:'The V6 and V7 original tool-seller NPC occupies the initially assumed straight-line starting point; preserve that NPC and use the existing right-hand access lane.'}],
 scopeNote:'Original bridge water/path/elevation, compact footprints, source characters, game quests and door coordinate contracts remain fixed. New rendering is inspected in the actual Node Canvas runtime, not a browser.'};
fs.mkdirSync(out,{recursive:true});const output=path.join(out,'qa-input.json');fs.writeFileSync(output,JSON.stringify(spec,null,2));console.log(JSON.stringify({bundle:expectedHash,qaInput:output,qaInputSha256:sha(fs.readFileSync(output)),regions:CHANGED_REGIONS.length,houseDoorCount:INTERIORS.length,inspectCount:Object.values(interiors).reduce((n,r)=>n+r.inspectInstanceIds.length,0),yardClearanceObjects:yardClearance.length,archWaterProbes:probes.length}));
