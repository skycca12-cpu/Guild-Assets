// Focused local verification for the replacement village. Uses the existing
// actual Canvas/event host with source loading rooted in the new candidate.
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..'),candidate=path.resolve(__dirname,'..');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const frozenHost=path.join(root,'world_candidate/test_runtime_node.cjs');
const hostedModule={exports:{}};
new Function('require','module','exports','__dirname','__filename',fs.readFileSync(frozenHost,'utf8'))(require,hostedModule,hostedModule.exports,candidate,frozenHost);
const host=hostedModule.exports;

async function run(){
 const bundleBytes=fs.readFileSync(path.join(candidate,'bundle.json')),bundle=JSON.parse(bundleBytes),baseline=JSON.parse(fs.readFileSync(path.join(root,'world_candidate/bundle.json')));
 const rid='oakvalley_village',village=bundle.regions[rid];assert.ok(village);assert.equal(bundle.startRegion,rid);assert.notEqual(bundle.id,baseline.id);
 const oldRuntime=fs.readFileSync(path.join(root,'world_candidate/runtime.js'),'utf8'),oldSaveKey=oldRuntime.match(/const SAVE_KEY = '([^']+)'/)[1];
 const otherUrls=new Set();for(const [id,r]of Object.entries(baseline.regions)){if(id===rid)continue;for(const a of r.assets){otherUrls.add(a.source.url);for(const s of Object.values(a.directionalSprites||{}))otherUrls.add(s.url);}for(const t of r.terrainDraws||[])otherUrls.add(t.image);if(r.player?.image)otherUrls.add(r.player.image);}
 for(const url of otherUrls)assert.equal(bundle.images[url],baseline.images[url],`A shared original source used outside the village changed: ${url}`);
 assert.deepEqual(village.document.portals.map(p=>p.id).sort(),['village_to_estate','village_to_meadow','village_to_foothills','village_to_battlefield'].sort());
 const env=await host.boot(bundle);assert.equal(env.api.snapshot().regionId,rid);assert.equal(env.api.validate().length,0);assert.notEqual(env.api.saveKey,oldSaveKey);
 const targets=host.configuredWaypoints(village),interactionPoints=[];
 for(const [id,interaction]of Object.entries(village.interactions||{})){const p=host.findInteractionPoint(env,id);assert.ok(p,`No actual E selection point: ${id}`);interactionPoints.push({id,...p,kind:interaction.kind});targets.push({id:'interaction:'+id,...p});}
 for(const p of village.document.portals){const point=host.portalPoint(env,p.id);assert.ok(point);targets.push({id:'portal:'+p.id,x:point.x,y:point.y});}
 const nav=host.connectivity(env,targets);if(!nav.passed)console.log(JSON.stringify({navigationDefects:nav.unreachable}));
 const bridgePoints=new Map(host.configuredWaypoints(village).map(p=>[p.id,p])),bridgeResults=[];
 const bridgeWest=bridgePoints.get('bridge_west'),bridgeEast=bridgePoints.get('bridge_east');assert.ok(bridgeWest&&bridgeEast,'Bridge bank checkpoints are required');
 for(const [from,to]of [[bridgeWest,bridgeEast],[bridgeEast,bridgeWest]]){
  host.walkTo(env,from);assert.equal(env.api.canStep(from.x,from.y,to.x,to.y).blocked,false,'Bridge must be directly walkable without a pathfinding detour');
  const dx=to.x-from.x,dy=to.y-from.y;assert.ok(dx===0||dy===0,'This physical bridge check expects axis-aligned authored bank points');const key=dx?(dx>0?'d':'a'):(dy>0?'s':'w');env.key('keydown',key);env.api.advance(Math.hypot(dx,dy)/82);env.key('keyup',key);const arrived=env.api.snapshot().player;assert.ok(Math.hypot(arrived.x-to.x,arrived.y-to.y)<.1,`Actual bridge movement stopped: ${JSON.stringify(arrived)}`);bridgeResults.push({from:{x:from.x,y:from.y},to:{x:to.x,y:to.y},arrived});
 }
 const portalResults=[];
 for(const p of village.document.portals){host.travel(env,p.id);const actual=env.api.snapshot().player;assert.ok(Math.hypot(actual.x-p.targetSpawnX,actual.y-p.targetSpawnY)<.01,`Outbound arrival silently relocated for ${p.id}`);const back=env.api.exportDocument().portals.find(v=>v.id===p.targetPortalId);assert.ok(back);host.travel(env,back.id);assert.equal(env.api.snapshot().regionId,rid);const returned=env.api.snapshot().player;assert.ok(Math.hypot(returned.x-back.targetSpawnX,returned.y-back.targetSpawnY)<.01,`Village arrival silently relocated for ${back.id}`);portalResults.push({out:p.id,back:back.id,destination:p.targetRegionId,arrival:actual,returned});}
 const npcResults=[];
 for(const id of ['village_elena','village_tool_seller','village_maren']){const result=host.interactWalk(env,id);assert.equal(result.kind,'npc');assert.equal(result.instanceId,id);npcResults.push({id,npcId:result.npcId,title:env.elements.get('npc-title').textContent});if(id==='village_tool_seller'){const before=host.plain(env.api.snapshot().questState),button=env.elements.get('shop-buy-tool_axe');assert.ok(button);button.click();assert.deepEqual(host.plain(env.api.snapshot().questState.inventory),before.inventory);assert.deepEqual(host.plain(env.api.snapshot().questState.economy),before.economy);}host.close(env);}
 host.interactWalk(env,'village_notice');assert.equal(env.api.storyFlag('villagerCluesHeard'),true);host.close(env);
 env.storage.set(oldSaveKey,'existing-world-progress-untouched');env.api.advance(.016);assert.equal(env.api.save(),true);const expected=host.plain(env.api.exportWorld()),reloaded=await host.boot(bundle,env.storage);assert.deepEqual(host.plain(reloaded.api.exportWorld()),expected);assert.equal(env.storage.get(oldSaveKey),'existing-world-progress-untouched');
 const captures=[];let timestamp=100;const waypoints=new Map(host.configuredWaypoints(village).map(p=>[p.id,p]));
 const pointFor=(key,id)=>waypoints.get(key)||host.findInteractionPoint(env,id);
 const square=pointFor('town_square','village_notice');
 const configs=[{name:'entry',point:village.document.spawn},{name:'square',point:square},{name:'inn',point:pointFor('village_inn_approach','village_inn')},{name:'workshop',point:pointFor('village_workshop_approach','village_workshop')}];
 for(const cfg of configs){assert.ok(cfg.point);assert.equal(env.api.warp(cfg.point.x,cfg.point.y).blocked,false);env.main.clientWidth=1440;env.main.clientHeight=842;env.main.getBoundingClientRect=()=>({left:0,top:0,width:1440,height:842});env.frame(timestamp+=16);const file=`v2-${cfg.name}-1440.png`,bytes=env.main.toBuffer('image/png');fs.writeFileSync(path.join(__dirname,file),bytes);captures.push({file,camera:env.api.snapshot().camera,player:env.api.snapshot().player,sha256:hash(bytes)});}
 assert.equal(env.api.warp(square.x,square.y).blocked,false);env.main.clientWidth=1280;env.main.clientHeight=662;env.main.getBoundingClientRect=()=>({left:0,top:0,width:1280,height:662});env.frame(timestamp+=16);let bytes=env.main.toBuffer('image/png');fs.writeFileSync(path.join(__dirname,'v2-square-1280.png'),bytes);captures.push({file:'v2-square-1280.png',camera:env.api.snapshot().camera,sha256:hash(bytes)});
 bytes=Buffer.from(env.api.frame().split(',')[1],'base64');fs.writeFileSync(path.join(__dirname,'v2-map.png'),bytes);captures.push({file:'v2-map.png',type:'full logical map without player',sha256:hash(bytes)});
 const report={passed:nav.passed,scope:'Replacement village geometry, existing NPC/quest bindings, 4 reciprocal exits, direct bridge traversal both ways, isolated save key, actual direct-2x Canvas views',inputHashes:{bundle:hash(bundleBytes),...Object.fromEntries(['runtime.js','quest-bridge.js','source-quest-engine.js','index.template.html'].map(f=>[f,hash(fs.readFileSync(path.join(candidate,f)))]))},navigation:{targetCount:targets.length,routeCount:nav.routes.length,unreachable:nav.unreachable},interactionPoints,bridgeResults,portalResults,npcResults,saveKey:env.api.saveKey,originalCandidateSavePreserved:true,captures,graphicsMocked:false,browserVerified:false,userVisualApproval:'pending',productionIntegration:false};
 fs.writeFileSync(path.join(__dirname,'v2-focused-qa-report.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));if(!nav.passed)process.exitCode=1;
}
run().catch(error=>{console.error(error);process.exitCode=1;});
