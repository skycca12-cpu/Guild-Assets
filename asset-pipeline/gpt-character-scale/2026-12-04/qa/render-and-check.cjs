const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const runtime=process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES;
const {createCanvas,Image}=require(path.join(runtime,'@napi-rs/canvas'));
const root=path.resolve(__dirname,'..'),work=path.resolve(root,'..');
const out=path.join(root,'evidence');fs.mkdirSync(out,{recursive:true});
const {createRenderer,frameAt}=require('../src/character-trial-renderer.js');
const embedded={};vm.runInNewContext(fs.readFileSync(path.join(root,'src/embedded-assets.js'),'utf8'),embedded);
const data=embedded.CHARACTER_TRIAL_DATA,manifest=data.manifest,actors=manifest.order.filter(x=>x!=='karen');
const directions=['down','left','up','right'];
const tests=[];function test(name,fn){try{fn();tests.push({name,passed:true});}catch(e){tests.push({name,passed:false,error:e.message});}}
const waits=[];
class GameImage extends Image {
  constructor(){super();waits.push(new Promise((res,rej)=>{this.onload=res;this.onerror=rej;}));}
  set src(v){super.src=typeof v==='string'&&v.startsWith('/assets/sd_v2/')?fs.readFileSync(path.join(work,'source/elena_v2_sheet.png')):v;}
  get src(){return super.src;}
}
const origin={exports:{},window:{},Image:GameImage,Math};
vm.runInNewContext(fs.readFileSync(path.join(work,'audit_runtime/original_sdV2Renderer.js'),'utf8'),origin);
origin.exports.getElenaV2Sheet();
function bg(ctx,w,h){ctx.fillStyle='#202a25';ctx.fillRect(0,0,w,h);}
function text(ctx,s,x,y,size=15,color='#f7ecda'){ctx.font=size+'px sans-serif';ctx.fillStyle=color;ctx.fillText(s,x,y);}
function foot(ctx,x,y,w=120){ctx.strokeStyle='#72876e';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(x-w/2,y+.5);ctx.lineTo(x+w/2,y+.5);ctx.stroke();}
function box(ctx,x,y,w,h){ctx.fillStyle='#2b3930';ctx.fillRect(x,y,w,h);}
function save(c,name){fs.writeFileSync(path.join(out,name),c.toBuffer('image/png'));}
async function main(){
 const r=createRenderer(data,{Image});await r.ready;await Promise.all(waits);
 const draw=(ctx,id,action,direction,frame,x,y,scale=4,size=18,allow=true)=>{
  ctx.save();ctx.translate(x,y);ctx.scale(scale,scale);
  const result=r.draw(ctx,{id,action,direction,frameIndex:frame,x:0,y:0,drawSize:size,originOffsetY:size===20.7?2:.6,allowKnownDefects:allow});
  ctx.restore();return result;
 };
 // Pixel equivalence to the actual unmodified V2 renderer, including filter.
 for(const scale of [1,4,8]) for(const action of ['idle','walk']) for(const d of directions) {
  const spec=origin.exports.ELENA_V2_ANIMS[action+'_'+d];
  for(let f=0;f<spec.frames;f++) test(`elena exact-render ${scale}x ${action}_${d} f${f}`,()=>{
   const a=createCanvas(240,240),b=createCanvas(240,240),ac=a.getContext('2d'),bc=b.getContext('2d');
   ac.scale(scale,scale);bc.scale(scale,scale);
   origin.exports.drawElenaV2Sprite(ac,action+'_'+d,f,20,23,18,'pixel_snap',{drawShadow:true});
   r.draw(bc,{id:'elena',action,direction:d,frameIndex:f,x:20,y:23,drawSize:18,allowKnownDefects:true});
   assert.deepEqual(Buffer.from(ac.getImageData(0,0,240,240).data),Buffer.from(bc.getImageData(0,0,240,240).data));
  });
 }
 for(const id of actors) for(const d of directions) for(const action of ['idle','walk']) {
  const clip=manifest.actors[id].clips[action+'_'+d];
  test(`${id} ${action}_${d} frame coverage and source timing`,()=>{
   const seen=[];for(let i=0;i<clip.frameCount;i++){const t=(i+.5)*clip.frameDurationsMs[0]/1000;seen.push(frameAt(clip,t));}
   assert.deepEqual(seen,Array.from({length:clip.frameCount},(_,i)=>i));
   if(id!=='elena'&&action==='walk')assert.equal(clip.sourceCycleMs,720);
   assert(Math.abs(clip.cycleMs-(action==='walk'?6000/9.5:4000/(d==='down'?4.5:4)))<1e-8);
  });
 }
 for(const [id,ds] of Object.entries({lilith:['down','up'],marta:['up'],ethan:['down','up']}))for(const d of ds)test(`quarantine ${id} ${d}`,()=>{
   const ctx=createCanvas(40,40).getContext('2d');const z=r.draw(ctx,{id,action:'walk',direction:d,elapsedSec:.2,x:20,y:25});
   assert.equal(z.action,'static');assert.equal(z.staticOnly,true);assert.equal(z.fallbackReason,'known_source_silhouette_drift');
 });
 for(const d of directions)test(`karen missing walk ${d}`,()=>{const ctx=createCanvas(40,40).getContext('2d');const z=r.draw(ctx,{id:'karen',action:'walk',direction:d,x:20,y:25});assert.equal(z.action,'static');assert(z.staticOnly);});
 // Four direction character size lineup, full frames only.
 {
  const c=createCanvas(1440,750),ctx=c.getContext('2d');bg(ctx,1440,750);
  text(ctx,'ELENA SCALE / EXISTING ORIGINALS AT ONE GAME SIZE',28,38,24);
  text(ctx,'96px frame • draw 18 • tile 16 • 5× camera • original body proportions retained',28,68,16,'#b9c9b8');
  actors.forEach((id,i)=>{const col=i%3,row=Math.floor(i/3),x=20+col*475,y=90+row*215;box(ctx,x,y,455,198);text(ctx,id.toUpperCase()+(id==='elena'?' · V2 reference':''),x+16,y+26,17,id==='elena'?'#e9bd73':'#f7ecda');directions.forEach((d,j)=>{const px=x+58+j*106;foot(ctx,px,y+136,84);draw(ctx,id,'static',d,0,px,y+136,5);text(ctx,d,px-18,y+167,13,'#b9c9b8');});});
  save(c,'all_characters_four_directions.png');
 }
 // Before/after external renderer size. This is a measured size comparison,
 // not a claim that all original visual defects were redrawn.
 {
  const c=createCanvas(1440,620),ctx=c.getContext('2d');bg(ctx,1440,620);
  text(ctx,'SIZE FIX / 20.7px external route → 18px Elena scale',26,36,24);text(ctx,'Same source PNG pixels, no per-frame reshaping. 6× camera. Node Canvas review.',26,65,16,'#b9c9b8');
  actors.filter(id=>id!=='elena').forEach((id,i)=>{const x=18+(i%4)*355,y=89+Math.floor(i/4)*255;box(ctx,x,y,338,237);text(ctx,id.toUpperCase(),x+16,y+26,17);foot(ctx,x+164,y+179,300);draw(ctx,'elena','static','down',0,x+57,y+179,6);draw(ctx,id,'static','down',0,x+166,y+179,6,20.7);draw(ctx,id,'static','down',0,x+277,y+179,6,18);text(ctx,'Elena',x+34,y+213,13,'#e9bd73');text(ctx,'before 20.7',x+130,y+213,13);text(ctx,'trial 18',x+252,y+213,13,'#b9dcac');});save(c,'before_after_scale.png');
 }
 // All walking frames, exact game filter, all four directions per actor.
 const animDir=path.join(out,'animation_frames');fs.mkdirSync(animDir,{recursive:true});
 for(let f=0;f<6;f++){
  const c=createCanvas(1440,750),ctx=c.getContext('2d');bg(ctx,1440,750);
  text(ctx,'WALK FRAME REVIEW / 9.5fps / original source animation',28,38,24);text(ctx,'Same scale; amber actors have source silhouette defects. Candidate only — not approved.',28,67,16,'#d6bb83');
  actors.forEach((id,i)=>{const x=20+i%3*475,y=90+Math.floor(i/3)*215;box(ctx,x,y,455,198);text(ctx,id.toUpperCase()+(id==='elena'?' · reference':manifest.actors[id].status==='수정필요'?' · FIX REQUIRED':''),x+16,y+26,17,manifest.actors[id].status==='수정필요'?'#efbb82':'#f7ecda');directions.forEach((d,j)=>{const px=x+58+j*106;foot(ctx,px,y+136,84);draw(ctx,id,'walk',d,f,px,y+136,5);text(ctx,d,px-18,y+169,13,'#b9c9b8');});});
  fs.writeFileSync(path.join(animDir,`all_${f}.png`),c.toBuffer('image/png'));
 }
 // Elena idle → walk → idle playback: 30fps evidence sampling, original FPS.
 const ecDir=path.join(out,'elena_sequence');fs.mkdirSync(ecDir,{recursive:true});
 for(let i=0;i<90;i++){
  const t=i/30,walking=t>=.6&&t<2.4,action=walking?'walk':'idle',clock=walking?t-.6:t<.6?t:t-2.4;
  const c=createCanvas(1080,430),ctx=c.getContext('2d');bg(ctx,1080,430);
  text(ctx,'ELENA V2 / FOUR DIRECTIONS / IDLE → WALK → IDLE',26,36,24);text(ctx,'Exact game renderer in Node Canvas — movement/contact not browser-verified',26,64,15,'#b9c9b8');
  directions.forEach((d,j)=>{const x=135+j*270;box(ctx,x-116,89,232,313);text(ctx,d.toUpperCase(),x-35,117,17);foot(ctx,x,294,210);ctx.save();ctx.translate(x,294);ctx.scale(8,8);const fi=origin.exports.computeAnimFrameIndex(action+'_'+d,clock);origin.exports.drawElenaV2Sprite(ctx,action+'_'+d,fi,0,0,18,'pixel_snap');ctx.restore();text(ctx,action+' / '+(fi+1),x-39,331,15,'#e9bd73');ctx.save();ctx.translate(x,374);origin.exports.drawElenaV2Sprite(ctx,action+'_'+d,fi,0,0,18,'pixel_snap');ctx.restore();});
  fs.writeFileSync(path.join(ecDir,`${String(i).padStart(3,'0')}.png`),c.toBuffer('image/png'));
 }
 // Actual browser-equivalent renderer output at native logical size plus 8×.
 {
  const c=createCanvas(720,310),ctx=c.getContext('2d');bg(ctx,720,310);text(ctx,'Native 18px + 8× camera / no new sprite art',25,35,21);directions.forEach((d,j)=>{const x=95+j*177;foot(ctx,x,224,140);draw(ctx,'elena','static',d,0,x,224,8);draw(ctx,'elena','static',d,0,x,275,1);text(ctx,d,x-18,63,14);});save(c,'elena_four_directions.png');
 }
 const report={engine:'Node.js + @napi-rs/canvas, NOT Chromium',originalRenderer:'REGION-PILOT-04 sdV2Renderer module',
  tests,passed:tests.filter(t=>t.passed).length,failed:tests.filter(t=>!t.passed).length,
  browser:'blocked: Chromium binary absent; official download403; cloud localhost refused',
  movementContact:'unverified in actual walking browser session',userApproved:false};
 fs.writeFileSync(path.join(root,'qa/renderer-results.json'),JSON.stringify(report,null,2));
 console.log(JSON.stringify({passed:report.passed,failed:report.failed,failures:tests.filter(t=>!t.passed),evidence:out}));
 if(report.failed)process.exitCode=1;
}
main().catch(e=>{console.error(e);process.exitCode=1;});
