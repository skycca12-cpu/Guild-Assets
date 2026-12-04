/* Sunlit meadow candidate: source atlas sprites, schema-v2 placement document.
 * Standalone local review runtime; no remote calls, production save keys or game activation.
 */
(() => {
  'use strict';
  const B = window.MEADOW_BUNDLE || window.ESTATE_BUNDLE;
  const $ = id => document.getElementById(id);
  const clone = v => JSON.parse(JSON.stringify(v));
  if (!B || !B.document || !Array.isArray(B.assets)) throw new Error('MEADOW_BUNDLE is missing');
  const initial = clone(B.document);
  let doc = clone(initial);
  const assets = new Map(B.assets.map(a => [a.id, a]));
  const collisionExtents = new Map(B.assets.map(a=>[a.id,Object.fromEntries(Object.entries(a.collisionByDirection||{}).map(([dir,bs])=>[dir,bs.length?{
    left:Math.min(...bs.map(b=>b.offsetX)),top:Math.min(...bs.map(b=>b.offsetY)),
    right:Math.max(...bs.map(b=>b.offsetX+b.w)),bottom:Math.max(...bs.map(b=>b.offsetY+b.h)),
  }:null]))]));
  const imageCache = new Map();
  const alphaCache = new Map();
  const W = doc.width * doc.tileSize, H = doc.height * doc.tileSize;
  const SAVE_KEY = 'dungeon-guild:sunlit-meadow-candidate:20261204:story-v1';
  const ELEVATION_VISUAL_OFFSET = B.rendering?.elevationVisualOffsetPx ?? 0;
  const canvas = $('game'), ctx = canvas.getContext('2d', {alpha:false});
  const terrain = document.createElement('canvas'); terrain.width=W; terrain.height=H;
  const tc = terrain.getContext('2d'); tc.imageSmoothingEnabled = false;
  const state = {
    player:{x:doc.spawn.x,y:doc.spawn.y,z:0,facing:'S',moving:false},
    foraged:new Set(),resources:{berry:0},roaming:new Map(),
    edit:false, overview:false, selected:null, keys:new Set(),
    camera:{x:0,y:0,zoom:2,w:640,h:360},
    ready:false, dragging:null, pan:null, toastTimer:null,
    history:[], redo:[], tick:0, saved:false, lastInteraction:null,
  };
  const categories={terrain:'지형',elevation:'절벽·계단',water:'물·다리',nature:'나무·식생',architecture:'건물·구조물',props:'생활 소품',farm:'농사',npc:'인물',creature:'생물',gatherable:'채집',portal_event:'이동·이벤트',fx:'효과'};
  const resourceNames={berry:'산딸기'};
  // Candidate attachment metadata is kept outside the production map schema.
  // Children serialize their parent in `state`; a decorative copy never inherits
  // the original house portal, quest, behavior, or reward binding.
  const ATTACHED='attached:';
  const attachmentGroups=B.attachmentGroups||[];
  const attachmentAssetIds=new Set(attachmentGroups.map(g=>g.childAssetId));
  const parentAssetIds=new Set(attachmentGroups.map(g=>g.parentAssetId));
  const portalBindings=B.portalBindings||[];
  const TERRAIN_STATES=new Set(['terrain-connection','terrain-boundary']);
  const fixedTerrainObjects=initial.objects.filter(o=>TERRAIN_STATES.has(o.state));
  const fixedTerrainIds=new Set(fixedTerrainObjects.map(o=>o.instanceId));
  const fixedTerrainAssetIds=new Set(fixedTerrainObjects.map(o=>o.assetId));
  const initialPortals=new Map(initial.portals.map(p=>[p.id,clone(p)]));
  let instanceSequence=0;
  function isAttachment(o){return attachmentAssetIds.has(o.assetId)||o.state?.startsWith(ATTACHED);}
  function isLockedObject(o){return isAttachment(o)||TERRAIN_STATES.has(o.state)||fixedTerrainAssetIds.has(o.assetId);}
  function isPaletteAsset(a){return !attachmentAssetIds.has(a.id)&&!fixedTerrainAssetIds.has(a.id);}
  function uniqueInstanceId(prefix,d=doc){let id=prefix;while(d.objects.some(o=>o.instanceId===id))id=`${prefix}_${++instanceSequence}`;return id;}
  function syncAttachments(d=doc){
    const parents=new Map(d.objects.filter(o=>parentAssetIds.has(o.assetId)).map(o=>[o.instanceId,o]));
    // Attach original loose children only when metadata identifies them or their
    // exact offset matches. This avoids adopting a nearby unrelated decoration.
    for(const g of attachmentGroups){
      const off=g.offset||{x:0,y:0};
      for(const parent of parents.values()){
        if(parent.assetId!==g.parentAssetId)continue;
        const matching=d.objects.find(o=>o.assetId===g.childAssetId&&o.state===ATTACHED+parent.instanceId);
        if(matching)continue;
        const loose=d.objects.find(o=>o.assetId===g.childAssetId&&!o.state?.startsWith(ATTACHED)&&
          ((g.childInstanceId===o.instanceId&&(!g.parentInstanceId||g.parentInstanceId===parent.instanceId))||
          (Math.abs(o.x-parent.x-off.x)<.01&&Math.abs(o.y-parent.y-off.y)<.01)));
        if(loose)loose.state=ATTACHED+parent.instanceId;
      }
    }
    d.objects=d.objects.filter(o=>!attachmentAssetIds.has(o.assetId)||(o.state?.startsWith(ATTACHED)&&parents.has(o.state.slice(ATTACHED.length))));
    for(const g of attachmentGroups){
      const off=g.offset||{x:0,y:0},asset=assets.get(g.childAssetId);if(!asset)continue;
      for(const parent of parents.values()){
        if(parent.assetId!==g.parentAssetId)continue;
        let child=d.objects.find(o=>o.assetId===g.childAssetId&&o.state===ATTACHED+parent.instanceId);
        if(!child){
          const template=initial.objects.find(o=>o.assetId===g.childAssetId);
          child=template?clone(template):{assetId:g.childAssetId,assetVersion:asset.version,layerGroup:asset.layerGroup};
          child.instanceId=uniqueInstanceId(`${parent.instanceId}_${g.role||'attachment'}`,d);d.objects.push(child);
        }
        child.state=ATTACHED+parent.instanceId;child.x=parent.x+off.x;child.y=parent.y+off.y;child.z=parent.z;child.solid=false;
        child.direction=asset.supportedDirections.includes(parent.direction)?parent.direction:asset.supportedDirections[0];
        if(asset.allowFlipX&&parent.flipX!==undefined)child.flipX=parent.flipX;else delete child.flipX;
        d.objects=d.objects.filter(o=>o===child||o.assetId!==g.childAssetId||o.state!==ATTACHED+parent.instanceId);
      }
    }
    for(const binding of portalBindings){
      const parent=d.objects.find(o=>o.instanceId===binding.parentInstanceId),template=initialPortals.get(binding.portalId);
      if(!parent){d.portals=d.portals.filter(p=>p.id!==binding.portalId);continue;}
      if(!template)continue;
      let portal=d.portals.find(p=>p.id===binding.portalId);if(!portal){portal=clone(template);d.portals.push(portal);}
      const off=binding.offset||{x:0,y:0};portal.x=clamp(parent.x+off.x,0,W);portal.y=clamp(parent.y+off.y,0,H);
    }
  }
  function movePlacement(o,x,y){
    const offsets=[{x:0,y:0},...attachmentGroups.filter(g=>g.parentAssetId===o.assetId).map(g=>g.offset||{x:0,y:0}),...portalBindings.filter(b=>b.parentInstanceId===o.instanceId).map(b=>b.offset||{x:0,y:0})];
    const nx=clamp(x,Math.max(...offsets.map(p=>-p.x)),Math.min(...offsets.map(p=>W-p.x))),ny=clamp(y,Math.max(...offsets.map(p=>-p.y)),Math.min(...offsets.map(p=>H-p.y)));
    if(o.roamArea){const a=o.roamArea;a.x=clamp(a.x+nx-o.x,0,W-(a.w??a.width));a.y=clamp(a.y+ny-o.y,0,H-(a.h??a.height));}
    o.x=nx;o.y=ny;o.z=surfaceAt(o.x,o.y).z;state.roaming.delete(o.instanceId);syncAttachments();
  }
  function makeDecorCopy(o){o.state='decor-copy';o.label=`${assets.get(o.assetId)?.name||o.label||'오브젝트'} (장식 배치)`;delete o.entryTarget;delete o.behaviorRef;delete o.questRef;delete o.resourceRef;delete o.roamArea;}
  const refUrl = ref => typeof ref === 'string' ? ref : ref?.url;
  function imageFor(key) { return imageCache.get(key); }
  function assetSprite(a, o={direction:'S'}) {
    return a.directionalSprites?.[o.direction] || a.directionalSprites?.S || {url:a.source.url,rect:a.source.rect};
  }
  function bounds(o,a) {
    return {x:o.x-a.pivot.x,y:o.y-a.pivot.y-(o.z||0)*ELEVATION_VISUAL_OFFSET,w:a.logicalSize.w,h:a.logicalSize.h};
  }
  function boxes(o,a) {
    if(o.solid===false) return [];
    return (a.collisionByDirection?.[o.direction] || a.collisionByDirection?.S || []).map(b=>({x:o.x+b.offsetX,y:o.y+b.offsetY,w:b.w,h:b.h}));
  }
  function visibleObjects() {return state.roaming.size?doc.objects.map(o=>{const p=state.roaming.get(o.instanceId);return p?{...o,x:p.x,y:p.y,z:p.z,direction:p.direction}:o;}):doc.objects;}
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
  function changed() {syncAttachments();doc.revision=(doc.revision||0)+1;doc.status='candidate';doc.updatedAt=new Date().toISOString();state.saved=false;rebuildRequiredVersions();updateSelection();}
  function rebuildRequiredVersions() {doc.requiredAssetVersions=Object.fromEntries([...new Set(doc.objects.map(o=>o.assetId))].map(id=>[id,assets.get(id)?.version||1]));}
  function validateDocument(d) {
    const errors=[];
    if(!d||d.schemaVersion!==2) return ['schemaVersion 2 맵이 아닙니다.'];
    if(d.regionId!=='sunlit_meadow')errors.push('햇살 초원(sunlit_meadow) 맵만 불러올 수 있습니다.');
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
        if(!Number.isInteger(o.z)||o.z<0||o.z>3)errors.push(`잘못된 오브젝트 높이: ${o.instanceId}`);
        if(a&&!a.supportedDirections.includes(o.direction))errors.push(`지원하지 않는 방향: ${o.instanceId}`);
        if(o.flipX!==undefined&&typeof o.flipX!=='boolean')errors.push(`잘못된 반전 값: ${o.instanceId}`);
        if(a&&o.flipX&&!a.allowFlipX)errors.push(`허용되지 않은 좌우 반전: ${o.instanceId}`);
        if((TERRAIN_STATES.has(o.state)||fixedTerrainAssetIds.has(o.assetId))&&!fixedTerrainIds.has(o.instanceId))errors.push(`지형 연결 타일을 독립 배치할 수 없습니다: ${o.instanceId}`);
      }
      for(const fixed of fixedTerrainObjects){
        const o=d.objects.find(o=>o.instanceId===fixed.instanceId);
        if(!o||['assetId','assetVersion','x','y','z','direction','state','solid','flipX','layerGroup'].some(k=>o[k]!==fixed[k]))errors.push(`지형 연결 타일은 이 배치 후보에서 바꿀 수 없습니다: ${fixed.instanceId}`);
      }
    }
    if(!d.spawn||!Number.isFinite(d.spawn.x)||!Number.isFinite(d.spawn.y)||d.spawn.x<0||d.spawn.x>W||d.spawn.y<0||d.spawn.y>H)errors.push('출발 위치가 올바르지 않습니다.');
    if(!Array.isArray(d.portals))errors.push('구역 이동 경계 목록이 없습니다.');
    else for(const p of d.portals)if(!Number.isFinite(p.x)||!Number.isFinite(p.y)||p.x<0||p.x>W||p.y<0||p.y>H||!(p.radiusPx>0))errors.push(`잘못된 이동 경계: ${p.id}`);
    if(!Array.isArray(d.transitions))errors.push('높이 연결 목록이 없습니다.');
    else for(const t of d.transitions){
      const dir={N:[0,-1],E:[1,0],S:[0,1],W:[-1,0]}[t.direction];
      if(!dir||!Number.isInteger(t.cellX)||!Number.isInteger(t.cellY)||t.cellX<0||t.cellX>=d.width||t.cellY<0||t.cellY>=d.height){errors.push(`잘못된 높이 연결: ${t.id}`);continue;}
      const hx=t.cellX+dir[0],hy=t.cellY+dir[1];
      if(hx<0||hx>=d.width||hy<0||hy>=d.height||d.elevation?.[t.cellY*d.width+t.cellX]!==t.from||d.elevation?.[hy*d.width+hx]!==t.to)errors.push(`실제 지형과 다른 높이 연결: ${t.id}`);
    }
    return [...new Set(errors)].slice(0,12);
  }
  function snapshot() {
    return {format:'sunlit-meadow-review-session',version:1,mapRevision:initial.updatedAt,document:clone(doc),foraged:[...state.foraged],resources:clone(state.resources),player:clone(state.player)};
  }
  function restore(s) {
    const d=s.document || s;
    const errs=validateDocument(d);if(errs.length)throw new Error(errs.join('\n'));
    // Atlas terrain belongs to this candidate. Reject a mismatched tile layout instead of silently displaying stale ground.
    for(const k of ['ground','water','path','elevation','transitions'])if(JSON.stringify(d[k])!==JSON.stringify(initial[k]))throw new Error('이 파일에서는 오브젝트 배치를 불러올 수 있습니다. 다른 지형 레이어는 해당 맵의 아틀라스 데이터가 함께 필요합니다.');
    const next=clone(d);next.status='candidate';syncAttachments(next);
    const previousDoc=doc,previousRoaming=state.roaming;doc=next;state.roaming=new Map();
    const p=s.player;
    const proposed=p&&Number.isFinite(p.x)&&Number.isFinite(p.y)&&p.x>0&&p.x<W&&p.y>0&&p.y<H ? {...state.player,...p} : {...state.player,x:doc.spawn.x,y:doc.spawn.y};
    const safe=nearestSafePosition(proposed.x,proposed.y,surfaceAt(proposed.x,proposed.y).z);
    if(!safe){doc=previousDoc;state.roaming=previousRoaming;throw new Error('이 배치에는 안전하게 걸을 수 있는 위치가 없습니다.');}
    rebuildRequiredVersions();state.player={...proposed,...safe};
    state.foraged=new Set(Array.isArray(s.foraged)?s.foraged.filter(id=>doc.objects.some(o=>o.instanceId===id)&&B.interactions?.[id]?.kind==='forage'):[]);
    state.resources={berry:Number.isInteger(s.resources?.berry)&&s.resources.berry>=0?s.resources.berry:0};
    state.selected=null;state.history=[];state.redo=[];setCounts();updateSelection();
  }
  function save() {
    try {localStorage.setItem(SAVE_KEY,JSON.stringify(snapshot()));state.saved=true;toast('이 후보의 배치와 채집 기록를 저장했어요.');return true;}
    catch(e){toast('브라우저 저장이 제한되어 있어요. ‘진행 보관 파일’로 저장해 주세요.',6000);return false;}
  }
  function loadSaved() {
    try {const raw=localStorage.getItem(SAVE_KEY);if(!raw)return false;const s=JSON.parse(raw);if(s.mapRevision!==initial.updatedAt)return false;restore(s);state.saved=true;return true;}
    catch(e){toast('저장된 후보를 읽지 못해 처음 배치로 열었어요.',5000);return false;}
  }
  function download(text,name,type='application/json') {
    const blob=new Blob([text],{type});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
  }
  function exportMap() {rebuildRequiredVersions();download(JSON.stringify(doc,null,2),'sunlit-meadow-map.json');toast('현재 배치를 맵 JSON으로 내보냈어요.');}
  function exportSession() {download(JSON.stringify(snapshot(),null,2),'sunlit-meadow-progress.json');toast('배치·채집·위치를 진행 파일로 보관했어요.');}
  const DIRS={N:[0,-1],E:[1,0],S:[0,1],W:[-1,0]};
  function surfaceAt(x,y){
    const cx=clamp(Math.floor(x/doc.tileSize),0,doc.width-1),cy=clamp(Math.floor(y/doc.tileSize),0,doc.height-1),i=cy*doc.width+cx;
    return {cx,cy,z:doc.elevation[i]||0,water:doc.water[i],path:doc.path[i]};
  }
  function allowedEdge(a,b){
    if(a.z===b.z)return true;
    // Transition (cellX,cellY) is the lower cell; direction points to the
    // immediately adjacent upper cell. Only that physical edge is traversable.
    return doc.transitions.some(t=>{
      const dir=DIRS[t.direction];if(!dir)return false;
      const bx=t.cellX+dir[0],by=t.cellY+dir[1];
      return (a.cx===t.cellX&&a.cy===t.cellY&&b.cx===bx&&b.cy===by&&a.z===t.from&&b.z===t.to)||
        (b.cx===t.cellX&&b.cy===t.cellY&&a.cx===bx&&a.cy===by&&b.z===t.from&&a.z===t.to);
    });
  }
  function compatibleSurface(a,b){
    if(a.z===b.z)return true;
    const dx=Math.abs(a.cx-b.cx),dy=Math.abs(a.cy-b.cy);
    if(dx+dy===1)return allowedEdge(a,b);
    if(dx===1&&dy===1){
      const p=surfaceAt((a.cx+.5)*doc.tileSize,(b.cy+.5)*doc.tileSize),q=surfaceAt((b.cx+.5)*doc.tileSize,(a.cy+.5)*doc.tileSize);
      return (allowedEdge(a,p)&&allowedEdge(p,b))||(allowedEdge(a,q)&&allowedEdge(q,b));
    }
    return false;
  }
  function isBlocked(x,y,r=5,from=null,ignoreId=null){
    if(x<r+1||y<r+1||x>W-r-1||y>H-r-1)return {blocked:true,reason:'bounds'};
    const target=surfaceAt(x,y);
    if(from&&!compatibleSurface(surfaceAt(from.x,from.y),target))return {blocked:true,reason:'elevation'};
    // Check the player's feet, not just the center tile. Diagonal approaches
    // cannot clip a lake corner or hang over an unconnected cliff edge.
    for(const [dx,dy] of [[0,0],[-r,-r],[r,-r],[-r,r],[r,r]]){
      const sample=surfaceAt(x+dx,y+dy);
      if(sample.water!=='none'&&sample.path!=='wood_bridge'&&sample.path!=='stone_bridge')return {blocked:true,reason:'water'};
      if(!compatibleSurface(target,sample))return {blocked:true,reason:'elevation'};
    }
    for(const base of doc.objects){
      const pos=state.roaming.get(base.instanceId),o=pos?{...base,x:pos.x,y:pos.y,z:pos.z,direction:pos.direction}:base;
      if(o.instanceId===ignoreId||(o.z||0)!==target.z)continue;
      const a=assets.get(o.assetId);if(!a)continue;
      const ext=collisionExtents.get(o.assetId)?.[o.direction]||collisionExtents.get(o.assetId)?.S;
      if(!ext||x+r<=o.x+ext.left||x-r>=o.x+ext.right||y+r<=o.y+ext.top||y-r>=o.y+ext.bottom)continue;
      for(const b of boxes(o,a))if(x+r>b.x&&x-r<b.x+b.w&&y+r>b.y&&y-r<b.y+b.h)return {blocked:true,reason:'object',instanceId:o.instanceId};
    }
    return {blocked:false,z:target.z};
  }
  function canStep(fromX,fromY,toX,toY,r=5,ignoreId=null){
    const steps=Math.max(1,Math.ceil(Math.hypot(toX-fromX,toY-fromY)/2));let prev={x:fromX,y:fromY};
    for(let i=1;i<=steps;i++){
      const x=fromX+(toX-fromX)*i/steps,y=fromY+(toY-fromY)*i/steps;
      const result=isBlocked(x,y,r,prev,ignoreId);if(result.blocked)return result;prev={x,y};
    }
    return {blocked:false,z:surfaceAt(toX,toY).z};
  }
  function nearestSafePosition(x,y,preferredZ){
    const current=isBlocked(x,y);if(!current.blocked)return {x,y,z:current.z};
    const candidates=[];
    for(let cy=1;cy<doc.height-1;cy++)for(let cx=1;cx<doc.width-1;cx++){
      const px=(cx+.5)*doc.tileSize,py=(cy+.5)*doc.tileSize,z=doc.elevation[cy*doc.width+cx]||0;
      candidates.push({x:px,y:py,z,score:(px-x)**2+(py-y)**2+(z===preferredZ?0:W*W+H*H)});
    }
    candidates.sort((a,b)=>a.score-b.score);
    for(const p of candidates)if(!isBlocked(p.x,p.y).blocked)return {x:p.x,y:p.y,z:p.z};
    return null;
  }
  function updateRoaming(dt){
    if(!dt||state.edit)return;
    for(const cfg of B.roaming||[]){
      const o=objById(cfg.instanceId),area=o?.roamArea;if(!o||!area)continue;
      const w=area.w??area.width,h=area.h??area.height;if(!(w>0&&h>0))continue;
      let p=state.roaming.get(o.instanceId);
      if(!p){p={x:o.x,y:o.y,z:o.z||0,direction:o.direction,seed:(cfg.seed||1)>>>0,target:null,pause:0};state.roaming.set(o.instanceId,p);}
      if(p.pause>0){p.pause-=dt;continue;}
      const rand=()=>{p.seed=(1664525*p.seed+1013904223)>>>0;return p.seed/4294967296;};
      if(!p.target)p.target={x:area.x+6+rand()*Math.max(0,w-12),y:area.y+6+rand()*Math.max(0,h-12)};
      const dx=p.target.x-p.x,dy=p.target.y-p.y,d=Math.hypot(dx,dy);
      if(d<2){p.target=null;p.pause=1+rand()*3;continue;}
      const distance=Math.min(d,(cfg.speed||7)*dt),x=p.x+dx/d*distance,y=p.y+dy/d*distance;
      if(surfaceAt(x,y).z!==p.z||isBlocked(x,y,4,p,o.instanceId).blocked||Math.hypot(x-state.player.x,y-state.player.y)<14){p.target=null;p.pause=.5+rand();continue;}
      p.x=x;p.y=y;
      const dir=Math.abs(dx)>Math.abs(dy)?(dx>0?'E':'W'):(dy>0?'S':'N'),a=assets.get(o.assetId);
      if(a.supportedDirections.includes(dir))p.direction=dir;
    }
  }
  function move(dx,dy,dt) {
    const length=Math.hypot(dx,dy);if(!length)return;
    dx/=length;dy/=length;
    const speed=state.keys.has('Shift')?122:82;
    const steps=Math.max(1,Math.ceil(speed*dt/2)),sx=dx*speed*dt/steps,sy=dy*speed*dt/steps;
    state.player.facing=Math.abs(dx)>Math.abs(dy)?(dx>0?'E':'W'):(dy>0?'S':'N');
    for(let i=0;i<steps;i++){
      let b=isBlocked(state.player.x+sx,state.player.y,5,state.player);
      if(!b.blocked){state.player.x+=sx;state.player.z=b.z;}
      b=isBlocked(state.player.x,state.player.y+sy,5,state.player);
      if(!b.blocked){state.player.y+=sy;state.player.z=b.z;}
    }
  }
  function interactionFor(o){
    const explicit=B.interactions?.[o.instanceId];
    // This meadow has no land-clearing or tree-felling prototype. Only explicitly
    // authored interactions are active; decorative copies get no inherited quest.
    if(!explicit||explicit.kind==='clear')return null;
    return explicit;
  }
  function nearestInteraction() {
    let best=null,bestD=38;
    for(const o of visibleObjects()){
      if((o.z||0)!==state.player.z)continue;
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
      if(p){toast(`${p.label} — 다음 구역으로 이어지는 경계입니다. 이 파일에는 햇살 초원만 담겨 있어요.`,4500);return {kind:'portal-boundary',id:p.id};}
      toast('조금 더 가까이 다가가 보세요.');return null;
    }
    const {o,a,interaction:i}=n;
    if(i.kind==='forage'){
      if(state.foraged.has(o.instanceId)){toast('이 산딸기는 이미 살펴보고 채집했어요.');state.lastInteraction={kind:'forage-depleted',instanceId:o.instanceId};return state.lastInteraction;}
      state.foraged.add(o.instanceId);state.resources.berry+=(Number.isInteger(i.amount)&&i.amount>0?i.amount:1);
      setCounts();state.saved=false;toast(i.text||'산딸기를 찾았어요. 후보 안의 채집 기록에만 남습니다.');
    }else toast(i.text||o.label||a.name,6000);
    state.lastInteraction={kind:i.kind,instanceId:o.instanceId};return state.lastInteraction;
  }
  function drawSprite(context,o,a,opacity=1) {
    const s=assetSprite(a,o),img=imageFor(s.url||a.source.url);if(!img)return;
    const b=bounds(o,a),r=s.rect||a.source.rect||{x:0,y:0,w:img.naturalWidth,h:img.naturalHeight};
    const flip=Boolean(a.allowFlipX&&(o.flipX??s.flipX));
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
    const x=Math.round(state.player.x-dw/2),y=Math.round(state.player.y-dh-(state.player.z||0)*ELEVATION_VISUAL_OFFSET+offset);
    context.drawImage(img,(f%cols)*fw,Math.floor(f/cols)*fh,fw,fh,x,y,dw,dh);
  }
  function drawWorld(context,opts={}) {
    context.imageSmoothingEnabled=false;
    context.drawImage(terrain,0,0);
    const os=visibleObjects();
    for(const o of os){const a=assets.get(o.assetId);if(a?.renderPass==='ground')drawSprite(context,o,a);}
    const sortable=os.filter(o=>{const a=assets.get(o.assetId);return a&&a.renderPass!=='ground'&&a.renderPass!=='foreground';}).map(o=>({o,y:o.y,z:o.z||0}));
    if(opts.player!==false)sortable.push({player:true,y:state.player.y,z:state.player.z});
    sortable.sort((a,b)=>a.y-b.y||a.z-b.z||(a.player?1:-1));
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
      if(!state.edit){state.camera.x=clamp(state.player.x-vw/2,0,Math.max(0,W-vw));state.camera.y=clamp(state.player.y-vh*(B.rendering?.cameraPlayerYRatio??.62),0,Math.max(0,H-vh));}
      else{state.camera.x=clamp(state.camera.x,0,Math.max(0,W-vw));state.camera.y=clamp(state.camera.y,0,Math.max(0,H-vh));}
    }
  }
  function clamp(v,min,max){return Math.max(min,Math.min(max,v));}
  function frame(t) {
    const dt=Math.min(.04,(t-(state.tick||t))/1000);state.tick=t;
    state.player.moving=false;
    if(state.ready&&!state.edit&&$('intro').classList.contains('hidden')){
      const k=state.keys,dx=(k.has('d')||k.has('D')||k.has('ArrowRight')?1:0)-(k.has('a')||k.has('A')||k.has('ArrowLeft')?1:0),dy=(k.has('s')||k.has('S')||k.has('ArrowDown')?1:0)-(k.has('w')||k.has('W')||k.has('ArrowUp')?1:0);
      state.player.moving=Boolean(dx||dy);if(dx||dy)move(dx,dy,dt);updateRoaming(dt);
    }
    if(state.ready){
      cameraUpdate();const dpr=Math.min(devicePixelRatio||1,2),r=canvas.getBoundingClientRect();
      if(canvas.width!==Math.floor(r.width*dpr)||canvas.height!==Math.floor(r.height*dpr)){canvas.width=Math.floor(r.width*dpr);canvas.height=Math.floor(r.height*dpr);}
      ctx.setTransform(1,0,0,1,0,0);ctx.fillStyle='#1a2c1c';ctx.fillRect(0,0,canvas.width,canvas.height);
      const c=state.camera;ctx.setTransform(c.zoom*dpr,0,0,c.zoom*dpr,-Math.round(c.x*c.zoom)*dpr,-Math.round(c.y*c.zoom)*dpr);ctx.imageSmoothingEnabled=false;
      drawWorld(ctx,{edit:state.edit,player:true});
      const n=!state.edit?nearestInteraction():null;
      $('context').style.display=n?'block':'none';
      if(n)$('context').textContent=`E  ${n.interaction.kind==='forage'?(state.foraged.has(n.o.instanceId)?'채집한 자리':'산딸기 채집'):'살펴보기'} · ${n.o.label||n.a.name}`;
    }
    requestAnimationFrame(frame);
  }
  function eventWorld(e){const r=canvas.getBoundingClientRect();return{x:(e.clientX-r.left)/state.camera.zoom+state.camera.x,y:(e.clientY-r.top)/state.camera.zoom+state.camera.y};}
  function hitObject(x,y) {
    const sorted=visibleObjects().slice().sort((a,b)=>b.y-a.y||(b.z||0)-(a.z||0));
    for(const o of sorted){
      const a=assets.get(o.assetId);if(!a||isLockedObject(o))continue;const b=bounds(o,a);
      if(x<b.x||y<b.y||x>b.x+b.w||y>b.y+b.h)continue;
      const s=assetSprite(a,o),key=s.url||a.source.url,img=imageFor(key);if(!img)continue;
      const r=s.rect||a.source.rect||{x:0,y:0,w:img.naturalWidth,h:img.naturalHeight};
      let u=(x-b.x)/b.w;if(Boolean(a.allowFlipX&&(o.flipX??s.flipX)))u=1-u;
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
    $('rotate-btn').disabled=!o||isLockedObject(o)||a.supportedDirections.length<2;
    $('rotate-btn').title=o&&a.supportedDirections.length<2?'이 원본에는 다른 방향 이미지가 없습니다.':'';
    $('flip-btn').disabled=!o||!a.allowFlipX;
    $('undo-btn').disabled=state.history.length===0;$('redo-btn').disabled=state.redo.length===0;
  }
  function setEdit(on){
    if(!on){
      const safe=nearestSafePosition(state.player.x,state.player.y,state.player.z);
      if(!safe){toast('걸을 공간이 없습니다. 배치 편집에서 통로를 먼저 열어 주세요.',6500);return false;}
      if(Math.hypot(safe.x-state.player.x,safe.y-state.player.y)>.1)toast('겹친 배치에서 가까운 안전한 자리로 옮겼어요.');
      Object.assign(state.player,safe);
    }
    state.edit=on;state.keys.clear();$('editor').classList.toggle('open',on);$('edit-btn').classList.toggle('active',on);$('edit-btn').textContent=on?'걷기 모드':'배치 편집';
    $('help').innerHTML=on?'클릭·드래그 배치 &nbsp; <kbd>Space</kbd>+드래그 화면 이동 &nbsp; <kbd>Delete</kbd> 삭제':'<kbd>WASD</kbd><kbd>↑↓←→</kbd> 이동 &nbsp; <kbd>E</kbd> 살펴보기·채집 &nbsp; <kbd>Shift</kbd> 달리기';
    updateSelection();canvas.focus();return true;
  }
  function duplicate(){const o=objById(state.selected);if(!o||isLockedObject(o))return;checkpoint();const n=clone(o);n.instanceId=uniqueInstanceId(`${o.assetId}_copy_${Date.now().toString(36)}`);n.x=clamp(n.x+16,0,W);n.y=clamp(n.y+16,0,H);n.z=surfaceAt(n.x,n.y).z;makeDecorCopy(n);doc.objects.push(n);state.selected=n.instanceId;changed();}
  function removeSelected(){const o=objById(state.selected);if(!o||isLockedObject(o))return;checkpoint();doc.objects=doc.objects.filter(x=>x.instanceId!==o.instanceId&&x.state!==ATTACHED+o.instanceId);state.selected=null;changed();}
  function rotate(){const o=objById(state.selected);if(!o||isLockedObject(o))return;const a=assets.get(o.assetId),dirs=a.supportedDirections.filter(d=>a.directionalSprites[d]);if(dirs.length<2){toast('이 원본에는 다른 방향 이미지가 없습니다.');return;}checkpoint();o.direction=dirs[(dirs.indexOf(o.direction)+1)%dirs.length];changed();}
  function populatePalette(){
    const cats=[...new Set(B.assets.filter(isPaletteAsset).map(a=>a.category))];for(const c of cats){const o=document.createElement('option');o.value=c;o.textContent=categories[c]||c;$('palette-category').append(o);}
    updatePalette();
  }
  function updatePalette(){const select=$('palette');select.textContent='';for(const a of B.assets.filter(a=>isPaletteAsset(a)&&($('palette-category').value==='all'||a.category===$('palette-category').value))){const o=document.createElement('option');o.value=a.id;o.textContent=a.name;select.append(o);}if(select.options.length)select.selectedIndex=0;}
  function addAsset(){const a=assets.get($('palette').value);if(!a||!isPaletteAsset(a))return;checkpoint();const viewW=(canvas.clientWidth-304)/state.camera.zoom;const x=clamp(Math.round((state.camera.x+viewW/2)/16)*16,0,W),y=clamp(Math.round((state.camera.y+state.camera.h/2)/16)*16,0,H);const o={instanceId:uniqueInstanceId(`${a.id}_placed_${Date.now().toString(36)}`),assetId:a.id,assetVersion:a.version,x,y,z:0,direction:a.supportedDirections[0],layerGroup:a.layerGroup};o.z=surfaceAt(o.x,o.y).z;makeDecorCopy(o);doc.objects.push(o);state.selected=o.instanceId;changed();toast('새 에셋을 화면 가운데에 놓았어요.');}
  function photo(){const c=document.createElement('canvas');c.width=W;c.height=H;const p=c.getContext('2d');drawWorld(p,{player:false,edit:false});c.toBlob(blob=>{const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='sunlit-meadow-map.png';a.click();setTimeout(()=>URL.revokeObjectURL(url),2500);});}
  $('start-btn').onclick=()=>{$('intro').classList.add('hidden');canvas.focus();};
  $('info-btn').onclick=()=>{$('intro').classList.remove('hidden');state.keys.clear();};
  $('overview-btn').onclick=()=>{state.overview=!state.overview;$('overview-btn').textContent=state.overview?'가까이 보기':'전체 보기';$('overview-btn').classList.toggle('active',state.overview);};
  $('edit-btn').onclick=()=>setEdit(!state.edit);$('save-btn').onclick=save;$('photo-btn').onclick=photo;
  $('export-btn').onclick=exportMap;$('session-export-btn').onclick=exportSession;
  $('import-btn').onclick=()=>$('load-input').click();
  $('load-input').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{const s=JSON.parse(await f.text());restore(s);toast('초원 배치를 불러왔어요.');}catch(err){toast(err.message,9000);}e.target.value='';};
  $('reset-btn').onclick=()=>{if(!confirm('현재 후보의 배치와 채집 기록을 처음 상태로 되돌릴까요? 정식 게임 세이브와는 무관합니다.'))return;doc=clone(initial);syncAttachments();state.foraged.clear();state.resources={berry:0};state.roaming.clear();state.player={x:doc.spawn.x,y:doc.spawn.y,z:surfaceAt(doc.spawn.x,doc.spawn.y).z,facing:'S',moving:false};state.history=[];state.redo=[];state.selected=null;try{localStorage.removeItem(SAVE_KEY);}catch{}setCounts();updateSelection();toast('처음 초원으로 되돌렸어요.');};
  $('rotate-btn').onclick=rotate;$('duplicate-btn').onclick=duplicate;$('delete-btn').onclick=removeSelected;
  $('flip-btn').onclick=()=>{const o=objById(state.selected);if(!o||isLockedObject(o)||!assets.get(o.assetId).allowFlipX)return;checkpoint();o.flipX=!o.flipX;changed();};
  $('position-btn').onclick=()=>{const o=objById(state.selected);if(!o||isLockedObject(o))return;const x=Number($('edit-x').value),y=Number($('edit-y').value);if(!Number.isFinite(x)||!Number.isFinite(y))return;checkpoint();movePlacement(o,x,y);changed();};
  $('undo-btn').onclick=()=>{if(!state.history.length)return;state.redo.push(clone(doc));doc=state.history.pop();syncAttachments();state.selected=null;state.saved=false;updateSelection();};
  $('redo-btn').onclick=()=>{if(!state.redo.length)return;state.history.push(clone(doc));doc=state.redo.pop();syncAttachments();state.selected=null;state.saved=false;updateSelection();};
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
    syncAttachments();state.player.z=surfaceAt(state.player.x,state.player.y).z;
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
    state.ready=true;$('loading').classList.add('hidden');if(restored)toast('마지막으로 저장한 초원을 불러왔어요.');
    requestAnimationFrame(frame);
  }
  window.meadowTest={
    ready:()=>state.ready,
    snapshot:()=>({document:clone(doc),player:clone(state.player),foraged:[...state.foraged],resources:clone(state.resources),imageCount:imageCache.size,errors:[],selected:state.selected,edit:state.edit,overview:state.overview,lastInteraction:clone(state.lastInteraction),camera:clone(state.camera)}),
    collision:(x,y,from)=>isBlocked(x,y,5,from),
    canStep,terrainAt:surfaceAt,
    roaming:()=>Object.fromEntries([...state.roaming].map(([id,p])=>[id,clone(p)])),
    nearby:()=>{const n=nearestInteraction();return n?{instanceId:n.o.instanceId,...n.interaction}:null;},
    interact,save,restore,
    exportDocument:()=>clone(doc),
    validate:()=>validateDocument(doc),
    warp:(x,y)=>{const b=isBlocked(x,y);if(b.blocked)return b;state.player.x=x;state.player.y=y;state.player.z=b.z;return {blocked:false};},
    move:(dx,dy,seconds)=>{for(let t=0;t<seconds;t+=.016)move(dx,dy,Math.min(.016,seconds-t));return clone(state.player);},
    select:id=>{const o=objById(id);if(!o||isLockedObject(o))return false;state.selected=id;updateSelection();return true;},
    pick:(x,y)=>hitObject(x,y)?.instanceId||null,
    frame:()=>{const c=document.createElement('canvas');c.width=W;c.height=H;drawWorld(c.getContext('2d'),{player:false,edit:false});return c.toDataURL('image/png');},
    saveKey:SAVE_KEY,
  };
  window.estateTest=window.meadowTest; // Backward-compatible local test harness alias.
  init().catch(e=>{errorPanel(e.message);console.error(e);});
})();
