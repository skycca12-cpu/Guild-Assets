// Actual candidate JS + PNG + Canvas capture for the three existing garden plots.
// Inspection cameras use explicit warps; this script does not certify navigation.
const fs=require('fs'),path=require('path'),crypto=require('crypto'),assert=require('node:assert/strict');
const {createCanvas,loadImage}=require(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES+'/@napi-rs/canvas');
const root=path.resolve(process.argv[2]||path.join(__dirname,'..'));
const candidate=path.resolve(process.argv[3]||path.join(root,'oakvalley_v6'));
const out=path.resolve(process.argv[4]||path.join(candidate,'qa-preview'));
fs.mkdirSync(out,{recursive:true});
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const hostPath=path.join(root,'world_candidate/test_runtime_node.cjs'),mod={exports:{}};
new Function('require','module','exports','__dirname','__filename',fs.readFileSync(hostPath,'utf8'))(require,mod,mod.exports,candidate,hostPath);
const plots=[
 {id:'west',bounds:{x:272,y:592,w:64,h:64},viewPoint:{x:304,y:656},crop:{x:240,y:560,w:144,h:128}},
 {id:'south',bounds:{x:520,y:768,w:64,h:64},viewPoint:{x:552,y:832},crop:{x:488,y:736,w:144,h:128}},
 {id:'north',bounds:{x:928,y:192,w:80,h:64},viewPoint:{x:1008,y:256},crop:{x:896,y:160,w:160,h:128}},
 {id:'bridge',bounds:{x:1136,y:304,w:160,h:48},viewPoint:{x:1216,y:328},crop:{x:1104,y:272,w:224,h:112}},
];
function closestPassable(e,p){
 const options=[];for(let dy=-24;dy<=24;dy+=4)for(let dx=-24;dx<=24;dx+=4)options.push({x:p.x+dx,y:p.y+dy,d:Math.hypot(dx,dy)});
 options.sort((a,b)=>a.d-b.d);const q=options.find(q=>!e.api.collision(q.x,q.y).blocked);assert.ok(q,'No passable inspection point');return{x:q.x,y:q.y};
}
async function main(){
 const raw=fs.readFileSync(path.join(candidate,'bundle.json')),b=JSON.parse(raw),e=await mod.exports.boot(b),captures=[];
 assert.equal(e.api.snapshot().regionId,'oakvalley_village');
 assert.equal(e.api.validate().length,0);
 const full=Buffer.from(e.api.frame().split(',')[1],'base64'),fullFile='v6-farms-full-map.png';
 fs.writeFileSync(path.join(out,fullFile),full);captures.push({file:fullFile,sha256:sha(full),kind:'actual-runtime-full-map-export',playerDrawn:false,width:1440,height:1008});
 const fullImage=await loadImage(full);let time=100;
 for(const p of plots){
  for(const scale of [2,4]){
   const c=createCanvas(p.crop.w*scale,p.crop.h*scale),cx=c.getContext('2d');cx.imageSmoothingEnabled=false;
   cx.drawImage(fullImage,p.crop.x,p.crop.y,p.crop.w,p.crop.h,0,0,c.width,c.height);
   const img=c.toBuffer('image/png'),file=`v6-farm-${p.id}-detail-${scale}x.png`;fs.writeFileSync(path.join(out,file),img);
   captures.push({file,sha256:sha(img),kind:'integer-enlarged-crop-of-actual-runtime-export',sourceSha256:sha(full),crop:p.crop,integerScale:scale,logicalTilePx:16});
  }
  const q=closestPassable(e,p.viewPoint);e.api.warp(q.x,q.y);e.frame(time+=16);
  const img=e.main.toBuffer('image/png'),file=`v6-farm-${p.id}-camera.png`;fs.writeFileSync(path.join(out,file),img);
  captures.push({file,sha256:sha(img),kind:'actual-runtime-camera-inspection',requestedViewPoint:p.viewPoint,player:e.api.snapshot().player,camera:e.api.snapshot().camera});
 }
 const receipt={candidateId:b.id,bundleSha256:sha(raw),sourceScripts:Object.fromEntries(['runtime.js','quest-bridge.js','source-quest-engine.js','index.template.html'].map(f=>[f,sha(fs.readFileSync(path.join(candidate,f)))])),plots,captures,
  browserVerified:false,graphicsMocked:false,navigationTestedByThisScript:false,inspectionCamerasUseWarp:true,originalsModified:false};
 fs.writeFileSync(path.join(out,'v6-farm-render-receipt.json'),JSON.stringify(receipt,null,2));
 console.log(JSON.stringify({candidate:b.id,bundleSha256:sha(raw),captures:captures.length,out}));
}
main().catch(e=>{console.error(e);process.exitCode=1;});
