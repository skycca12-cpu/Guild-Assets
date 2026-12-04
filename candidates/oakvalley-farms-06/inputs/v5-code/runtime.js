/* Oakvalley V5 owner review candidate: isolated scene extension, direct-2x source renderer.
 * Standalone local review runtime; no remote calls, production save keys or game activation.
 */
(() => {
  'use strict';
  const WORLD=window.WORLD_BUNDLE;
  if(!WORLD?.regions)throw new Error('WORLD_BUNDLE regions are missing.');
  let regionId=WORLD.startRegion||Object.keys(WORLD.regions)[0];
  let B=WORLD.regions[regionId];
  const $ = id => document.getElementById(id);
  const clone = v => JSON.parse(JSON.stringify(v));
  if (!B || !B.document || !Array.isArray(B.assets)) throw new Error('Starting region bundle is missing');
  let initial = clone(B.document);
  let doc = clone(initial);
  let assets = new Map(B.assets.map(a => [a.id, a]));
  const makeCollisionExtents=list=>new Map(list.map(a=>[a.id,Object.fromEntries(Object.entries(a.collisionByDirection||{}).map(([dir,bs])=>[dir,bs.length?{
    left:Math.min(...bs.map(b=>b.offsetX)),top:Math.min(...bs.map(b=>b.offsetY)),
    right:Math.max(...bs.map(b=>b.offsetX+b.w)),bottom:Math.max(...bs.map(b=>b.offsetY+b.h)),
  }:null]))]));
  let collisionExtents=makeCollisionExtents(B.assets);
  let collisionIndex=new Map(),collisionIndexDocument=null,collisionIndexDirty=true,mobileCollisionIds=new Set();
  const imageCache = new Map();
  const alphaCache = new Map();
  let W = doc.width * doc.tileSize, H = doc.height * doc.tileSize;
  const SAVE_KEY = 'dungeon-guild:oakvalley-v5:20261204:source-quests-v1';
  let regionSessions={};
  let worldStory={},worldElapsed=0,guardianAttempt=null,casting=null;
  const quests=window.WorldQuestBridge.create(WORLD);
  let activeDialog=null;
  let ELEVATION_VISUAL_OFFSET = B.rendering?.elevationVisualOffsetPx ?? 0;
  const canvas = $('game'), ctx = canvas.getContext('2d', {alpha:false});
  const terrain = document.createElement('canvas'); terrain.width=W; terrain.height=H;
  const tc = terrain.getContext('2d'); tc.imageSmoothingEnabled = false;
  const state = {
    player:{x:doc.spawn.x,y:doc.spawn.y,z:0,facing:'S',moving:false},
    foraged:new Set(),removed:new Set(),acted:new Set(),collectedAt:{},vineHits:{},resources:{},roaming:new Map(),lastTransition:null,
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
  let attachmentGroups=B.attachmentGroups||[];
  let attachmentAssetIds=new Set(attachmentGroups.map(g=>g.childAssetId));
  let parentAssetIds=new Set(attachmentGroups.map(g=>g.parentAssetId));
  let portalBindings=B.portalBindings||[];
  const TERRAIN_STATES=new Set(['terrain-connection','terrain-boundary']);
  let fixedTerrainObjects=initial.objects.filter(o=>TERRAIN_STATES.has(o.state));
  let fixedTerrainIds=new Set(fixedTerrainObjects.map(o=>o.instanceId));
  let fixedTerrainAssetIds=new Set(fixedTerrainObjects.map(o=>o.assetId));
  let initialPortals=new Map(initial.portals.map(p=>[p.id,clone(p)]));
  let instanceSequence=0;
  function isAttachment(o){return attachmentAssetIds.has(o.assetId)||o.state?.startsWith(ATTACHED);}
  function isGuardianObject(o){return (B.guardians||[]).some(g=>g.instanceId===o.instanceId);}
  function isLockedObject(o){return isAttachment(o)||TERRAIN_STATES.has(o.state)||fixedTerrainAssetIds.has(o.assetId)||isGuardianObject(o);}
  function isPaletteAsset(a){return !attachmentAssetIds.has(a.id)&&!fixedTerrainAssetIds.has(a.id)&&!(B.guardians||[]).some(g=>initial.objects.find(o=>o.instanceId===g.instanceId)?.assetId===a.id);}
  function uniqueInstanceId(prefix,d=doc){let id=prefix;while(d.objects.some(o=>o.instanceId===id))id=`${prefix}_${++instanceSequence}`;return id;}
  function syncAttachments(d=doc){
    collisionIndexDirty=true;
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
  function visibleObjects() {return doc.objects.filter(o=>!state.removed.has(o.instanceId)).map(o=>{const p=state.roaming.get(o.instanceId);return p?{...o,x:p.x,y:p.y,z:p.z,direction:p.direction}:o;});}
  function collisionCandidates(x,y,r){
    if(collisionIndexDirty||collisionIndexDocument!==doc){
      collisionIndex=new Map();mobileCollisionIds=new Set([...(B.roaming||[]),...(B.guardians||[])].map(v=>v.instanceId));
      for(const o of doc.objects){
        if(o.solid===false||mobileCollisionIds.has(o.instanceId))continue;
        const ext=collisionExtents.get(o.assetId)?.[o.direction]||collisionExtents.get(o.assetId)?.S;if(!ext)continue;
        for(let cy=Math.floor((o.y+ext.top)/64);cy<=Math.floor((o.y+ext.bottom)/64);cy++)for(let cx=Math.floor((o.x+ext.left)/64);cx<=Math.floor((o.x+ext.right)/64);cx++){const key=`${cx},${cy}`;if(!collisionIndex.has(key))collisionIndex.set(key,[]);collisionIndex.get(key).push(o);}
      }
      collisionIndexDocument=doc;collisionIndexDirty=false;
    }
    const candidates=new Map();
    for(let cy=Math.floor((y-r)/64);cy<=Math.floor((y+r)/64);cy++)for(let cx=Math.floor((x-r)/64);cx<=Math.floor((x+r)/64);cx++)for(const o of collisionIndex.get(`${cx},${cy}`)||[])if(!state.removed.has(o.instanceId))candidates.set(o.instanceId,o);
    for(const id of mobileCollisionIds){const original=objById(id);if(!original||state.removed.has(id))continue;const p=state.roaming.get(id);candidates.set(id,p?{...original,x:p.x,y:p.y,z:p.z,direction:p.direction}:original);}
    return candidates.values();
  }
  function objById(id) {return doc.objects.find(o=>o.instanceId===id);}
  function errorPanel(message) {
    $('loading').classList.add('hidden');
    const p=$('load-error');p.style.display='block';p.textContent='';
    const h=document.createElement('h2');h.textContent='맵을 불러오지 못했습니다';p.append(h);
    const pre=document.createElement('pre');pre.style.whiteSpace='pre-wrap';pre.textContent=message;p.append(pre);
  }
  function toast(s,ms=3200) { $('toast').textContent=s;$('toast').classList.add('visible');clearTimeout(state.toastTimer);state.toastTimer=setTimeout(()=>$('toast').classList.remove('visible'),ms); }
  function setCounts(){state.resources=quests.getInventory();const eco=quests.getEconomy();$('count-text').textContent=`${Object.entries(state.resources).filter(([,n])=>n>0).length}종 · ${eco.gold}G · ${eco.exp} 경험치`;}
  function checkpoint() {state.history.push(clone(doc));if(state.history.length>40)state.history.shift();state.redo=[];}
  function changed() {syncAttachments();doc.revision=(doc.revision||0)+1;doc.status='candidate';doc.updatedAt=new Date().toISOString();state.saved=false;rebuildRequiredVersions();updateSelection();}
  function rebuildRequiredVersions() {doc.requiredAssetVersions=Object.fromEntries([...new Set(doc.objects.map(o=>o.assetId))].map(id=>[id,assets.get(id)?.version||1]));}
  function validateDocument(d) {
    const errors=[];
    if(!d||d.schemaVersion!==2) return ['schemaVersion 2 맵이 아닙니다.'];
    if(d.regionId!==initial.regionId)errors.push(`현재 지역(${initial.regionId})의 맵만 불러올 수 있습니다.`);
    if(d.width!==90||d.height!==63||d.tileSize!==16)errors.push('90×63 타일, 16px 맵 규격이 아닙니다.');
    for(const key of ['ground','water','path','elevation'])if(!Array.isArray(d[key])||d[key].length!==5670)errors.push(`${key} 레이어 크기가 맞지 않습니다.`);
    if(!Array.isArray(d.objects))errors.push('오브젝트 목록이 없습니다.');
    else {
      const ids=new Set();
      for(const o of d.objects){
        if(ids.has(o.instanceId))errors.push(`중복 ID: ${o.instanceId}`);ids.add(o.instanceId);
        const a=assets.get(o.assetId);
        if(!a)errors.push(`이 파일에 없는 에셋: ${o.assetId}`);
        if(a&&o.assetVersion!==a.version)errors.push(`현재 등록 버전과 다른 에셋: ${o.instanceId}`);
        if(a&&d.requiredAssetVersions?.[o.assetId]!==a.version)errors.push(`필수 에셋 버전이 맞지 않습니다: ${o.assetId}`);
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
      for(const guardian of B.guardians||[]){const original=initial.objects.find(o=>o.instanceId===guardian.instanceId),current=d.objects.find(o=>o.instanceId===guardian.instanceId);if(!original||!current||['assetId','x','y','z','direction','solid'].some(k=>current[k]!==original[k]))errors.push(`순찰 수호상은 이 배치 후보에서 바꿀 수 없습니다: ${guardian.instanceId}`);}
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
  function snapshot(){storeCurrentRegion();return {format:'connected-world-review-session',version:1,worldId:WORLD.id,worldRevision:WORLD.revision||1,activeRegionId:regionId,regions:clone(regionSessions),quests:quests.snapshot(),story:clone(worldStory),elapsed:worldElapsed};}
  function compactSession(full){
    const compact={...full,format:'connected-world-review-compact',regions:{}};
    const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b),fixedLayers=new Set(['ground','water','path','elevation','transitions','objects','portals']);
    for(const [id,r]of Object.entries(full.regions)){
      const base=WORLD.regions[id].document,baseObjects=new Map(base.objects.map(o=>[o.instanceId,o])),currentIds=new Set(r.document.objects.map(o=>o.instanceId));
      const metadata={};for(const [key,value]of Object.entries(r.document))if(!fixedLayers.has(key)&&!same(value,base[key]))metadata[key]=clone(value);
      const delta={metadata,objects:r.document.objects.filter(o=>!same(o,baseObjects.get(o.instanceId))).map(clone),removedObjectIds:base.objects.filter(o=>!currentIds.has(o.instanceId)).map(o=>o.instanceId)};
      if(!same(r.document.portals,base.portals))delta.portals=clone(r.document.portals);
      const {document:unused,...progress}=r;compact.regions[id]={...progress,mapDelta:delta};
    }
    return compact;
  }
  function expandSession(compact){
    const full={...compact,format:'connected-world-review-session',regions:{}};
    for(const [id,r]of Object.entries(compact.regions||{})){
      if(!WORLD.regions[id])throw new Error(`이 후보에 없는 지역 저장: ${id}`);
      const delta=r.mapDelta;if(!delta||!Array.isArray(delta.objects)||!Array.isArray(delta.removedObjectIds))throw new Error('오브젝트 변경 기록이 올바르지 않습니다.');
      const metadata=delta.metadata||{};if(['ground','water','path','elevation','transitions','objects','portals'].some(k=>Object.hasOwn(metadata,k)))throw new Error('고정 지형을 변경한 저장은 읽을 수 없습니다.');
      const base=clone(WORLD.regions[id].document),removed=new Set(delta.removedObjectIds),changed=new Map();
      for(const o of delta.objects){if(!o||typeof o.instanceId!=='string'||changed.has(o.instanceId)||removed.has(o.instanceId))throw new Error('중복되거나 잘못된 오브젝트 변경 기록입니다.');changed.set(o.instanceId,clone(o));}
      base.objects=base.objects.filter(o=>!removed.has(o.instanceId)).map(o=>{const next=changed.get(o.instanceId);changed.delete(o.instanceId);return next||o;});
      base.objects.push(...changed.values());Object.assign(base,clone(metadata));if(delta.portals!==undefined)base.portals=clone(delta.portals);
      const {mapDelta:unused,...progress}=r;full.regions[id]={...progress,document:base};
    }
    return full;
  }
  function restoreMap(s) {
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
    // A placement-only import must not replenish already claimed resources or
    // erase quest action proofs. A full world progress file uses restore above.
    state.foraged=new Set((Array.isArray(s.foraged)?s.foraged:[...state.foraged]).filter(id=>doc.objects.some(o=>o.instanceId===id)));
    state.removed=new Set((Array.isArray(s.removed)?s.removed:[...state.removed]).filter(id=>doc.objects.some(o=>o.instanceId===id)));
    state.acted=new Set(Array.isArray(s.acted)?s.acted:[...state.acted]);
    state.selected=null;state.history=[];state.redo=[];setCounts();updateSelection();
  }
  function save() {
    try {localStorage.setItem(SAVE_KEY,JSON.stringify(compactSession(snapshot())));state.saved=true;toast('모든 지역 배치·소지품·퀘스트 진행을 이 후보에 저장했어요.');return true;}
    catch(e){toast('브라우저 저장이 제한되어 있어요. ‘진행 보관 파일’로 저장해 주세요.',6000);return false;}
  }
  function loadSaved() {
    try {const raw=localStorage.getItem(SAVE_KEY);if(!raw)return false;const s=JSON.parse(raw);if(s.worldId!==WORLD.id||s.worldRevision!==(WORLD.revision||1))return false;restore(s);state.saved=true;return true;}
    catch(e){toast('저장된 후보를 읽지 못해 처음 배치로 열었어요.',5000);return false;}
  }
  function download(text,name,type='application/json') {
    const blob=new Blob([text],{type});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
  }
  function exportMap() {rebuildRequiredVersions();download(JSON.stringify(doc,null,2),`${regionId}-map.json`);toast('현재 배치를 맵 JSON으로 내보냈어요.');}
  function exportSession() {download(JSON.stringify(snapshot(),null,2),'connected-world-progress.json');toast('배치·채집·위치를 진행 파일로 보관했어요.');}
  function assignRegion(id){
    if(!WORLD.regions[id])throw new Error(`이 후보에 없는 지역: ${id}`);
    regionId=id;B=WORLD.regions[id];initial=clone(B.document);W=initial.width*initial.tileSize;H=initial.height*initial.tileSize;
    assets=new Map(B.assets.map(a=>[a.id,a]));collisionExtents=makeCollisionExtents(B.assets);ELEVATION_VISUAL_OFFSET=B.rendering?.elevationVisualOffsetPx??0;
    attachmentGroups=B.attachmentGroups||[];attachmentAssetIds=new Set(attachmentGroups.map(g=>g.childAssetId));parentAssetIds=new Set(attachmentGroups.map(g=>g.parentAssetId));portalBindings=B.portalBindings||[];
    fixedTerrainObjects=initial.objects.filter(o=>TERRAIN_STATES.has(o.state));fixedTerrainIds=new Set(fixedTerrainObjects.map(o=>o.instanceId));fixedTerrainAssetIds=new Set(fixedTerrainObjects.map(o=>o.assetId));initialPortals=new Map(initial.portals.map(p=>[p.id,clone(p)]));
  }
  function storeCurrentRegion(){regionSessions[regionId]={document:clone(doc),foraged:[...state.foraged],removed:[...state.removed],acted:[...state.acted],collectedAt:clone(state.collectedAt),vineHits:clone(state.vineHits),player:clone(state.player),guardianAttempt:clone(guardianAttempt),guardianPositions:Object.fromEntries((B.guardians||[]).filter(g=>state.roaming.has(g.instanceId)).map(g=>[g.instanceId,clone(state.roaming.get(g.instanceId))]))};}
  function paintTerrain(){
    if(!(B.terrainDraws||[]).length)throw new Error(`원본 지형 배치가 없습니다: ${regionId}`);
    terrain.width=W;terrain.height=H;tc.imageSmoothingEnabled=false;
    for(const t of B.terrainDraws){const img=imageFor(t.image);if(!img)throw new Error(`지형 이미지가 없습니다: ${t.image}`);const r=t.rect||{x:0,y:0,w:img.naturalWidth,h:img.naturalHeight};tc.drawImage(img,r.x,r.y,r.w,r.h,t.x,t.y,t.w,t.h);}
  }
  function regionName(id){return WORLD.regions[id]?.document?.settings?.name||WORLD.regions[id]?.name||id;}
  function updateRegionTitle(){const name=regionName(regionId);$('region-title').textContent=name;$('place-title').textContent=name;$('region-caption').textContent=B.subtitle||B.story?.subtitle||'이어지는 길, 이어지는 이야기';}
  function enterRegion(id,spawn,options={}){
    const previous=regionId;if(options.store!==false)storeCurrentRegion();
    assignRegion(id);const s=regionSessions[id];doc=clone(s?.document||initial);syncAttachments();
    const errs=validateDocument(doc);if(errs.length)throw new Error(errs.join('\n'));
    state.foraged=new Set(s?.foraged||[]);state.removed=new Set(s?.removed||[]);state.acted=new Set(s?.acted||[]);state.collectedAt=clone(s?.collectedAt||{});state.vineHits=clone(s?.vineHits||{});state.roaming.clear();
    const p=spawn||(options.restorePlayer?s?.player:null)||doc.spawn,safe=nearestSafePosition(p.x,p.y,surfaceAt(p.x,p.y).z);if(!safe)throw new Error(`걸을 수 있는 입구가 없습니다: ${id}`);
    state.player={...state.player,...safe,facing:options.facing||p.facing||'S',moving:false};state.keys.clear();state.history=[];state.redo=[];state.selected=null;state.dragging=null;state.pan=null;state.edit=false;casting=null;
    $('editor').classList.remove('open');$('edit-btn').classList.remove('active');$('edit-btn').textContent='배치 편집';closePanels();
    paintTerrain();updateRegionTitle();populatePalette();updateSelection();setCounts();resetGuardians(Boolean(options.portalId));
    if(options.restorePlayer&&s?.guardianAttempt?.regionId===id){guardianAttempt=clone(s.guardianAttempt);for(const [key,p]of Object.entries(s.guardianPositions||{}))if((B.guardians||[]).some(g=>g.instanceId===key)&&Number.isFinite(p.x)&&Number.isFinite(p.y))state.roaming.set(key,clone(p));}
    state.lastTransition={from:previous,to:id,portalId:options.portalId||null};
    if(options.emitVisit!==false){for(const target of new Set([id,...(B.visitTargets||[])]))dispatchAction({type:'visit_zone',targetId:target,amount:1},{kind:'region-entry',from:previous,portalId:options.portalId||null});}
    return {ok:true,regionId:id,player:clone(state.player)};
  }
  function restore(s){
    if(s?.format==='connected-world-review-compact')s=expandSession(s);
    if(s?.format!=='connected-world-review-session')return restoreMap(s);
    if(s.worldId!==WORLD.id||s.worldRevision!==(WORLD.revision||1)||!WORLD.regions[s.activeRegionId])throw new Error('현재 세계 후보와 다른 진행 파일입니다.');
    const old=snapshot(),oldRegion=regionId,oldDoc=doc;
    try{
      for(const [id,r]of Object.entries(s.regions||{})){
        assignRegion(id);const errs=validateDocument(r.document);if(errs.length)throw new Error(errs.join('\n'));
        for(const k of ['ground','water','path','elevation','transitions'])if(JSON.stringify(r.document[k])!==JSON.stringify(initial[k]))throw new Error(`${id}: 원본 지형 데이터가 다릅니다.`);
        if((r.removed||[]).some(id=>fixedTerrainIds.has(id)||(B.guardians||[]).some(g=>g.instanceId===id)))throw new Error('고정 지형이나 순찰 수호상을 삭제한 진행 파일은 읽을 수 없습니다.');
      }
      quests.restore(s.quests);regionSessions=clone(s.regions||{});worldStory=clone(s.story||{});worldElapsed=Number.isFinite(s.elapsed)&&s.elapsed>=0?s.elapsed:0;
      enterRegion(s.activeRegionId,null,{store:false,restorePlayer:true,emitVisit:false});
    }catch(e){quests.restore(old.quests);regionSessions=old.regions;worldStory=old.story;worldElapsed=old.elapsed;assignRegion(oldRegion);doc=oldDoc;enterRegion(oldRegion,null,{store:false,restorePlayer:true,emitVisit:false});throw e;}
  }
  function hasStoryFlag(flag){return worldStory[flag]===true||quests.hasFlag(flag);}
  function conditionReason(i){
    for(const f of i.requiresStoryFlags||[])if(!hasStoryFlag(f))return i.lockedText||({villagerCluesHeard:'마을 사람이나 게시판에서 숲길의 단서를 먼저 들어 주세요.',deepForestClue:'깊은 숲에 남은 봉인의 기록을 먼저 찾아 주세요.',altarSealDisarmed:'수호상들의 감시를 피해 봉인부터 해제해야 합니다.',vinesClearedFlag:'길을 막은 덩굴부터 베어내야 합니다.'}[f]||'이 장소와 이어지는 단서를 먼저 확인해 주세요.');
    if(i.requiresObjective){const r=i.requiresObjective,p=quests.snapshot().state.quests[r.questId];if((p?.objectiveCounts?.[r.objectiveId]||0)<(r.minCount||1))return i.lockedText||'먼저 의뢰에 적힌 준비를 마쳐 주세요.';}
    if(i.requiresAnyItem&&!i.requiresAnyItem.some(id=>(quests.getInventory()[id]||0)>0))return i.lockedText||'알맞은 도구가 필요합니다.';
    if(i.requiresQuest&&quests.status(i.requiresQuest)!=='completed')return '선행 의뢰를 마쳐야 합니다.';
    return null;
  }
  function nearestPortal(){return doc.portals.filter(p=>Math.hypot(p.x-state.player.x,p.y-state.player.y)<p.radiusPx&&surfaceAt(p.x,p.y).z===state.player.z).sort((a,b)=>Math.hypot(a.x-state.player.x,a.y-state.player.y)-Math.hypot(b.x-state.player.x,b.y-state.player.y))[0]||null;}
  function portalTargetSpawn(p){
    const spawn={x:p.targetSpawnX,y:p.targetSpawnY},target=WORLD.regions[p.targetRegionId];
    if(!target||!p.targetPortalId)return spawn;
    const original=target.document.portals.find(v=>v.id===p.targetPortalId);
    const currentDocument=p.targetRegionId===regionId?doc:(regionSessions[p.targetRegionId]?.document||target.document);
    const current=currentDocument.portals.find(v=>v.id===p.targetPortalId);
    if(original&&current&&Number.isFinite(current.x)&&Number.isFinite(current.y)){
      // A building can move in the candidate editor. Preserve its authored exit
      // offset while following this particular reciprocal door, including after
      // a save restored from inside that building. No official registry changes.
      spawn.x+=current.x-original.x;spawn.y+=current.y-original.y;
    }
    return spawn;
  }
  function travelPortal(p){
    if(!p)return {ok:false,reason:'not_at_portal'};
    if(p.requireStoryFlag&&!hasStoryFlag(p.requireStoryFlag)){toast(p.lockedText||'이 길을 열 단서나 의뢰를 먼저 확인해 주세요.');return {ok:false,reason:'story_gate',required:p.requireStoryFlag};}
    if(p.questGate&&quests.status(p.questGate.questId)!==(p.questGate.status||'completed')){toast('이 길과 연결된 선행 의뢰를 먼저 마쳐 주세요.');return {ok:false,reason:'quest_gate'};}
    if(!WORLD.regions[p.targetRegionId]){toast('이 구역은 아직 실행 후보에 포함되지 않았습니다.');return {ok:false,reason:'missing_region'};}
    const result=enterRegion(p.targetRegionId,portalTargetSpawn(p),{portalId:p.id,facing:p.direction});toast(`${regionName(regionId)}에 도착했어요.`);return result;
  }
  function dispatchAction(action,proof){
    // G19's original helper unconditionally marks evasion. The candidate accepts
    // its altar objective only after the actual guardian challenge succeeds.
    if(action?.type==='talk_npc'&&action.targetId==='broken_altar_clue'&&proof?.kind!=='seal_disarmed')return {blocked:true,reason:'guardian_challenge_required'};
    const result=quests.action(action,{regionId,...proof});state.saved=false;setCounts();
    if(result.autoClaims?.length)toast(result.autoClaims.map(r=>r.message).join('\n'),6500);
    else if(result.newlyReadyQuestIds?.length)toast('의뢰 목표를 마쳤어요. 의뢰인을 찾아가 보세요.',4500);
    return result;
  }
  function modalOpen(){return ['intro','journal','npc-dialog','world-map'].some(id=>!$(id).classList.contains('hidden'));}
  function closePanels(){for(const id of ['intro','journal','npc-dialog','world-map'])$(id).classList.add('hidden');activeDialog=null;state.keys.clear();canvas.focus();}
  function appendText(parent,tag,text,cls){const e=document.createElement(tag);e.textContent=text;if(cls)e.className=cls;parent.append(e);return e;}
  function addButton(parent,id,label,fn,disabled=false){const b=document.createElement('button');b.id=id;b.textContent=label;b.disabled=disabled;b.onclick=()=>{if(!b.disabled)fn();};parent.append(b);return b;}
  function showJournal(){
    closePanels();$('journal').classList.remove('hidden');const list=$('quest-list');list.textContent='';
    const labels={locked:'선행 조건',available:'받을 수 있는 의뢰',active:'진행 중',ready_to_claim:'보고할 수 있음',completed:'완료'};
    for(const q of quests.list()){
      const card=appendText(list,'section','',`quest-card ${q.status}`);appendText(card,'h3',q.spec.title.ko);appendText(card,'p',labels[q.status]);
      for(const o of q.spec.objectives)appendText(card,'p',`${o.label.ko}  ${q.progress[o.id]||0}/${o.requiredCount}`,'quest-objective');
      if(q.status==='locked')appendText(card,'p',q.blockedReasons.join(' · '),'muted');
      const binding=WORLD.questBindings?.[q.spec.id];if(binding?.regionId)appendText(card,'p',`수락: ${regionName(binding.regionId)}${binding.turnInRegionId?` · 진행·보고: ${regionName(binding.turnInRegionId)}`:''}`,'muted');
      if(q.spec.id==='q_g03_lilith_broken_altar')appendText(card,'p',worldStory.altarSealDisarmed?'수호상 감시를 피하고 봉인을 해제했습니다.':'깊은 숲 단서 → 제단의 두 수호상 감시를 피해 봉인에 접근해야 합니다.','muted');
    }
    const heldFeatures=WORLD.heldQuestFeatures||(WORLD.sourceStory?.unimplemented||[]).map(text=>text.includes('G17')?{title:'하롤드의 멧돼지 의뢰',reason:'원본 멧돼지 PNG와 전투가 준비되지 않아 진행할 수 없습니다.'}:text.includes('mine')?{title:'지하 광산',reason:'이번 연결본은 입구까지 제공하며 지하 탐험은 본편 시스템 연결이 남아 있습니다.'}:{title:'정식 게임 적용',reason:'별도 검수와 승인이 필요합니다.'});
    for(const held of heldFeatures)appendText(list,'p',`${held.title||held.id}: ${held.reason||held.status}`,'held-note');
    const inv=$('inventory-list');inv.textContent='';for(const [id,n]of Object.entries(quests.getInventory()).filter(([,n])=>n>0))appendText(inv,'p',`${WORLD.itemNames?.[id]||id} ×${n}`);
    appendText(inv,'p',`${quests.getEconomy().gold}G · 경험치 ${quests.getEconomy().exp} (이 후보의 기록)`);
  }
  function openWorldMap(){closePanels();$('world-map').classList.remove('hidden');const list=$('region-list');list.textContent='';for(const [id,r]of Object.entries(WORLD.regions)){const e=appendText(list,'section','',id===regionId?'current-region':'');appendText(e,'h3',regionName(id));appendText(e,'p',id===regionId?'현재 위치':regionSessions[id]?'방문함':'아직 방문하지 않음');appendText(e,'p',(r.document.portals||[]).map(p=>regionName(p.targetRegionId)).join(' · '));}}
  function npcStillNear(){if(!activeDialog||activeDialog.regionId!==regionId)return false;const n=nearestInteraction();return n?.o.instanceId===activeDialog.instanceId;}
  function openNpc(o,i){
    closePanels();activeDialog={regionId,instanceId:o.instanceId,npcId:i.npcId};$('npc-dialog').classList.remove('hidden');$('npc-title').textContent=o.label||assets.get(o.assetId)?.name||i.npcId;$('npc-text').textContent=i.text||'무엇이 궁금한가요?';
    const holder=$('npc-actions');holder.textContent='';
    for(const item of i.shopItems||[]){const row=appendText(holder,'section','', 'npc-quest');appendText(row,'h3',`${item.label||WORLD.itemNames?.[item.itemId]||item.itemId} · ${item.priceGold}G`);if(item.balanceStatus==='provisional')appendText(row,'p','원본의 잠정 가격입니다.','muted');addButton(row,`shop-buy-${item.itemId}`,'구입하기',()=>{if(!npcStillNear())return;const r=quests.buy(item,{regionId,instanceId:o.instanceId,source:item.source});toast(r.message||r.reason);state.saved=false;setCounts();openNpc(o,i);});}
    const ids=i.questIds||quests.list().filter(q=>q.spec.giverNpcId===i.npcId||quests.canTurnIn(q.spec.id,i.npcId)).map(q=>q.spec.id);
    for(const id of ids){const q=quests.spec(id);if(!q)continue;const status=quests.status(id),block=appendText(holder,'section','', 'npc-quest');appendText(block,'h3',q.title.ko);
      const refresh=(result)=>{toast(result.message||({items_missing:'필요한 의뢰 물품이 부족합니다.',objectives_incomplete:'의뢰 목표를 더 확인해 주세요.',already_claimed:'이미 보상을 받은 의뢰입니다.'}[result.reason]||result.reason||'진행을 기록했어요.'),5000);state.saved=false;setCounts();openNpc(o,i);};
      if(status==='available'&&q.giverNpcId===i.npcId){appendText(block,'p',q.dialogue.offer.ko);addButton(block,`quest-accept-${id}`,'의뢰 받기',()=>{if(npcStillNear())refresh(quests.accept(id,i.npcId));});}
      else if(status==='active'){appendText(block,'p',q.dialogue.inProgress.ko);if(q.objectives.some(v=>v.actionType==='deliver_item')&&quests.canTurnIn(id,i.npcId))addButton(block,`quest-deliver-${id}`,'의뢰 물품 전달',()=>{if(npcStillNear())refresh(quests.deliver(id,i.npcId));});}
      else if(status==='ready_to_claim'&&quests.canTurnIn(id,i.npcId)){appendText(block,'p',q.dialogue.complete.ko);addButton(block,`quest-claim-${id}`,'완료 보고 · 보상 받기',()=>{if(npcStillNear())refresh(quests.grant(id,i.npcId));});}
      else if(status==='completed')appendText(block,'p',q.dialogue.complete.ko);
      else appendText(block,'p',quests.list().find(v=>v.spec.id===id).blockedReasons.join(' · ')||'다른 의뢰인에게 받을 수 있습니다.','muted');
    }
  }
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
    const epsilon=1e-7; // Exact edge contact remains passable after floating-point movement.
    if(x<r+1||y<r+1||x>W-r-1||y>H-r-1)return {blocked:true,reason:'bounds'};
    const target=surfaceAt(x,y);
    for(const zone of B.collisionZones||[])if((zone.z===undefined||zone.z===target.z)&&x+r>zone.x+epsilon&&x-r<zone.x+zone.w-epsilon&&y+r>zone.y+epsilon&&y-r<zone.y+zone.h-epsilon)return {blocked:true,reason:zone.reason||'collision-zone',zoneId:zone.id};
    if(from&&!compatibleSurface(surfaceAt(from.x,from.y),target))return {blocked:true,reason:'elevation'};
    // Check the player's feet, not just the center tile. Diagonal approaches
    // cannot clip a lake corner or hang over an unconnected cliff edge.
    for(const [dx,dy] of [[0,0],[-r,-r],[r,-r],[-r,r],[r,r]]){
      const sample=surfaceAt(x+dx,y+dy);
      if(sample.water!=='none'&&sample.path!=='wood_bridge'&&sample.path!=='stone_bridge')return {blocked:true,reason:'water'};
      if(!compatibleSurface(target,sample))return {blocked:true,reason:'elevation'};
    }
    for(const o of collisionCandidates(x,y,r)){
      if(o.instanceId===ignoreId||(o.z||0)!==target.z)continue;
      const a=assets.get(o.assetId);if(!a)continue;
      const ext=collisionExtents.get(o.assetId)?.[o.direction]||collisionExtents.get(o.assetId)?.S;
      if(!ext||x+r<=o.x+ext.left||x-r>=o.x+ext.right||y+r<=o.y+ext.top||y-r>=o.y+ext.bottom)continue;
      for(const b of boxes(o,a))if(x+r>b.x+epsilon&&x-r<b.x+b.w-epsilon&&y+r>b.y+epsilon&&y-r<b.y+b.h-epsilon)return {blocked:true,reason:'object',instanceId:o.instanceId};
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
    // Only authored interactions are active; decorative copies get no inherited
    // quest, resource reward, door, or story flag.
    if(!explicit)return null;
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
  function collectInteraction(o,i){
    const cooldown=Number(i.cooldownSeconds)||0,last=state.collectedAt[o.instanceId];
    if(state.foraged.has(o.instanceId)&&(!cooldown||worldElapsed-last<cooldown)){toast(cooldown?'조금 지나면 다시 채집할 수 있어요.':'이미 챙긴 자리입니다.');return {kind:'resource-depleted',instanceId:o.instanceId};}
    const itemId=i.resourceId||i.itemId||(i.kind==='forage'&&regionId==='sunlit_meadow'?'wild_berry':i.resource);
    if(!itemId){toast('이 자원의 원본 아이템 연결은 아직 준비되지 않았습니다.');return {kind:'unimplemented',instanceId:o.instanceId};}
    const amount=Number.isInteger(i.amount)&&i.amount>0?i.amount:1;
    const action=i.action||(i.actionType?{type:i.actionType,targetId:i.targetId||regionId,amount:1}:i.kind==='forage'?{type:'forage',targetId:regionId,amount:1}:null);
    const result=quests.collect(itemId,amount,action,{regionId,instanceId:o.instanceId,kind:'physical-collection'});
    if(result.ok){state.foraged.add(o.instanceId);state.collectedAt[o.instanceId]=worldElapsed;if(i.removeOnCollect&&!isLockedObject(o))state.removed.add(o.instanceId);state.saved=false;setCounts();toast(`${WORLD.itemNames?.[itemId]||o.label||itemId} ×${amount}`);}
    return {kind:i.kind,instanceId:o.instanceId,itemId,amount,...result};
  }
  function runAction(o,i,key=o.instanceId){
    const blocked=conditionReason(i);if(blocked){toast(blocked,5500);return {ok:false,reason:'condition',instanceId:o.instanceId};}
    if(i.once&&state.acted.has(key)){toast(i.alreadyText||'이미 확인한 내용입니다.');return {ok:false,reason:'already_acted',instanceId:o.instanceId};}
    const result=i.action?dispatchAction(i.action,{kind:'physical-interaction',instanceId:o.instanceId}):{};
    if(result.blocked){toast('먼저 제단의 두 수호상을 피하고 봉인을 해제해야 합니다.');return {ok:false,...result};}
    if(i.storyFlag||i.setStoryFlag)worldStory[i.storyFlag||i.setStoryFlag]=true;
    if(i.once)state.acted.add(key);if(i.removeOnCollect&&!isLockedObject(o))state.removed.add(o.instanceId);
    if(i.text)toast(i.text,6500);state.saved=false;setCounts();return {ok:true,kind:i.kind||'action',instanceId:o.instanceId,...result};
  }
  function strikeVine(o,i){
    const blocked=conditionReason(i);if(blocked){toast(blocked,5500);return {kind:'vine-blocked',instanceId:o.instanceId};}
    const required=i.hitsRequired||3,current=Math.min(required,(state.vineHits[o.instanceId]||0)+1);state.vineHits[o.instanceId]=current;
    if(current>=required){worldStory[i.setStoryFlag||'vinesClearedFlag']=true;state.acted.add(o.instanceId);for(const id of i.removeInstanceIds||[o.instanceId])if(!fixedTerrainIds.has(id))state.removed.add(id);toast('덩굴을 세 번 베어 길을 열었습니다. 이 후보 안에서 다음 지역으로 이동할 수 있어요.',6000);}
    else toast(`덩굴을 베어내는 중… ${current}/${required}`);
    state.saved=false;return {kind:'vine',instanceId:o.instanceId,hits:current,cleared:current>=required};
  }
  function interact(){
    if(state.edit||!state.ready||modalOpen())return null;
    if(casting){toast('찌를 던졌습니다. 잠시 기다려 주세요.');return null;}
    const n=nearestInteraction(),portal=nearestPortal();
    if(portal&&(!n||Math.hypot(portal.x-state.player.x,portal.y-state.player.y)<n.d-1)){const result=travelPortal(portal);state.lastInteraction={kind:'portal',portalId:portal.id,...result};return state.lastInteraction;}
    if(!n){const p=nearestPortal();if(p){const result=travelPortal(p);state.lastInteraction={kind:'portal',portalId:p.id,...result};return state.lastInteraction;}toast('조금 더 가까이 다가가 보세요.');return null;}
    const {o,a,interaction:i}=n;let result;
    const blocked=conditionReason(i);if(blocked){toast(blocked,6000);state.lastInteraction={kind:'interaction-blocked',instanceId:o.instanceId,reason:blocked};return state.lastInteraction;}
    if(i.kind==='npc'||i.kind==='shop'){
      dispatchAction({type:'talk_npc',targetId:i.npcId,amount:1},{kind:'npc-talk',instanceId:o.instanceId});
      if(i.onTalk)runAction(o,i.onTalk,`npc-talk:${o.instanceId}`);
      openNpc(o,i);result={kind:'npc',instanceId:o.instanceId,npcId:i.npcId};
    }else if(i.kind==='door'&&i.portalId){const p=doc.portals.find(p=>p.id===i.portalId);result={kind:'portal',portalId:i.portalId,...travelPortal(p)};}
    else if(['forage','resource','clear','mine'].includes(i.kind))result=collectInteraction(o,i);
    else if(i.kind==='action'||i.kind==='landmark')result=runAction(o,i);
    else if(i.kind==='vine')result=strikeVine(o,i);
    else if(i.kind==='seal')result=trySeal(o,i);
    else if(i.kind==='fishing'&&i.fishPool?.length){casting={regionId,instanceId:o.instanceId,remaining:i.castSeconds??.55,interaction:i};toast('찌를 던졌어요…');result={kind:'fishing-cast',instanceId:o.instanceId};}
    else{toast(i.text||o.label||a.name,6000);result={kind:i.kind,instanceId:o.instanceId};}
    state.lastInteraction=result;return result;
  }
  function updateCast(dt){
    if(!casting)return;casting.remaining-=dt;if(casting.remaining>0)return;
    const c=casting;casting=null;if(c.regionId!==regionId)return;
    const pool=c.interaction.fishPool.filter(p=>p.weight>0),sum=pool.reduce((n,p)=>n+p.weight,0);let roll=Math.random()*sum,selected=pool[0];
    for(const p of pool){roll-=p.weight;if(roll<=0){selected=p;break;}}
    if(!selected)return;
    quests.collect(selected.itemId,1,c.interaction.action||{type:'forage',targetId:regionId,amount:1},{kind:'timed-source-fishing',regionId,instanceId:c.instanceId});
    setCounts();state.saved=false;state.lastInteraction={kind:'fishing-catch',instanceId:c.instanceId,itemId:selected.itemId,amount:1};toast(`낚시 성공 · ${WORLD.itemNames?.[selected.itemId]||selected.itemId} ×1`);
  }
  function resetGuardians(viaPortal){
    for(const g of B.guardians||[]){const o=objById(g.instanceId);if(!o)continue;state.roaming.set(o.instanceId,{x:o.x,y:o.y,z:o.z||0,direction:o.direction,pathIndex:0});}
    guardianAttempt=(B.guardians||[]).length?{regionId,enteredViaPortal:viaPortal,walked:0,frames:0,movedById:{},startedAt:worldElapsed}:null;
  }
  function guardianLineOfSight(g,p){
    const d=Math.hypot(p.x-g.x,p.y-g.y),steps=Math.max(1,Math.ceil(d/4));
    for(let i=1;i<steps;i++){const x=g.x+(p.x-g.x)*i/steps,y=g.y+(p.y-g.y)*i/steps;
      for(const o of visibleObjects()){
        if(o.instanceId===g.instanceId||(B.guardians||[]).some(v=>v.instanceId===o.instanceId)||o.solid===false||(o.z||0)!==p.z)continue;
        const a=assets.get(o.assetId);if(!a)continue;
        for(const b of boxes(o,a))if(x>b.x&&x<b.x+b.w&&y>b.y&&y<b.y+b.h)return false;
      }
    }return true;
  }
  function observingGuardian(){
    for(const cfg of B.guardians||[]){const o=objById(cfg.instanceId),p=state.roaming.get(cfg.instanceId)||o;if(!p||p.z!==state.player.z)continue;
      if(Math.hypot(p.x-state.player.x,p.y-state.player.y)<(cfg.detectRadius||88)&&guardianLineOfSight({...p,instanceId:cfg.instanceId},state.player))return cfg.instanceId;
    }return null;
  }
  function guardianDetected(id){
    const safe=nearestSafePosition(doc.spawn.x,doc.spawn.y,surfaceAt(doc.spawn.x,doc.spawn.y).z);if(safe)Object.assign(state.player,safe);
    worldStory.guardianDetections=(worldStory.guardianDetections||0)+1;
    guardianAttempt={regionId,enteredViaPortal:Boolean(guardianAttempt?.enteredViaPortal),walked:0,frames:0,movedById:{},startedAt:worldElapsed};state.keys.clear();
    toast('수호상이 기척을 알아챘습니다. 입구로 물러났어요. 돌기둥 뒤를 이용해 다시 접근해 보세요.',6000);state.lastInteraction={kind:'guardian-detected',guardianId:id};
  }
  function updateGuardians(dt){
    if(!(B.guardians||[]).length||worldStory.altarSealDisarmed)return;
    if(guardianAttempt&&dt>0)guardianAttempt.frames++;
    for(const cfg of B.guardians){
      const p=state.roaming.get(cfg.instanceId),o=objById(cfg.instanceId);if(!p||!o||!cfg.path?.length)continue;
      const raw=cfg.path[p.pathIndex%cfg.path.length],target=Array.isArray(raw)?{x:raw[0],y:raw[1]}:raw,dx=target.x-p.x,dy=target.y-p.y,d=Math.hypot(dx,dy);
      if(d<2){p.pathIndex=(p.pathIndex+1)%cfg.path.length;continue;}
      const distance=Math.min(d,(cfg.speed||18)*dt),x=p.x+dx/d*distance,y=p.y+dy/d*distance;
      if(!isBlocked(x,y,4,p,cfg.instanceId).blocked){const moved=Math.hypot(x-p.x,y-p.y);p.x=x;p.y=y;if(guardianAttempt){guardianAttempt.movedById??={};guardianAttempt.movedById[cfg.instanceId]=(guardianAttempt.movedById[cfg.instanceId]||0)+moved;}const dir=Math.abs(dx)>Math.abs(dy)?(dx>0?'E':'W'):(dy>0?'S':'N');if(assets.get(o.assetId).supportedDirections.includes(dir))p.direction=dir;}
    }
    const seen=observingGuardian();if(seen)guardianDetected(seen);
  }
  function trySeal(o,i){
    const blocked=conditionReason(i);if(blocked){toast(blocked,5500);return {kind:'seal-blocked',reason:'missing_clue'};}
    if(worldStory.altarSealDisarmed){const result=dispatchAction(i.action,{kind:'seal_disarmed',proof:worldStory.altarEvasionProof,instanceId:o.instanceId});toast('이미 해제한 봉인의 흔적을 다시 확인했습니다.');return {kind:'seal-already-open',...result};}
    const seen=observingGuardian();if(seen){guardianDetected(seen);return {kind:'seal-blocked',reason:'observed'};}
    const required=B.guardianChallenge?.minApproachDistance??80;
    const realPatrol=(B.guardians||[]).every(g=>objById(g.instanceId)&&!state.removed.has(g.instanceId)&&state.roaming.has(g.instanceId)&&(guardianAttempt?.movedById?.[g.instanceId]||0)>2);
    if((B.guardians||[]).length!==2||!realPatrol||!guardianAttempt?.enteredViaPortal||guardianAttempt.walked<required||guardianAttempt.frames<2){toast('제단 입구에서 직접 들어와 두 수호상의 감시를 피해 접근해야 합니다.');return {kind:'seal-blocked',reason:'no_actual_approach'};}
    const proof={regionId,enteredViaPortal:true,guardianIds:B.guardians.map(g=>g.instanceId),guardianPatrolPx:clone(guardianAttempt.movedById),walkedPx:guardianAttempt.walked,observedFrames:guardianAttempt.frames,startedAt:guardianAttempt.startedAt,finishedAt:worldElapsed};
    worldStory.altarSealDisarmed=true;worldStory.altarEvasionProof=proof;state.saved=false;
    const result=dispatchAction(i.action,{kind:'seal_disarmed',proof,instanceId:o.instanceId});toast(i.text||'두 수호상의 감시를 피해 봉인을 해제했습니다. 리리스의 단서를 확인할 수 있어요.',6500);
    return {...result,kind:'seal-disarmed',proof};
  }
  function stepGame(dt){
    worldElapsed+=dt;updateCast(dt);
    for(const [id,last]of Object.entries(state.collectedAt)){const cooldown=B.interactions?.[id]?.cooldownSeconds;if(cooldown>0&&worldElapsed-last>=cooldown){state.foraged.delete(id);state.removed.delete(id);}}
    const k=state.keys,dx=(k.has('d')||k.has('D')||k.has('ArrowRight')?1:0)-(k.has('a')||k.has('A')||k.has('ArrowLeft')?1:0),dy=(k.has('s')||k.has('S')||k.has('ArrowDown')?1:0)-(k.has('w')||k.has('W')||k.has('ArrowUp')?1:0);
    const before={x:state.player.x,y:state.player.y};state.player.moving=Boolean(!casting&&(dx||dy));if(state.player.moving)move(dx,dy,dt);
    if(guardianAttempt)guardianAttempt.walked+=Math.hypot(state.player.x-before.x,state.player.y-before.y);
    updateRoaming(dt);updateGuardians(dt);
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
      if(!state.edit){
        const desiredX=state.player.x-vw/2,desiredY=state.player.y-vh*(B.rendering?.cameraPlayerYRatio??.62),room=B.cameraBounds;
        if(room&&[room.x,room.y,room.w,room.h].every(Number.isFinite)&&room.w>0&&room.h>0){
          const roomAxis=(desired,start,size,view)=>size<=view?start+(size-view)/2:clamp(desired,start,start+size-view);
          state.camera.x=roomAxis(desiredX,room.x,room.w,vw);state.camera.y=roomAxis(desiredY,room.y,room.h,vh);
        }else{state.camera.x=clamp(desiredX,0,Math.max(0,W-vw));state.camera.y=clamp(desiredY,0,Math.max(0,H-vh));}
      }
      else{state.camera.x=clamp(state.camera.x,0,Math.max(0,W-vw));state.camera.y=clamp(state.camera.y,0,Math.max(0,H-vh));}
    }
  }
  function clamp(v,min,max){return Math.max(min,Math.min(max,v));}
  function frame(t) {
    const dt=Math.min(.04,(t-(state.tick||t))/1000);state.tick=t;
    state.player.moving=false;
    if(state.ready&&!state.edit&&!modalOpen())stepGame(dt);
    if(state.ready){
      cameraUpdate();const dpr=Math.min(devicePixelRatio||1,2),r=canvas.getBoundingClientRect();
      if(canvas.width!==Math.floor(r.width*dpr)||canvas.height!==Math.floor(r.height*dpr)){canvas.width=Math.floor(r.width*dpr);canvas.height=Math.floor(r.height*dpr);}
      ctx.setTransform(1,0,0,1,0,0);ctx.fillStyle='#1a2c1c';ctx.fillRect(0,0,canvas.width,canvas.height);
      const c=state.camera;ctx.setTransform(c.zoom*dpr,0,0,c.zoom*dpr,-Math.round(c.x*c.zoom)*dpr,-Math.round(c.y*c.zoom)*dpr);ctx.imageSmoothingEnabled=false;
      drawWorld(ctx,{edit:state.edit,player:true});
      let n=!state.edit?nearestInteraction():null;const p=!state.edit?nearestPortal():null;if(p&&n&&Math.hypot(p.x-state.player.x,p.y-state.player.y)<n.d-1)n=null;
      $('context').style.display=n||p?'block':'none';
      if(n)$('context').textContent=`E  ${n.interaction.kind==='npc'?'대화':n.interaction.kind==='door'?'문 열기':n.interaction.kind==='vine'?'덩굴 베기':n.interaction.kind==='seal'?'봉인 살펴보기':['resource','forage','mine'].includes(n.interaction.kind)?'채집':'살펴보기'} · ${n.o.label||n.a.name}`;
      else if(p)$('context').textContent=`E  ${p.label||regionName(p.targetRegionId)} 이동`;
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
    $('palette-category').textContent='';const all=document.createElement('option');all.value='all';all.textContent='모든 에셋';$('palette-category').append(all);$('palette-category').value='all';
    const cats=[...new Set(B.assets.filter(isPaletteAsset).map(a=>a.category))];for(const c of cats){const o=document.createElement('option');o.value=c;o.textContent=categories[c]||c;$('palette-category').append(o);}
    updatePalette();
  }
  function updatePalette(){const select=$('palette');select.textContent='';for(const a of B.assets.filter(a=>isPaletteAsset(a)&&($('palette-category').value==='all'||a.category===$('palette-category').value))){const o=document.createElement('option');o.value=a.id;o.textContent=a.name;select.append(o);}if(select.options.length)select.selectedIndex=0;}
  function addAsset(){const a=assets.get($('palette').value);if(!a||!isPaletteAsset(a))return;checkpoint();const viewW=(canvas.clientWidth-304)/state.camera.zoom;const x=clamp(Math.round((state.camera.x+viewW/2)/16)*16,0,W),y=clamp(Math.round((state.camera.y+state.camera.h/2)/16)*16,0,H);const o={instanceId:uniqueInstanceId(`${a.id}_placed_${Date.now().toString(36)}`),assetId:a.id,assetVersion:a.version,x,y,z:0,direction:a.supportedDirections[0],layerGroup:a.layerGroup};o.z=surfaceAt(o.x,o.y).z;makeDecorCopy(o);doc.objects.push(o);state.selected=o.instanceId;changed();toast('새 에셋을 화면 가운데에 놓았어요.');}
  function photo(){const c=document.createElement('canvas');c.width=W;c.height=H;const p=c.getContext('2d');drawWorld(p,{player:false,edit:false});c.toBlob(blob=>{const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=`${regionId}-map.png`;a.click();setTimeout(()=>URL.revokeObjectURL(url),2500);});}
  $('start-btn').onclick=()=>{$('intro').classList.add('hidden');canvas.focus();};
  $('info-btn').onclick=()=>{$('intro').classList.remove('hidden');state.keys.clear();};
  $('overview-btn').onclick=()=>{state.overview=!state.overview;$('overview-btn').textContent=state.overview?'가까이 보기':'전체 보기';$('overview-btn').classList.toggle('active',state.overview);};
  $('edit-btn').onclick=()=>setEdit(!state.edit);$('save-btn').onclick=save;$('photo-btn').onclick=photo;
  $('export-btn').onclick=exportMap;$('session-export-btn').onclick=exportSession;
  $('import-btn').onclick=()=>$('load-input').click();
  $('load-input').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{const s=JSON.parse(await f.text());restore(s);toast('배치와 진행 기록을 불러왔어요.');}catch(err){toast(err.message,9000);}e.target.value='';};
  $('reset-btn').onclick=()=>{if(!confirm('현재 지역의 오브젝트 배치를 원래대로 되돌릴까요? 퀘스트와 채집 기록은 유지됩니다.'))return;doc=clone(initial);syncAttachments();state.roaming.clear();const safe=nearestSafePosition(doc.spawn.x,doc.spawn.y,surfaceAt(doc.spawn.x,doc.spawn.y).z);if(safe)Object.assign(state.player,safe);state.history=[];state.redo=[];state.selected=null;resetGuardians(Boolean(guardianAttempt?.enteredViaPortal));setCounts();updateSelection();toast('현재 지역의 배치를 되돌렸어요.');};
  $('journal-btn').onclick=showJournal;$('journal-close').onclick=closePanels;$('npc-close').onclick=closePanels;$('world-map-btn').onclick=openWorldMap;$('world-map-close').onclick=closePanels;
  $('reset-world-btn').onclick=()=>{if(!confirm('이 세계 후보의 모든 진행을 처음부터 시작할까요? 정식 세이브는 변경하지 않습니다.'))return;quests.reset();regionSessions={};worldStory={};worldElapsed=0;try{localStorage.removeItem(SAVE_KEY);}catch{}enterRegion(WORLD.startRegion,null,{store:false});};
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
    if(e.key==='Escape'){if(modalOpen())closePanels();else if(state.edit)setEdit(false);}if(e.key.toLowerCase()==='j')showJournal();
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
    for(const region of Object.values(WORLD.regions)){
      for(const a of region.assets){keys.add(a.source.url);for(const r of Object.values(a.directionalSprites||{}))keys.add(r.url);}
      for(const t of region.terrainDraws||[])keys.add(t.image);
      if(region.player?.image)keys.add(region.player.image);
    }
    const failures=[];
    await Promise.all([...keys].filter(Boolean).map(key=>new Promise(resolve=>{
      const source=WORLD.images?.[key]||B.images?.[key]||key;
      if(!source.startsWith('data:image/')){failures.push(`포함되지 않은 이미지: ${key}`);resolve();return;}
      const img=new Image();img.onload=()=>{imageCache.set(key,img);resolve();};img.onerror=()=>{failures.push(`PNG 읽기 실패: ${key}`);resolve();};img.src=source;
    })));
    if(failures.length)throw new Error(failures.join('\n'));
    paintTerrain();updateRegionTitle();populatePalette();updateSelection();setCounts();const restored=loadSaved();
    state.ready=true;$('loading').classList.add('hidden');
    if(restored)toast('저장한 세계·배치·퀘스트 진행을 불러왔어요.');
    else dispatchAction({type:'visit_zone',targetId:regionId,amount:1},{kind:'initial-region'});
    requestAnimationFrame(frame);
  }
  window.worldTest={
    ready:()=>state.ready,
    snapshot:()=>({regionId,story:clone(worldStory),questState:quests.snapshot(),guardianAttempt:clone(guardianAttempt),casting:clone(casting),lastTransition:clone(state.lastTransition),removed:[...state.removed],acted:[...state.acted],document:clone(doc),player:clone(state.player),foraged:[...state.foraged],resources:clone(state.resources),imageCount:imageCache.size,errors:[],selected:state.selected,edit:state.edit,overview:state.overview,lastInteraction:clone(state.lastInteraction),camera:clone(state.camera)}),
    collision:(x,y,from)=>isBlocked(x,y,5,from),
    canStep,terrainAt:surfaceAt,
    roaming:()=>Object.fromEntries([...state.roaming].map(([id,p])=>[id,clone(p)])),
    nearby:()=>{const n=nearestInteraction();return n?{instanceId:n.o.instanceId,...n.interaction}:null;},
    interact,save,restore,exportWorld:snapshot,
    advance:seconds=>{for(let t=0;t<seconds;t+=.016)if(!state.edit&&!modalOpen())stepGame(Math.min(.016,seconds-t));},
    portal:()=>nearestPortal()?clone(nearestPortal()):null,
    storyFlag:hasStoryFlag,quests:()=>quests.list(),
    enterRegionForInspection:id=>enterRegion(id,null,{emitVisit:false}),
    observingGuardian,

    exportDocument:()=>clone(doc),
    validate:()=>validateDocument(doc),
    warp:(x,y)=>{const b=isBlocked(x,y);if(b.blocked)return b;state.player.x=x;state.player.y=y;state.player.z=b.z;return {blocked:false};},
    move:(dx,dy,seconds)=>{for(let t=0;t<seconds;t+=.016)move(dx,dy,Math.min(.016,seconds-t));return clone(state.player);},
    select:id=>{const o=objById(id);if(!o||isLockedObject(o))return false;state.selected=id;updateSelection();return true;},
    pick:(x,y)=>hitObject(x,y)?.instanceId||null,
    frame:()=>{const c=document.createElement('canvas');c.width=W;c.height=H;drawWorld(c.getContext('2d'),{player:false,edit:false});return c.toDataURL('image/png');},
    saveKey:SAVE_KEY,
  };
  window.meadowTest=window.worldTest;window.estateTest=window.worldTest; // Local test compatibility aliases.
  init().catch(e=>{errorPanel(e.message);console.error(e);});
})();
