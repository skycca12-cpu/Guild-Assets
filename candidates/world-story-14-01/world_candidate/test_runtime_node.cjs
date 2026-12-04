// Actual delivered JS, actual source quest engine, real Skia PNG/Canvas.
// Minimal DOM/event/storage host only. This is not a browser or production game test.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('node:assert/strict'),crypto=require('crypto');
const {createCanvas,Image}=require(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES+'/@napi-rs/canvas');
const scripts=['source-quest-engine.js','quest-bridge.js','runtime.js'].map(f=>({name:f,text:fs.readFileSync(path.join(__dirname,f),'utf8')}));
const templateText=fs.readFileSync(path.join(__dirname,'index.template.html'),'utf8'),testText=fs.readFileSync(__filename,'utf8');
const sha=x=>crypto.createHash('sha256').update(x).digest('hex'),plain=x=>JSON.parse(JSON.stringify(x));
class QuotaStorage extends Map{
 set(key,value){const bytes=2*([...this].filter(([k])=>k!==key).reduce((n,[k,v])=>n+k.length+v.length,0)+key.length+value.length);if(bytes>5*1024*1024){const e=new Error('5 MiB UTF-16 localStorage quota exceeded');e.name='QuotaExceededError';throw e;}return super.set(key,value);}
 bytes(){return 2*[...this].reduce((n,[k,v])=>n+k.length+v.length,0);}
}
class Element{
 constructor(id,registry,tag='DIV'){
  this.disabled=false;
  this._id='';Object.defineProperty(this,'id',{get:()=>this._id,set:v=>{this._id=String(v);registry.set(this._id,this);}});this.id=id;this.tagName=tag.toUpperCase();this.style={};this.options=[];this.children=[];this._text='';this.checked=id==='snap';this.selectedIndex=0;this.files=[];this.classSet=new Set(['journal','npc-dialog','world-map'].includes(id)?['hidden']:[]);
  this.classList={add:(...xs)=>xs.forEach(x=>this.classSet.add(x)),remove:(...xs)=>xs.forEach(x=>this.classSet.delete(x)),contains:x=>this.classSet.has(x),toggle:(x,on)=>{if(on??!this.classSet.has(x))this.classSet.add(x);else this.classSet.delete(x);}};
 }
 get value(){return this._value??this.options[this.selectedIndex]?.value??'';}set value(v){this._value=String(v);}
 get textContent(){return this._text;}set textContent(v){this._text=String(v);this.children=[];this.options=[];}
 append(v){this.children.push(v);this.options.push(v);}focus(){}click(){if(!this.disabled)this.onclick?.({});}
}
async function boot(bundle,storage=new QuotaStorage()){
 const elements=new Map(),canvasEvents=new Map(),windowEvents=new Map(),errors=[];let frameCallback;
 const main=createCanvas(1440,842);Object.assign(main,{clientWidth:1440,clientHeight:842,tagName:'CANVAS',getBoundingClientRect:()=>({left:0,top:0,width:1440,height:842}),focus:()=>{},setPointerCapture:()=>{},addEventListener:(e,fn)=>canvasEvents.set(e,fn)});elements.set('game',main);
 const document={getElementById:id=>{if(!elements.has(id))elements.set(id,new Element(id,elements));return elements.get(id);},createElement:tag=>tag==='canvas'?createCanvas(1,1):new Element('',elements,tag),querySelectorAll:()=>[],activeElement:main};
 const window={WORLD_BUNDLE:bundle,addEventListener:(e,fn)=>windowEvents.set(e,fn)};
 const testMath=Object.create(Math);let randomSeed=123456789;testMath.random=()=>{randomSeed=(1664525*randomSeed+1013904223)>>>0;return randomSeed/4294967296;};
 const context={window,document,Image,console:{...console,error:e=>errors.push(String(e))},Map,Set,Math:testMath,Date,JSON,Number,Promise,Blob,URL,Uint8ClampedArray,requestAnimationFrame:fn=>frameCallback=fn,setTimeout:()=>0,clearTimeout:()=>{},devicePixelRatio:1,confirm:()=>true,localStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)}};
 for(const s of scripts)vm.runInNewContext(s.text,context,{filename:s.name});
 const deadline=Date.now()+30000;while(!window.worldTest.ready()&&!errors.length&&Date.now()<deadline)await new Promise(r=>setTimeout(r,20));
 assert.deepEqual(errors,[]);assert.equal(window.worldTest.ready(),true,'Every embedded original PNG must decode.');document.getElementById('start-btn').click();
 const frame=t=>{assert.equal(typeof frameCallback,'function');frameCallback(t);};
 const key=(type,k)=>windowEvents.get(type)?.({key:k,repeat:false,ctrlKey:false,metaKey:false,preventDefault:()=>{}});
 const pointer=(type,x,y)=>{const c=window.worldTest.snapshot().camera;canvasEvents.get(type)?.({clientX:(x-c.x)*c.zoom,clientY:(y-c.y)*c.zoom,pointerId:1,button:0});};
 return{api:window.worldTest,main,elements,document,frame,key,pointer,storage,errors,bundle};
}
function findInteractionPoint(env,id){
 const {api}=env,d=api.exportDocument(),o=d.objects.find(o=>o.instanceId===id);if(!o)return null;
 const region=env.bundle.regions[api.snapshot().regionId],a=region.assets.find(a=>a.id===o.assetId),anchor=a.anchorsByDirection?.[o.direction]?.interact||a.anchorsByDirection?.[o.direction]?.door||{x:0,y:0};
 const before=api.snapshot().player,candidates=[];
 for(let y=Math.floor((o.y+anchor.y-36)/8)*8;y<=o.y+anchor.y+36;y+=8)for(let x=Math.floor((o.x+anchor.x-36)/8)*8;x<=o.x+anchor.x+36;x+=8){const dist=Math.hypot(x-o.x-anchor.x,y-o.y-anchor.y);if(dist<36)candidates.push({x,y,dist});}
 candidates.sort((a,b)=>a.dist-b.dist);
 try{for(const {x,y}of candidates){if(api.warp(x,y).blocked)continue;if(api.nearby()?.instanceId===id)return{x,y};}return null;}finally{api.warp(before.x,before.y);}
}
function pressE(env){env.key('keydown','e');env.key('keyup','e');return env.api.snapshot().lastInteraction;}
function close(env){env.key('keydown','Escape');env.key('keyup','Escape');}
function interactAt(env,id){close(env);const p=findInteractionPoint(env,id);assert.ok(p,`No reachable E point for ${env.api.snapshot().regionId}/${id}`);assert.equal(env.api.warp(p.x,p.y).blocked,false);return pressE(env);}
function render(env,dir,name,full=false){const raw=full?Buffer.from(env.api.frame().split(',')[1],'base64'):env.main.toBuffer('image/png');fs.writeFileSync(path.join(dir,name),raw);return {file:name,sha256:sha(raw)};}
function configuredWaypoints(region){const w=region.qa?.waypoints||[];return Array.isArray(w)?w.map((p,i)=>Array.isArray(p)?{id:p[0],x:p[1],y:p[2]}:{id:p.id||p.name||String(i),...p}):Object.entries(w).map(([id,p])=>Array.isArray(p)?{id,x:p[0],y:p[1]}:{id,...p});}
function connectivity(env,targets=[]){
 const api=env.api,d=api.exportDocument(),step=8,nx=d.width*d.tileSize/step+1,ny=d.height*d.tileSize/step+1,parent=new Int32Array(nx*ny);parent.fill(-2);
 const spawn=api.snapshot().player;
 const nearGrid=p=>{const candidates=[];for(let y=Math.floor(p.y/step)-2;y<=Math.ceil(p.y/step)+2;y++)for(let x=Math.floor(p.x/step)-2;x<=Math.ceil(p.x/step)+2;x++)if(x>0&&y>0&&x<nx-1&&y<ny-1&&!api.canStep(p.x,p.y,x*step,y*step).blocked)candidates.push({x,y,d:Math.hypot(x*step-p.x,y*step-p.y)});return candidates.sort((a,b)=>a.d-b.d);};
 const startPoint=nearGrid(spawn)[0];assert.ok(startPoint,'No nearby 8px node joins the exact spawn with actual substep collision.');
 const start=startPoint.y*nx+startPoint.x,queue=[start];parent[start]=-1;let calls=0;
 const targetNodes=targets.map(p=>api.collision(p.x,p.y).blocked?[]:nearGrid(p).map(c=>c.y*nx+c.x));
 const goalIndex=new Map();targetNodes.forEach((nodes,i)=>nodes.forEach(n=>{if(!goalIndex.has(n))goalIndex.set(n,[]);goalIndex.get(n).push(i);}));
 const found=new Map();
 for(let head=0;head<queue.length&&found.size<targets.length;head++){const current=queue[head];for(const i of goalIndex.get(current)||[])if(!found.has(i))found.set(i,current);const x=current%nx,y=Math.floor(current/nx);for(const[dx,dy]of[[1,0],[-1,0],[0,1],[0,-1]]){const xx=x+dx,yy=y+dy;if(xx<1||yy<1||xx>=nx-1||yy>=ny-1)continue;const next=yy*nx+xx;if(parent[next]!==-2)continue;calls++;const result=api.canStep(x*step,y*step,xx*step,yy*step);if(result.blocked){if(api.collision(xx*step,yy*step).blocked)parent[next]=-3;continue;}parent[next]=current;queue.push(next);}}
 const unreachable=targets.filter((_,i)=>!found.has(i));
 const routes=targets.flatMap((p,i)=>{if(!found.has(i))return[];const points=[{x:p.x,y:p.y}];let cur=found.get(i);while(cur!==-1){points.push({x:cur%nx*step,y:Math.floor(cur/nx)*step});cur=parent[cur];assert.ok(cur>=-1);}points.push({x:spawn.x,y:spawn.y});return[{id:p.id,points:points.reverse()}];});
 return{passed:!unreachable.length,unreachable,routes,calls,discoveredNodes:queue.length};
}
function compactPath(points){const out=[];for(const p of points){const n=out.length;if(n&&Math.hypot(p.x-out[n-1].x,p.y-out[n-1].y)<.001)continue;if(n>=2){const a=out[n-2],b=out[n-1];if((b.x-a.x)*(p.y-b.y)===(b.y-a.y)*(p.x-b.x)){out[n-1]=p;continue;}}out.push(p);}return out;}
function walkSegment(env,p,options={}){
 const before=env.api.snapshot(),from=before.player,dx=p.x-from.x,dy=p.y-from.y;if(Math.hypot(dx,dy)<.02)return true;
 const blocked=env.api.canStep(from.x,from.y,p.x,p.y);assert.equal(blocked.blocked,false,`Movement segment blocked in ${before.regionId}: ${JSON.stringify({from,to:p,blocked})}`);
 const xKey=dx>0?'d':'a',yKey=dy>0?'s':'w';
 if(Math.abs(dx)>.001&&Math.abs(dy)>.001){const diagonal=Math.min(Math.abs(dx),Math.abs(dy));env.key('keydown',xKey);env.key('keydown',yKey);env.api.advance(diagonal*Math.SQRT2/82);env.key('keyup',xKey);env.key('keyup',yKey);}
 let now=env.api.snapshot();if((now.story.guardianDetections||0)>(before.story.guardianDetections||0)){if(options.allowDetection)return false;assert.fail('Unexpected guardian detection during real keyboard movement.');}
 for(const [axis,target,key]of [['x',p.x,xKey],['y',p.y,yKey]]){const d=target-now.player[axis];if(Math.abs(d)>.02){env.key('keydown',key);env.api.advance(Math.abs(d)/82);env.key('keyup',key);now=env.api.snapshot();if((now.story.guardianDetections||0)>(before.story.guardianDetections||0)){if(options.allowDetection)return false;assert.fail('Unexpected guardian detection during real keyboard movement.');}}}
 assert.ok(Math.hypot(now.player.x-p.x,now.player.y-p.y)<.1,`Keyboard movement stopped in ${now.regionId}: ${JSON.stringify({from,to:p,actual:now.player})}`);return true;
}
function walkTo(env,p,options={}){close(env);const before=env.api.snapshot().player;if(Math.hypot(before.x-p.x,before.y-p.y)<.02)return true;const nav=connectivity(env,[{id:'walk-target',...p}]);assert.ok(nav.passed,`No real collision route to ${env.api.snapshot().regionId}/${JSON.stringify(p)}`);for(const segment of compactPath(nav.routes[0].points).slice(1))if(!walkSegment(env,segment,options))return false;return true;}
function interactWalk(env,id,options={}){const p=findInteractionPoint(env,id);assert.ok(p,`No interaction point for ${env.api.snapshot().regionId}/${id}`);if(!walkTo(env,p,options))return null;return pressE(env);}
function portalPoint(env,id){
 const api=env.api,p=api.exportDocument().portals.find(p=>p.id===id);assert.ok(p,`Unknown portal ${id}`);const before=api.snapshot().player,candidates=[];
 for(let y=Math.floor((p.y-p.radiusPx)/8)*8;y<=p.y+p.radiusPx;y+=8)for(let x=Math.floor((p.x-p.radiusPx)/8)*8;x<=p.x+p.radiusPx;x+=8)if(Math.hypot(x-p.x,y-p.y)<p.radiusPx)candidates.push({x,y,dist:Math.hypot(x-p.x,y-p.y)});
 candidates.sort((a,b)=>a.dist-b.dist);try{for(const point of candidates){if(!api.warp(point.x,point.y).blocked&&api.portal()?.id===id)return point;}return null;}finally{api.warp(before.x,before.y);}
}
function travel(env,id,options={}){const before=env.api.snapshot().regionId,p=env.api.exportDocument().portals.find(p=>p.id===id),point=portalPoint(env,id);assert.ok(point,`No walkable portal point for ${id}`);walkTo(env,point,options);const result=pressE(env);assert.equal(env.api.snapshot().regionId,p.targetRegionId,`E did not enter ${id}: ${JSON.stringify(result)}`);env.travelLog??=[];env.travelLog.push({from:before,portalId:id,to:p.targetRegionId,arrival:env.api.snapshot().player});return result;}
function click(env,id){const button=env.elements.get(id);assert.ok(button,`Missing actual UI button ${id}`);assert.equal(button.disabled,false);button.click();}
async function storyTests(env,bundle,qa,tests,renders){
 const ids={opening:'q_g02_guild_cleanup_opening',karen:'q_g03_rescue_beastkin',elena:'q_g03_rescue_lost_child',lilith:'q_g03_lilith_broken_altar',lich:'q_g03_recruit_lich'},quest=id=>env.api.snapshot().questState.state.quests[id],inv=()=>env.api.snapshot().questState.inventory,eco=()=>env.api.snapshot().questState.economy;
 const start=plain(env.api.exportWorld());assert.equal(quest(ids.opening).status,'active');assert.equal(env.api.quests().find(q=>q.spec.id===ids.lich).status,'locked');assert.deepEqual(plain(inv()),{});assert.deepEqual(plain(eco()),{gold:0,exp:0});
 // A read-only diagnostic setup checks an actual shop button before earned gold.
 // Restore the untouched new-game snapshot before beginning the walking story.
 env.api.enterRegionForInspection('oakvalley_village');interactAt(env,'village_tool_seller');click(env,'shop-buy-tool_axe');assert.deepEqual(plain(inv()),{});assert.equal(eco().gold,0);env.api.restore(start);
 tests.push('Official initial G02 is active; later quests are locked; 0G and empty inventory block an actual 15G shop purchase');
 travel(env,'estate_hall_door');interactWalk(env,'guild_hall_first_adventurer');assert.equal(quest(ids.opening).objectiveCounts.obj_first_adventurer||0,0);close(env);
 for(const id of ['spot_wood_scrap_1','spot_wood_scrap_2']){const result=interactWalk(env,id);assert.equal(result.ok,true);assert.ok(env.api.snapshot().removed.includes(id));}
 interactWalk(env,'guild_hall_first_adventurer');assert.equal(quest(ids.opening).status,'completed');assert.deepEqual(plain(eco()),{gold:50,exp:30});close(env);
 interactWalk(env,'guild_hall_first_adventurer');assert.equal(eco().gold,50);close(env);
 interactWalk(env,'hall_belpina');for(const id of [ids.karen,ids.elena,ids.lilith]){click(env,'quest-accept-'+id);assert.equal(quest(id).status,'active');}close(env);
 tests.push('Real indoor debris twice plus guarded first-adventurer conversation complete G02 exactly once; Belpina accepts only newly available original quests');
 console.log(JSON.stringify({storyCheckpoint:'G02 complete and 3 original quests accepted',economy:eco()}));renders.push(render(env,qa,'story-guild-opening.png',true));
 travel(env,'hall_exit');travel(env,'estate_to_village');interactWalk(env,'village_tool_seller');click(env,'shop-buy-tool_axe');assert.equal(inv().tool_axe,1);assert.equal(eco().gold,35);close(env);
 interactWalk(env,'village_notice');assert.equal(env.api.storyFlag('villagerCluesHeard'),true);travel(env,'village_to_meadow');assert.equal(quest(ids.karen).objectiveCounts.obj_visit_meadow_beastkin,1);assert.equal(quest(ids.elena).objectiveCounts.obj_visit_meadow_child,1);
 tests.push('Actual tool-shop UI spends the source provisional 15G and gives one axe; E portals emit actual meadow visit events');
 interactWalk(env,'world_sun_clover_0');const clover=inv().sun_clover;assert.ok(clover>0);pressE(env);assert.equal(inv().sun_clover,clover,'Repeated E before source regrowth cannot duplicate resources');
 interactWalk(env,'world_meadow_herb_0');assert.ok(inv().ing_herb_leaf>0);assert.equal(quest(ids.elena).status,'ready_to_claim');
 interactWalk(env,'meadow_karen');click(env,'quest-deliver-'+ids.karen);assert.equal(inv().sun_clover,clover-1);assert.equal(quest(ids.karen).status,'ready_to_claim');const rewardButton=env.elements.get('quest-claim-'+ids.karen);click(env,'quest-claim-'+ids.karen);assert.equal(quest(ids.karen).status,'completed');const afterKaren=plain(eco());rewardButton.click();assert.deepEqual(plain(eco()),afterKaren);close(env);
 interactWalk(env,'meadow_elena');click(env,'quest-claim-'+ids.elena);assert.equal(quest(ids.elena).status,'completed');click(env,'quest-accept-'+ids.lich);assert.equal(quest(ids.lich).status,'active');close(env);
 tests.push('Physical meadow resources progress original targets; delivery consumes clover; Karen and Elena rewards cannot repeat; Elena prerequisite unlocks Mordred request');
 let casts=0;while(!(inv().fish_meadow_carp>0)&&casts<12){const fishBefore=Object.values(inv()).reduce((a,b)=>a+b,0);const result=interactWalk(env,'meadow_fishing_bank');assert.equal(result.kind,'fishing-cast');assert.equal(Object.values(inv()).reduce((a,b)=>a+b,0),fishBefore);env.api.advance(.25);assert.ok(env.api.snapshot().casting);env.api.advance(.31);assert.equal(env.api.snapshot().casting,null);assert.equal(env.api.snapshot().lastInteraction.kind,'fishing-catch');casts++;}
 assert.ok(inv().fish_meadow_carp>0,'Actual source weighted fishing must produce a deliverable carp in this seeded run');tests.push(`Real 0.55-second fishing uses source spring/day weighted fish table; carp caught after ${casts} casts`);
 console.log(JSON.stringify({storyCheckpoint:'Karen and Elena complete; carp caught',economy:eco(),inventory:inv()}));renders.push(render(env,qa,'story-meadow-quests.png',true));
 const gate=portalPoint(env,'meadow_to_outer');walkTo(env,gate);const blocked=pressE(env);assert.equal(env.api.snapshot().regionId,'sunlit_meadow');assert.equal(blocked.reason,'story_gate');
 const vine='world_meadow_vine_0';for(let n=1;n<=3;n++){const r=interactWalk(env,vine);assert.equal(r.kind,'vine');assert.equal(r.hits,n);assert.equal(env.api.storyFlag('vinesClearedFlag'),n===3);}assert.equal(env.api.storyFlag('outerForestGraphicsApproved'),false);
 travel(env,'meadow_to_outer');interactWalk(env,'outer_old_wall');assert.equal(env.api.storyFlag('outerRuinsObserved'),true);travel(env,'outer_to_deep');interactWalk(env,'deep_seal_record');assert.equal(env.api.storyFlag('deepForestClue'),true);travel(env,'deep_to_altar');
 tests.push('Clue plus owned axe and three distinct strikes open only the candidate vine gate; graphics approval remains false; real forest exploration obtains the seal clue');
 console.log(JSON.stringify({storyCheckpoint:'Deep forest clue and actual altar portal entry',player:env.api.snapshot().player,attempt:env.api.snapshot().guardianAttempt}));
 fs.writeFileSync(path.join(qa,'story-altar-checkpoint.json'),JSON.stringify(env.api.exportWorld()));
 await altarAndReturnTests(env,bundle,qa,tests,renders,ids);
}
async function altarAndReturnTests(env,bundle,qa,tests,renders,ids){
 const quest=id=>env.api.snapshot().questState.state.quests[id],inv=()=>env.api.snapshot().questState.inventory,eco=()=>env.api.snapshot().questState.economy;
 const arrival=plain(env.api.exportWorld());
 assert.equal(env.api.select('altar_guardian_west'),false);
 const removedGuardian=env.api.exportDocument();removedGuardian.objects=removedGuardian.objects.filter(o=>o.instanceId!=='altar_guardian_west');assert.throws(()=>env.api.restore(removedGuardian),/수호상/);
 const skipApproach=interactAt(env,'altar_seal');assert.equal(skipApproach.kind,'seal-blocked');assert.equal(skipApproach.reason,'no_actual_approach');assert.equal(quest(ids.lilith).objectiveCounts.obj_altar_clue||0,0);env.api.restore(arrival);
 interactAt(env,'altar_lilith');assert.equal(env.api.snapshot().lastInteraction.kind,'interaction-blocked');env.api.restore(arrival);
 walkTo(env,{x:496,y:528});walkTo(env,{x:672,y:456});const unseen=walkTo(env,{x:760,y:480},{allowDetection:true});assert.equal(unseen,false);assert.equal(env.api.snapshot().story.guardianDetections,1);assert.deepEqual(plain(env.api.snapshot().player).x,720);assert.equal(env.api.snapshot().player.z,0);assert.equal(quest(ids.lilith).objectiveCounts.obj_altar_clue||0,0);
 for(const p of [{x:496,y:528},{x:480,y:224},{x:672,y:224},{x:672,y:296},{x:688,y:296}])walkTo(env,p);
 assert.equal(env.api.observingGuardian(),null);assert.equal(env.api.nearby().instanceId,'altar_seal');const opened=pressE(env);assert.equal(opened.kind,'seal-disarmed');assert.equal(env.api.snapshot().story.guardianDetections,1);assert.equal(quest(ids.lilith).objectiveCounts.obj_altar_clue,1);assert.equal(opened.proof.guardianIds.length,2);assert.ok(Object.values(opened.proof.guardianPatrolPx).every(n=>n>2));assert.ok(opened.proof.walkedPx>180);
 tests.push('Both actual source-statue guardians patrol; detection returns to the entrance; real keyboard evasion plus physical seal interaction advances G19 only after a successful attempt');
 tests.push('Missing guardians, editor deletion, direct seal approach without actual walking, and Lilith conversation before seal completion cannot satisfy the challenge');
 fs.writeFileSync(path.join(qa,'world-guardian-proof.json'),JSON.stringify({detections:1,successfulAttempt:opened.proof,sourceArt:'Unmodified A01 stone statues; static frames, not approved animated golem art'},null,2));renders.push(render(env,qa,'story-altar-seal.png',true));
 const herb=inv().ing_herb_leaf;interactWalk(env,'altar_lilith');click(env,'quest-deliver-'+ids.lilith);assert.equal(inv().ing_herb_leaf,herb-1);click(env,'quest-claim-'+ids.lilith);assert.equal(quest(ids.lilith).status,'completed');close(env);
 travel(env,'altar_to_deep');travel(env,'deep_to_outer');travel(env,'outer_to_meadow');travel(env,'meadow_to_farm_lake');travel(env,'farm_lake_to_meadow');travel(env,'meadow_to_village');
 travel(env,'village_to_foothills');travel(env,'foothills_to_pass');travel(env,'pass_to_dwarf');interactWalk(env,'dwarf_borin');close(env);assert.equal(env.api.storyFlag('dwarfFamilyWarningSeen'),true);travel(env,'dwarf_to_mine');
 for(const [id,i]of Object.entries(bundle.regions.mine_entrance.interactions||{}))if(i.kind==='mine'){const item=i.resourceId||i.itemId,before=inv()[item]||0;interactWalk(env,id);assert.equal(inv()[item],before+(i.amount||1));tests.push('Actual authored mine-entrance ore interaction increments only its source resource');break;}
 renders.push(render(env,qa,'story-mine-entrance.png',true));travel(env,'mine_to_dwarf');travel(env,'dwarf_to_pass');travel(env,'pass_to_foothills');travel(env,'foothills_to_village');
 travel(env,'village_to_battlefield');travel(env,'battlefield_to_dying');travel(env,'dying_to_tower');travel(env,'tower_inside');
 const carp=inv().fish_meadow_carp;interactWalk(env,'tower_mordred');click(env,'quest-deliver-'+ids.lich);assert.equal(inv().fish_meadow_carp,carp-1);click(env,'quest-claim-'+ids.lich);assert.equal(quest(ids.lich).status,'completed');close(env);
 assert.equal(Object.keys(questState(env).state.quests).filter(id=>quest(id).status==='completed').length,5);assert.deepEqual(plain(eco()),{gold:405,exp:220});
 const rewardRows=questState(env).rewardLedger.filter(r=>r.questId);assert.equal(rewardRows.length,5);assert.equal(new Set(rewardRows.map(r=>r.questId)).size,5);assert.equal(questState(env).rewardLedger.filter(r=>r.kind==='purchase').length,1);
 tests.push('Lilith consumes the real herb after evasion; actual Mordred interior delivery consumes a caught carp; five original rewards total 420G and 220EXP, with 15G actually spent for 405G remaining');
 renders.push(render(env,qa,'story-mordred-recruitment.png',true));
 for(const id of ['tower_interior_exit','tower_to_dying','dying_to_battlefield','battlefield_to_village','village_to_estate','estate_hall_door'])travel(env,id);
 assert.ok(env.api.snapshot().removed.includes('spot_wood_scrap_1'));assert.ok(env.api.snapshot().removed.includes('spot_wood_scrap_2'));interactWalk(env,'guild_hall_first_adventurer');assert.equal(eco().gold,405);close(env);travel(env,'hall_exit');
 const traveled=new Set(env.travelLog.map(p=>p.from+'/'+p.portalId)),allPortals=Object.entries(bundle.regions).flatMap(([id,r])=>r.document.portals.map(p=>id+'/'+p.id));assert.deepEqual(allPortals.filter(id=>!traveled.has(id)),[]);assert.equal(Object.keys(env.api.exportWorld().regions).length,16);
 tests.push('Actual keys and E traverse every one of the 30 directed portals in both directions across 14 exterior maps and two interiors; earlier per-map cleanup persists on return');
 fs.writeFileSync(path.join(qa,'world-story-proof.json'),JSON.stringify({quests:questState(env),story:env.api.snapshot().story,traversals:env.travelLog,regionsVisited:Object.keys(env.api.exportWorld().regions)},null,2));
 fs.writeFileSync(path.join(qa,'story-complete-checkpoint.json'),JSON.stringify(env.api.exportWorld()));
 console.log(JSON.stringify({storyCheckpoint:'All 5 original quests and all 30 portal directions complete',economy:eco(),portalCount:traveled.size}));
}
function questState(env){return env.api.snapshot().questState;}
async function storageAndEditorTests(env,bundle,qa,tests){
 close(env);env.api.advance(.016);const region=env.api.snapshot().regionId,r=bundle.regions[region],assetMap=new Map(r.assets.map(a=>[a.id,a]));
 const prop=env.api.exportDocument().objects.find(o=>!r.interactions?.[o.instanceId]&&assetMap.get(o.assetId)?.category==='props'&&assetMap.get(o.assetId)?.collisionByDirection?.[o.direction]?.length&&env.api.select(o.instanceId));assert.ok(prop,'Movable real prop needed for placement/save validation');
 const original=plain(prop),player=env.api.snapshot().player;click(env,'edit-btn');assert.equal(env.api.snapshot().edit,true);assert.equal(env.api.select(prop.instanceId),true);env.elements.get('edit-x').value=player.x;env.elements.get('edit-y').value=player.y;click(env,'position-btn');assert.equal(env.api.collision(player.x,player.y).blocked,true);click(env,'edit-btn');assert.equal(env.api.snapshot().edit,false);const safe=env.api.snapshot().player;assert.equal(env.api.collision(safe.x,safe.y).blocked,false);assert.ok(Math.hypot(safe.x-player.x,safe.y-player.y)>.1);
 const badZ=env.api.exportDocument();badZ.objects.find(o=>o.instanceId===prop.instanceId).z='not-a-height';assert.throws(()=>env.api.restore(badZ),/높이/);
 const noFlip=r.assets.find(a=>!a.allowFlipX&&env.api.exportDocument().objects.some(o=>o.assetId===a.id));assert.ok(noFlip);const badFlip=env.api.exportDocument();badFlip.objects.find(o=>o.assetId===noFlip.id).flipX=true;assert.throws(()=>env.api.restore(badFlip),/반전/);
 tests.push('Actual placement UI moves a source prop, safe walking recovery prevents overlap trapping, connected terrain stays locked, and invalid heights or unsupported flips are rejected');
 env.storage.set('pre-existing-unrelated-save','keep-original-data');env.api.advance(.016);const expected=plain(env.api.exportWorld());assert.equal(Object.keys(expected.regions).length,16);assert.equal(env.api.save(),true);
 const savedRaw=env.storage.get(env.api.saveKey),saved=JSON.parse(savedRaw),utf16Bytes=2*(savedRaw.length+env.api.saveKey.length);assert.equal(saved.format,'connected-world-review-compact');assert.ok(utf16Bytes<5*1024*1024);assert.equal(savedRaw.includes('"ground"'),false);assert.ok(Object.values(saved.regions).some(s=>s.mapDelta.objects.some(o=>o.instanceId===original.instanceId)));
 assert.throws(()=>new QuotaStorage().set('oversize','x'.repeat(2621441)),/quota/);
 const reloaded=await boot(bundle,env.storage);assert.deepEqual(plain(reloaded.api.exportWorld()),expected);assert.equal(reloaded.storage.get('pre-existing-unrelated-save'),'keep-original-data');assert.deepEqual(plain(reloaded.api.snapshot().questState.economy),{gold:405,exp:220});
 const claimedBefore=plain(reloaded.api.snapshot().questState.rewardLedger);travel(reloaded,'estate_hall_door');interactWalk(reloaded,'guild_hall_first_adventurer');close(reloaded);assert.deepEqual(plain(reloaded.api.snapshot().questState.rewardLedger),claimedBefore);
 const progressBefore=reloaded.api.snapshot(),layout=reloaded.api.exportDocument();reloaded.api.restore(layout);assert.deepEqual(reloaded.api.snapshot().removed,progressBefore.removed);assert.deepEqual(reloaded.api.snapshot().acted,progressBefore.acted);assert.deepEqual(plain(reloaded.api.snapshot().questState),plain(progressBefore.questState));
 tests.push('All 16 scene sessions, one real placement change, five completed quests and once-only rewards survive a fresh VM reload under an enforced 5MiB UTF-16 quota; unrelated save data and layout-import progress remain intact');
 fs.writeFileSync(path.join(qa,'world-save-proof.json'),JSON.stringify({format:saved.format,regionCount:16,completedQuestCount:5,changedObject:original.instanceId,localStorageUtf16Bytes:utf16Bytes,enforcedQuotaBytes:5*1024*1024,fullSessionUtf16Bytes:JSON.stringify(expected).length*2,freshRuntimeDeepEqual:true,unrelatedSavePreserved:true},null,2));
 console.log(JSON.stringify({saveCheckpoint:'All 16 maps and 5 completed quests restored under real quota',utf16Bytes}));
}

