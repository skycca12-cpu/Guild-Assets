import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root=dirname(fileURLToPath(import.meta.url));
const output=join(root,'game');
await mkdir(output,{recursive:true});
const {chromium}=createRequire(import.meta.url)(process.env.QA_PLAYWRIGHT||'playwright');
const origin=new URL(process.env.QA_BASE_URL||'http://127.0.0.1:3073/').origin;
const variants={standard:'front-48.png',double:'front-96.png',quad:'front-192.png'};
const digest=bytes=>createHash('sha256').update(bytes).digest('hex');
const sources=Object.fromEntries(await Promise.all(Object.entries(variants).map(async ([k,file])=>
  [k,{file,sha256:digest(await readFile(join(root,'pixel',file)))}])));
const browser=await chromium.launch({headless:true,executablePath:'/usr/bin/chromium',
  args:['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage']});
try{
  const context=await browser.newContext({viewport:{width:1600,height:960},locale:'ko-KR',serviceWorkers:'block'});
  await context.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await context.route('**/__deskqa/**',async r=>{
    const name=new URL(r.request().url()).pathname.split('/').at(-1);
    assert.ok(Object.values(variants).includes(name),name);
    await r.fulfill({contentType:'image/png',body:await readFile(join(root,'pixel',name))});
  });
  await context.addInitScript(sources=>{
    localStorage.setItem('dungeon_open_guide_collapsed_v1','1');
    const qa={which:'current',sources,images:{},trace:null,item:null,raw:null};
    qa.ready=Promise.all(Object.entries(sources).map(async ([mode,{file}])=>{
      const image=new Image();
      image.src='/__deskqa/'+file;
      await image.decode();
      qa.images[mode]=image;
    }));
    qa.draw=(ctx,item,x,y,w,h,assetId,drawCrisp)=>{
      if(item.id!==qa.item?.id)return undefined;
      const image=qa.images[qa.which];
      qa.trace={mode:qa.which,id:item.id,assetId,footprint:[item.widthTiles,item.heightTiles],
        origin:[x,y],source:image?[image.width,image.height]:[48,48],display:[w,h],
        sourceSHA256:sources[qa.which]?.sha256??null,
        smoothing:ctx.imageSmoothingEnabled};
      if(!image)return undefined;
      drawCrisp(ctx,image,0,0,image.width,image.height,x,y,w,h);
      return true;
    };
    window.__DESK_QA__=qa;
  },sources);
  async function attach(route,rewrite){
    const response=await route.fetch();
    assert.equal(response.status(),200);
    await route.fulfill({response,body:rewrite(await response.text())});
  }
  function replaceOnce(s,needle,replacement){
    assert.equal(s.split(needle).length,2,needle);
    return s.replace(needle,replacement);
  }
  await context.route('**/src/game/externalAssetSync.ts*',route=>attach(route,source=>
    replaceOnce(source,'const drew = tryDrawApprovedExternalAssetById(',
      'const drew = window.__DESK_QA__?.draw(ctx,item,x,drawY,w,drawH,chosen.assetId,drawCrispPixelAlignedSprite) ?? tryDrawApprovedExternalAssetById(')));
  await context.route('**/src/components/GameCanvas.tsx*',route=>attach(route,source=>{
    const marker='getSnapshot: () => getRenderAssetTraceSnapshot(),';
    return replaceOnce(source,marker,marker+`
      setDeskFixture() {
        const world=worldRef.current;
        const loc="adventurer_guild";
        if (activeLocation!==loc) throw new Error("Use the adventurer guild");
        const fixture=buildStage2PilotRoomPreset(world,"guild");
        const map=world.maps[loc];
        const item=map.furniture.find(x=>x.kind==="reception_desk" && x.tileX===3 && x.tileY===4);
        if(!item) throw new Error("Reception desk missing");
        const elena=world.characters.find(x=>x.fixedId==="receptionist_a");
        const sophia=world.characters.find(x=>x.fixedId==="receptionist_b");
        if(!elena||!sophia) throw new Error("Existing staff missing");
        Object.assign(elena,{location:loc,x:item.tileX*16+15,y:item.tileY*16-9,state:"idle",
          dir:"down",aiTask:"idle",aiTimer:999,path:[],speech:null});
        Object.assign(sophia,{location:loc,x:item.tileX*16+36,y:item.tileY*16+27,state:"idle",
          dir:"up",aiTask:"idle",aiTimer:999,path:[],speech:null});
        world.economy.minuteOfDay=720;
        world.timeSec=0;
        window.__DESK_QA__.item=item;
        staticCacheRef.current={};
        return {id:item.id, footprint:[item.widthTiles,item.heightTiles], placement:[item.tileX,item.tileY],
          facing:item.facing??"down",solid:item.solid,interactSpots:item.interactSpots,staff:[elena.id,sophia.id],
          otherFurniture:fixture.placedFurniture};
      },
      `);
  }));
  const page=await context.newPage();
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(origin+'/',{waitUntil:'networkidle'});
  for(const name of ['게임 실행','새 게임 시작','스킵']){
    const button=page.getByRole('button',{name}).first();
    if(await button.waitFor({state:'visible',timeout:3100}).then(()=>true,()=>false)) await button.click();
  }
  await page.getByRole('button',{name:'건설'}).first().waitFor({timeout:15000});
  await page.waitForFunction(()=>window.__DUNGEON_QA_TRACE__?.setDeskFixture);
  await page.evaluate(()=>window.__DESK_QA__.ready);
  await page.locator('button[title$=" (Space)"]').click();
  const fixture=await page.evaluate(()=>window.__DUNGEON_QA_TRACE__.setDeskFixture());
  assert.deepEqual(fixture.footprint,[3,1]);
  assert.equal(fixture.facing,'down');
  await page.waitForTimeout(650);
  const probe=await page.evaluate(id=>{
    const g=window.__DUNGEON_QA_TRACE__.getSnapshot();
    const q=window.__DESK_QA__;
    return {raw:!!q.raw, trace:q.trace,floor:g.floors,desk:g.furniture.find(x=>x.entityId===id),strict:g.strictApprovedOnly};
  },fixture.id);
  console.log(JSON.stringify(probe));
  await page.waitForFunction(id=>{
    const snapshot=window.__DUNGEON_QA_TRACE__.getSnapshot();
    return window.__DESK_QA__.trace?.id===id &&
      snapshot.floors.some(row=>row.isApprovedFloorMaster&&row.tileKind==='wood_floor');
  },fixture.id,{timeout:9000});
  const originalBytes=await readFile(join(root,'original-approved-48.png'))
    .catch(() => readFile(join(root,'approved-render-desk.png')));

  const runs=[];
  for(const zoom of [1,3]){
    await page.evaluate(({zoom,tile})=>{
      const driver=window.__DUNGEON_QA_TRACE__;
      const cam=driver.getSnapshot().camera;
      const z=Math.round(cam.baseScale*zoom);
      const pan=zoom===1?[0,0]:[(208-(tile[0]*16+24))*z,(123-(tile[1]*16+8))*z];
      driver.setCamera(zoom,...pan);
    },{zoom,tile:fixture.placement});
    await page.waitForFunction(expected=>window.__DUNGEON_QA_TRACE__.getSnapshot().camera?.zoom===expected,zoom);
    for(const which of ['current','standard','double','quad']){
      await page.evaluate(which=>{
        window.__DESK_QA__.trace=null;
        window.__DESK_QA__.which=which;
      },which);
      await page.waitForFunction(which=>window.__DESK_QA__.trace?.mode===which,which);
      const observation=await page.evaluate(fixture=>{
        const snap=window.__DUNGEON_QA_TRACE__.getSnapshot();
        const canvas=document.querySelector('canvas[data-guild-qa-canvas]').getBoundingClientRect();
        const x=canvas.x+(snap.camera.offsetX+(fixture.placement[0]*16+24)*snap.camera.scale)/snap.camera.dpr;
        const y=canvas.y+(snap.camera.offsetY+(fixture.placement[1]*16+7)*snap.camera.scale)/snap.camera.dpr;
        return {trace:window.__DESK_QA__.trace, camera:snap.camera,
          existingFurn:snap.furniture.find(row=>row.entityId===fixture.id),
          staff:snap.characters.filter(row=>fixture.staff.includes(row.entityId)),
          floor:snap.floors.filter(row=>row.isApprovedFloorMaster),
          projectedCenter:[x,y]};
      },fixture);
      assert.deepEqual(observation.trace.display,[48,16]);
      assert.deepEqual(observation.trace.footprint,[3,1]);
      assert.equal(observation.trace.smoothing,false);
      assert.equal(observation.staff.length,2);
      assert.equal(observation.existingFurn.renderTier,'external_approved');
      assert.equal(observation.existingFurn.assetId,'guild-1-03');
      const [x,y]=observation.projectedCenter;
      const width=zoom===1?880:980,height=zoom===1?480:570;
      const clip={x:Math.round(Math.max(0,Math.min(1600-width,x-width/2))),
        y:Math.round(Math.max(50,Math.min(960-height,y-height/2))),width,height};
      const file='reception-'+which+'-x'+zoom+'.png';
      const png=await page.screenshot({type:'png',clip,path:join(output,file)});
      runs.push({file,sha256:digest(png),zoom,which,clip,...observation});
    }
  }
  for(const z of [1,3]){
    const rows=runs.filter(row=>row.zoom===z);
    assert.ok(rows.every(row=>JSON.stringify(row.clip)===JSON.stringify(rows[0].clip)));
    assert.ok(rows.every(row=>JSON.stringify(row.trace.origin)===JSON.stringify(rows[0].trace.origin)));
  }
  assert.deepEqual(runs.map(r=>r.trace.source),[[48,48],[48,48],[96,96],[192,192],[48,48],[48,48],[96,96],[192,192]]);
  assert.deepEqual(errors,[]);
  await writeFile(join(output,'capture.json'),JSON.stringify({build:process.env.QA_GAME_COMMIT,fixture,
    originalPNG:{file:'original-guild-1-03-48x48.png',sha256:digest(originalBytes),assetId:'guild-1-03'},
    scope:'Development-game canvas fixture. Existing assets and game state; browser-only substitution at one drawImage call.',
    runs,errors},null,2)+'\n');
  console.log('captured',runs.length,'desk game screenshots');
}finally{await browser.close();}
