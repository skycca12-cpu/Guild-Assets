// Focused bridge checks. Called only after the final V7 bundle is frozen.
const q=require('./qa_support.cjs');
const {fs,path,assert,plain,sha,samePose,pushKeys,directRoute,bitmap,createCanvas,loadImage,decode,rgbaAt,saveCamera,saveDetail}=q;
async function playerBitmap(bundle,region,player,cameraZoom=1){const p=region.player,im=await loadImage(bundle.images[p.image]),f=p.directions[player.facing]??0,w=p.drawW||32,h=p.drawH||32,c=createCanvas(w*cameraZoom,h*cameraZoom),cx=c.getContext('2d');assert.ok(Number.isInteger(cameraZoom),'Reference raster requires the actual integer camera zoom');cx.imageSmoothingEnabled=false;cx.drawImage(im,(f%p.cols)*p.frameW,Math.floor(f/p.cols)*p.frameH,p.frameW,p.frameH,0,0,c.width,c.height);const raw=cx.getImageData(0,0,c.width,c.height).data,data=new Uint8ClampedArray(w*h*4);for(let y=0;y<h;y++)for(let x=0;x<w;x++){const from=((y*cameraZoom+Math.floor(cameraZoom/2))*c.width+x*cameraZoom+Math.floor(cameraZoom/2))*4;data.set(raw.slice(from,from+4),(y*w+x)*4);}return{data,width:w,height:h,x:Math.round(player.x-w/2),y:Math.round(player.y-h-(player.z||0)*(region.rendering?.elevationVisualOffsetPx||0))};}
function pixelAtWorld(fp,x,y){const xx=Math.floor((x-fp.x)*(fp.scale||1)),yy=Math.floor((y-fp.y)*(fp.scale||1));return xx<0||yy<0||xx>=fp.width||yy>=fp.height?[0,0,0,0]:[...fp.data.slice((yy*fp.width+xx)*4,(yy*fp.width+xx)*4+4)];}
function alphaAtWorld(fp,x,y){return pixelAtWorld(fp,x,y)[3];}
function sameRGB(a,b){return a[0]===b[0]&&a[1]===b[1]&&a[2]===b[2];}
async function occlusionAt({bundle,region,e,host,out,fronts,point,id,time,expectBehind}){
 host.walkTo(e,point);samePose(e.api.snapshot().player,point,'Bridge camera reached by WASD');
 const capture=saveCamera(e,out,'v7-bridge-'+id+'-camera.png',time),p=e.api.snapshot().player,player=await playerBitmap(bundle,region,p,e.api.snapshot().camera.zoom),bg=await decode(Buffer.from(e.api.frame().split(',')[1],'base64'));
 const actual={data:e.main.getContext('2d').getImageData(0,0,e.main.width,e.main.height).data,width:e.main.width,height:e.main.height},camera=e.api.snapshot().camera;
 let overlap=0,correct=0,visible=0;const errors=[];
 for(let y=0;y<player.height;y++)for(let x=0;x<player.width;x++){
  const i=(y*player.width+x)*4,source=[...player.data.slice(i,i+4)];if(source[3]!==255)continue;
  const wx=player.x+x,wy=player.y+y,back=rgbaAt(bg,wx,wy);if(sameRGB(source,back))continue;
  const frontPixels=fronts.map(fp=>{assert.equal(fp.scale,camera.zoom,'Front-reference raster must use the real camera scale');return pixelAtWorld(fp,wx+.5,wy+.5);}).filter(p=>p[3]===255),front=frontPixels.at(-1),screenX=Math.floor((wx+.5)*camera.zoom-Math.round(camera.x*camera.zoom)),screenY=Math.floor((wy+.5)*camera.zoom-Math.round(camera.y*camera.zoom)),got=rgbaAt(actual,screenX,screenY);
  if(front){if(sameRGB(source,front))continue;overlap++;const expected=expectBehind?front:source;if(sameRGB(got,expected))correct++;else if(errors.length<8)errors.push({world:{x:wx,y:wy},expected,actual:got});}
  else if(sameRGB(got,source))visible++;
 }
 assert.ok(overlap>0,'Selected pose has no actual opaque player/bridge overlap: '+id);assert.equal(correct,overlap,'Incorrect player/bridge draw ordering '+JSON.stringify(errors));assert.ok(visible>0,'Original player must remain visible above/beside the railing');
 return{id,point,player:plain(p),expectedPlayerBehind:expectBehind,overlappingOpaquePlayerPixels:overlap,correctlyOrderedPixels:correct,visibleUnoccludedPlayerPixels:visible,capture,passed:true};
}
async function checkBridge({bundle,e,host,out,spec}){
 const region=bundle.regions.oakvalley_village,assets=new Map(region.assets.map(a=>[a.id,a])),objects=new Map(region.document.objects.map(o=>[o.instanceId,o]));
 assert.equal(e.api.snapshot().regionId,'oakvalley_village');assert.ok(Array.isArray(spec.frontInstanceIds)&&spec.frontInstanceIds.length,'Actual front-part IDs are required');
 const fronts=[];for(const id of spec.frontInstanceIds){const o=objects.get(id);assert.ok(o,'Missing bridge front '+id);const a=assets.get(o.assetId);assert.ok(['ySort','foreground'].includes(a.renderPass),'Bridge front must participate in actor occlusion');fronts.push(await bitmap(o,a,bundle.images,region.rendering?.elevationVisualOffsetPx||0,2));}
 const west={x:1120,y:328},east={x:1312,y:328},walks=[directRoute(host,e,{id:'bridge-west-to-east',points:[[west.x,west.y],[east.x,east.y]]}),directRoute(host,e,{id:'bridge-east-to-west',points:[[east.x,east.y],[west.x,west.y]]})];
 const railAttempts=[];
 for(const x of [1144,1196,1220,1288])for(const[key,label]of[['w','north'],['s','south']]){
  host.walkTo(e,{x,y:328});const start=plain(e.api.snapshot().player);pushKeys(e,[key],.75);const firstStop=plain(e.api.snapshot().player);assert.ok(Math.abs(firstStop.x-x)<.03,'Rail collision must not teleport sideways');assert.ok(firstStop.y>=309-1e-6&&firstStop.y<=339+1e-6,'Player escaped the protected bridge rail');assert.ok(Math.abs(firstStop.y-328)>5,'Rail attempt must actually walk toward the rail');pushKeys(e,[key],.15);const end=plain(e.api.snapshot().player);assert.ok(Math.abs(end.x-x)<.03&&end.y>=309-1e-6&&end.y<=339+1e-6,'Continued pressure crossed the original rail');const beyond=e.api.canStep(end.x,end.y,end.x,end.y+(key==='w'?-2:2));assert.equal(beyond.blocked,true,'Outward step must still be blocked at the rail');railAttempts.push({x,side:label,start,firstStop,end,additionalSubpixelApproach:Math.abs(end.y-firstStop.y),outwardStepResult:plain(beyond),passed:true});
 }
 for(const keys of [['w','a'],['w','d'],['s','a'],['s','d']]){
  host.walkTo(e,{x:1204,y:328});const positions=[];for(let i=0;i<24;i++){pushKeys(e,keys,.016);const p=plain(e.api.snapshot().player);assert.ok(p.y>=309-1e-6&&p.y<=339+1e-6,'Diagonal bridge escape');assert.equal(e.api.collision(p.x,p.y).blocked,false);positions.push(p);}railAttempts.push({keys,kind:'diagonal-rail-pressure',frames:positions.length,start:{x:1204,y:328},end:positions.at(-1),passed:true});
 }
 const openings=[];assert.ok(spec.waterOpeningProbes?.length>=2,'Two authored arch opening probes are required');
 for(const p of spec.waterOpeningProbes){const surface=e.api.terrainAt(p.x,p.y);assert.notEqual(surface.water,'none','Arch opening is on land');assert.equal(surface.path,'none','Arch hole must not create a second walkable crossing');const collision=e.api.collision(p.x,p.y);assert.equal(collision.blocked,true,'River beneath the arch became passable');assert.equal(collision.reason,'water');const alpha=Math.max(0,...fronts.map(fp=>alphaAtWorld(fp,p.x,p.y)));assert.ok(alpha<128,'Arch probe does not visibly open onto water');openings.push({point:p,surface,collision,maximumFrontAlpha:alpha,passed:true});}
 const occlusion=[];let time=600;
 for(const p of spec.occlusionPoses||[{id:'front-left',x:1196,y:338},{id:'front-right',x:1220,y:338}])occlusion.push(await occlusionAt({bundle,region,e,host,out,fronts,point:{x:p.x,y:p.y},id:p.id,time:time+=16,expectBehind:true}));
 if(spec.frontBankPose)occlusion.push(await occlusionAt({bundle,region,e,host,out,fronts,point:spec.frontBankPose,id:'front-bank',time:time+=16,expectBehind:false}));
 const cameras=[];for(const p of [{id:'west-entry',x:1120,y:328},{id:'center',x:1204,y:328},{id:'east-entry',x:1312,y:328}]){host.walkTo(e,p);cameras.push(saveCamera(e,out,'v7-bridge-'+p.id+'-camera.png',time+=16));}
 const full=Buffer.from(e.api.frame().split(',')[1],'base64'),crop=spec.captureBounds||{x:1104,y:264,w:240,h:144};for(const scale of [2,4])cameras.push(await saveDetail(full,out,'v7-bridge-detail-'+scale+'x.png',crop,scale));
 return{passed:true,walks,railAttempts,waterOpenings:openings,occlusion,captures:cameras,sourcePlayerImage:region.player.image,sourcePlayerImageSha256:sha(Buffer.from(bundle.images[region.player.image].split(',')[1],'base64')),renderingExtensionsImplemented:false,underBridgeWalkingImplemented:false,browserVerified:false};
}
module.exports={checkBridge,occlusionAt,playerBitmap};
