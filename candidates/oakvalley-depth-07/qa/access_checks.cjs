// V7 external clearance, five real door round trips and interior access checks.
const q=require('./qa_support.cjs');
const {fs,path,assert,plain,sha,samePose,directRoute,makeDoorRoutes,saveCamera,saveDetail,checkCorridorFootprints}=q;
function findInspectableApproach(e,host,bundle,instanceId){
 const region=bundle.regions[e.api.snapshot().regionId],document=e.api.exportDocument(),object=document.objects.find(o=>o.instanceId===instanceId),asset=region.assets.find(a=>a.id===object?.assetId);assert.ok(object&&asset,'Inspectable furniture is missing '+instanceId);
 const anchor=asset.anchorsByDirection?.[object.direction]?.interact||asset.anchorsByDirection?.[object.direction]?.door||{x:0,y:0},target={x:object.x+anchor.x,y:object.y+anchor.y},original=plain(e.api.snapshot().player),candidates=[],rejected=[];
 try{for(let y=Math.floor((target.y-38)/4)*4;y<=target.y+38;y+=4)for(let x=Math.floor((target.x-38)/4)*4;x<=target.x+38;x+=4){const distance=Math.hypot(x-target.x,y-target.y);if(distance>=38||e.api.warp(x,y).blocked||e.api.nearby()?.instanceId!==instanceId)continue;const portal=e.api.portal(),portalDistance=portal?Math.hypot(portal.x-x,portal.y-y):null;if(portal&&portalDistance<distance-1){rejected.push({x,y,portalId:portal.id,objectDistance:distance,portalDistance});continue;}candidates.push({x,y,distance});}}finally{e.api.warp(original.x,original.y);}
 candidates.sort((a,b)=>a.distance-b.distance);assert.ok(candidates.length,'No collision-free approach satisfies actual E/portal priority for '+instanceId);
 const navigation=host.connectivity(e,candidates.map((p,i)=>({id:String(i),x:p.x,y:p.y}))),reachable=new Set(navigation.routes.map(r=>r.id)),index=candidates.findIndex((p,i)=>reachable.has(String(i)));assert.ok(index>=0,'All valid inspect approaches are isolated from the daily interior route: '+instanceId);
 return{point:{x:candidates[index].x,y:candidates[index].y},collisionAndPriorityValidPointCount:candidates.length,reachableValidPointCount:reachable.size,portalPriorityRejectedPointCount:rejected.length,portalPriorityRejectedExamples:rejected.slice(0,4),sampleStepPx:4,usesActualRuntimeNearestInteraction:true};
}
async function checkAccess({bundle,e,host,out,spec,doorContract,v6Layout}){
 const exterior=bundle.regions.oakvalley_village;
 assert.equal(e.api.snapshot().regionId,'oakvalley_village');
 const corridorCopies=JSON.parse(JSON.stringify(v6Layout.corridors));
 const doorRoutes=makeDoorRoutes(doorContract);
 // New hedge/fence art may not reintroduce the former bench/table road defect.
 const clearanceIds=[...new Set([...v6Layout.publicFurnitureIds,...(spec.yardClearanceInstanceIds||[])])];
 const clearance=await checkCorridorFootprints(exterior,bundle.images,clearanceIds,[...corridorCopies,...doorRoutes]);
 assert.ok(clearance.passed,'V7 yard/public-prop corridor footprint violation: '+JSON.stringify({opaque:clearance.failedOpaque.slice(0,8),collision:clearance.failedCollision.slice(0,8)}));
 const routes=[],captures=[];let time=1000;
 for(const route of corridorCopies){routes.push(directRoute(host,e,route));captures.push(saveCamera(e,out,'v7-corridor-'+route.id+'.png',time+=16));}
 const doors=[];
 for(const[id,d]of Object.entries(doorContract.doors)){
  host.close(e);assert.equal(e.api.snapshot().regionId,'oakvalley_village');
  const route=doorRoutes.find(r=>r.id===id+'-door-front'),approach=directRoute(host,e,route);
  assert.equal(e.api.portal()?.id,d.portal.id,'Door no longer reachable from authored return point');
  const outside=plain(e.api.snapshot().player),entry=host.pressE(e);assert.equal(e.api.snapshot().regionId,d.interiorRegionId,'E must enter the same compact interior');
  const region=bundle.regions[d.interiorRegionId],inside=spec.interiors?.[d.interiorRegionId]||{},arrival=plain(e.api.snapshot().player);
  samePose(arrival,d.interiorSpawn,'Interior authored spawn');
  assert.deepEqual(plain(e.api.exportDocument().portals),plain(region.document.portals),'Interior exit portal lost during attachment sync');
  const points=inside.approachPoints||[],furnitureApproaches=[],inspectInteractions=[],requiredFrontAccess=[];
  for(const p of points){host.walkTo(e,p);samePose(e.api.snapshot().player,p,'Actual interior furniture approach');furnitureApproaches.push({id:p.id||p.label||'furniture',point:{x:p.x,y:p.y},passed:true,mechanicImplemented:false});}
  if(inside.directRoutes)for(const r of inside.directRoutes)furnitureApproaches.push(directRoute(host,e,r));
  for(const front of inside.requiredFrontApproaches||[]){const route=directRoute(host,e,{id:front.instanceId+'-front-lane',points:front.lane,halfWidth:5});host.walkTo(e,front.point);samePose(e.api.snapshot().player,front.point,'Required comfortable front interaction point');const before=plain(e.api.snapshot().questState),result=host.pressE(e);assert.equal(result?.kind,'inspect','Front-of-furniture E must inspect, not exit or select an NPC: '+front.instanceId);assert.equal(result.instanceId,front.instanceId);assert.equal(e.api.snapshot().regionId,d.interiorRegionId);assert.deepEqual(plain(e.api.snapshot().questState),before);requiredFrontAccess.push({instanceId:front.instanceId,point:front.point,frontLane:route,result,passed:true});host.close(e);}
  for(const instanceId of inside.inspectInstanceIds||[]){const before=plain(e.api.snapshot().questState),approach=findInspectableApproach(e,host,bundle,instanceId);host.walkTo(e,approach.point);samePose(e.api.snapshot().player,approach.point,'Reach actual inspect point by WASD');const result=host.pressE(e);assert.equal(result?.kind,'inspect','Decorative furniture must retain its inspect interaction: '+instanceId);assert.equal(result.instanceId,instanceId);assert.equal(e.api.snapshot().regionId,d.interiorRegionId);assert.deepEqual(plain(e.api.snapshot().questState),before,'Furniture inspect must not change source quests/inventory/economy');inspectInteractions.push({instanceId,approach,result,player:plain(e.api.snapshot().player),passed:true});host.close(e);}
  const file='v7-'+d.interiorRegionId+'-camera.png';captures.push(saveCamera(e,out,file,time+=16));
  const full=Buffer.from(e.api.frame().split(',')[1],'base64'),fullFile='v7-'+d.interiorRegionId+'-full-map.png';fs.writeFileSync(path.join(out,fullFile),full);captures.push({file:fullFile,sha256:sha(full),kind:'actual-runtime-full-map-export',regionId:d.interiorRegionId,playerDrawn:false});
  if(inside.captureBounds)for(const scale of [2,4])captures.push(await saveDetail(full,out,'v7-'+d.interiorRegionId+'-detail-'+scale+'x.png',inside.captureBounds,scale));
  const exitBefore=plain(e.api.exportDocument().portals.find(p=>p.id===d.returnPortal.id));assert.deepEqual(exitBefore,d.returnPortal,'Original exit/return portal contract changed');
  const returned=host.travel(e,d.returnPortal.id);assert.equal(e.api.snapshot().regionId,'oakvalley_village');
  const expected={x:d.returnPortal.targetSpawnX,y:d.returnPortal.targetSpawnY};samePose(e.api.snapshot().player,expected,'Door must return to exact external spawn');assert.equal(e.api.collision(expected.x,expected.y).blocked,false);
  doors.push({id,approach,entryFrom:outside,entryResult:entry,interiorArrival:arrival,furnitureApproaches,requiredFrontAccess,inspectInteractions,exitResult:returned,returnPosition:plain(e.api.snapshot().player),passed:true});
 }
 assert.equal(doors.length,5);
 return{passed:true,clearance,unchangedPublicCorridors:routes,doorApproaches:doorRoutes,doorRoundTrips:doors,captures,sittingSleepingOrFarmingGameplayVerified:false,browserVerified:false};
}
module.exports={checkAccess};