async function run(file){
 const bytes=fs.readFileSync(file),bundle=JSON.parse(bytes),qa=path.join(__dirname,bundle.id.includes('SMOKE')?'qa-smoke':'qa');fs.mkdirSync(qa,{recursive:true});
 let env=await boot(bundle);env.bundle=bundle;const tests=[],renders=[];env.frame(100);assert.equal(env.api.validate().length,0);tests.push('Actual source engine and all source PNGs load with the delivered world runtime');renders.push(render(env,qa,'world-first-view.png'));
 assert.equal(env.api.snapshot().questState.sourceEngineSha256,'b974464bab11911f6725c83a686c9aaabf0e9b267240a189475d01d594ba4391');
 if(bundle.id.includes('SMOKE')){
  const first=env.api.snapshot().regionId;pressE(env);assert.notEqual(env.api.snapshot().regionId,first);pressE(env);assert.equal(env.api.snapshot().regionId,first);tests.push('E enters the paired actual-source region and returns');
  env.api.save();const saved=plain(env.api.exportWorld());env=await boot(bundle,env.storage);env.bundle=bundle;assert.deepEqual(plain(env.api.exportWorld()),saved);tests.push('Fresh runtime reload preserves both region sessions and source quest state');
 }else await fullWorldTests(env,bundle,qa,tests,renders);
 const report={passed:true,tests,testCount:tests.length,imagesDecoded:env.api.snapshot().imageCount,regionCount:Object.keys(bundle.regions).length,questSpecs:bundle.quests.length,renders,inputHashes:{bundleSha256:sha(bytes),...Object.fromEntries(scripts.map(s=>[s.name,sha(s.text)])),'index.template.html':sha(templateText),'test_runtime_node.cjs':sha(testText)},graphicsMocked:false,browserVerified:false,productionGameVerified:false};fs.writeFileSync(path.join(qa,'world-runtime-test-report.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
}
async function fullWorldTests(env,bundle,qa,tests,renders){
 const staticIds=new Set([...templateText.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]));const referencedIds=[...scripts.find(s=>s.name==='runtime.js').text.matchAll(/\$\('([^']+)'\)/g)].map(m=>m[1]);assert.deepEqual(referencedIds.filter(id=>!staticIds.has(id)),[]);tests.push('Every runtime-referenced static control exists in the actual HTML template');
 const navigation=[];
 for(const [id,region]of Object.entries(bundle.regions)){
  env.api.enterRegionForInspection(id);assert.equal(env.api.validate().length,0,id);
  const fixed=region.document.objects.find(o=>['terrain-boundary','terrain-connection'].includes(o.state));if(fixed){assert.equal(env.api.select(fixed.instanceId),false);assert.equal(env.elements.get('palette').options.some(o=>o.value===fixed.assetId),false);}
  const targets=configuredWaypoints(region);const nav=connectivity(env,targets);navigation.push({regionId:id,...nav});
  if(!nav.passed)console.log(JSON.stringify({navigationDefect:id,unreachable:nav.unreachable}));
  const raw=Buffer.from(env.api.frame().split(',')[1],'base64');fs.writeFileSync(path.join(qa,id+'-runtime.png'),raw);
 }
 fs.writeFileSync(path.join(qa,'world-navigation-report.json'),JSON.stringify(navigation,null,2));assert.ok(navigation.every(n=>n.passed),'Unreachable story points: '+JSON.stringify(navigation.filter(n=>!n.passed).map(({regionId,unreachable})=>({regionId,unreachable}))));tests.push('Every authored story waypoint connects through actual per-region collision; all region source sprites rendered');
 click(env,'reset-world-btn');env.travelLog=[];
 await storyTests(env,bundle,qa,tests,renders);
 await storageAndEditorTests(env,bundle,qa,tests);
}
module.exports={boot,findInteractionPoint,interactAt,interactWalk,walkTo,travel,portalPoint,pressE,close,connectivity,configuredWaypoints,plain,storyTests,altarAndReturnTests,storageAndEditorTests,QuotaStorage};
if(require.main===module)run(path.resolve(process.argv[2]||path.join(__dirname,'bundle.json'))).catch(e=>{console.error(e);process.exitCode=1;});
