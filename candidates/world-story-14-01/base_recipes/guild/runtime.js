/* Guild estate candidate: source atlas sprites, schema-v2 placement document.
 * Standalone local review runtime; no remote calls, production save keys or game activation.
 */
(() => {
  'use strict';
  const B = window.ESTATE_BUNDLE;
  const $ = id => document.getElementById(id);
  const clone = v => JSON.parse(JSON.stringify(v));
  if (!B || !B.document || !Array.isArray(B.assets)) throw new Error('ESTATE_BUNDLE is missing');
  const initial = clone(B.document);
  let doc = clone(initial);
  const assets = new Map(B.assets.map(a => [a.id, a]));
  const imageCache = new Map();
  const alphaCache = new Map();
  const W = doc.width * doc.tileSize, H = doc.height * doc.tileSize;
  const SAVE_KEY = 'dungeon-guild:estate-candidate:20261204:story-v1';
  const canvas = $('game'), ctx = canvas.getContext('2d', {alpha:false});
  const terrain = document.createElement('canvas'); terrain.width=W; terrain.height=H;
  const tc = terrain.getContext('2d'); tc.imageSmoothingEnabled = false;
  const state = {
    player:{x:doc.spawn.x,y:doc.spawn.y,z:0,facing:'S',moving:false},
    cleared:new Set(),resources:{wood:0,stone:0,fiber:0},
    edit:false, overview:false, selected:null, keys:new Set(),
    camera:{x:0,y:0,zoom:2,w:640,h:360},
    ready:false, dragging:null, pan:null, toastTimer:null,
    history:[], redo:[], tick:0, saved:false, lastInteraction:null,
  };
  const categories={terrain:'지형',elevation:'절벽·계단',water:'물·다리',nature:'나무·식생',architecture:'건물·구조물',props:'생활 소품',farm:'농사',npc:'인물',creature:'생물',gatherable:'정리·채집',portal_event:'이동·이벤트',fx:'효과'};
  const resourceNames={wood:'목재',stone:'돌',fiber:'풀'};
  // Candidate-only attachment contract. Serialize the parent in the child's state
  // so a saved/imported/duplicated hall keeps its shadow, without modifying the bundle.
  const HALL_ASSET='estate_guild_hall_a04', SHADOW_ASSET='estate_hall_ground_shadow_a04';
  const ORIGINAL_HALL='estate_guild_hall', ORIGINAL_SHADOW='estate_guild_ground_shadow';
  const INTERIOR_PORTAL='portal_estate_to_guild_interior', ATTACHED='attached:';
  const initialHall=initial.objects.find(o=>o.instanceId===ORIGINAL_HALL);
  const initialShadow=initial.objects.find(o=>o.instanceId===ORIGINAL_SHADOW);
  const initialDoor=initial.portals.find(p=>p.id===INTERIOR_PORTAL);
  const shadowOffset={x:(initialShadow?.x||0)-(initialHall?.x||0),y:(initialShadow?.y||0)-(initialHall?.y||0)};
  const doorOffset={x:(initialDoor?.x||0)-(initialHall?.x||0),y:(initialDoor?.y||0)-(initialHall?.y||0)};
  let instanceSequence=0;
  function isAttachment(o){return o.assetId===SHADOW_ASSET||o.state?.startsWith(ATTACHED);}
  function uniqueInstanceId(prefix,d=doc){let id=prefix;while(d.objects.some(o=>o.instanceId===id))id=`${prefix}_${++instanceSequence}`;return id;}
  function syncHallAttachments(d=doc){
    const halls=d.objects.filter(o=>o.assetId===HALL_ASSET);
    const parents=new Map(halls.map(o=>[o.instanceId,o]));
    // Drop detached shadows, including remnants from older candidate saves.
    d.objects=d.objects.filter(o=>{
      if(o.assetId!==SHADOW_ASSET)return true;
      const parentId=o.state?.startsWith(ATTACHED)?o.state.slice(ATTACHED.length):o.instanceId===ORIGINAL_SHADOW?ORIGINAL_HALL:null;
      return parentId&&parents.has(parentId);
    });
    for(const hall of halls){
      if(hall.instanceId===ORIGINAL_HALL&&initialDoor){
        hall.x=clamp(hall.x,Math.max(0,-doorOffset.x),Math.min(W,W-doorOffset.x));
        hall.y=clamp(hall.y,Math.max(0,-doorOffset.y),Math.min(H,H-doorOffset.y));
      }
      let shadow=d.objects.find(o=>o.assetId===SHADOW_ASSET&&(o.state===ATTACHED+hall.instanceId||(hall.instanceId===ORIGINAL_HALL&&o.instanceId===ORIGINAL_SHADOW)));
      if(!shadow&&initialShadow){
        shadow=clone(initialShadow);
        shadow.instanceId=uniqueInstanceId(hall.instanceId===ORIGINAL_HALL?ORIGINAL_SHADOW:`${hall.instanceId}_shadow`,d);
        d.objects.push(shadow);
      }
      if(shadow){
        shadow.state=ATTACHED+hall.instanceId;shadow.x=hall.x+shadowOffset.x;shadow.y=hall.y+shadowOffset.y;
        shadow.z=hall.z;shadow.direction=hall.direction;shadow.solid=false;
        if(hall.flipX!==undefined)shadow.flipX=hall.flipX;else delete shadow.flipX;
        // Keep exactly one shadow for this parent even if an imported file contains duplicates.
        d.objects=d.objects.filter(o=>o===shadow||o.assetId!==SHADOW_ASSET||o.state!==ATTACHED+hall.instanceId);
      }
    }
    const mainHall=parents.get(ORIGINAL_HALL);
    if(!mainHall)d.portals=d.portals.filter(p=>p.id!==INTERIOR_PORTAL);
    else if(initialDoor){
      let portal=d.portals.find(p=>p.id===INTERIOR_PORTAL);
      if(!portal){portal=clone(initialDoor);d.portals.push(portal);}
      portal.x=mainHall.x+doorOffset.x;portal.y=mainHall.y+doorOffset.y;
    }
  }
  function movePlacement(o,x,y){o.x=clamp(x,0,W);o.y=clamp(y,0,H);syncHallAttachments();}
  function makeDecorHall(o){o.state='decor-copy';o.label='길드 본관 (장식 배치)';delete o.entryTarget;delete o.behaviorRef;delete o.questRef;delete o.resourceRef;}
  const refUrl = ref => typeof ref === 'string' ? ref : ref?.url;
  function imageFor(key) { return imageCache.get(key); }
  function assetSprite(a, o={direction:'S'}) {
    return a.directionalSprites?.[o.direction] || a.directionalSprites?.S || {url:a.source.url,rect:a.source.rect};
  }
  function bounds(o,a) {
    return {x:o.x-a.pivot.x,y:o.y-a.pivot.y-(o.z||0)*8,w:a.logicalSize.w,h:a.logicalSize.h};
  }
  function boxes(o,a) {
    if(o.solid===false) return [];
    return (a.collisionByDirection?.[o.direction] || a.collisionByDirection?.S || []).map(b=>({x:o.x+b.offsetX,y:o.y+b.offsetY,w:b.w,h:b.h}));
  }
  function visibleObjects() {return doc.objects.filter(o=>!state.cleared.has(o.instanceId));}
  function objById(id) {return doc.objects.find(o=>o.instanceId===id);}
  function errorPanel(message) {
    $('loading').classList.add('hidden');
    const p=$('load-error');p.style.display='block';p.textContent='';
    const h=document.createElement('h2');h.textContent='맵을 불러오지 못했습니다';p.append(h);
    const pre=document.createElement('pre');pre.style.whiteSpace='pre-wrap';pre.textContent=message;p.append(pre);
  }
  function toast(s,ms=3200) { $('toast').textContent=s;$('toast').classList.add('visible');clearTimeout(state.toastTimer);state.toastTimer=setTimeout(()=>$('toast').classList.remove('visible'),ms); }
  function setCounts() { const entries=Object.entries(state.resources).filter(([,n])=>n>0);$('count-text').textContent=entries.length ? entries.map(([k,v])=>`${resourceNames[k]||k} ${v}`).join(' · ') : '—'; }
  function checkpoint() {state.history.push(clone(doc));if(state.history.length>40)state.history.shift();state.redo=[];}
  function changed() {syncHallAttachments();doc.revision=(doc.revision||0)+1;doc.status='candidate';doc.updatedAt=new Date().toISOString();state.saved=false;rebuildRequiredVersions();updateSelection();}
  function rebuildRequiredVersions() {doc.requiredAssetVersions=Object.fromEntries([...new Set(doc.objects.map(o=>o.assetId))].map(id=>[id,assets.get(id)?.version||1]));}
  function validateDocument(d) {
    const errors=[];
    if(!d||d.schemaVersion!==2) return ['schemaVersion 2 맵이 아닙니다.'];
    if(d.regionId!=='guild_estate')errors.push('길드 부지(guild_estate) 맵만 불러올 수 있습니다.');
    if(d.width!==90||d.height!==63||d.tileSize!==16)errors.push('90×63 타일, 16px 맵 규격이 아닙니다.');
    for(const key of ['ground','water','path','elevation'])if(!Array.isArray(d[key])||d[key].length!==5670)errors.push(`${key} 레이어 크기가 맞지 않습니다.`);
    if(!Array.isArray(d.objects))errors.push('오브젝트 목록이 없습니다.');
    else {
      const ids=new Set();
      for(const o of d.objects){
        if(ids.has(o.instanceId))errors.push(`중복 ID: ${o.instanceId}`);ids.add(o.instanceId);
        const a=assets.get(o.assetId);
        if(!a)errors.push(`이 파일에 없는 에셋: ${o.assetId}`);
        if(!Number.isFinite(o.x)||!Number.isFinite(o.y)||o.x<0||o.y<0||o.x>W||o.y>H)errors.push(`맵 밖 배치: ${o.instanceId}`);
        if(a&&!a.supportedDirections.includes(o.direction))errors.push(`지원하지 않는 방향: ${o.instanceId}`);
      }
    }
    if(!d.spawn||!Number.isFinite(d.spawn.x)||!Number.isFinite(d.spawn.y))errors.push('출발 위치가 없습니다.');
    return [...new Set(errors)].slice(0,12);
  }
  function snapshot() {
    return {format:'guild-estate-review-session',version:1,mapRevision:initial.updatedAt,document:clone(doc),cleared:[...state.cleared],resources:clone(state.resources),player:clone(state.player)};
  }
  function restore(s) {
    const d=s.document || s;
    const errs=validateDocument(d);if(errs.length)throw new Error(errs.join('\n'));
    // Atlas terrain belongs to this candidate. Reject a mismatched tile layout instead of silently displaying stale ground.
    for(const k of ['ground','water','path','elevation'])if(JSON.stringify(d[k])!==JSON.stringify(initial[k]))throw new Error('이 파일에서는 오브젝트 배치를 불러올 수 있습니다. 다른 지형 레이어는 해당 맵의 아틀라스 데이터가 함께 필요합니다.');
    doc=clone(d);doc.status='candidate';syncHallAttachments();rebuildRequiredVersions();
    state.cleared=new Set(Array.isArray(s.cleared)?s.cleared.filter(id=>doc.objects.some(o=>o.instanceId===id)):[]);
    state.resources={wood:0,stone:0,fiber:0,...s.resources};
    const p=s.player;
    state.player=p&&Number.isFinite(p.x)&&Number.isFinite(p.y)&&p.x>0&&p.x<W&&p.y>0&&p.y<H ? {...state.player,...p} : {...state.player,x:doc.spawn.x,y:doc.spawn.y};
    state.selected=null;state.history=[];state.redo=[];setCounts();updateSelection();
  }
  function save() {
    try {localStorage.setItem(SAVE_KEY,JSON.stringify(snapshot()));state.saved=true;toast('이 후보의 배치와 정리 상태를 저장했어요.');return true;}
    catch(e){toast('브라우저 저장이 제한되어 있어요. ‘진행 보관 파일’로 저장해 주세요.',6000);return false;}
  }
  function loadSaved() {
    try {const raw=localStorage.getItem(SAVE_KEY);if(!raw)return false;const s=JSON.parse(raw);if(s.mapRevision!==initial.updatedAt)return false;restore(s);state.saved=true;return true;}
    catch(e){toast('저장된 후보를 읽지 못해 처음 배치로 열었어요.',5000);return false;}
  }
  function download(text,name,type='application/json') {
    const blob=new Blob([text],{type});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
  }
  function exportMap() {rebuildRequiredVersions();download(JSON.stringify(doc,null,2),'guild-estate-map.json');toast('현재 배치를 맵 JSON으로 내보냈어요.');}
  function exportSession() {download(JSON.stringify(snapshot(),null,2),'guild-estate-progress.json');toast('배치·정리·위치를 진행 파일로 보관했어요.');}
  function isBlocked(x,y,r=5) {
    if(x<r+1||y<r+1||x>W-r-1||y>H-r-1)return {blocked:true,reason:'bounds'};
    const cx=Math.floor(x/16),cy=Math.floor(y/16),i=cy*90+cx;
    const p=doc.path[i],z=doc.elevation[i]||0;
    if(doc.water[i]!=='none'&&p!=='wood_bridge'&&p!=='stone_bridge')return {blocked:true,reason:'water'};
    if(z!==state.player.z&&!doc.transitions.some(t=>Math.abs(t.cellX-cx)<=1&&Math.abs(t.cellY-cy)<=1&&(t.from===z||t.to===z)))return {blocked:true,reason:'elevation'};
    for(const o of visibleObjects()){
      const a=assets.get(o.assetId);if(!a)continue;
      for(const b of boxes(o,a))if(x+r>b.x&&x-r<b.x+b.w&&y+r>b.y&&y-r<b.y+b.h)return {blocked:true,reason:'object',instanceId:o.instanceId};
    }
    return {blocked:false,z};
  }
  function move(dx,dy,dt) {
    const length=Math.hypot(dx,dy);if(!length)return;
    dx/=length;dy/=length;
    const speed=state.keys.has('Shift')?122:82;
    const steps=Math.max(1,Math.ceil(speed*dt/2)),sx=dx*speed*dt/steps,sy=dy*speed*dt/steps;
    state.player.facing=Math.abs(dx)>Math.abs(dy)?(dx>0?'E':'W'):(dy>0?'S':'N');
    for(let i=0;i<steps;i++){
      let b=isBlocked(state.player.x+sx,state.player.y);
      if(!b.blocked){state.player.x+=sx;state.player.z=b.z;}
      b=isBlocked(state.player.x,state.player.y+sy);
      if(!b.blocked){state.player.y+=sy;state.player.z=b.z;}
    }
  }
  function interactionFor(o) {
    const explicit=B.interactions?.[o.instanceId];if(explicit)return explicit;
    const a=assets.get(o.assetId);
    if(o.state==='clearable'||o.behaviorRef==='estate_clearable'){
      const kind=o.resourceRef?.includes('stone')?'stone':o.resourceRef?.includes('wood')||a?.functionType==='tree'?'wood':'fiber';
      return {kind:'clear',resource:kind,amount:1,text:o.label||a?.name||'정리'};
    }
    return null;
  }
  function nearestInteraction() {
    let best=null,bestD=38;
    for(const o of visibleObjects()){
      const interaction=interactionFor(o);if(!interaction)continue;
      const a=assets.get(o.assetId);if(!a)continue;
      const anchor=a.anchorsByDirection?.[o.direction]?.interact||a.anchorsByDirection?.[o.direction]?.door||{x:0,y:0};
      const tx=o.x+anchor.x,ty=o.y+anchor.y;
      const d=Math.hypot(tx-state.player.x,ty-state.player.y);
      if(d<bestD){bestD=d;best={o,a,interaction,d};}
    }
    return best;
  }
  function interact() {
    if(state.edit||!state.ready||!$('intro').classList.contains('hidden'))return null;
    const n=nearestInteraction();
    if(!n){
      const p=doc.portals.find(p=>Math.hypot(p.x-state.player.x,p.y-state.player.y)<p.radiusPx);
      if(p){toast(`${p.label} — 이 후보에는 길드 부지만 담겨 있어요.`,4500);return {kind:'portal-boundary',id:p.id};}
      toast('조금 더 가까이 다가가 보세요.');return null;
    }
    const {o,a,interaction:i}=n;
    if(i.kind==='clear'){
      state.cleared.add(o.instanceId);
      if(i.resource)state.resources[i.resource]=(state.resources[i.resource]||0)+(i.amount||1);
      setCounts();state.saved=false;
      const tail=i.resource?` · ${resourceNames[i.resource]||i.resource} ${i.amount||1}`:'';
      toast(`${o.label||a.name} 정리${tail}`);
    }else toast(i.text||o.label||a.name,6000);
    state.lastInteraction={kind:i.kind,instanceId:o.instanceId};return state.lastInteraction;
  }
  function drawSprite(context,o,a,opacity=1) {
    const s=assetSprite(a,o),img=imageFor(s.url||a.source.url);if(!img)return;
    const b=bounds(o,a),r=s.rect||a.source.rect||{x:0,y:0,w:img.naturalWidth,h:img.naturalHeight};
    const flip=Boolean(o.flipX??s.flipX);
    context.save();context.globalAlpha=opacity;
    if(flip){context.translate(b.x+b.w,b.y);context.scale(-1,1);context.drawImage(img,r.x,r.y,r.w,r.h,0,0,b.w,b.h);}
    else context.drawImage(img,r.x,r.y,r.w,r.h,b.x,b.y,b.w,b.h);
    context.restore();
  }
  function drawPlayer(context) {
    const p=B.player;if(!p)return;
    const img=imageFor(p.image);if(!img)return;
    const f=p.directions?.[state.player.facing]??0;
    const fw=p.frameW||img.naturalWidth,fh=p.frameH||img.naturalHeight;
    const cols=p.cols||1;
    const dw=p.drawW||32,dh=p.drawH||32;
    const offset=state.player.moving?Math.sin(state.tick/80)*.65:0;
    const x=Math.round(state.player.x-dw/2),y=Math.round(state.player.y-dh-(state.player.z||0)*8+offset);
    context.drawImage(img,(f%cols)*fw,Math.floor(f/cols)*fh,fw,fh,x,y,dw,dh);
  }
  function drawWorld(context,opts={}) {
    context.imageSmoothingEnabled=false;
    context.drawImage(terrain,0,0);
    const os=visibleObjects();
    for(const o of os){const a=assets.get(o.assetId);if(a?.renderPass==='ground')drawSprite(context,o,a);}
    const sortable=os.filter(o=>{const a=assets.get(o.assetId);return a&&a.renderPass!=='ground'&&a.renderPass!=='foreground';}).map(o=>({o,y:o.y,z:o.z||0}));
    if(opts.player!==false)sortable.push({player:true,y:state.player.y,z:state.player.z});
    sortable.sort((a,b)=>a.z-b.z||a.y-b.y||(a.player?1:-1));
    for(const item of sortable){
      if(item.player){drawPlayer(context);continue;}
      const o=item.o,a=assets.get(o.assetId);let opacity=1;
      if(opts.player!==false&&!state.overview&&!state.edit&&a.functionType==='tree'){
        const b=bounds(o,a);
        if(state.player.x>b.x+5&&state.player.x<b.x+b.w-5&&state.player.y>b.y+8&&state.player.y<o.y-8)opacity=.62;
      }
      drawSprite(context,o,a,opacity);
    }
    for(const o of os){const a=assets.get(o.assetId);if(a?.renderPass==='foreground')drawSprite(context,o,a);}
    if(!opts.edit)return;
    if($('grid').checked){context.strokeStyle='#dbe7a72a';context.lineWidth=.5;context.beginPath();for(let x=0;x<=W;x+=16){context.moveTo(x,0);context.lineTo(x,H);}for(let y=0;y<=H;y+=16){context.moveTo(0,y);context.lineTo(W,y);}context.stroke();}
    if($('collision').checked){context.lineWidth=1;context.strokeStyle='#eea773';context.fillStyle='#eea77333';for(const o of os){const a=assets.get(o.assetId);if(!a)continue;for(const b of boxes(o,a)){context.fillRect(b.x,b.y,b.w,b.h);context.strokeRect(b.x,b.y,b.w,b.h);}}}
    const o=objById(state.selected);if(o){const a=assets.get(o.assetId),b=bounds(o,a);context.strokeStyle='#ffe6a0';context.lineWidth=1.2;context.strokeRect(b.x-.5,b.y-.5,b.w+1,b.h+1);context.fillStyle='#ffe6a0';context.fillRect(o.x-2,o.y-2,4,4);}
  }
  function cameraUpdate() {
    const rect=canvas.getBoundingClientRect(),availW=rect.width-(state.edit?304:0),availH=rect.height;
    if(state.overview){
      state.camera.zoom=Math.min((availW-24)/W,(availH-24)/H);
      state.camera.w=rect.width/state.camera.zoom;state.camera.h=rect.height/state.camera.zoom;
      state.camera.x=-(availW/state.camera.zoom-W)/2;state.camera.y=-(availH/state.camera.zoom-H)/2;
    }else{
      state.camera.zoom=rect.width<760?2:2;
      state.camera.w=rect.width/state.camera.zoom;state.camera.h=rect.height/state.camera.zoom;
      const vw=availW/state.camera.zoom,vh=availH/state.camera.zoom;
      if(!state.edit){state.camera.x=clamp(state.player.x-vw/2,0,Math.max(0,W-vw));state.camera.y=clamp(state.player.y-vh*.68,0,Math.max(0,H-vh));}
      else{state.camera.x=clamp(state.camera.x,0,Math.max(0,W-vw));state.camera.y=clamp(state.camera.y,0,Math.max(0,H-vh));}
    }
  }
  function clamp(v,min,max){return Math.max(min,Math.min(max,v));}
  function frame(t) {
    const dt=Math.min(.04,(t-(state.tick||t))/1000);state.tick=t;
    state.player.moving=false;
    if(state.ready&&!state.edit&&$('intro').classList.contains('hidden')){
      const k=state.keys,dx=(k.has('d')||k.has('D')||k.has('ArrowRight')?1:0)-(k.has('a')||k.has('A')||k.has('ArrowLeft')?1:0),dy=(k.has('s')||k.has('S')||k.has('ArrowDown')?1:0)-(k.has('w')||k.has('W')||k.has('ArrowUp')?1:0);
      state.player.moving=Boolean(dx||dy);if(dx||dy)move(dx,dy,dt);
    }
    if(state.ready){
      cameraUpdate();const dpr=Math.min(devicePixelRatio||1,2),r=canvas.getBoundingClientRect();
      if(canvas.width!==Math.floor(r.width*dpr)||canvas.height!==Math.floor(r.height*dpr)){canvas.width=Math.floor(r.width*dpr);canvas.height=Math.floor(r.height*dpr);}
      ctx.setTransform(1,0,0,1,0,0);ctx.fillStyle='#1a2c1c';ctx.fillRect(0,0,canvas.width,canvas.height);
      const c=state.camera;ctx.setTransform(c.zoom*dpr,0,0,c.zoom*dpr,-Math.round(c.x*c.zoom)*dpr,-Math.round(c.y*c.zoom)*dpr);ctx.imageSmoothingEnabled=false;
      drawWorld(ctx,{edit:state.edit,player:true});
      const n=!state.edit?nearestInteraction():null;
      $('context').style.display=n?'block':'none';
      if(n)$('context').textContent=`E  ${n.interaction.kind==='clear'?'정리하기':'살펴보기'} · ${n.o.label||n.a.name}`;
    }
    requestAnimationFrame(frame);
  }
  function eventWorld(e){const r=canvas.getBoundingClientRect();return{x:(e.clientX-r.left)/state.camera.zoom+state.camera.x,y:(e.clientY-r.top)/state.camera.zoom+state.camera.y};}
  function hitObject(x,y) {
    const sorted=visibleObjects().slice().sort((a,b)=>(b.z||0)-(a.z||0)||b.y-a.y);
    for(const o of sorted){
      const a=assets.get(o.assetId);if(!a||isAttachment(o))continue;const b=bounds(o,a);
      if(x<b.x||y<b.y||x>b.x+b.w||y>b.y+b.h)continue;
      const s=assetSprite(a,o),key=s.url||a.source.url,img=imageFor(key);if(!img)continue;
      const r=s.rect||a.source.rect||{x:0,y:0,w:img.naturalWidth,h:img.naturalHeight};
      let u=(x-b.x)/b.w;if(Boolean(o.flipX??s.flipX))u=1-u;
      const sx=Math.min(img.naturalWidth-1,Math.max(0,Math.floor(r.x+u*r.w))),sy=Math.min(img.naturalHeight-1,Math.max(0,Math.floor(r.y+(y-b.y)/b.h*r.h)));
      let pixels=alphaCache.get(key);
      if(!pixels){const c=document.createElement('canvas');c.width=img.naturalWidth;c.height=img.naturalHeight;const cc=c.getContext('2d',{willReadFrequently:true});cc.drawImage(img,0,0);pixels=cc.getImageData(0,0,c.width,c.height).data;alphaCache.set(key,pixels);}
      if(pixels[(sy*img.naturalWidth+sx)*4+3]>24)return o;
    }
    return null;
  }
  function updateSelection(){
    const o=objById(state.selected),a=o?assets.get(o.assetId):null;
    $('selected-name').textContent=o?(o.label||a.name):'선택한 오브젝트 없음';
    $('selected-info').textContent=o?`${categories[a.category]||a.category} · ${Math.round(a.logicalSize.w)}×${Math.round(a.logicalSize.h)}px · ${o.direction}`:'오브젝트를 클릭하세요.';
    $('edit-x').value=o?Math.round(o.x):'';$('edit-y').value=o?Math.round(o.y):'';
    for(const id of ['position-btn','duplicate-btn','delete-btn'])$(id).disabled=!o;
    $('rotate-btn').disabled=!o||a.supportedDirections.length<2;
    $('rotate-btn').title=o&&a.supportedDirections.length<2?'이 원본에는 다른 방향 이미지가 없습니다.':'';
    $('flip-btn').disabled=!o||!a.allowFlipX;
    $('undo-btn').disabled=state.history.length===0;$('redo-btn').disabled=state.redo.length===0;
  }
  function setEdit(on){state.edit=on;state.keys.clear();$('editor').classList.toggle('open',on);$('edit-btn').classList.toggle('active',on);$('edit-btn').textContent=on?'걷기 모드':'배치 편집';$('help').innerHTML=on?'클릭·드래그 배치 &nbsp; <kbd>Space</kbd>+드래그 화면 이동 &nbsp; <kbd>Delete</kbd> 삭제':'<kbd>WASD</kbd><kbd>↑↓←→</kbd> 이동 &nbsp; <kbd>E</kbd> 살펴보기·정리 &nbsp; <kbd>Shift</kbd> 달리기';updateSelection();canvas.focus();}
  function duplicate(){const o=objById(state.selected);if(!o||isAttachment(o))return;checkpoint();const n=clone(o);n.instanceId=uniqueInstanceId(`${o.assetId}_copy_${Date.now().toString(36)}`);n.x=clamp(n.x+16,0,W);n.y=clamp(n.y+16,0,H);if(n.assetId===HALL_ASSET)makeDecorHall(n);doc.objects.push(n);state.selected=n.instanceId;changed();}
  function removeSelected(){const o=objById(state.selected);if(!o||isAttachment(o))return;checkpoint();doc.objects=doc.objects.filter(x=>x.instanceId!==o.instanceId&&x.state!==ATTACHED+o.instanceId);state.selected=null;changed();}
  function rotate(){const o=objById(state.selected);if(!o)return;const a=assets.get(o.assetId),dirs=a.supportedDirections.filter(d=>a.directionalSprites[d]);if(dirs.length<2){toast('이 원본에는 다른 방향 이미지가 없습니다.');return;}checkpoint();o.direction=dirs[(dirs.indexOf(o.direction)+1)%dirs.length];changed();}
  function populatePalette(){
    const cats=[...new Set(B.assets.filter(a=>a.id!==SHADOW_ASSET).map(a=>a.category))];for(const c of cats){const o=document.createElement('option');o.value=c;o.textContent=categories[c]||c;$('palette-category').append(o);}
    updatePalette();
  }
  function updatePalette(){const select=$('palette');select.textContent='';for(const a of B.assets.filter(a=>a.id!==SHADOW_ASSET&&($('palette-category').value==='all'||a.category===$('palette-category').value))){const o=document.createElement('option');o.value=a.id;o.textContent=a.name;select.append(o);}if(select.options.length)select.selectedIndex=0;}
  function addAsset(){const a=assets.get($('palette').value);if(!a||a.id===SHADOW_ASSET)return;checkpoint();const viewW=(canvas.clientWidth-304)/state.camera.zoom;const x=clamp(Math.round((state.camera.x+viewW/2)/16)*16,0,W),y=clamp(Math.round((state.camera.y+state.camera.h/2)/16)*16,0,H);const o={instanceId:uniqueInstanceId(`${a.id}_placed_${Date.now().toString(36)}`),assetId:a.id,assetVersion:a.version,x,y,z:0,direction:a.supportedDirections[0],layerGroup:a.layerGroup};if(a.id===HALL_ASSET)makeDecorHall(o);doc.objects.push(o);state.selected=o.instanceId;changed();toast('새 에셋을 화면 가운데에 놓았어요.');}
  function photo(){const c=document.createElement('canvas');c.width=W;c.height=H;const p=c.getContext('2d');drawWorld(p,{player:false,edit:false});c.toBlob(blob=>{const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='guild-estate-map.png';a.click();setTimeout(()=>URL.revokeObjectURL(url),2500);});}
  $('start-btn').onclick=()=>{$('intro').classList.add('hidden');canvas.focus();};
  $('info-btn').onclick=()=>{$('intro').classList.remove('hidden');state.keys.clear();};
  $('overview-btn').onclick=()=>{state.overview=!state.overview;$('overview-btn').textContent=state.overview?'가까이 보기':'전체 보기';$('overview-btn').classList.toggle('active',state.overview);};
  $('edit-btn').onclick=()=>setEdit(!state.edit);$('save-btn').onclick=save;$('photo-btn').onclick=photo;
  $('export-btn').onclick=exportMap;$('session-export-btn').onclick=exportSession;
  $('import-btn').onclick=()=>$('load-input').click();
  $('load-input').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{const s=JSON.parse(await f.text());restore(s);toast('부지 배치를 불러왔어요.');}catch(err){toast(err.message,9000);}e.target.value='';};
  $('reset-btn').onclick=()=>{if(!confirm('현재 후보의 배치와 정리 기록을 처음 상태로 되돌릴까요? 정식 게임 세이브와는 무관합니다.'))return;doc=clone(initial);syncHallAttachments();state.cleared.clear();state.resources={wood:0,stone:0,fiber:0};state.player={x:doc.spawn.x,y:doc.spawn.y,z:0,facing:'S',moving:false};state.history=[];state.redo=[];state.selected=null;try{localStorage.removeItem(SAVE_KEY);}catch{}setCounts();updateSelection();toast('처음 부지로 되돌렸어요.');};
  $('rotate-btn').onclick=rotate;$('duplicate-btn').onclick=duplicate;$('delete-btn').onclick=removeSelected;
  $('flip-btn').onclick=()=>{const o=objById(state.selected);if(!o||!assets.get(o.assetId).allowFlipX)return;checkpoint();o.flipX=!o.flipX;changed();};
  $('position-btn').onclick=()=>{const o=objById(state.selected);if(!o||isAttachment(o))return;const x=Number($('edit-x').value),y=Number($('edit-y').value);if(!Number.isFinite(x)||!Number.isFinite(y))return;checkpoint();movePlacement(o,x,y);changed();};
  $('undo-btn').onclick=()=>{if(!state.history.length)return;state.redo.push(clone(doc));doc=state.history.pop();syncHallAttachments();state.selected=null;state.saved=false;updateSelection();};
  $('redo-btn').onclick=()=>{if(!state.redo.length)return;state.history.push(clone(doc));doc=state.redo.pop();syncHallAttachments();state.selected=null;state.saved=false;updateSelection();};
  $('palette-category').onchange=updatePalette;$('add-btn').onclick=addAsset;
  $('touch-interact').onclick=interact;
  for(const el of document.querySelectorAll('[data-key]')){el.onpointerdown=e=>{e.preventDefault();el.setPointerCapture(e.pointerId);state.keys.add(el.dataset.key);};el.onpointerup=el.onpointercancel=()=>state.keys.delete(el.dataset.key);}
  window.addEventListener('keydown',e=>{
    if(['INPUT','SELECT','TEXTAREA'].includes(document.activeElement.tagName))return;
    if(['ArrowUp','ArrowDown','ArrowLeft','ArrowRight',' '].includes(e.key))e.preventDefault();
    state.keys.add(e.key);if(e.repeat)return;
    if(e.key.toLowerCase()==='e')interact();
    if(e.key==='Escape'){if(!$('intro').classList.contains('hidden'))$('intro').classList.add('hidden');else if(state.edit)setEdit(false);}
    if(state.edit){if(e.key==='Delete'||e.key==='Backspace')removeSelected();if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'){e.preventDefault();$('undo-btn').click();}if(e.key.toLowerCase()==='r')rotate();}
    if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='s'){e.preventDefault();save();}
  });
  window.addEventListener('keyup',e=>state.keys.delete(e.key));window.addEventListener('blur',()=>state.keys.clear());
  canvas.addEventListener('pointerdown',e=>{canvas.focus();if(!state.edit)return;canvas.setPointerCapture(e.pointerId);const p=eventWorld(e);if(state.keys.has(' ')||e.button===1){state.pan={x:e.clientX,y:e.clientY,cx:state.camera.x,cy:state.camera.y};return;}const o=hitObject(p.x,p.y);state.selected=o?.instanceId||null;if(o)state.dragging={id:o.instanceId,dx:p.x-o.x,dy:p.y-o.y,startX:o.x,startY:o.y,checkpoint:false};updateSelection();});
  canvas.addEventListener('pointermove',e=>{if(state.pan&&!state.overview){state.camera.x=state.pan.cx-(e.clientX-state.pan.x)/state.camera.zoom;state.camera.y=state.pan.cy-(e.clientY-state.pan.y)/state.camera.zoom;return;}const drag=state.dragging;if(!drag)return;const o=objById(drag.id);if(!o)return;const p=eventWorld(e);if(!drag.checkpoint&&Math.hypot(p.x-drag.dx-drag.startX,p.y-drag.dy-drag.startY)>2){checkpoint();drag.checkpoint=true;}if(drag.checkpoint){const snap=$('snap').checked?16:1;movePlacement(o,Math.round((p.x-drag.dx)/snap)*snap,Math.round((p.y-drag.dy)/snap)*snap);updateSelection();}});
  canvas.addEventListener('pointerup',()=>{if(state.dragging?.checkpoint)changed();state.dragging=null;state.pan=null;});
  canvas.addEventListener('pointercancel',()=>{state.dragging=null;state.pan=null;});
  canvas.addEventListener('contextmenu',e=>e.preventDefault());
  async function init(){
    syncHallAttachments();
    const errs=validateDocument(doc);if(errs.length)throw new Error(errs.join('\n'));
    const keys=new Set();
    for(const a of B.assets){keys.add(a.source.url);for(const r of Object.values(a.directionalSprites||{}))keys.add(r.url);}
    for(const t of B.terrainDraws||[])keys.add(t.image);
    if(B.player?.image)keys.add(B.player.image);
    const failures=[];
    await Promise.all([...keys].filter(Boolean).map(key=>new Promise(resolve=>{
      const source=B.images?.[key]||key;
      if(!source.startsWith('data:image/')){failures.push(`포함되지 않은 이미지: ${key}`);resolve();return;}
      const img=new Image();img.onload=()=>{imageCache.set(key,img);resolve();};img.onerror=()=>{failures.push(`PNG 읽기 실패: ${key}`);resolve();};img.src=source;
    })));
    if(failures.length)throw new Error(failures.join('\n'));
    if(!(B.terrainDraws||[]).length)throw new Error('지면 아틀라스 배치가 없습니다.');
    for(const t of B.terrainDraws){const img=imageFor(t.image);const r=t.rect||{x:0,y:0,w:img.naturalWidth,h:img.naturalHeight};tc.drawImage(img,r.x,r.y,r.w,r.h,t.x,t.y,t.w,t.h);}
    populatePalette();updateSelection();setCounts();const restored=loadSaved();
    state.ready=true;$('loading').classList.add('hidden');if(restored)toast('마지막으로 저장한 부지를 불러왔어요.');
    requestAnimationFrame(frame);
  }
  window.estateTest={
    ready:()=>state.ready,
    snapshot:()=>({document:clone(doc),player:clone(state.player),cleared:[...state.cleared],resources:clone(state.resources),imageCount:imageCache.size,errors:[],selected:state.selected,edit:state.edit,overview:state.overview,lastInteraction:clone(state.lastInteraction),camera:clone(state.camera)}),
    collision:(x,y)=>isBlocked(x,y),
    nearby:()=>{const n=nearestInteraction();return n?{instanceId:n.o.instanceId,...n.interaction}:null;},
    interact,save,restore,
    exportDocument:()=>clone(doc),
    validate:()=>validateDocument(doc),
    warp:(x,y)=>{const b=isBlocked(x,y);if(b.blocked)return b;state.player.x=x;state.player.y=y;state.player.z=b.z;return {blocked:false};},
    move:(dx,dy,seconds)=>{for(let t=0;t<seconds;t+=.016)move(dx,dy,Math.min(.016,seconds-t));return clone(state.player);},
    select:id=>{const o=objById(id);if(!o||isAttachment(o))return false;state.selected=id;updateSelection();return true;},
    pick:(x,y)=>hitObject(x,y)?.instanceId||null,
    frame:()=>{const c=document.createElement('canvas');c.width=W;c.height=H;drawWorld(c.getContext('2d'),{player:false,edit:false});return c.toDataURL('image/png');},
    saveKey:SAVE_KEY,
  };
  init().catch(e=>{errorPanel(e.message);console.error(e);});
})();
