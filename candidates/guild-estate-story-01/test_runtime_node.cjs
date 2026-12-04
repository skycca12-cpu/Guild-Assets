// Executes delivered runtime.js with REAL Skia Canvas and PNG Image decoding.
// Only DOM controls/event scheduling/storage are hosted by this local harness.
// This is independent runtime rendering, not a browser or production-game test.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('node:assert/strict'),crypto=require('crypto');
const {createCanvas,Image}=require(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES+'/@napi-rs/canvas');
const bundlePath=process.argv[2]||path.join(__dirname,'bundle.json');
const bundle=JSON.parse(fs.readFileSync(bundlePath,'utf8'));
const script=fs.readFileSync(path.join(__dirname,'runtime.js'),'utf8');
const storage=new Map();
const qa=path.join(__dirname,'qa');fs.mkdirSync(qa,{recursive:true});
class Element{
  constructor(id=''){this.id=id;this.style={};this._text='';this.options=[];this.selectedIndex=0;this.classSet=new Set();this.checked=['snap'].includes(id);this.classList={add:(...a)=>a.forEach(x=>this.classSet.add(x)),remove:(...a)=>a.forEach(x=>this.classSet.delete(x)),contains:x=>this.classSet.has(x),toggle:(x,on)=>{if(on??!this.classSet.has(x))this.classSet.add(x);else this.classSet.delete(x);}};this.files=[];}
  get value(){return this._value??this.options[this.selectedIndex]?.value??'';}set value(v){this._value=String(v);}
  get textContent(){return this._text;}set textContent(v){this._text=String(v);this.options=[];}
  append(v){this.options.push(v);}focus(){}click(){this.onclick?.({});}
}
async function boot(){
  const elements=new Map(),canvasEvents=new Map(),windowEvents=new Map();let frameCallback;
  const main=createCanvas(1440,842);
  Object.assign(main,{clientWidth:1440,clientHeight:842,tagName:'CANVAS',getBoundingClientRect:()=>({left:0,top:0,width:1440,height:842}),focus:()=>{},setPointerCapture:()=>{},addEventListener:(event,fn)=>canvasEvents.set(event,fn)});
  elements.set('game',main);
  const doc={getElementById:id=>{if(!elements.has(id))elements.set(id,new Element(id));return elements.get(id);},createElement:tag=>tag==='canvas'?createCanvas(1,1):new Element(tag),querySelectorAll:()=>[],activeElement:main};
  doc.getElementById('palette-category').value='all';
  const window={ESTATE_BUNDLE:bundle,addEventListener:(event,fn)=>windowEvents.set(event,fn)};
  const errors=[];
  const sandbox={window,document:doc,console:{...console,error:e=>errors.push(String(e))},Image,Map,Set,Blob,URL,Uint8ClampedArray,Math,Date,JSON,Number,Promise,requestAnimationFrame:fn=>frameCallback=fn,setTimeout:()=>0,clearTimeout:()=>{},devicePixelRatio:1,confirm:()=>true,localStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)}};
  vm.runInNewContext(script,sandbox,{filename:'runtime.js'});
  const deadline=Date.now()+15000;
  while(!window.estateTest.ready()&&Date.now()<deadline&&!errors.length)await new Promise(r=>setTimeout(r,20));
  assert.deepEqual(errors,[]);assert.equal(window.estateTest.ready(),true,'Source PNGs must decode through real Skia Image.');
  doc.getElementById('start-btn').click();
  const frame=t=>{assert.equal(typeof frameCallback,'function');frameCallback(t);};
  const pointer=(type,x,y)=>{const c=window.estateTest.snapshot().camera;canvasEvents.get(type)?.({clientX:(x-c.x)*c.zoom,clientY:(y-c.y)*c.zoom,pointerId:1,button:0});};
  const key=(type,k)=>windowEvents.get(type)?.({key:k,repeat:false,ctrlKey:false,metaKey:false,preventDefault:()=>{}});
  return{api:window.estateTest,elements,doc,main,frame,pointer,key,errors};
}
function writeRender(canvas,name){const raw=canvas.toBuffer('image/png');fs.writeFileSync(path.join(qa,name),raw);return{name,width:canvas.width,height:canvas.height,sha256:crypto.createHash('sha256').update(raw).digest('hex')};}
function connectivity(api){
  const step=8,nx=181,ny=127,total=nx*ny,parent=new Int32Array(total);parent.fill(-2);
  const spawn=api.snapshot().player,sx=Math.round(spawn.x/step),sy=Math.round(spawn.y/step),start=sy*nx+sx;
  const targets=[['door',720,304],['well',640,446],['village',1384,520],['bench',344,480],['south_open',880,690]];
  const goals=new Set(targets.map(([,x,y])=>Math.round(y/step)*nx+Math.round(x/step)));
  for(const [id,x,y]of targets)assert.equal(api.collision(x,y).blocked,false,`Required destination ${id} is blocked: ${JSON.stringify(api.collision(x,y))}`);
  assert.equal(api.collision(sx*step,sy*step).blocked,false,'Spawn grid center must be walkable.');
  const queue=[start];parent[start]=-1;let calls=1;
  for(let head=0;head<queue.length&&goals.size;head++){
    const cell=queue[head];goals.delete(cell);const x=cell%nx,y=Math.floor(cell/nx);
    for(const [dx,dy]of [[1,0],[-1,0],[0,1],[0,-1]]){
      const xx=x+dx,yy=y+dy;if(xx<1||yy<1||xx>=nx-1||yy>=ny-1)continue;
      const next=yy*nx+xx;if(parent[next]!==-2)continue;calls++;
      if(api.collision(xx*step,yy*step).blocked){parent[next]=-3;continue;}
      parent[next]=cell;queue.push(next);
    }
  }
  assert.equal(goals.size,0,'All five story destinations must be connected to spawn using actual runtime collision.');
  const routes=targets.map(([id,x,y])=>{
    const points=[];let i=Math.round(y/step)*nx+Math.round(x/step);
    while(i!==-1){points.push([i%nx*step,Math.floor(i/nx)*step]);i=parent[i];assert.ok(i>=-1,'Invalid route chain');}points.reverse();
    return{id,target:[x,y],end:points[points.length-1],steps:points.length-1,lengthPx:(points.length-1)*step,points};
  });
  const report={passed:true,method:'8px four-neighbor BFS calling delivered runtime estateTest.collision at every new grid node; no clearance or removal before test',collisionQueries:calls,discoveredWalkableNodes:queue.length,routes};
  fs.writeFileSync(path.join(qa,'connectivity-report.json'),JSON.stringify(report,null,2));
  return{report,reachable:(x,y)=>parent[Math.round(y/step)*nx+Math.round(x/step)]>=-1};
}
(async()=>{
  let env=await boot();let{api,elements}=env;
  const tests=[],renders=[];
  assert.equal(api.validate().length,0);tests.push('Candidate document validated by delivered runtime');
  env.frame(100);renders.push(writeRender(env.main,'node-runtime-first-view.png'));
  const fullData=api.frame();const rawFull=Buffer.from(fullData.split(',')[1],'base64');fs.writeFileSync(path.join(qa,'node-runtime-full-map.png'),rawFull);renders.push({name:'node-runtime-full-map.png',width:1440,height:1008,sha256:crypto.createHash('sha256').update(rawFull).digest('hex')});
  const pixels=env.main.getContext('2d').getImageData(0,0,env.main.width,env.main.height).data,colors=new Set();
  for(let i=0;i<pixels.length;i+=4*137)colors.add(`${pixels[i]},${pixels[i+1]},${pixels[i+2]},${pixels[i+3]}`);
  assert.ok(colors.size>30,'Actual source sprite rendering must contain a nontrivial pixel palette.');
  tests.push(`Real PNG decoding + actual drawWorld rendering (${api.snapshot().imageCount} images, ${colors.size} sampled colors)`);
  const connected=connectivity(api);tests.push('Actual collision 8px BFS connects spawn to door, well, village exit, bench and southern open plot');
  let s=api.snapshot();assert.equal(s.document.objects.length,bundle.document.objects.length);
  const start={...s.player};env.key('keydown','ArrowRight');for(let t=116;t<=500;t+=16)env.frame(t);env.key('keyup','ArrowRight');
  const step=api.snapshot().player;assert.ok(step.x>start.x+5,'Spawn must permit walking east.');tests.push('Actual keydown/frame/keyup movement advances from spawn');
  const clearedCases=[];let duplicateCase=false;
  for(const resource of ['fiber','wood','stone']){
    let clearTarget;
    for(const [id,i]of Object.entries(bundle.interactions||{})){
      if(i.kind!=='clear'||i.resource!==resource||api.snapshot().cleared.includes(id))continue;
      const o=bundle.document.objects.find(o=>o.instanceId===id),a=bundle.assets.find(a=>a.id===o.assetId);if(!o||!a)continue;
      const anchor=a.anchorsByDirection?.[o.direction]?.interact||{x:0,y:0};
      for(let r=14;r<=30&&!clearTarget;r+=4)for(let angle=0;angle<Math.PI*2;angle+=Math.PI/8){
        const x=o.x+anchor.x+Math.cos(angle)*r,y=o.y+anchor.y+Math.sin(angle)*r;
        if(!connected.reachable(x,y)||api.warp(x,y).blocked)continue;
        const nearby=api.nearby();if(!nearby||nearby.instanceId!==id)continue;
        const before=api.snapshot();env.key('keydown','e');env.key('keyup','e');const result=api.snapshot().lastInteraction,after=api.snapshot();
        assert.equal(result?.kind,'clear');assert.equal(result.instanceId,id);assert.equal(after.resources[resource],before.resources[resource]+(i.amount||1));
        assert.ok(after.cleared.includes(id));
        for(const b of a.collisionByDirection?.[o.direction]||[]){const hit=api.collision(o.x+b.offsetX+b.w/2,o.y+b.offsetY+b.h/2);assert.notEqual(hit.instanceId,o.instanceId);}
        const next=api.nearby();assert.notEqual(next?.instanceId,id,'A cleared object must never remain interactable.');
        if(!duplicateCase&&(!next||next.kind!=='clear')){
          env.key('keydown','e');env.key('keyup','e');assert.deepEqual(api.snapshot().resources,after.resources);duplicateCase=true;
        }
        clearTarget={resource,instanceId:id,amount:i.amount||1,position:[x,y]};break;
      }
      if(clearTarget)break;
    }
    assert.ok(clearTarget,`A reachable ${resource} object must clear and pay once.`);clearedCases.push(clearTarget);
  }
  assert.ok(duplicateCase,'At least one isolated resource must prove repeated E gives no duplicate payment.');
  tests.push('Actual E events clear all three resource types (fiber, wood, stone) and remove their collisions');
  tests.push('Repeated E on an emptied interaction spot gives no duplicate resource payment');
  assert.equal(api.save(),true);const saved=api.snapshot();
  env=await boot();({api,elements}=env);s=api.snapshot();
  assert.deepEqual(JSON.parse(JSON.stringify(s.cleared)),JSON.parse(JSON.stringify(saved.cleared)));
  assert.deepEqual(JSON.parse(JSON.stringify(s.resources)),JSON.parse(JSON.stringify(saved.resources)));
  tests.push('Actual save and fresh-runtime reload preserve clearing and counts');
  elements.get('edit-btn').click();elements.get('overview-btn').click();env.frame(1000);
  let pick;
  for(const o of s.document.objects){
    if(s.cleared.includes(o.instanceId)||o.x<180||o.x>1200||o.y<330||o.y>850)continue;
    const a=bundle.assets.find(a=>a.id===o.assetId);if(!a||a.category==='architecture')continue;
    const b={x:o.x-a.pivot.x,y:o.y-a.pivot.y,w:a.logicalSize.w,h:a.logicalSize.h};
    for(let yy=b.y+2;yy<b.y+b.h&&!pick;yy+=3)for(let xx=b.x+2;xx<b.x+b.w;xx+=3){if(api.pick(xx,yy)===o.instanceId){pick={o,x:xx,y:yy};break;}}
    if(pick)break;
  }
  assert.ok(pick,'Actual alpha-aware hit testing must find a visible sprite pixel.');
  env.doc.getElementById('snap').checked=false;
  env.pointer('pointerdown',pick.x,pick.y);env.pointer('pointermove',pick.x+16,pick.y);env.pointer('pointerup',pick.x+16,pick.y);
  assert.equal(api.exportDocument().objects.find(o=>o.instanceId===pick.o.instanceId).x,pick.o.x+16);
  tests.push('Real decoded-alpha hit test + pointer drag changes an independent sprite');
  elements.get('undo-btn').click();assert.equal(api.exportDocument().objects.find(o=>o.instanceId===pick.o.instanceId).x,pick.o.x);
  elements.get('redo-btn').click();assert.equal(api.exportDocument().objects.find(o=>o.instanceId===pick.o.instanceId).x,pick.o.x+16);
  tests.push('Actual editor controls undo and redo placement');
  // Regression: a building's shadow and original entry anchor must be edited as one group.
  const beforeHallEdits=JSON.parse(JSON.stringify(api.exportDocument()));
  const hallId='estate_guild_hall',shadowId='estate_guild_ground_shadow',portalId='portal_estate_to_guild_interior';
  function assertHallGroup(id,x,y,hasPortal){
    const d=api.exportDocument(),h=d.objects.find(o=>o.instanceId===id);
    assert.ok(h);assert.equal(h.x,x);assert.equal(h.y,y);
    const children=d.objects.filter(o=>o.state==='attached:'+id);
    assert.equal(children.length,1,'A hall must have exactly one attached shadow.');
    assert.equal(children[0].assetId,'estate_hall_ground_shadow_a04');assert.equal(children[0].x,x);assert.equal(children[0].y,y);
    if(hasPortal){const p=d.portals.find(p=>p.id===portalId);assert.ok(p);assert.equal(p.x,x);assert.equal(p.y,y+11);}
    return {h,shadow:children[0]};
  }
  const originalHall=beforeHallEdits.objects.find(o=>o.instanceId===hallId);
  assertHallGroup(hallId,originalHall.x,originalHall.y,true);
  assert.equal(api.select(shadowId),false,'A shadow is never an independent editor selection.');
  assert.ok(elements.get('palette').options.every(o=>o.value!=='estate_hall_ground_shadow_a04'),'Attached shadows must not appear in the placement palette.');
  assert.notEqual(api.pick(originalHall.x+20,originalHall.y+7),shadowId,'Ground shadow pixels may not be picked independently.');
  api.select(hallId);elements.get('edit-x').value=originalHall.x+32;elements.get('edit-y').value=originalHall.y+16;elements.get('position-btn').click();
  assertHallGroup(hallId,originalHall.x+32,originalHall.y+16,true);
  elements.get('undo-btn').click();assertHallGroup(hallId,originalHall.x,originalHall.y,true);
  elements.get('redo-btn').click();assertHallGroup(hallId,originalHall.x+32,originalHall.y+16,true);
  // The pointermove assertion is deliberately before pointerup: no lagging shadow while dragging.
  let h=api.exportDocument().objects.find(o=>o.instanceId===hallId),px=h.x-35,py=h.y-60;
  assert.equal(api.pick(px,py),hallId);env.pointer('pointerdown',px,py);env.pointer('pointermove',px+16,py+8);
  assertHallGroup(hallId,h.x+16,h.y+8,true);env.pointer('pointerup',px+16,py+8);
  const movedHall=api.exportDocument().objects.find(o=>o.instanceId===hallId);
  tests.push('Hall coordinate edit and in-progress drag move shadow and door portal; undo/redo preserve group');
  const groupedExport=JSON.parse(JSON.stringify(api.exportDocument()));api.restore(groupedExport);
  assertHallGroup(hallId,movedHall.x,movedHall.y,true);assert.deepEqual(JSON.parse(JSON.stringify(api.exportDocument())),groupedExport);
  api.save();env=await boot();({api,elements}=env);assertHallGroup(hallId,movedHall.x,movedHall.y,true);
  elements.get('edit-btn').click();elements.get('overview-btn').click();env.frame(1050);
  tests.push('Hall attachment metadata survives JSON import and saved fresh-runtime reload');
  api.select(hallId);elements.get('duplicate-btn').click();
  const copiedId=api.snapshot().selected,copied=assertHallGroup(copiedId,movedHall.x+16,movedHall.y+16,false);
  assert.equal(copied.h.state,'decor-copy');assert.equal(copied.h.entryTarget,undefined);
  assert.equal(api.exportDocument().portals.filter(p=>p.targetRegionId==='adventurer_guild').length,1,'Decor copies must not duplicate the original interior portal.');
  elements.get('delete-btn').click();assert.equal(api.exportDocument().objects.some(o=>o.instanceId===copiedId||o.state==='attached:'+copiedId),false);
  assertHallGroup(hallId,movedHall.x,movedHall.y,true);
  elements.get('undo-btn').click();assertHallGroup(copiedId,movedHall.x+16,movedHall.y+16,false);
  elements.get('redo-btn').click();assert.equal(api.exportDocument().objects.some(o=>o.state==='attached:'+copiedId),false);
  api.select(hallId);elements.get('delete-btn').click();
  assert.equal(api.exportDocument().objects.some(o=>o.instanceId===hallId||o.instanceId===shadowId),false);
  assert.equal(api.exportDocument().portals.some(p=>p.id===portalId),false);
  elements.get('undo-btn').click();assertHallGroup(hallId,movedHall.x,movedHall.y,true);
  elements.get('redo-btn').click();assert.equal(api.exportDocument().portals.some(p=>p.id===portalId),false);
  elements.get('palette').value='estate_guild_hall_a04';elements.get('add-btn').click();
  const placedId=api.snapshot().selected,placed=api.exportDocument().objects.find(o=>o.instanceId===placedId);
  assertHallGroup(placedId,placed.x,placed.y,false);assert.equal(placed.state,'decor-copy');assert.equal(api.exportDocument().portals.some(p=>p.id===portalId),false);
  elements.get('delete-btn').click();assert.equal(api.exportDocument().objects.some(o=>o.assetId==='estate_hall_ground_shadow_a04'),false);
  tests.push('Hall duplicate/add include one shadow; delete removes attachments; only the original hall owns a door portal');
  api.restore(beforeHallEdits);
  const singleDir=api.exportDocument().objects.find(o=>bundle.assets.find(a=>a.id===o.assetId)?.supportedDirections.length===1);assert.ok(singleDir);
  api.select(singleDir.instanceId);assert.equal(elements.get('rotate-btn').disabled,true);elements.get('rotate-btn').click();
  assert.equal(api.exportDocument().objects.find(o=>o.instanceId===singleDir.instanceId).direction,singleDir.direction);tests.push('Unsupported facing directions remain disabled and cannot rotate the sprite');
  const exported=JSON.parse(JSON.stringify(api.exportDocument()));api.restore(exported);
  assert.deepEqual(JSON.parse(JSON.stringify(api.exportDocument())),exported);tests.push('Actual schema-v2 export/import placement roundtrip');
  env.frame(1100);renders.push(writeRender(env.main,'node-runtime-editor-view.png'));
  assert.equal(storage.size,1);assert.ok(storage.has('dungeon-guild:estate-candidate:20261204:story-v1'));tests.push('Only isolated candidate save key is written');
  const report={passed:true,testCount:tests.length,tests,renders,clearCases:clearedCases,connectivity:connected.report.routes.map(({points,...route})=>route),inputHashes:{bundleSha256:crypto.createHash('sha256').update(fs.readFileSync(bundlePath)).digest('hex'),runtimeSha256:crypto.createHash('sha256').update(script).digest('hex')},objectCount:bundle.document.objects.length,spawn:bundle.document.spawn,source:'Executed delivered runtime.js with @napi-rs/canvas Skia; real Image decoding/canvas. DOM controls/events/storage hosted locally.',graphicsMocked:false,browserVisualVerified:false,productionIntegrationVerified:false};
  fs.writeFileSync(path.join(qa,'node-runtime-test-report.json'),JSON.stringify(report,null,2));
  console.log(JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1;});
