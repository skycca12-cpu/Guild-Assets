// Draft/final road-layout review: actual source alpha and actual WASD centerline traversal.
// Corridor walks follow <= 4px centerline subdivisions; they cannot substitute a grass detour.
const fs=require('fs'),path=require('path'),crypto=require('crypto'),assert=require('node:assert/strict');
const {createCanvas,loadImage}=require(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES+'/@napi-rs/canvas');
const root=path.resolve(process.argv[2]||path.join(__dirname,'..'));
const candidate=path.resolve(process.argv[3]||path.join(root,'oakvalley_v6'));
const out=path.resolve(process.argv[4]||path.join(candidate,'qa-layout-draft'));
fs.mkdirSync(out,{recursive:true});
const sha=b=>crypto.createHash('sha256').update(b).digest('hex'),plain=x=>JSON.parse(JSON.stringify(x));
const hostPath=path.join(root,'world_candidate/test_runtime_node.cjs'),hm={exports:{}};
new Function('require','module','exports','__dirname','__filename',fs.readFileSync(hostPath,'utf8'))(require,hm,hm.exports,candidate,hostPath);
const h=hm.exports;
function segmentDistance(x,y,a,b){const dx=b[0]-a[0],dy=b[1]-a[1],t=Math.max(0,Math.min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy||1)));return Math.hypot(x-a[0]-t*dx,y-a[1]-t*dy);}
function pathDistance(x,y,points){let d=Infinity;for(let i=1;i<points.length;i++)d=Math.min(d,segmentDistance(x,y,points[i-1],points[i]));return d;}
function spriteSpec(o,a){const s=a.directionalSprites?.[o.direction]||a.source;return{key:s.url||a.source.url,rect:s.rect||a.source.rect,left:o.x-a.pivot.x,top:o.y-a.pivot.y,w:a.logicalSize.w,h:a.logicalSize.h};}
async function footprint(o,a,images){const s=spriteSpec(o,a),im=await loadImage(images[s.key]),canvas=createCanvas(Math.ceil(s.w),Math.ceil(s.h)),cx=canvas.getContext('2d');cx.imageSmoothingEnabled=false;const r=s.rect||{x:0,y:0,w:im.width,h:im.height};cx.drawImage(im,r.x,r.y,r.w,r.h,0,0,s.w,s.h);return{...s,data:cx.getImageData(0,0,canvas.width,canvas.height).data,pixelWidth:canvas.width,pixelHeight:canvas.height};}
function rectDistance(x,y,r){return Math.hypot(Math.max(r.x-x,0,x-r.x-r.w),Math.max(r.y-y,0,y-r.y-r.h));}
function segCrossesRect(a,b,r){let lo=0,hi=1;const dx=b[0]-a[0],dy=b[1]-a[1];for(const[p,q]of[[-dx,a[0]-r.x],[dx,r.x+r.w-a[0]],[-dy,a[1]-r.y],[dy,r.y+r.h-a[1]]]){if(Math.abs(p)<1e-10){if(q<0)return false;}else{const t=q/p;if(p<0)lo=Math.max(lo,t);else hi=Math.min(hi,t);if(lo>hi)return false;}}return true;}
function rectLineDistance(r,pts){let d=Infinity;for(let i=1;i<pts.length;i++){const a=pts[i-1],b=pts[i];if(segCrossesRect(a,b,r))return 0;d=Math.min(d,rectDistance(a[0],a[1],r),rectDistance(b[0],b[1],r));for(const[x,y]of[[r.x,r.y],[r.x+r.w,r.y],[r.x,r.y+r.h],[r.x+r.w,r.y+r.h]])d=Math.min(d,segmentDistance(x,y,a,b));}return d;}
function pushKeys(e,keys,seconds){for(const k of keys)e.key('keydown',k);e.api.advance(seconds);for(const k of keys)e.key('keyup',k);}
function microWalk(e,target){
 const p=e.api.snapshot().player,dx=target.x-p.x,dy=target.y-p.y,blocked=e.api.canStep(p.x,p.y,target.x,target.y);
 if(blocked.blocked)return{passed:false,at:plain(p),target,blocked};
 const xKey=dx>0?'d':'a',yKey=dy>0?'s':'w';
 if(Math.abs(dx)>1e-7&&Math.abs(dy)>1e-7)pushKeys(e,[xKey,yKey],Math.min(Math.abs(dx),Math.abs(dy))*Math.SQRT2/82);
 for(const[axis,key]of[['x',xKey],['y',yKey]]){const p2=e.api.snapshot().player,d=target[axis]-p2[axis];if(Math.abs(d)>1e-7)pushKeys(e,[key],Math.abs(d)/82);}
 const after=plain(e.api.snapshot().player),err=Math.hypot(after.x-target.x,after.y-target.y);
 return err<.03?{passed:true,after}:{passed:false,at:after,target,errorPx:err,blocked:e.api.collision(target.x,target.y)};
}
async function main(){
 const raw=fs.readFileSync(path.join(candidate,'bundle.json')),manifestRaw=fs.readFileSync(path.join(candidate,'layout-change-manifest.json')),b=JSON.parse(raw),m=JSON.parse(manifestRaw),r=b.regions.oakvalley_village;
 const assets=new Map(r.assets.map(a=>[a.id,a])),objects=new Map(r.document.objects.map(o=>[o.instanceId,o]));
 const opaqueChecks=[],collisionChecks=[];
 for(const id of m.publicFurnitureIds){const o=objects.get(id);assert.ok(o,id);const a=assets.get(o.assetId),fp=await footprint(o,a,b.images);
  for(const c of m.corridors){let opaque=0,intersecting=0;const samples=[];for(let y=0;y<fp.pixelHeight;y++)for(let x=0;x<fp.pixelWidth;x++){const alpha=fp.data[(y*fp.pixelWidth+x)*4+3];if(alpha<128)continue;opaque++;const px=fp.left+x+.5,py=fp.top+y+.5;if(pathDistance(px,py,c.points)<c.halfWidth){intersecting++;if(samples.length<6)samples.push({x:px,y:py,alpha});}}
   opaqueChecks.push({instanceId:id,assetId:o.assetId,corridorId:c.id,opaquePixels:opaque,intersectingOpaquePixels:intersecting,examples:samples,passed:intersecting===0});
   const boxes=o.solid===false?[]:(a.collisionByDirection?.[o.direction]||[]).map(q=>({x:o.x+q.offsetX,y:o.y+q.offsetY,w:q.w,h:q.h}));
   const distances=boxes.map(box=>({box,distancePx:rectLineDistance(box,c.points)}));collisionChecks.push({instanceId:id,corridorId:c.id,halfWidth:c.halfWidth,distances,passed:distances.every(x=>x.distancePx>=c.halfWidth)});
  }
 }
 const e=await h.boot(b),walks=[];let time=100;
 for(const c of m.corridors){h.close(e);const start={x:c.points[0][0],y:c.points[0][1]};let result={id:c.id,halfWidth:c.halfWidth,start,passed:true,subdivisionMaximumPx:4,substeps:0,distanceWalked:0};
  try{h.walkTo(e,start);}catch(error){result.passed=false;result.stage='reachable-corridor-entry';result.error=String(error);}
  if(result.passed){outer:for(let i=1;i<c.points.length;i++){const a=c.points[i-1],z=c.points[i],dist=Math.hypot(z[0]-a[0],z[1]-a[1]),steps=Math.max(1,Math.ceil(dist/4));for(let j=1;j<=steps;j++){const target={x:a[0]+(z[0]-a[0])*j/steps,y:a[1]+(z[1]-a[1])*j/steps},step=microWalk(e,target);result.substeps++;if(!step.passed){result.passed=false;result.stage='direct-centerline-keyboard';result.segmentIndex=i-1;result.failure=step;break outer;}result.distanceWalked+=dist/steps;}}}
  result.finalPosition=plain(e.api.snapshot().player);e.frame(time+=16);const capture=e.main.toBuffer('image/png'),file='v6-corridor-'+c.id+'.png';fs.writeFileSync(path.join(out,file),capture);result.capture={file,sha256:sha(capture)};walks.push(result);
 }
 const full=Buffer.from(e.api.frame().split(',')[1],'base64');fs.writeFileSync(path.join(out,'v6-layout-full-map.png'),full);
 const failedOpaque=opaqueChecks.filter(x=>!x.passed),failedCollision=collisionChecks.filter(x=>!x.passed),failedWalks=walks.filter(x=>!x.passed);
 const report={candidateId:b.id,bundleSha256:sha(raw),layoutManifestSha256:sha(manifestRaw),scope:'Public-furniture opaque footprint and direct corridor navigation; no full-world collision scan',
  alphaThreshold:128,shadowAndTransparentBoundingBoxExcluded:true,footprintRules:'Original source is drawn at actual logical size; each opaque pixel center is tested against the authored corridor half-width',
  corridors:m.corridors,publicFurnitureIds:m.publicFurnitureIds,opaqueChecks,collisionChecks,walks,
  passed:!failedOpaque.length&&!failedCollision.length&&!failedWalks.length,failedOpaque,failedCollision,failedWalks,fullMapSha256:sha(full),graphicsMocked:false,browserVerified:false,userVisualApproval:'pending',fullWorldCollisionScanPerformed:false};
 fs.writeFileSync(path.join(out,'v6-layout-review.json'),JSON.stringify(report,null,2));console.log(JSON.stringify({bundleSha256:sha(raw),passed:report.passed,failedOpaque,failedCollision,failedWalks,out}));
}
main().catch(e=>{console.error(e);process.exitCode=1;});
