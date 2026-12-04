// Focused V6 surface/layout QA using real candidate PNG, JavaScript and Canvas.
// Only manifest-declared furniture deltas may alter collision; original crops are decorative.
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict'),crypto=require('crypto'),{execFileSync}=require('node:child_process');
const {createCanvas,loadImage}=require(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES+'/@napi-rs/canvas');
const root=path.resolve(process.argv[2]||path.join(__dirname,'..'));
const candidate=path.resolve(process.argv[3]||path.join(root,'oakvalley_v6'));
const out=path.resolve(process.argv[4]||path.join(candidate,'qa'));
fs.mkdirSync(out,{recursive:true});
const sha=b=>crypto.createHash('sha256').update(b).digest('hex'),plain=x=>JSON.parse(JSON.stringify(x));
const baseFolder=path.join(root,'oakvalley_v5'),hostPath=path.join(root,'world_candidate/test_runtime_node.cjs');
function loadHost(dir){const m={exports:{}};new Function('require','module','exports','__dirname','__filename',fs.readFileSync(hostPath,'utf8'))(require,m,m.exports,dir,hostPath);return m.exports;}
const h=loadHost(candidate),baselineHost=loadHost(baseFolder);
const plots=[
 {id:'west',bounds:{x:272,y:592,w:64,h:64},assetId:'meadow_carrot_a04',count:12,viewPoint:{x:304,y:656},approaches:[{x:304,y:584},{x:264,y:624},{x:304,y:656}],cropCenter:{x:304,y:624}},
 {id:'south',bounds:{x:520,y:768,w:64,h:64},assetId:'meadow_cabbage_a04',count:12,viewPoint:{x:552,y:832},approaches:[{x:552,y:764},{x:592,y:800},{x:552,y:832}],cropCenter:{x:552,y:800}},
 {id:'north',bounds:{x:928,y:192,w:80,h:64},assetId:'meadow_beet_a04',count:15,viewPoint:{x:1008,y:256},approaches:[{x:920,y:224},{x:1016,y:224},{x:968,y:264}],cropCenter:{x:968,y:224}},
];
const permittedDeltaIds=new Set(['oakv2_estate_a01_crate_0058','oakv2_estate_a01_crate_0059','oakv2_estate_barrel_a02_0060','oakv2_meadow_cart_a02_0057','oakv2_oak_market_stall_a02_0137','oakv2_oak_open_grain_sack_a02_0133','oakv2_oak_round_table_a04_0114','oakv2_oak_table_set_a02_0113','oakv2_oak_tied_sack_a02_0132','oakv2_oak_wood_bench_a02_0115','oakv2_oak_wood_bench_a02_0116','oakv2_square_bench','oakv2_water_bench','village_notice','village_well']);
const hit=o=>({blocked:o.blocked,reason:o.reason||null,z:o.z??null,instanceId:o.instanceId||null});
const poseSame=(a,b,msg)=>assert.ok(Math.hypot(a.x-b.x,a.y-b.y)<.03,msg);
const inRect=(x,y,r,pad=0)=>x>=r.x-pad&&x<=r.x+r.w+pad&&y>=r.y-pad&&y<=r.y+r.h+pad;
function colliderRects(o,assets){return !o||o.solid===false?[]:(assets.get(o.assetId).collisionByDirection?.[o.direction]||[]).map(c=>({x:o.x+c.offsetX,y:o.y+c.offsetY,w:c.w,h:c.h}));}
function closest(e,p){const q=[];for(let dy=-16;dy<=16;dy+=4)for(let dx=-16;dx<=16;dx+=4)q.push({x:p.x+dx,y:p.y+dy,d:Math.hypot(dx,dy)});q.sort((a,b)=>a.d-b.d);const result=q.find(q=>!e.api.collision(q.x,q.y).blocked);assert.ok(result,'No approach near '+JSON.stringify(p));return{x:result.x,y:result.y};}
function stableRects(rows){return rows.map(r=>JSON.stringify({x:r.x,y:r.y,w:r.w,h:r.h})).sort();}
async function main(){
 const raw=fs.readFileSync(path.join(candidate,'bundle.json')),baseRaw=fs.readFileSync(path.join(baseFolder,'bundle.json')),b=JSON.parse(raw),base=JSON.parse(baseRaw);
 const manifestRaw=fs.readFileSync(path.join(candidate,'layout-change-manifest.json')),m=JSON.parse(manifestRaw),terrainRaw=fs.readFileSync(path.join(candidate,'terrain-edge-change-manifest.json'));
 assert.equal(sha(baseRaw),'0d9f60ec600ed036698962f9fe99c93333d9aeb441a763a1b8782f8bb14d6561');assert.equal(m.baseV5BundleSha256,sha(baseRaw));assert.equal(m.candidateId,b.id);
 assert.notEqual(b.id,base.id);assert.equal(b.startRegion,'oakvalley_village');
 const old=base.regions.oakvalley_village,r=b.regions.oakvalley_village,oldAssets=new Map(old.assets.map(a=>[a.id,a])),assets=new Map(r.assets.map(a=>[a.id,a]));
 for(const[id,a]of oldAssets)assert.deepEqual(assets.get(id),a,'Existing asset changed: '+id);
 const preservedRegions=[];for(const[id,region]of Object.entries(base.regions))if(id!=='oakvalley_village'){assert.deepEqual(b.regions[id],region,id);preservedRegions.push(id);}assert.equal(Object.keys(b.regions).length,Object.keys(base.regions).length);
 for(const k of ['quests','questBindings','autoAcceptQuestIds','initialContext','initialInventory','itemNames','sourceStory'])assert.deepEqual(b[k],base[k],k);
 for(const[k,v]of Object.entries(base.images))assert.equal(b.images[k],v,'Existing PNG changed: '+k);
 for(const k of ['player','interactions','attachmentGroups','portalBindings','rendering','collisionZones'])assert.deepEqual(r[k],old[k],k);
 for(const k of ['schemaVersion','regionId','width','height','tileSize','elevation','water','path','transitions','portals','spawn'])assert.deepEqual(r.document[k],old.document[k],k);
 const{name:oldName,...oldSettings}=old.document.settings,{name:newName,...newSettings}=r.document.settings;assert.deepEqual(newSettings,oldSettings);
 const oldObjects=new Map(old.document.objects.map(o=>[o.instanceId,o])),objects=new Map(r.document.objects.map(o=>[o.instanceId,o])),declared=new Map(m.objectDeltas.map(d=>[d.instanceId,d])),actualDeltas=[];
 assert.equal(declared.size,m.objectDeltas.length,'Duplicate manifest object IDs');
 for(const id of new Set([...oldObjects.keys(),...objects.keys()])){const o=oldObjects.get(id)||null,n=objects.get(id)||null;if(JSON.stringify(o)===JSON.stringify(n))continue;const d=declared.get(id);assert.ok(d,'Undeclared object delta: '+id);assert.ok(permittedDeltaIds.has(id),'Unapproved type of object delta: '+id);assert.deepEqual(d.old,o);assert.deepEqual(d.new,n);actualDeltas.push(d);}
 assert.equal(actualDeltas.length,declared.size,'Stale/inaccurate manifest object delta');
 const expectedCollisionRects=actualDeltas.flatMap(d=>[...colliderRects(d.old,oldAssets),...colliderRects(d.new,assets)]);assert.deepEqual(stableRects(m.allowedCollisionRects),stableRects(expectedCollisionRects),'Collision allowance not derived from actual object changes');
 for(const id of m.removedOutdoorTableIds){assert.ok(oldObjects.has(id));assert.ok(!objects.has(id));assert.equal(r.interactions[id],undefined);}assert.equal(m.removedOutdoorTableIds.length,3);
 assert.equal(m.preservedUsefulWorkbench,'oakv2_oak_manual_workbench_a04_0141');assert.deepEqual(objects.get(m.preservedUsefulWorkbench),oldObjects.get(m.preservedUsefulWorkbench));
 const cropIds=old.document.objects.filter(o=>plots.some(p=>p.assetId===o.assetId)).map(o=>o.instanceId);assert.equal(cropIds.length,39);assert.deepEqual([...m.cropIdsPreserved].sort(),[...cropIds].sort());
 for(const id of cropIds){const o=objects.get(id);assert.deepEqual(o,oldObjects.get(id),'Original crop changed: '+id);assert.equal(o.solid,false);assert.equal(r.interactions[id],undefined);assert.equal((assets.get(o.assetId).collisionByDirection?.[o.direction]||[]).length,0);}
 for(const p of plots)assert.equal(old.document.objects.filter(o=>o.assetId===p.assetId).length,p.count);
 const changedWaypointIds=[];for(const[k,v]of Object.entries(old.qa.waypoints)){if(JSON.stringify(r.qa.waypoints[k])!==JSON.stringify(v)){assert.ok(['rumor_board','water_seat','shop_goods'].includes(k));changedWaypointIds.push(k);}}assert.deepEqual(r.qa.ambiguousCorners,old.qa.ambiguousCorners);
 const groundCells=[];for(let i=0;i<old.document.ground.length;i++)if(old.document.ground[i]!==r.document.ground[i])groundCells.push(i);assert.deepEqual(groundCells,[...m.changedGroundCells].sort((a,b)=>a-b));
 for(const i of groundCells)assert.ok(m.smallEarthRecesses.some(q=>q.allowedVisualRects.some(z=>inRect(i%90*16,Math.floor(i/90)*16,z))),'Ground change outside declared seating recess');
 const bridgeCells=[];for(let i=0;i<old.document.path.length;i++)if(old.document.path[i]==='stone_bridge')bridgeCells.push(i);assert.equal(bridgeCells.length,30);
 const door=fs.readFileSync(path.join(candidate,'door-contract.json'));assert.equal(sha(door),sha(fs.readFileSync(path.join(baseFolder,'door-contract.json'))));
 const runtime=fs.readFileSync(path.join(candidate,'runtime.js'),'utf8'),oldRuntime=fs.readFileSync(path.join(baseFolder,'runtime.js'),'utf8');
 assert.equal(runtime.replace('Oakvalley V6 owner review candidate','Oakvalley V5 owner review candidate').replace('dungeon-guild:oakvalley-v6:20261205:source-quests-v1','dungeon-guild:oakvalley-v5:20261204:source-quests-v1'),oldRuntime,'Unexpected runtime-function modification');
 const e=await h.boot(b),oldEnv=await baselineHost.boot(base);assert.equal(e.api.validate().length,0);assert.equal(e.errors.length,0);assert.notEqual(e.api.saveKey,oldEnv.api.saveKey);
 let samples=0,becameBlocked=0,becamePassable=0,blockerIdentityOnly=0;const collisionChanges=[];
 for(let y=4;y<1008;y+=8)for(let x=4;x<1440;x+=8){samples++;const a=hit(oldEnv.api.collision(x,y)),z=hit(e.api.collision(x,y));if(JSON.stringify(a)===JSON.stringify(z))continue;
  assert.ok(m.allowedCollisionRects.some(rect=>inRect(x,y,rect,5)),`Collision changed outside declared old/new colliders at ${x},${y}`);
  assert.ok(declared.has(a.instanceId)||declared.has(z.instanceId),`Collision change unrelated to declared props at ${x},${y}`);
  if(!a.blocked&&z.blocked)becameBlocked++;else if(a.blocked&&!z.blocked)becamePassable++;else blockerIdentityOnly++;
  collisionChanges.push({x,y,before:a,after:z});
 }
 const navigation=[],captures=[];let time=100;
 for(const p of plots){const targets=[...p.approaches,p.cropCenter].map((t,i)=>({id:p.id+'-point-'+i,...closest(e,t)})),nav=h.connectivity(e,targets);assert.ok(nav.passed,JSON.stringify(nav.unreachable));for(const t of targets){h.walkTo(e,t);poseSame(e.api.snapshot().player,t,'Real keyboard garden movement');}navigation.push({plot:p.id,targets,reached:targets.length,existingCropCount:p.count,cropInteractionCount:0});
  h.walkTo(e,closest(e,p.viewPoint));e.frame(time+=16);const png=e.main.toBuffer('image/png'),file=`v6-farm-${p.id}-walk-camera.png`;fs.writeFileSync(path.join(out,file),png);captures.push({file,sha256:sha(png),kind:'actual-keyboard-navigation-camera',player:plain(e.api.snapshot().player),camera:plain(e.api.snapshot().camera)});
 }
 const wp=new Map(h.configuredWaypoints(r).map(p=>[p.id,p])),bridge=[];
 for(const[from,to]of[[wp.get('bridge_west'),wp.get('bridge_east')],[wp.get('bridge_east'),wp.get('bridge_west')]]){h.walkTo(e,from);const key=to.x>from.x?'d':'a';e.key('keydown',key);e.api.advance(Math.abs(to.x-from.x)/82);e.key('keyup',key);poseSame(e.api.snapshot().player,to,'Actual WASD bridge traversal');bridge.push({from,to,actual:plain(e.api.snapshot().player)});}
 h.walkTo(e,wp.get('bridge_middle'));e.frame(time+=16);const bridgePng=e.main.toBuffer('image/png');fs.writeFileSync(path.join(out,'v6-bridge-walk-camera.png'),bridgePng);captures.push({file:'v6-bridge-walk-camera.png',sha256:sha(bridgePng),kind:'actual-keyboard-navigation-camera',player:plain(e.api.snapshot().player),camera:plain(e.api.snapshot().camera)});
 const full=Buffer.from(e.api.frame().split(',')[1],'base64');fs.writeFileSync(path.join(out,'v6-farms-full-map.png'),full);captures.push({file:'v6-farms-full-map.png',sha256:sha(full),kind:'actual-runtime-full-map-export',playerDrawn:false,width:1440,height:1008});
 const baselineFull=Buffer.from(oldEnv.api.frame().split(',')[1],'base64');async function rgba(buffer){const image=await loadImage(buffer),canvas=createCanvas(1440,1008),context=canvas.getContext('2d');context.drawImage(image,0,0);return context.getImageData(0,0,1440,1008).data;}
 const oldPixels=await rgba(baselineFull),pixels=await rgba(full),allowedPixels=new Uint8Array(1440*1008);
 for(const r of m.allowedVisualRects)for(let y=Math.max(0,Math.floor(r.y));y<Math.min(1008,Math.ceil(r.y+r.h));y++)allowedPixels.fill(1,y*1440+Math.max(0,Math.floor(r.x)),y*1440+Math.min(1440,Math.ceil(r.x+r.w)));
 let changedPixels=0,outsideChangedPixels=0;const outsideExamples=[];for(let i=0;i<pixels.length;i+=4){if(pixels[i]===oldPixels[i]&&pixels[i+1]===oldPixels[i+1]&&pixels[i+2]===oldPixels[i+2]&&pixels[i+3]===oldPixels[i+3])continue;changedPixels++;if(!allowedPixels[i/4]){outsideChangedPixels++;if(outsideExamples.length<10)outsideExamples.push({x:i/4%1440,y:Math.floor(i/4/1440)});}}assert.equal(outsideChangedPixels,0,'Unexpected rendered change outside declared pixels: '+JSON.stringify(outsideExamples));
 const storyFlag=r.interactions.village_notice.storyFlag;assert.equal(storyFlag,old.interactions.village_notice.storyFlag);const notice=h.interactWalk(e,'village_notice');assert.equal(notice.kind,'action');assert.equal(e.api.snapshot().story[storyFlag],true);h.close(e);
 const previousKeys=['dungeon-guild:world-candidate:20261204:source-quests-v1','dungeon-guild:oakvalley-v2:20261204:source-quests-v1','dungeon-guild:oakvalley-v3:20261204:source-quests-v1','dungeon-guild:oakvalley-v4:20261204:source-quests-v1',oldEnv.api.saveKey];previousKeys.forEach(k=>e.storage.set(k,'preserve-previous-save'));
 const saved=plain(e.api.exportDocument()),savedPose=plain(e.api.snapshot().player);assert.equal(e.api.save(),true);const restored=await h.boot(b,e.storage);assert.deepEqual(plain(restored.api.exportDocument()),saved);poseSame(restored.api.snapshot().player,savedPose,'V6 save/restore');assert.equal(restored.api.snapshot().story[storyFlag],true);previousKeys.forEach(k=>assert.equal(restored.storage.get(k),'preserve-previous-save'));
 const layoutScript=path.join(__dirname,'review_layout.cjs'),captureScript=path.join(__dirname,'capture_farms.cjs');execFileSync(process.execPath,[layoutScript,root,candidate,out],{stdio:'pipe'});const layout=JSON.parse(fs.readFileSync(path.join(out,'v6-layout-review.json')));assert.equal(layout.bundleSha256,sha(raw));assert.ok(layout.passed,'Public-furniture footprint or direct centerline traversal failed');assert.equal(layout.fullMapSha256,sha(full));
 execFileSync(process.execPath,[captureScript,root,candidate,out],{stdio:'pipe'});const render=JSON.parse(fs.readFileSync(path.join(out,'v6-farm-render-receipt.json')));assert.equal(render.bundleSha256,sha(raw));assert.equal(render.captures[0].sha256,sha(full));
 assert.equal(sha(fs.readFileSync(path.join(candidate,'bundle.json'))),sha(raw),'Candidate rebuilt during QA; results must not be used');
 const report={passed:true,candidateId:b.id,scope:'Terrain boundaries, three gardens, bridge material joins, relocated public furniture and two prop palette candidates',inputHashes:{bundle:sha(raw),baseV5Bundle:sha(baseRaw),doorContract:sha(door),layoutManifest:sha(manifestRaw),terrainManifest:sha(terrainRaw),test:sha(fs.readFileSync(__filename)),host:sha(fs.readFileSync(hostPath)),layoutTest:sha(fs.readFileSync(layoutScript)),captureScript:sha(fs.readFileSync(captureScript)),...Object.fromEntries(['runtime.js','quest-bridge.js','source-quest-engine.js','index.template.html'].map(f=>[f,sha(fs.readFileSync(path.join(candidate,f)))]))},
  preservedOtherRegions:preservedRegions,preservedExistingImageKeys:Object.keys(base.images).length,preservedOriginalAssets:oldAssets.size,preservedObjectCount:oldObjects.size-actualDeltas.length,declaredObjectDeltaCount:actualDeltas.length,removedOutdoorTables:m.removedOutdoorTableIds,existingCropDecorations:39,cropObjectsAndImagesChanged:0,changedWaypointIds,groundCellsChanged:groundCells,
  collisionComparison:{samples,gridStepPx:8,changed:collisionChanges.length,becameBlocked,becamePassable,blockerIdentityOnly,outsideDeclaredChanges:0,details:collisionChanges},plotNavigation:navigation,bridge,bridgeCellsPreserved:bridgeCells.length,
  renderedChangeScope:{baselineRenderSha256:sha(baselineFull),changedPixels,outsideChangedPixels,allowedVisualRectCount:m.allowedVisualRects.length},publicFurnitureClearance:{opaqueTests:layout.opaqueChecks.length,collisionTests:layout.collisionChecks.length,failed:0,alphaThreshold:128},directCorridorWalks:layout.walks.map(w=>({id:w.id,passed:w.passed,substeps:w.substeps,distanceWalked:w.distanceWalked})),
  movedNotice:{passed:true,storyFlag,actualInteraction:notice,restoredStoryFlag:true},captures,detailRenderReceiptSha256:sha(fs.readFileSync(path.join(out,'v6-farm-render-receipt.json'))),layoutReviewSha256:sha(fs.readFileSync(path.join(out,'v6-layout-review.json'))),previousSaveKeysPreserved:previousKeys.length,saveKey:restored.api.saveKey,
  existingCharactersQuestsAndEconomyUnchanged:true,previousDoorAndBridgeContractsUnchanged:true,newFarmingGameplayImplemented:false,sittingGameplayImplemented:false,graphicsMocked:false,browserVerified:false,officialEditorCompatibility:false,userVisualApproval:'pending',productionIntegration:false};
 fs.writeFileSync(path.join(out,'v6-focused-qa-report.json'),JSON.stringify(report,null,2));
 console.log(JSON.stringify({passed:true,bundle:sha(raw),collisionSamples:samples,expectedCollisionChanges:collisionChanges.length,outsideCollisionChanges:0,outsidePixelChanges:0,plotApproaches:12,directCorridors:layout.walks.length,opaqueClearanceChecks:layout.opaqueChecks.length,preservedRegions:preservedRegions.length,cropDecorations:39,report:path.join(out,'v6-focused-qa-report.json')}));
}
main().catch(e=>{console.error(e);process.exitCode=1;});
