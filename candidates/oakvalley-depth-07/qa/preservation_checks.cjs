// Independent V6-to-V7 scope checks. The implementation supplies exact deltas,
// while this verifier fixes the allowed scene set and protected game contracts.
const q=require('./qa_support.cjs');
const {assert,plain,colliders,rectKeys,inRect,hit}=q;
const EXTERIOR='oakvalley_village';
const INTERIORS=['oakvalley_inn_interior','oakvalley_shop_interior','oakvalley_workshop_interior','oakvalley_home_west_interior','oakvalley_home_south_interior'];
const CHANGED_REGIONS=[EXTERIOR,...INTERIORS];
function objectDeltas(oldRegion,region){const before=new Map(oldRegion.document.objects.map(o=>[o.instanceId,o])),after=new Map(region.document.objects.map(o=>[o.instanceId,o])),out=[];for(const id of new Set([...before.keys(),...after.keys()])){const old=before.get(id)||null,current=after.get(id)||null;if(JSON.stringify(old)!==JSON.stringify(current))out.push({instanceId:id,old,new:current});}return out;}
function checkStatic({base,bundle,scopes,doorContract,v6Layout}){
 assert.notEqual(bundle.id,base.id);assert.equal(bundle.startRegion,EXTERIOR);assert.deepEqual(Object.keys(bundle.regions).sort(),Object.keys(base.regions).sort());
 const preserved=[];for(const[id,r]of Object.entries(base.regions))if(!CHANGED_REGIONS.includes(id)){assert.deepEqual(bundle.regions[id],r,'Unrelated region changed: '+id);preserved.push(id);}assert.equal(preserved.length,15);
 for(const k of ['quests','questBindings','autoAcceptQuestIds','initialContext','initialInventory','itemNames','sourceStory'])assert.deepEqual(bundle[k],base[k],'Source story/economy changed: '+k);
 for(const[key,value]of Object.entries(base.images))assert.equal(bundle.images[key],value,'Existing source image overwritten: '+key);
 const reports={};
 for(const id of CHANGED_REGIONS){
  const old=base.regions[id],r=bundle.regions[id],m=scopes[id];assert.ok(m,'Missing exact region scope '+id);
  const oldAssets=new Map(old.assets.map(a=>[a.id,a])),assets=new Map(r.assets.map(a=>[a.id,a]));
  for(const[key,value]of oldAssets){if((m.removedAssetIds||[]).includes(key)){assert.ok(!assets.has(key));assert.ok(!r.document.objects.some(o=>o.assetId===key),'Removed asset is still used');}else assert.deepEqual(assets.get(key),value,'Existing asset definition changed '+id+'/'+key);}
  for(const k of ['player','rendering','collisionZones','cameraBounds','roaming','guardians','attachmentGroups'])assert.deepEqual(r[k],old[k],'Protected region contract '+id+'/'+k);
  for(const k of ['schemaVersion','regionId','width','height','tileSize','elevation','water','path','transitions','portals','spawn'])assert.deepEqual(r.document[k],old.document[k],'Protected tile/door contract '+id+'/'+k);
  const{name:oldName,...oldSettings}=old.document.settings,{name:newName,...newSettings}=r.document.settings;assert.deepEqual(newSettings,oldSettings,'Existing gameplay settings changed '+id);
  const actual=objectDeltas(old,r),declared=new Map((m.objectDeltas||[]).map(d=>[d.instanceId,d]));assert.equal(declared.size,(m.objectDeltas||[]).length,'Duplicate object delta declaration');
  for(const d of actual){const expected=declared.get(d.instanceId);assert.ok(expected,'Undeclared object delta '+id+'/'+d.instanceId);assert.deepEqual(expected.old,d.old);assert.deepEqual(expected.new,d.new);if(d.old){const a=oldAssets.get(d.old.assetId);assert.ok(!['npc','creature'].includes(a.category),'Existing character/creature changed');}}
  assert.equal(actual.length,declared.size,'Stale region delta declaration '+id);
  const expectedCollision=actual.flatMap(d=>[...colliders(d.old,oldAssets),...colliders(d.new,assets)]);assert.deepEqual(rectKeys(m.allowedCollisionRects||[]),rectKeys(expectedCollision),'Collision bounds must derive from real changed objects '+id);
  const removedDoors=new Set(m.removedDoorInstanceIds||[]);if(id===EXTERIOR)assert.equal(removedDoors.size,0,'Exterior door cannot be removed');
  for(const doorId of removedDoors){assert.equal(old.interactions?.[doorId]?.kind,'door','Only the floating internal door interaction may be removed');assert.ok(actual.some(d=>d.instanceId===doorId&&d.old&&!d.new));}
  const expectedInteractions=plain(old.interactions||{}),interactionDeltas=m.interactionDeltas||[];
  if(id===EXTERIOR)assert.equal(interactionDeltas.length,0,'Exterior story interactions cannot change');
  for(const delta of interactionDeltas){
   assert.deepEqual(delta.old,old.interactions?.[delta.instanceId]||null,'Stale interaction declaration');
   if(removedDoors.has(delta.instanceId)){assert.equal(delta.old.kind,'door');assert.equal(delta.new,null);}
   else{assert.equal(delta.old?.kind,'inspect','Only decorative inspect prose may change');if(delta.new){const{text:oldText,...oldFields}=delta.old,{text:newText,...newFields}=delta.new;assert.deepEqual(newFields,oldFields,'Inspect revision may change text only');}else assert.ok(actual.some(d=>d.instanceId===delta.instanceId&&d.old&&!d.new),'Only removed furniture may lose its inspect text');}
   if(delta.new===null)delete expectedInteractions[delta.instanceId];else expectedInteractions[delta.instanceId]=plain(delta.new);
  }
  for(const doorId of removedDoors)assert.ok(interactionDeltas.some(d=>d.instanceId===doorId&&d.new===null),'Missing explicit floating-door interaction removal');
  assert.deepEqual(r.interactions||{},expectedInteractions,'Undeclared or gameplay-changing interaction revision '+id);
  const expectedBindings=(old.portalBindings||[]).filter(binding=>!removedDoors.has(binding.parentInstanceId));assert.deepEqual(r.portalBindings||[],expectedBindings,'Only the removed internal door binding may change '+id);
  const ground=[];assert.equal(r.document.ground.length,old.document.ground.length);for(let i=0;i<old.document.ground.length;i++)if(old.document.ground[i]!==r.document.ground[i])ground.push(i);assert.deepEqual(ground,[...(m.changedGroundCells||[])].sort((a,b)=>a-b),'Undeclared ground-cell change '+id);
  reports[id]={objectDeltas:actual,addedAssetIds:[...assets.keys()].filter(k=>!oldAssets.has(k)),removedAssetIds:m.removedAssetIds||[],removedDoorInstanceIds:[...removedDoors],changedGroundCells:ground,protectedPlayerImage:r.player?.image,documentGeometryPreserved:true};
 }
 const oldVillage=base.regions[EXTERIOR],village=bundle.regions[EXTERIOR],objects=new Map(village.document.objects.map(o=>[o.instanceId,o])),oldObjects=new Map(oldVillage.document.objects.map(o=>[o.instanceId,o]));
 const cropIds=oldVillage.document.objects.filter(o=>['meadow_carrot_a04','meadow_cabbage_a04','meadow_beet_a04'].includes(o.assetId)).map(o=>o.instanceId);assert.equal(cropIds.length,39);for(const id of cropIds)assert.deepEqual(objects.get(id),oldObjects.get(id),'Original crop changed '+id);
 for(const id of v6Layout.publicFurnitureIds)assert.deepEqual(objects.get(id),oldObjects.get(id),'V6 public furniture moved '+id);
 for(const[id,d]of Object.entries(doorContract.doors)){assert.deepEqual(objects.get(id),oldObjects.get(id),'Existing house structure changed '+id);assert.deepEqual(village.document.portals.find(p=>p.id===d.portal.id),d.portal);assert.deepEqual(bundle.regions[d.interiorRegionId].document.portals.find(p=>p.id===d.returnPortal.id),d.returnPortal);}
 assert.equal(village.document.path.filter(v=>v==='stone_bridge').length,30);
 return{preservedOtherRegions:preserved,preservedExistingImageKeys:Object.keys(base.images).length,existingCropDecorations:39,cropObjectsAndImagesChanged:0,protectedPublicFurnitureIds:v6Layout.publicFurnitureIds,bridgeCellsPreserved:30,regionChanges:reports,sourceCharactersQuestsAndEconomyUnchanged:true,doorCoordinatesAndReturnSpawnsUnchanged:true};
}
function compareCollisions(before,after,scope,width=1440,height=1008){const changedIds=new Set(scope.objectDeltas.map(d=>d.instanceId)),changes=[];let samples=0;for(let y=4;y<height;y+=8)for(let x=4;x<width;x+=8){samples++;const a=hit(before.api.collision(x,y)),b=hit(after.api.collision(x,y));if(JSON.stringify(a)===JSON.stringify(b))continue;assert.ok((scope.allowedCollisionRects||[]).some(r=>inRect(x,y,r,5)),'Collision changed outside declared bounds '+JSON.stringify({x,y,a,b}));assert.ok(changedIds.has(a.instanceId)||changedIds.has(b.instanceId),'Collision change unrelated to declared objects');changes.push({x,y,before:a,after:b});}return{samples,gridStepPx:8,changed:changes.length,outsideDeclaredChanges:0,becameBlocked:changes.filter(v=>!v.before.blocked&&v.after.blocked).length,becamePassable:changes.filter(v=>v.before.blocked&&!v.after.blocked).length,blockerIdentityOnly:changes.filter(v=>v.before.blocked&&v.after.blocked).length,details:changes};}
module.exports={EXTERIOR,INTERIORS,CHANGED_REGIONS,objectDeltas,checkStatic,compareCollisions};
