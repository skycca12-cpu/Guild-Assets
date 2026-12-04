// Focused visual-terrain revision QA: actual candidate JS, source PNG and Skia Canvas.
// Minimal DOM/event/localStorage host; this is not a browser or official-game test.
// Usage: node verify_gravel.cjs WORK_ROOT [CANDIDATE_DIRECTORY] [OUTPUT_DIRECTORY]
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict'),crypto=require('crypto');
const root=path.resolve(process.argv[2]||path.join(__dirname,'../..'));
const candidate=path.resolve(process.argv[3]||path.join(root,'oakvalley_v5'));
const out=path.resolve(process.argv[4]||path.join(candidate,'qa'));
fs.mkdirSync(out,{recursive:true});
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const plain=x=>JSON.parse(JSON.stringify(x));
const hostPath=path.join(root,'world_candidate/test_runtime_node.cjs'),hostModule={exports:{}};
new Function('require','module','exports','__dirname','__filename',fs.readFileSync(hostPath,'utf8'))(require,hostModule,hostModule.exports,candidate,hostPath);
const h=hostModule.exports;
const samePosition=(a,b,label)=>assert.ok(Math.hypot(a.x-b.x,a.y-b.y)<.02,`${label}: ${JSON.stringify({actual:a,expected:b})}`);
const functionalHit=h=>({blocked:h.blocked,reason:h.reason||null,z:h.z??null,instanceId:h.instanceId||null});
const countDiff=(a,b)=>a.reduce((n,v,i)=>n+(JSON.stringify(v)!==JSON.stringify(b[i])),0);

function capture(e,name,time){
  e.frame(time);
  const s=plain(e.api.snapshot()),raw=e.main.toBuffer('image/png');
  fs.writeFileSync(path.join(out,name),raw);
  return {file:name,sha256:sha(raw),kind:'actual-runtime-camera-capture',regionId:s.regionId,player:s.player,camera:s.camera};
}

