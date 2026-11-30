const $ = id => document.getElementById(id);
const labels = {complete:'완료',active:'제작 중',waiting:'대기',revision:'수정 필요',failed:'실패'};
const source = location.hostname.endsWith('.github.io') ? 'state.json' : 'api/state';
const isPages = source === 'state.json';
const selected = {category:'',item:'',limit:30};
let state, revision='', renderKey='', animation, panelAsset;
const el = (tag,text) => Object.assign(document.createElement(tag),text === undefined ? {} : {textContent:text});
const asset = (item,file) => `assets/${encodeURIComponent(item.id)}/${encodeURIComponent(file)}?v=${item.updated}`;
function choose(item){
  selected.item=item.id;
  render();
  if(innerWidth<900) $('details').scrollIntoView({behavior:'smooth',block:'start'});
}
function button(text, fn, active){
  const b=el('button',text); b.type='button'; b.onclick=fn;
  if(active !== undefined) b.setAttribute('aria-pressed',active);
  return b;
}
function listItem(item){
  const b=button(item.title,()=>choose(item),selected.item===item.id);
  const tag=el('span',labels[item.status]); tag.dataset.state=item.status;
  if(item.work?.frame)b.append(el('small',`${item.action||item.work.action||'작업'} ${item.work.frame}/${item.frames??'—'}번`));
  b.append(tag);
  return b;
}
function updateTime(value){
  return new Intl.DateTimeFormat('ko-KR',{dateStyle:'short',timeStyle:'short'}).format(new Date(value));
}
function render(){
  if(!state)return;
  const {totals,categories,items,briefing}=state;
  const pct=totals.framesTotal ? totals.framesDone/totals.framesTotal*100 : 0;
  $('percent').textContent=pct.toFixed(2)+'%';
  $('overall').value=pct;
  const expansionScope=briefing.expansionScope;
  const hasUnscopedExpansion=expansionScope && (expansionScope.status!=='confirmed' || expansionScope.totalAssets!==expansionScope.registeredAssets);
  $('counts').textContent=`에셋 ${totals.done}/${totals.total} · 프레임 ${totals.framesDone}/${totals.framesTotal}`+(totals.unscoped?` · 규격 확인 ${totals.unscoped}건`:'')+(hasUnscopedExpansion?' · 확장 전체 수량 미확정':'');
  $('updated').textContent=state.generatedAt?'업데이트 '+updateTime(state.generatedAt):'실시간 파일 감시';
  $('categories').replaceChildren(
    button('전체',()=>{selected.category='';selected.limit=30;render();},!selected.category),
    ...Object.entries(categories).map(([category,count])=>{
      const b=button(category,()=>{selected.category=category;selected.limit=30;render();},selected.category===category);
      b.append(el('small',`${count.done}/${count.total} · ${count.framesTotal ? Math.round(100*count.framesDone/count.framesTotal) : 0}%`));
      return b;
    })
  );
  const byId=new Map(items.map(item=>[item.id,item]));
  const showTasks=(node,keys,empty,limit=6)=>{
    const list=keys.slice(0,limit).map(key=>byId.get(key)).filter(Boolean);
    $(node).replaceChildren(...(list.length?list.map(listItem):[el('small',empty)]));
  };
  showTasks('active',briefing.active,'현재 제작 중인 항목 없음',4);
  showTasks('next-work',briefing.next,'다음 작업 미지정',4);
  showTasks('rework',briefing.revisions,'수정 필요 항목 없음',4);
  $('remaining').textContent=`대기 ${briefing.remaining.length}건 · 목록에서 상태별 확인`;
  $('quality-counts').replaceChildren(...[
    ['파일 생성',totals.generated],['자동 파일 검사 통과',totals.filePassed],['시각 검수 통과',totals.visualPassed],
    ['최종 완료',totals.done],['검수 실패',totals.failed],['수정 필요',totals.revision]
  ].flatMap(([term,count])=>[el('dt',term),el('dd',count+'건')]));
  $('history').replaceChildren(...[...briefing.history,...(briefing.statusHistory||[])].sort((a,b)=>b.at.localeCompare(a.at)).slice(0,5).map(entry=>{
    const row=el('article');
    const time=el('time',updateTime(entry.at)); time.dateTime=entry.at;
    row.append(time,el('h3',entry.title),el('p',entry.detail));
    return row;
  }));
  const recent=items.filter(item=>item.updated && item.status==='complete').sort((a,b)=>b.updated-a.updated).slice(0,4);
  $('recent').replaceChildren(...(recent.length?recent.map(listItem):[el('small','검수 결과 대기 중')]));
  const filter=$('search').value.trim().toLowerCase(), status=$('status').value;
  const filtered=items.filter(item=>(!selected.category||item.category===selected.category)&&(!status||item.status===status)&&(!filter||(item.title+' '+item.id).toLowerCase().includes(filter)));
  $('items').replaceChildren(...(filtered.length?filtered.slice(0,selected.limit).map(listItem):[el('small','조건에 맞는 항목 없음')]));
  $('more').hidden=filtered.length<=selected.limit;
  panelAsset=items.find(item=>item.id===selected.item)||items.find(item=>item.id==='elena-idle-down')||recent[0];
  if(!panelAsset)return;
  const background=panelAsset.kind==='portrait'
    ? items.find(row=>row.kind==='portrait-background'&&row.character===panelAsset.character&&row.status==='complete')
    : undefined;
  const key=JSON.stringify([panelAsset,background?.updated]);
  if(key!==renderKey){renderKey=key;detail(panelAsset,items,background);}
}
function figure(title,child){
  const f=el('figure');f.append(child,el('figcaption',title));return f;
}
function img(url,alt,width){
  const picture=el('img');picture.src=url;picture.alt=alt;
  if(width)picture.width=width;
  picture.className='checker';
  return picture;
}
function previewFrames(item){
  const group=el('div');group.className='samples';
  const scales=item.size||[96,96];
  const sizes=[[Math.min(scales[0],192), scales[0]+'px 원본'],[18,'18px 인게임'],[108,'18px ×6']];
  const canvases=sizes.map(([size,title],i)=>{
    const canvas=el('canvas');canvas.className='checker';canvas.style.boxSizing='content-box';
    canvas.width=i===2?18:size;canvas.height=i===2?18:size;
    if(i===2){canvas.style.width='108px';canvas.style.height='108px';}
    group.append(figure(title,canvas));return canvas;
  });
  const frames=item.files.pngs.map(file=>new Promise((resolve,reject)=>{
    const picture=new Image();picture.onload=()=>resolve(picture);picture.onerror=reject;picture.src=asset(item,file);
  }));
  const current=animation={};
  Promise.all(frames).then(images=>{
    if(animation!==current)return;
    let index=0;
    function draw(){
      if(animation!==current)return;
      const frame=images[index];
      for(const canvas of canvases){
        const ctx=canvas.getContext('2d');
        ctx.clearRect(0,0,canvas.width,canvas.height);
        ctx.imageSmoothingEnabled=false;
        const scale=Math.min(canvas.width/frame.width,canvas.height/frame.height);
        const w=Math.max(1,Math.round(frame.width*scale)), h=Math.max(1,Math.round(frame.height*scale));
        ctx.drawImage(frame,Math.floor((canvas.width-w)/2),Math.floor((canvas.height-h)/2),w,h);
      }
      if(images.length>1){
        current.timer=setTimeout(draw,item.timing?.[index]||180);
        index=(index+1)%images.length;
      }
    }
    draw();
  }).catch(()=>group.append(el('p','프레임을 읽을 수 없습니다.')));
  return group;
}
function portraitCard(item,background){
  const card=el('div');
  card.className='portrait-card';
  for(const [row,description] of [[background,''],[item,item.title]]){
    const picture=el('img');
    picture.src=asset(row,row.files.pngs[0]);
    picture.alt=description;
    card.append(picture);
  }
  return figure('대화 카드 배경 적용 · 176 × 192px',card);
}
function detail(item,items,background){
  if(animation)clearTimeout(animation.timer);
  animation=null;
  const box=$('details');
  box.replaceChildren(el('h2',item.title),el('small',`${item.category} · ${labels[item.status]} · ${item.frames??'규격 확인 중'} 프레임`));
  if(item.hold&&item.status==='waiting')box.append(el('p',item.hold));
  if(item.notes)box.append(el('p',item.notes));
  const qa=item.quality;
  const result={waiting:'대기',passed:'통과',failed:'실패',stale:'파일 변경 후 재검수 대기'};
  box.append(el('p',`파일 ${qa.filesGenerated?'생성됨':'미생성'} · 자동 검사 ${result[qa.fileCheck]} · 시각 검수 ${result[qa.visualCheck]}`));
  if(qa.visualNotes)box.append(el('p',qa.visualNotes));
  for(const finding of qa.motionFindings||[])box.append(el('p',finding));
  if(item.work?.frame)box.append(el('p',`제작 중인 프레임 ${item.work.frame}/${item.frames??'—'}`));
  const coverage=state.briefing.coverage[item.character];
  if(coverage){
    const directions={down:'정면',left:'좌측',up:'후면',right:'우측'};
    const actionNames={static:'정지',idle:'대기',walk:'걷기'};
    const missing=Object.entries(coverage.directions).filter(([,checks])=>checks.missing.length)
      .map(([action,checks])=>`${actionNames[action]||action} ${checks.missing.map(direction=>directions[direction]).join(', ')}`);
    if(missing.length)box.append(el('p','미제작 방향 · '+missing.join(' / ')));
    if(coverage.actionsPending)box.append(el('p',`미완료 행동·방향 ${coverage.actionsPending}건`));
  }
  for(const error of item.errors){const p=el('p',error);p.className='error';box.append(p);}
  if(item.files.pngs?.length){
    if(item.kind==='portrait'){
      if(background)box.append(portraitCard(item,background));
      const picture=img(asset(item,item.files.pngs[0]),item.title,192);
      picture.classList.add('portrait-original');
      box.append(figure('투명 초상화 원본 · 512px',picture));
    }else if(item.kind==='portrait-background'){
      const picture=img(asset(item,item.files.pngs[0]),item.title,256);
      picture.className='portrait-original';
      box.append(figure('대화 카드 배경 원본 · 512px',picture));
    }else box.append(previewFrames(item));
  }
  for(const [prop,label,width] of [['sheet','PNG 통합 시트',384],['gif','반복 GIF',420],['preview','검수 미리보기',400]]){
    if(!item.files[prop])continue;
    box.append(figure(label,img(asset(item,item.files[prop]),label,width)));
  }
  if(item.files.layers){
    const labels={back:'뒤쪽',cover:'이불',front:'앞쪽'};
    const layers=el('div');layers.className='samples';
    for(const role of ['back','cover','front']){
      const file=item.files.layers[role];
      if(!file)continue;
      const label=labels[role], link=el('a');
      link.href=asset(item,file);
      link.append(img(link.href,label,(item.size?.[0]||48)*2));
      layers.append(figure(label,link));
    }
    box.append(el('h2','가림 레이어'),layers);
  }
  const related=items.filter(row=>row.status==='complete'&&row.files.pngs?.length&&row.id!==item.id&&(
    item.character&&row.character===item.character&&(row.action==='static'||row.kind==='portrait')||
    item.interaction&&row.id==='elena-static-down'
  ));
  if(related.length){
    const strip=el('div');strip.className='samples';
    for(const row of (item.character?related:related.slice(0,8))){
      const pixels=row.kind==='portrait'?96:row.size?.[0]||96;
      strip.append(figure(row.title,img(asset(row,row.files.pngs[0]),row.title,pixels)));
    }
    box.append(el('h2',item.interaction?'캐릭터 비교':'캐릭터 비교 · 방향과 초상화'),strip);
  }
  if(item.files.metadata){const a=el('a','메타데이터 JSON');a.href=asset(item,item.files.metadata);a.target='_blank';box.append(a);}
  if(item.kind==='portrait'&&isPages){
    const manifest=el('a','대화·비서용 감정 ID 목록');
    manifest.href='dialogue-portraits.json';
    const row=el('p');row.append(manifest);box.append(row);
  }
  if(item.review?.pending)box.append(el('p',item.review.note));
  if(isPages){
    const issue=el('a','GitHub에 수정 요청');
    const params=new URLSearchParams({title:`[수정 요청] ${item.title}`,body:`Asset: ${item.id}\n\n수정할 내용:\n`});
    issue.href='https://github.com/skycca12-cpu/Guild-Assets/issues/new?'+params;
    box.append(el('hr'),issue);
  }else{
    const form=el('form');
    const label=el('label','수정 요청');label.htmlFor='review-note';
    const note=el('textarea');note.id='review-note';note.maxLength=2000;note.value=item.review?.pending?item.review.note:'';
    const save=button('수정 필요로 표시',()=>review(true));const resolve=button('수정 요청 해제',()=>review(false));
    const msg=el('small');msg.setAttribute('role','status');
    async function review(pending){
      try {
        const res=await fetch('api/review',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:item.id,note:note.value,pending})});
        if(!res.ok)throw Error((await res.json()).error);
        await load();
      }catch(error){msg.textContent=error.message;}
    }
    form.onsubmit=e=>{e.preventDefault();review(true);};
    form.append(label,note,save,' ',resolve,' ',msg);box.append(el('hr'),form);
  }
}
async function load(){
  try{
    const res=await fetch(source,{cache:'no-store'});
    if(!res.ok)throw Error('현황 데이터 요청 실패');
    const next=await res.text();
    if(next!==revision){state=JSON.parse(next);revision=next;render();}
  }catch(error){$('updated').textContent=error.message;}
}
$('search').oninput=$('status').onchange=()=>{selected.limit=30;render();};
$('more').onclick=()=>{selected.limit+=30;render();};
load();
setInterval(load,isPages?20000:2500);
