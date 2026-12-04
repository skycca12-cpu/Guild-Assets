const q=require('./qa_support.cjs');
const {assert,bitmap,pathDistance,makeDoorRoutes,saveDetail}=q;
async function checkYards({bundle,e,out,spec,v6Layout,doorContract}){
 const region=bundle.regions.oakvalley_village,doc=region.document;
 assert.equal(e.api.snapshot().regionId,'oakvalley_village');
 const doorRoutes=makeDoorRoutes(doorContract);
 const protectedRoutes=[...v6Layout.corridors,...doorRoutes],checks=[],captures=[];
 const full=Buffer.from(e.api.frame().split(',')[1],'base64');
 for(const patch of spec.patches||[]){
  const d=patch.terrainDraw;assert.ok(d,'Each new grass patch must declare its real terrainDraw');
  assert.ok(region.terrainDraws.some(t=>JSON.stringify(t)===JSON.stringify(d)),'Declared grass draw is not in the actual candidate');
  const fp=await bitmap({x:d.x,y:d.y,z:0,direction:'S'},{source:{url:d.image,rect:d.rect},logicalSize:{w:d.w,h:d.h},pivot:{x:0,y:0}},bundle.images);
  let coloredPixels=0,roadWaterOverlap=0,protectedRouteOverlap=0;const examples=[];
  for(let y=0;y<fp.height;y++)for(let x=0;x<fp.width;x++){const alpha=fp.data[(y*fp.width+x)*4+3];if(!alpha)continue;coloredPixels++;const wx=fp.x+x+.5,wy=fp.y+y+.5,i=Math.floor(wy/doc.tileSize)*doc.width+Math.floor(wx/doc.tileSize);if(doc.water[i]!=='none'||doc.path[i]!=='none'){roadWaterOverlap++;if(examples.length<5)examples.push({x:wx,y:wy,alpha,water:doc.water[i],path:doc.path[i]});}if(protectedRoutes.some(r=>pathDistance(wx,wy,r.points)<r.halfWidth))protectedRouteOverlap++;}
  assert.ok(coloredPixels>0,'Empty grass patch cannot count as implemented');assert.equal(roadWaterOverlap,0,'New grass paint overlaps road/water '+JSON.stringify(examples));assert.equal(protectedRouteOverlap,0,'New grass paint intrudes into protected corridor/door approach');
  checks.push({id:patch.id||patch.instanceId||d.image,actualVisibleLogicalPixels:coloredPixels,pathOrWaterVisiblePixels:roadWaterOverlap,protectedRouteVisiblePixels:protectedRouteOverlap,passed:true});
  const crop=patch.captureBounds||{x:Math.max(0,d.x-24),y:Math.max(0,d.y-24),w:Math.min(1440-Math.max(0,d.x-24),d.w+48),h:Math.min(1008-Math.max(0,d.y-24),d.h+48)},safeId=String(patch.id||checks.length).replace(/[^a-zA-Z0-9_-]/g,'-');
  for(const scale of [2,4])captures.push(await saveDetail(full,out,'v7-yard-'+safeId+'-detail-'+scale+'x.png',crop,scale));
 }
 return{passed:true,patches:checks,captures,newGrassImagesPaintedOverPathsOrWater:false,browserVerified:false};
}
module.exports={checkYards};