async function run(){
  const raw=fs.readFileSync(path.join(candidate,'bundle.json')),b=JSON.parse(raw);
  const baseRaw=fs.readFileSync(path.join(root,'oakvalley_v4/bundle.json')),base=JSON.parse(baseRaw);
  const village='oakvalley_village',old=base.regions[village],r=b.regions[village];
  assert.notEqual(b.id,base.id,'New candidate must not claim the frozen V4 identity');
  assert.equal(b.startRegion,village);
  const preservedRegions=[];
  for(const [id,scene]of Object.entries(base.regions))if(id!==village){assert.deepEqual(b.regions[id],scene,`Prior region changed: ${id}`);preservedRegions.push(id);}
  assert.equal(Object.keys(b.regions).length,Object.keys(base.regions).length,'Unexpected extra/removed regions');
  for(const key of ['quests','questBindings','autoAcceptQuestIds','initialContext','initialInventory','itemNames','sourceStory'])assert.deepEqual(b[key],base[key],`Quest/economy/story source changed: ${key}`);
  for(const [key,value]of Object.entries(base.images))assert.equal(b.images[key],value,`Existing original/approved image changed: ${key}`);
  for(const key of ['assets','player','interactions','attachmentGroups','portalBindings','rendering','qa','collisionZones'])assert.deepEqual(r[key],old[key],`Exterior functional/asset contract changed: ${key}`);
  for(const key of ['schemaVersion','regionId','width','height','tileSize','elevation','water','transitions','objects','portals','spawn','requiredAssetVersions'])assert.deepEqual(r.document[key],old.document[key],`Exterior structural document changed: ${key}`);
  const {name:oldName,...oldSettings}=old.document.settings,{name:newName,...newSettings}=r.document.settings;
  assert.deepEqual(newSettings,oldSettings,'Functional scene settings changed');
  const doorRaw=fs.readFileSync(path.join(candidate,'door-contract.json'));
  assert.equal(sha(doorRaw),sha(fs.readFileSync(path.join(root,'oakvalley_v4/door-contract.json'))),'Existing five-house reciprocal door contract changed');
  const doors=JSON.parse(doorRaw).doors;
  for(let i=0;i<old.document.path.length;i++)if(['wood_bridge','stone_bridge'].includes(old.document.path[i]))assert.equal(r.document.path[i],old.document.path[i],`Structural bridge changed at cell ${i}`);

  let e=await h.boot(b);
  assert.equal(e.api.validate().length,0);
  assert.notEqual(e.api.saveKey,'dungeon-guild:oakvalley-v4:20261204:source-quests-v1','V5 must keep V4 saves separate');
  const originalStorageKeys=['dungeon-guild:world-candidate:20261204:source-quests-v1','dungeon-guild:oakvalley-v2:20261204:source-quests-v1','dungeon-guild:oakvalley-v3:20261204:source-quests-v1','dungeon-guild:oakvalley-v4:20261204:source-quests-v1'];
  originalStorageKeys.forEach(k=>e.storage.set(k,'preserved-previous-candidate-save'));
  const baseEnv=await h.boot(base);
  let collisionSamples=0,blockedSamples=0;
  // Every 8px half-tile sample detects road repaint accidentally removing a
  // water collision or turning a decorative pebble into a movement obstacle.
  for(let y=4;y<1008;y+=8)for(let x=4;x<1440;x+=8){const a=functionalHit(e.api.collision(x,y)),z=functionalHit(baseEnv.api.collision(x,y));assert.deepEqual(a,z,`Collision changed at ${x},${y}`);collisionSamples++;if(a.blocked)blockedSamples++;}
  const targets=[...h.configuredWaypoints(r)];
  for(const id of Object.keys(r.interactions)){const p=h.findInteractionPoint(e,id);assert.ok(p,`Interaction has no reachable activation point: ${id}`);targets.push({id:'interaction:'+id,...p});}
  for(const p of r.document.portals){const q=h.portalPoint(e,p.id);assert.ok(q,p.id);targets.push({id:'portal:'+p.id,...q});}
  const navigation=h.connectivity(e,targets);assert.ok(navigation.passed,JSON.stringify(navigation.unreachable));
  const wp=new Map(h.configuredWaypoints(r).map(p=>[p.id,p]));
  const bridge=[];
  for(const [from,to]of [[wp.get('bridge_west'),wp.get('bridge_east')],[wp.get('bridge_east'),wp.get('bridge_west')]]){
    h.walkTo(e,from);const key=to.x>from.x?'d':'a';e.key('keydown',key);e.api.advance(Math.abs(to.x-from.x)/82);e.key('keyup',key);samePosition(e.api.snapshot().player,to,'Actual WASD bridge traversal');bridge.push({from,to,actual:plain(e.api.snapshot().player)});
  }
  const houseDoors=[];
  for(const [building,door]of Object.entries(doors)){
    const result=h.interactWalk(e,building);assert.equal(result.kind,'portal');assert.equal(e.api.snapshot().regionId,door.interiorRegionId);
    samePosition(e.api.snapshot().player,b.regions[door.interiorRegionId].document.spawn,'Unchanged compact-room spawn');
    const exit=e.api.exportDocument().portals.find(p=>p.id===door.returnPortal.id);assert.ok(exit);
    h.travel(e,exit.id);assert.equal(e.api.snapshot().regionId,village);samePosition(e.api.snapshot().player,{x:exit.targetSpawnX,y:exit.targetSpawnY},'Correct reciprocal return');
    houseDoors.push({building,interior:door.interiorRegionId,exitPortal:exit.id,returnedTo:plain(e.api.snapshot().player)});
  }
  const externalPortals=[];
  for(const id of ['village_to_estate','village_to_meadow','village_to_foothills','village_to_battlefield']){
    const p=e.api.exportDocument().portals.find(p=>p.id===id);h.travel(e,id);samePosition(e.api.snapshot().player,{x:p.targetSpawnX,y:p.targetSpawnY},'External arrival '+id);
    const back=e.api.exportDocument().portals.find(q=>q.id===p.targetPortalId);assert.ok(back);h.travel(e,back.id);samePosition(e.api.snapshot().player,{x:back.targetSpawnX,y:back.targetSpawnY},'External return '+back.id);externalPortals.push({out:id,back:back.id});
  }
  const captured=[];let time=100;
  for(const [name,id]of [['north-road','arrival_north'],['inn-frontage','village_inn_approach'],['well-court','town_square'],['workshop-yard','village_workshop_approach'],['home-yard','village_home_west_approach'],['forest-lane','arrival_west'],['bridge','bridge_middle']]){h.walkTo(e,wp.get(id));captured.push(capture(e,'v5-'+name+'.png',time+=16));}
  const rawMap=Buffer.from(e.api.frame().split(',')[1],'base64');fs.writeFileSync(path.join(out,'v5-full-map.png'),rawMap);captured.push({file:'v5-full-map.png',sha256:sha(rawMap),kind:'actual-runtime-full-map-export',playerDrawn:false,width:1440,height:1008});
  h.walkTo(e,wp.get('town_square'));const savedPose=plain(e.api.snapshot().player),savedDocument=plain(e.api.exportDocument());assert.equal(e.api.save(),true);e=await h.boot(b,e.storage);samePosition(e.api.snapshot().player,savedPose,'V5 isolated save/reload');assert.deepEqual(plain(e.api.exportDocument()),savedDocument);originalStorageKeys.forEach(k=>assert.equal(e.storage.get(k),'preserved-previous-candidate-save'));
  const report={passed:true,candidateId:b.id,inputHashes:{bundle:sha(raw),baseV4Bundle:sha(baseRaw),doorContract:sha(doorRaw),...Object.fromEntries(['runtime.js','quest-bridge.js','source-quest-engine.js','index.template.html'].map(f=>[f,sha(fs.readFileSync(path.join(candidate,f)))])),test:sha(fs.readFileSync(__filename)),host:sha(fs.readFileSync(hostPath))},scope:'visual road and yard terrain revision, existing functionality preserved',unchangedOtherOriginalScenes:preservedRegions.filter(id=>!Object.values(doors).some(d=>d.interiorRegionId===id)),unchangedCompactInteriorScenes:Object.values(doors).map(d=>d.interiorRegionId),preservedExistingImageKeys:Object.keys(base.images).length,existingCharactersAndFurnitureUnchanged:true,changedTerrainCells:{ground:countDiff(old.document.ground,r.document.ground),path:countDiff(old.document.path,r.document.path)},collisionComparison:{gridStepPx:8,samples:collisionSamples,blockedSamples,changed:0},villageNavigation:{targets:targets.length,reached:navigation.routes.length},bridge,houseDoors,externalPortals,saveKey:e.api.saveKey,previousSaveKeysPreserved:true,persistentSaveUtf16Bytes:e.storage.bytes(),captures:captured,graphicsMocked:false,browserVerified:false,officialEditorCompatibility:false,productionIntegration:false,userVisualApproval:'pending'};
  fs.writeFileSync(path.join(out,'v5-focused-qa-report.json'),JSON.stringify(report,null,2));
  console.log(JSON.stringify({passed:true,candidateId:b.id,collisionSamples,targets:targets.length,houseDoors:houseDoors.length,externalPortals:externalPortals.length,captures:captured.length,report:path.join(out,'v5-focused-qa-report.json')}));
}
run().catch(error=>{console.error(error);process.exitCode=1;});
