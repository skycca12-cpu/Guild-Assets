// Executes delivered runtime.js with REAL Skia Canvas and PNG Image decoding.
// Only DOM controls/event scheduling/storage are hosted by this local harness.
// This is independent runtime rendering, not a browser or production-game test.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('node:assert/strict'),crypto=require('crypto');
const {createCanvas,Image}=require(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES+'/@napi-rs/canvas');
const bundlePath=process.argv[2]||path.join(__dirname,'bundle.json');
const bundleBytes=fs.readFileSync(bundlePath);
const bundle=JSON.parse(bundleBytes.toString('utf8'));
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
  const window={MEADOW_BUNDLE:bundle,addEventListener:(event,fn)=>windowEvents.set(event,fn)};
  const errors=[];
  const sandbox={window,document:doc,console:{...console,error:e=>errors.push(String(e))},Image,Map,Set,Blob,URL,Uint8ClampedArray,Math,Date,JSON,Number,Promise,requestAnimationFrame:fn=>frameCallback=fn,setTimeout:()=>0,clearTimeout:()=>{},devicePixelRatio:1,confirm:()=>true,localStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)}};
  vm.runInNewContext(script,sandbox,{filename:'runtime.js'});
  const deadline=Date.now()+15000;
  while(!window.meadowTest.ready()&&Date.now()<deadline&&!errors.length)await new Promise(r=>setTimeout(r,20));
  assert.deepEqual(errors,[]);assert.equal(window.meadowTest.ready(),true,'Source PNGs must decode through real Skia Image.');
  doc.getElementById('start-btn').click();
  const frame=t=>{assert.equal(typeof frameCallback,'function');frameCallback(t);};
  const pointer=(type,x,y)=>{const c=window.meadowTest.snapshot().camera;canvasEvents.get(type)?.({clientX:(x-c.x)*c.zoom,clientY:(y-c.y)*c.zoom,pointerId:1,button:0});};
  const key=(type,k)=>windowEvents.get(type)?.({key:k,repeat:false,ctrlKey:false,metaKey:false,preventDefault:()=>{}});
  return{api:window.meadowTest,elements,doc,main,frame,pointer,key,errors};
}
function writeRender(canvas,name){const raw=canvas.toBuffer('image/png');fs.writeFileSync(path.join(qa,name),raw);return{name,width:canvas.width,height:canvas.height,sha256:crypto.createHash('sha256').update(raw).digest('hex')};}
const asPlain=x=>JSON.parse(JSON.stringify(x));
function configuredWaypoints(){
  const entries=bundle.qa?.waypoints;
  if(Array.isArray(entries))return entries.map((v,i)=>Array.isArray(v)?{id:v[0],x:v[1],y:v[2]}:{id:v.id||v.name||String(i),x:v.x,y:v.y});
  return Object.entries(entries||{}).map(([id,p])=>Array.isArray(p)?{id,x:p[0],y:p[1]}:{id,...p});
}
function connectivity(api){
  const step=8,W=bundle.document.width*bundle.document.tileSize,H=bundle.document.height*bundle.document.tileSize;
  const nx=W/step+1,ny=H/step+1,total=nx*ny,parent=new Int32Array(total);parent.fill(-2);
  const spawn=api.snapshot().player,sx=Math.round(spawn.x/step),sy=Math.round(spawn.y/step),start=sy*nx+sx;
  const targets=configuredWaypoints();assert.ok(targets.length>=5,'Story-map builder must declare at least five meaningful QA waypoints.');
  const goals=new Set(targets.map(({x,y})=>Math.round(y/step)*nx+Math.round(x/step)));
  for(const {id,x,y}of targets)assert.equal(api.collision(x,y).blocked,false,`Story destination ${id} is blocked: ${JSON.stringify(api.collision(x,y))}`);
  assert.equal(api.collision(sx*step,sy*step).blocked,false,'Spawn grid center must be walkable.');
  const queue=[start];parent[start]=-1;let calls=1;
  for(let head=0;head<queue.length;head++){
    const cell=queue[head];goals.delete(cell);const x=cell%nx,y=Math.floor(cell/nx);
    for(const [dx,dy]of [[1,0],[-1,0],[0,1],[0,-1]]){
      const xx=x+dx,yy=y+dy;if(xx<1||yy<1||xx>=nx-1||yy>=ny-1)continue;
      const next=yy*nx+xx;if(parent[next]!==-2)continue;calls++;
      const result=api.collision(xx*step,yy*step,{x:x*step,y:y*step});
      if(result.blocked){if(result.reason!=='elevation')parent[next]=-3;continue;}
      parent[next]=cell;queue.push(next);
    }
  }
  const unreachable=targets.filter(({x,y})=>parent[Math.round(y/step)*nx+Math.round(x/step)]< -1);
  assert.equal(goals.size,0,`Unreachable story destinations: ${JSON.stringify(unreachable)}`);
  const routes=targets.map(({id,x,y})=>{
    const points=[];let i=Math.round(y/step)*nx+Math.round(x/step);
    while(i!==-1){points.push([i%nx*step,Math.floor(i/nx)*step]);i=parent[i];assert.ok(i>=-1,'Invalid route chain');}points.reverse();
    return{id,target:[x,y],end:points.at(-1),steps:points.length-1,lengthPx:(points.length-1)*step,points};
  });
  const report={passed:true,method:'8px four-neighbor BFS calling delivered runtime meadowTest.collision with the previous position for every candidate edge; no asset removal before test',collisionQueries:calls,discoveredWalkableNodes:queue.length,routes};
  fs.writeFileSync(path.join(qa,'connectivity-report.json'),JSON.stringify(report,null,2));
  return{report,reachable:(x,y)=>parent[Math.round(y/step)*nx+Math.round(x/step)]>=-1};
}
function probeInteraction(env,id,connected){
  const {api}=env,o=api.exportDocument().objects.find(o=>o.instanceId===id),a=bundle.assets.find(a=>a.id===o?.assetId);
  if(!o||!a)return null;
  const anchor=a.anchorsByDirection?.[o.direction]?.interact||a.anchorsByDirection?.[o.direction]?.door||{x:0,y:0};
  for(let r=12;r<=36;r+=4)for(let angle=0;angle<Math.PI*2;angle+=Math.PI/12){
    const x=o.x+anchor.x+Math.cos(angle)*r,y=o.y+anchor.y+Math.sin(angle)*r;
    if(!connected.reachable(x,y)||api.warp(x,y).blocked)continue;
    if(api.nearby()?.instanceId!==id)continue;
    return {x,y,o,a};
  }
  return null;
}
(async()=>{
  let env=await boot();let{api,elements}=env;const tests=[],renders=[],interactionCases=[];
  assert.equal(api.validate().length,0);tests.push('Candidate schema-v2 sunlit_meadow document validated by the delivered runtime');
  env.frame(100);renders.push(writeRender(env.main,'node-runtime-first-view.png'));
  const rawFull=Buffer.from(api.frame().split(',')[1],'base64');fs.writeFileSync(path.join(qa,'node-runtime-full-map.png'),rawFull);
  renders.push({name:'node-runtime-full-map.png',width:1440,height:1008,sha256:crypto.createHash('sha256').update(rawFull).digest('hex')});
  const pixels=env.main.getContext('2d').getImageData(0,0,env.main.width,env.main.height).data,colors=new Set();
  for(let i=0;i<pixels.length;i+=4*137)colors.add(`${pixels[i]},${pixels[i+1]},${pixels[i+2]},${pixels[i+3]}`);
  assert.ok(colors.size>30,'Source PNG rendering must contain a nontrivial pixel palette.');
  tests.push(`Real PNG decoding and delivered drawWorld rendering (${api.snapshot().imageCount} images, ${colors.size} sampled colors)`);
  const connected=connectivity(api);tests.push(`Actual collision BFS reaches all ${connected.report.routes.length} declared story destinations from spawn`);
  const start={...api.snapshot().player};
  const direction=[['ArrowRight',1,0],['ArrowDown',0,1],['ArrowLeft',-1,0],['ArrowUp',0,-1]].find(([,dx,dy])=>!api.canStep(start.x,start.y,start.x+dx*24,start.y+dy*24).blocked);
  assert.ok(direction,'Spawn must have a clear walking direction.');
  env.key('keydown',direction[0]);for(let t=116;t<=400;t+=16)env.frame(t);env.key('keyup',direction[0]);
  assert.ok(Math.hypot(api.snapshot().player.x-start.x,api.snapshot().player.y-start.y)>5);tests.push('Actual keydown/frame/keyup events move the original player sprite from spawn');
  const transitionCases=[];
  for(const t of bundle.document.transitions){
    const [dx,dy]={N:[0,-1],E:[1,0],S:[0,1],W:[-1,0]}[t.direction],s=bundle.document.tileSize;
    const low={x:(t.cellX+.5)*s,y:(t.cellY+.5)*s},high={x:low.x+dx*s,y:low.y+dy*s};
    assert.equal(api.terrainAt(low.x,low.y).z,t.from);assert.equal(api.terrainAt(high.x,high.y).z,t.to);
    assert.equal(api.canStep(low.x,low.y,high.x,high.y).blocked,false,`Stair edge blocked: ${JSON.stringify(t)}`);
    assert.equal(api.canStep(high.x,high.y,low.x,low.y).blocked,false,`Return stair edge blocked: ${JSON.stringify(t)}`);
    assert.equal(api.warp(low.x,low.y).blocked,false);api.move(dx,dy,.22);assert.equal(api.snapshot().player.z,t.to);
    assert.equal(api.warp(high.x,high.y).blocked,false);api.move(-dx,-dy,.22);assert.equal(api.snapshot().player.z,t.from);
    transitionCases.push({id:t.id,low,high,from:t.from,to:t.to,direction:t.direction});
  }
  assert.ok(transitionCases.length>=2,'Both hills need real connected transitions.');
  tests.push(`Actual movement climbs and descends all ${transitionCases.length} authored stair edges`);
  const forbiddenEdges=[];
  for(let cy=1;cy<bundle.document.height-1&&forbiddenEdges.length<6;cy++)for(let cx=1;cx<bundle.document.width-1&&forbiddenEdges.length<6;cx++){
    const a={x:cx*16+8,y:cy*16+8};
    for(const [dx,dy]of [[1,0],[0,1]]){
      const b={x:a.x+dx*16,y:a.y+dy*16};if(api.terrainAt(a.x,a.y).z===api.terrainAt(b.x,b.y).z)continue;
      if(api.collision(a.x,a.y).blocked||api.collision(b.x,b.y).blocked)continue;
      const hit=api.canStep(a.x,a.y,b.x,b.y);if(hit.reason==='elevation')forbiddenEdges.push({a,b});
    }
  }
  assert.ok(forbiddenEdges.length>=2,'Unconnected cliff boundaries must remain impassable.');
  tests.push('Unconnected cliff boundaries reject walking; elevation change is limited to exact stair edges');
  const wi=bundle.document.water.findIndex((w,i)=>w!=='none'&&!['wood_bridge','stone_bridge'].includes(bundle.document.path[i]));assert.ok(wi>=0);
  const water={x:(wi%90+.5)*16,y:(Math.floor(wi/90)+.5)*16};assert.equal(api.collision(water.x,water.y).reason,'water');
  tests.push('Lake water blocks the player footprint');
  const kinds=new Set(Object.values(bundle.interactions||{}).map(i=>i.kind));
  assert.ok(kinds.has('forage'),'Meadow needs an explicit berry interaction.');assert.equal(kinds.has('clear'),false,'No meadow tree-felling or land-clearing actions.');
  for(const kind of kinds){
    let selected;
    for(const [id,i]of Object.entries(bundle.interactions)){
      if(i.kind!==kind)continue;
      const p=probeInteraction(env,id,connected);if(!p)continue;
      const before=api.snapshot();env.key('keydown','e');env.key('keyup','e');const after=api.snapshot();
      assert.equal(after.lastInteraction?.instanceId,id);assert.equal(after.lastInteraction?.kind,kind);
      if(kind==='forage'){
        assert.ok(after.foraged.includes(id));assert.equal(after.resources.berry,before.resources.berry+(i.amount||1));
        assert.equal(after.document.objects.length,before.document.objects.length,'Foraging must not remove the whole berry bush.');
        env.key('keydown','e');env.key('keyup','e');assert.equal(api.snapshot().resources.berry,after.resources.berry);
        assert.equal(api.snapshot().lastInteraction.kind,'forage-depleted');
      }else assert.deepEqual(asPlain(after.resources),asPlain(before.resources),'Inspection may not invent economic rewards.');
      selected={kind,instanceId:id,position:[p.x,p.y]};break;
    }
    assert.ok(selected,`An actual reachable ${kind} interaction must respond to E.`);interactionCases.push(selected);
  }
  tests.push(`Actual E events exercise ${[...kinds].join(', ')}; berries pay once into an isolated candidate count, with the shrub retained`);
  assert.equal(api.save(),true);const saved=api.snapshot();env=await boot();({api,elements}=env);
  assert.deepEqual(asPlain(api.snapshot().foraged),asPlain(saved.foraged));assert.deepEqual(asPlain(api.snapshot().resources),asPlain(saved.resources));
  tests.push('Save and fresh runtime reload preserve berry records and candidate counts');
  if(bundle.roaming?.length){
    const before=Object.fromEntries(bundle.roaming.map(r=>{const o=api.exportDocument().objects.find(o=>o.instanceId===r.instanceId);return[r.instanceId,{x:o.x,y:o.y}];}));
    for(let t=0;t<=12000;t+=40){
      env.frame(500+t);
      for(const [id,p]of Object.entries(api.roaming())){
        const o=api.exportDocument().objects.find(o=>o.instanceId===id),area=o.roamArea;
        assert.ok(p.x>=area.x&&p.x<=area.x+(area.w??area.width)&&p.y>=area.y&&p.y<=area.y+(area.h??area.height),'Roaming object left its area.');
        assert.equal(p.z,o.z||0);assert.ok(bundle.assets.find(a=>a.id===o.assetId).supportedDirections.includes(p.direction));
      }
    }
    assert.ok(Object.entries(api.roaming()).some(([id,p])=>Math.hypot(p.x-before[id].x,p.y-before[id].y)>2),'At least one configured local roamer must walk.');
    tests.push('Local NPC/animal wandering remains inside authored areas and uses only original source directions');
  }
  elements.get('edit-btn').click();elements.get('overview-btn').click();env.frame(13000);
  let pick;
  for(const o of api.exportDocument().objects){
    if(o.roamArea||o.state?.startsWith('attached:')||o.x<100||o.x>1340||o.y<100||o.y>920)continue;
    const a=bundle.assets.find(a=>a.id===o.assetId);if(!a||a.category==='architecture')continue;
    const b={x:o.x-a.pivot.x,y:o.y-a.pivot.y,w:a.logicalSize.w,h:a.logicalSize.h};
    for(let y=b.y+2;y<b.y+b.h&&!pick;y+=3)for(let x=b.x+2;x<b.x+b.w;x+=3)if(api.pick(x,y)===o.instanceId){pick={o,x,y};break;}
    if(pick)break;
  }
  assert.ok(pick,'Actual decoded-alpha picking must find a source sprite pixel.');env.doc.getElementById('snap').checked=false;
  env.pointer('pointerdown',pick.x,pick.y);env.pointer('pointermove',pick.x+16,pick.y);env.pointer('pointerup',pick.x+16,pick.y);
  assert.equal(api.exportDocument().objects.find(o=>o.instanceId===pick.o.instanceId).x,pick.o.x+16);
  elements.get('undo-btn').click();assert.equal(api.exportDocument().objects.find(o=>o.instanceId===pick.o.instanceId).x,pick.o.x);
  elements.get('redo-btn').click();assert.equal(api.exportDocument().objects.find(o=>o.instanceId===pick.o.instanceId).x,pick.o.x+16);
  tests.push('Actual alpha picking, pointer dragging, undo, and redo move an independent sprite');
  const fixed=bundle.document.objects.filter(o=>['terrain-boundary','terrain-connection'].includes(o.state));assert.ok(fixed.length);
  for(const o of fixed){assert.equal(api.select(o.instanceId),false);assert.ok(elements.get('palette').options.every(a=>a.value!==o.assetId));}
  const movedTerrain=asPlain(api.exportDocument());movedTerrain.objects.find(o=>o.instanceId===fixed[0].instanceId).x+=16;
  assert.throws(()=>api.restore(movedTerrain),/지형 연결/);
  const missingTerrain=asPlain(api.exportDocument());missingTerrain.objects=missingTerrain.objects.filter(o=>o.instanceId!==fixed[0].instanceId);
  assert.throws(()=>api.restore(missingTerrain),/지형 연결/);
  tests.push('Cliff and stair sprites stay locked in selection, palette, and JSON import so artwork cannot detach from collision terrain');
  const beforeTrap=asPlain(api.exportDocument());
  const blocker=beforeTrap.objects.find(o=>o.solid!==false&&!o.state?.startsWith('attached:')&&!['terrain-boundary','terrain-connection'].includes(o.state)&&bundle.assets.find(a=>a.id===o.assetId)?.functionType==='tree'&&bundle.assets.find(a=>a.id===o.assetId)?.collisionByDirection?.[o.direction]?.length);
  assert.ok(blocker);const box=bundle.assets.find(a=>a.id===blocker.assetId).collisionByDirection[blocker.direction][0];
  function overlapPlayer(){
    const p=api.snapshot().player;assert.equal(api.select(blocker.instanceId),true);
    elements.get('edit-x').value=p.x-box.offsetX-box.w/2;elements.get('edit-y').value=p.y-box.offsetY-box.h/2;elements.get('position-btn').click();
    assert.equal(api.collision(p.x,p.y).blocked,true,'Test must genuinely place collision over the player.');return p;
  }
  const blockedSave=overlapPlayer();api.save();env=await boot();({api,elements}=env);
  let safe=api.snapshot().player;assert.equal(api.collision(safe.x,safe.y).blocked,false);assert.ok(Math.hypot(safe.x-blockedSave.x,safe.y-blockedSave.y)>2);
  elements.get('edit-btn').click();const blockedExit=overlapPlayer();elements.get('edit-btn').click();safe=api.snapshot().player;
  assert.equal(api.snapshot().edit,false);assert.equal(api.collision(safe.x,safe.y).blocked,false);assert.ok(Math.hypot(safe.x-blockedExit.x,safe.y-blockedExit.y)>2);
  tests.push('Placing a solid prop over the player recovers to a real walkable position on save reload and on leaving placement mode');
  api.restore(beforeTrap);elements.get('edit-btn').click();elements.get('overview-btn').click();env.doc.getElementById('snap').checked=false;env.frame(13200);
  const beforeGroups=asPlain(api.exportDocument()),groupCases=[];
  const parentAssets=[...new Set((bundle.attachmentGroups||[]).map(g=>g.parentAssetId))];
  function assertGroup(id,x,y,original){
    const d=api.exportDocument(),p=d.objects.find(o=>o.instanceId===id);assert.ok(p);assert.equal(p.x,x);assert.equal(p.y,y);
    for(const g of bundle.attachmentGroups.filter(g=>g.parentAssetId===p.assetId)){
      const children=d.objects.filter(o=>o.assetId===g.childAssetId&&o.state==='attached:'+id);assert.equal(children.length,1);
      assert.equal(children[0].x,x+(g.offset?.x||0));assert.equal(children[0].y,y+(g.offset?.y||0));assert.equal(children[0].z,p.z);
      assert.equal(api.select(children[0].instanceId),false);assert.ok(elements.get('palette').options.every(o=>o.value!==g.childAssetId));
    }
    if(original)for(const b of (bundle.portalBindings||[]).filter(b=>b.parentInstanceId===id)){
      const portal=d.portals.find(p=>p.id===b.portalId);assert.ok(portal);assert.equal(portal.x,x+(b.offset?.x||0));assert.equal(portal.y,y+(b.offset?.y||0));
    }
    return p;
  }
  for(const assetId of parentAssets){
    const parent=api.exportDocument().objects.find(o=>o.assetId===assetId);assert.ok(parent);
    assertGroup(parent.instanceId,parent.x,parent.y,true);
    api.select(parent.instanceId);elements.get('edit-x').value=parent.x+16;elements.get('edit-y').value=parent.y+16;elements.get('position-btn').click();
    assertGroup(parent.instanceId,parent.x+16,parent.y+16,true);
    elements.get('undo-btn').click();assertGroup(parent.instanceId,parent.x,parent.y,true);
    elements.get('redo-btn').click();assertGroup(parent.instanceId,parent.x+16,parent.y+16,true);
    const moved=api.exportDocument().objects.find(o=>o.instanceId===parent.instanceId),a=bundle.assets.find(a=>a.id===assetId);let point;
    for(let y=moved.y-a.pivot.y+2;y<moved.y-a.pivot.y+a.logicalSize.h&&!point;y+=3)for(let x=moved.x-a.pivot.x+2;x<moved.x-a.pivot.x+a.logicalSize.w;x+=3)if(api.pick(x,y)===moved.instanceId){point={x,y};break;}
    assert.ok(point);env.pointer('pointerdown',point.x,point.y);env.pointer('pointermove',point.x+8,point.y+8);
    assertGroup(parent.instanceId,moved.x+8,moved.y+8,true);env.pointer('pointerup',point.x+8,point.y+8);
    const final=api.exportDocument().objects.find(o=>o.instanceId===parent.instanceId),portalCount=api.exportDocument().portals.length;
    api.select(parent.instanceId);elements.get('duplicate-btn').click();const copyId=api.snapshot().selected;
    const copy=assertGroup(copyId,final.x+16,final.y+16,false);assert.equal(copy.state,'decor-copy');assert.equal(copy.entryTarget,undefined);
    assert.equal(api.exportDocument().portals.length,portalCount,'A decorative duplicate must not create a region portal.');
    elements.get('delete-btn').click();assert.equal(api.exportDocument().objects.some(o=>o.instanceId===copyId||o.state==='attached:'+copyId),false);
    api.select(parent.instanceId);elements.get('delete-btn').click();assert.equal(api.exportDocument().objects.some(o=>o.instanceId===parent.instanceId||o.state==='attached:'+parent.instanceId),false);
    for(const b of (bundle.portalBindings||[]).filter(b=>b.parentInstanceId===parent.instanceId))assert.equal(api.exportDocument().portals.some(p=>p.id===b.portalId),false);
    elements.get('undo-btn').click();assertGroup(parent.instanceId,final.x,final.y,true);
    groupCases.push({assetId,parentId:parent.instanceId});
  }
  if(groupCases.length)tests.push(`Generic attachment groups: ${groupCases.length} parent types pass coordinate edit, live drag, undo/redo, duplicate and delete; ${(bundle.portalBindings||[]).length} declared portal bindings checked`);
  const groupExport=asPlain(api.exportDocument());api.restore(groupExport);assert.deepEqual(asPlain(api.exportDocument()),groupExport);
  api.save();env=await boot();({api,elements}=env);assert.deepEqual(asPlain(api.exportDocument()),groupExport);
  tests.push('Generic attachments and portal positions survive JSON import and saved fresh-runtime reload');
  api.restore(beforeGroups);elements.get('edit-btn').click();elements.get('overview-btn').click();env.frame(14000);
  const singleDir=api.exportDocument().objects.find(o=>!o.state?.startsWith('attached:')&&!['terrain-boundary','terrain-connection'].includes(o.state)&&bundle.assets.find(a=>a.id===o.assetId)?.supportedDirections.length===1);assert.ok(singleDir);
  assert.equal(api.select(singleDir.instanceId),true);assert.equal(elements.get('rotate-btn').disabled,true);elements.get('rotate-btn').click();
  assert.equal(api.exportDocument().objects.find(o=>o.instanceId===singleDir.instanceId).direction,singleDir.direction);
  tests.push('Unsupported facing directions remain disabled; no false 4-direction rotation');
  const exported=asPlain(api.exportDocument());api.restore(exported);assert.deepEqual(asPlain(api.exportDocument()),exported);
  const wrongRegion=asPlain(exported);wrongRegion.regionId='guild_estate';assert.throws(()=>api.restore(wrongRegion),/sunlit_meadow/);
  const wrongTerrain=asPlain(exported);wrongTerrain.elevation[0]+=1;assert.throws(()=>api.restore(wrongTerrain),/지형/);
  assert.deepEqual(asPlain(api.exportDocument()),exported);tests.push('Schema-v2 placement roundtrip passes; a different region or mismatched terrain is rejected without mutation');
  const badHeight=asPlain(exported);badHeight.objects.find(o=>o.instanceId===singleDir.instanceId).z='not-a-height';assert.throws(()=>api.restore(badHeight),/높이/);
  const noFlip=exported.objects.find(o=>!bundle.assets.find(a=>a.id===o.assetId).allowFlipX);assert.ok(noFlip);
  const badFlip=asPlain(exported);badFlip.objects.find(o=>o.instanceId===noFlip.instanceId).flipX=true;assert.throws(()=>api.restore(badFlip),/반전/);
  assert.deepEqual(asPlain(api.exportDocument()),exported);tests.push('Malformed elevation and source-forbidden flip are rejected before importing the document');
  env.frame(14500);renders.push(writeRender(env.main,'node-runtime-editor-view.png'));
  assert.equal(storage.size,1);assert.ok(storage.has('dungeon-guild:sunlit-meadow-candidate:20261204:story-v1'));
  tests.push('Only the isolated sunlit-meadow candidate save key is written');
  const report={passed:true,testCount:tests.length,tests,renders,interactionCases,transitionCases,forbiddenEdges,attachmentGroups:groupCases,connectivity:connected.report.routes.map(({points,...route})=>route),inputHashes:{bundleSha256:crypto.createHash('sha256').update(bundleBytes).digest('hex'),runtimeSha256:crypto.createHash('sha256').update(script).digest('hex')},objectCount:bundle.document.objects.length,spawn:bundle.document.spawn,source:'Executed delivered runtime.js with @napi-rs/canvas Skia; real Image decoding/canvas. DOM controls/events/storage hosted locally.',graphicsMocked:false,browserVisualVerified:false,productionIntegrationVerified:false};
  fs.writeFileSync(path.join(qa,'node-runtime-test-report.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1;});
