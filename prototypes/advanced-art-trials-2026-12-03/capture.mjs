import {createRequire} from 'node:module';
import {readFile,writeFile} from 'node:fs/promises';
import {dirname,join,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {performance} from 'node:perf_hooks';
import assert from 'node:assert/strict';
const trial=dirname(fileURLToPath(import.meta.url));
const pilot=resolve(process.env.PILOT_ROOT);
const load=async p=>JSON.parse(await readFile(p,'utf8'));
const work=dirname(trial);
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE);
const suite=process.argv[2]||'all';
const game=process.env.QA_GAME_URL||'http://127.0.0.1:3073';
const forestNames=['birch-crossing','pond-loop'];
const forests=Object.fromEntries(await Promise.all(forestNames.map(async n=>[n,await load(join(trial,'05-maps',n+'.json'))])));
const storage=await load(join(trial,'04-storage','layout.json'));
const dining=await load(join(trial,'02-dining','layout.json'));
const clips=await load(join(trial,'03-dining-motion','source.json'));
const files={};
for(const f of forestNames)files[f]=join(trial,'05-maps',f+'-ground.png');
const spec=forests[forestNames[0]];
for(const [k,v] of Object.entries(spec.spriteSpecs)){
 files[k]=join(['oak-crown','pine-spire','birch-light'].includes(k)?join(trial,'01-trees'):pilot,['oak-crown','pine-spire','birch-light'].includes(k)?k+'.png':v.file);
}
for(const [k,v] of Object.entries(spec.shadowLayers))files[k]=join(pilot,v.file);
for(const [k,v] of Object.entries(storage.files))files[k]=join(trial,v);
for(const [k,v] of Object.entries(dining.files))files[k]=join(trial,v);
for(const [action,clip] of Object.entries(clips)){
 clip.keys=clip.images.map((path,i)=>{const key=action+'_'+i;files[key]=join(trial,path);return key;});
}
const browser=await chromium.launch({headless:true,executablePath:'/usr/bin/chromium',
 args:['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--disk-cache-size=1','--media-cache-size=1','--disable-background-networking','--disable-breakpad']});
try{
 const context=await browser.newContext({viewport:{width:1100,height:790},locale:'ko-KR',deviceScaleFactor:1,serviceWorkers:'block'});
 await context.route('**/*',r=>new URL(r.request().url()).origin===game?r.continue():r.abort());
 await context.route('**/__hardqa/**',async r=>{
    const key=new URL(r.request().url()).pathname.split('/').at(-1);
    assert.ok(files[key],key);
    await r.fulfill({contentType:'image/png',body:await readFile(files[key])});
 });
 await context.addInitScript(({forests,storage,dining,clips,keys})=>{
   localStorage.setItem('dungeon_open_guide_collapsed_v1','1');
   const q={forests,storage,dining,clips,dishes:new Map(),animation:null,images:{},layout:new Map(),marks:[],actor:null,ground:null,mode:null,frameTimes:[]};
   q.ready=Promise.all(keys.map(async key=>{const img=new Image();img.src='/__hardqa/'+key;await img.decode();q.images[key]=img;}));
   q.image=(ctx,key,foot,pivot,unit=2)=>{
     const im=q.images[key]; if(!im)return;
     ctx.save();ctx.imageSmoothingEnabled=false;
     ctx.drawImage(im,foot[0]-pivot[0]/unit,foot[1]-pivot[1]/unit,im.width/unit,im.height/unit);
     ctx.restore();
   };
   q.prop=(ctx,item)=>{
     const row=q.layout.get(item.id);
     if(!row)return false;
     q.image(ctx,row.sprite,row.foot,row.pivot);
     if(row.top)q.image(ctx,row.top.sprite,row.top.foot,row.top.pivot);
     q.marks.push(['prop',item.id]);
     return true;
   };
   q.afterFurniture=(ctx,item)=> {
     for(const ref of q.dishes.get(item.id)??[])q.image(ctx,ref.sprite,ref.foot,ref.pivot);
   };
   q.character=(ctx,c)=>{
     if(!q.animation||c!==q.actor)return false;
     const [action,i]=q.animation,m=q.clips[action],k=m.keys[i];
     if(!k||m.direction!==c.dir)throw new Error('Unsourced phase '+action);
     q.image(ctx,k,[c.x,c.y],m.anchor,96/m.drawSize);
     q.marks.push(['signed-frame',k]);
     return true;
   };
   q.shadows=ctx=>{
     if(!q.ground)return;
     const map=q.forests[q.mode];
     for(const row of map.placements){
       const key=map.shadowBindings[row.sprite]; if(!key)continue;
       const m=map.shadowLayers[key];
       ctx.drawImage(q.images[key],row.foot[0]+m.offsetFromFoot[0],row.foot[1]+m.offsetFromFoot[1],...m.logicalSize);
     }
   };
   window.__HARD_QA__=q;
 },{forests,storage,dining,clips,keys:Object.keys(files)});
 function change(text,needle,replacement){
   assert.equal(text.split(needle).length,2,needle);
   return text.replace(needle,replacement);
 }
 await context.route('**/src/components/GameCanvas.tsx*',async route=>{
   const res=await route.fetch();let t=await res.text();
   t=change(t,'const drawMapFurniture = import.meta.env.DEV ? drawConstructionFurniture : drawFurniture;',`
      const drawDefaultMapFurniture = import.meta.env.DEV ? drawConstructionFurniture : drawFurniture;
      const drawMapFurniture = (...args) => {
        if(!window.__HARD_QA__?.prop(args[0],args[1])) drawDefaultMapFurniture(...args);
        window.__HARD_QA__?.afterFurniture(args[0],args[1]);
      };`);
   t=change(t,'ctx.drawImage(staticCacheRef.current[activeLocation], 0, 0, LOGICAL_WIDTH, LOGICAL_HEIGHT);',`
     if(window.__HARD_QA__?.mode) window.__HARD_QA__.marks=[];
     ctx.drawImage(window.__HARD_QA__?.ground ?? staticCacheRef.current[activeLocation],0,0,LOGICAL_WIDTH,LOGICAL_HEIGHT);
     window.__HARD_QA__?.shadows(ctx);`);
   t=change(t,'drawCharacter(ctx, d.char, world.timeSec);',`
     if(!window.__HARD_QA__?.character(ctx,d.char))drawCharacter(ctx,d.char,world.timeSec);
     if(window.__HARD_QA__?.mode)window.__HARD_QA__.marks.push(['actor',d.char.id]);`);
   t=change(t,'const sx = Math.round(char.x * scale);',
     'if(window.__HARD_QA__?.mode==="motion") continue; const sx = Math.round(char.x * scale);');
   const marker='getSnapshot: () => getRenderAssetTraceSnapshot(),';
   t=change(t,marker,marker+`
   hardSetup(mode, variant, night=false){
      const world=worldRef.current,loc="adventurer_guild",q=window.__HARD_QA__;
      if(activeLocation!==loc)throw new Error("Expected the guild scene");
      const map=world.maps[loc];q.original= q.original??{tiles:structuredClone(map.tiles),furniture:structuredClone(map.furniture),floor:map.floorTheme};
      map.tiles=structuredClone(q.original.tiles);map.furniture=structuredClone(q.original.furniture);map.floorTheme=q.original.floor;
      q.mode=mode;q.layout.clear();q.dishes.clear();q.ground=null;q.actor=null;q.animation=null;
      for(const c of world.characters) {
         if(c.location===loc)c.location="guild_backyard";
         c.aiTimer=999;c.path=[];c.speech=null;c.aiTask="idle";
      }
      const actor=(key,x,y,dir,state='idle')=>{
        const c=world.characters.find(c=>c.fixedId===key)??world.characters.find(c=>c.name===key);
        if(!c) throw new Error('Missing existing actor '+key);
        Object.assign(c,{location:loc,x,y,dir,state,aiTimer:999,path:[],speech:null});
        return c;
      };
      const install=(rows)=>{
        for(const rec of rows){
          q.layout.set(rec.id,rec);
          map.furniture.push({id:rec.id,kind:"crate",label:rec.sprite,layer:"object",
            tileX:rec.foot[0]/16-.5,tileY:rec.foot[1]/16-1,widthTiles:1,heightTiles:1,
            solid:false,facing:"down",interactSpots:[],isDecorOnly:true});
        }
      };
      const room=(minX,maxX,minY,maxY)=>{
        map.tiles=Array.from({length:17},(_,y)=>Array.from({length:26},(_,x)=>{
          if(x<minX||x>maxX||y<minY||y>maxY)return 'wall_timber';
          if(y===minY)return 'wall_cream';
          return 'wood_floor';
        }));
      };
      if(q.forests[mode]){
         const m=q.forests[mode];
         map.floorTheme="guild_backyard";
         map.tiles=m.baselineTileKinds;
         map.furniture=[];
         q.ground=q.images[mode];
         install(m.placements.map(r=>({...r,pivot:m.spriteSpecs[r.sprite].footOriginSourcePx})));
         for(const a of m.actors)
           actor(a.kind==='staff'?a.key:(a.key==='slime'?'말랑이':'그릭'),...a.foot,a.facing);
      }else if(mode==='storage'){
         const plan=q.storage.plans[variant];
         room(3,22,3,14);map.furniture=[];
         install(plan.rows);
         const a=plan.approach[0];q.actor=actor('receptionist_b',...a.point,a.facing);
      }else{
         room(2,23,2,14);map.furniture=[];
         const furn=(id,kind,tileX,tileY,widthTiles=1,heightTiles=1,layer='object',facing='down')=>
              ({id,kind,tileX,tileY,widthTiles,heightTiles,layer,facing,solid:kind!=='chair',interactSpots:[],label:kind});
         const table=(id,x,y)=>({...furn(id,'dining_table',x,y,2),dishes:[]});
         const chair=(id,x,y,dir)=>furn(id,'chair',x,y,1,1,'object',dir);
         const tableA=table('qa-main',12,8),tableB=table('qa-south',14,12),tableC=table('qa-east',18,8);
         const tables=[tableA,tableB,tableC];
         if(mode==='dining') {
           const edits=[[['bread',8,5],['beer',21,5]],[['bread',8,5]],[['beer',22,5]]];
           for(const [i,item] of tables.entries())item.dishes=edits[i].map(([food,offsetX,offsetY])=>({food,offsetX,offsetY}));
         } else {
           tableA.dishes=[{food:'bread',offsetX:16,offsetY:5}];
         }
         const coreChairs=[
           chair('qa-up',13,9,'up'),chair('qa-down',12,7,'down'),chair('qa-left',14,8,'left'),chair('qa-right',11,8,'right')
         ];
         // Keep food anchors on the renderer's table surface and the central aisle open.
         map.furniture.push(...tables,...coreChairs,chair('qa-s1',12,11,'down'),chair('qa-s2',14,12,'left'),
           chair('qa-e1',17,8,'right'),chair('qa-e2',19,7,'down'),chair('qa-e3',19,9,'up'),
           furn('qa-lamp-a','candle_stand',7,5),furn('qa-lamp-b','candle_stand',21,10),
           furn('qa-warm-window-a','window_warm',12,1,2,2,'wall_decor'),
           furn('qa-warm-window-b','window_warm',19,1,2,2,'wall_decor'),
           furn('qa-banner','weapon_rack',16,2,1,1,'wall_decor'),
           furn('qa-cask','barrel',6,4),furn('qa-barrel','barrel',5,4),furn('qa-plant','potted_plant',22,4));
         if(mode==='dining'){
           if(variant==='new'){
             for(const [i,f] of tables.entries()){
               f.dishes=[];
               const [x,y]=[f.tileX*16,f.tileY*16];
               const prop=(sprite,dx,dy,pivot)=>({sprite,foot:[x+dx,y+dy],pivot});
               const linen=prop('linen',15,5,[18,8]);
               q.dishes.set(f.id,[linen,prop(i===1?'empty-plate':'bread-plate',8,5,[9,6]),prop(i===2?'empty-plate':'stew-bowl',23,6,[9,6])]);
             }
             for(const y of [5,6,7,8,9,10,11,12]) for(const x of [8,9])map.tiles[y][x]='carpet_red';
             map.furniture.push(furn('qa-hearth','fireplace',4,3,2,1),furn('qa-banner-2','banner_guild',17,2,1,1,'wall_decor'),
               furn('qa-woodcase','bookshelf',4,8,2,1),furn('qa-board','quest_board',21,2,2,1,'wall_decor'),
               furn('qa-ferment','barrel',21,6),furn('qa-lamp-c','candle_stand',8,12),furn('qa-plant2','potted_plant',4,12));
           }
           actor('receptionist_b',184,136,'right','eating');
           actor('receptionist_a',237,135,'left','eating');
           actor('manager',225,178,'up','idle');
         }else{
           q.actor=actor('receptionist_b',215,174,variant,'idle');
           q.chair=coreChairs.find(c=>c.facing===variant);
         }
      }
      world.timeSec=0;
      world.economy.minuteOfDay=night?1270:740;
      world.meta.expansion.season="summer";world.meta.expansion.weather="clear";
      world.droppedGear=[];staticCacheRef.current={};
      return {mode,variant,tiles:map.tiles.length*map.tiles[0].length,character:q.actor&&q.actor.id};
   },
   hardStep(phase,t,animation){
      const world=worldRef.current,q=window.__HARD_QA__,c=q.actor,chair=q.chair;
      const offsets={up:[0,-2],down:[0,2],left:[-2,0],right:[2,0]};
      const facing=chair.facing,[dx,dy]=offsets[facing],seat=[chair.tileX*16+8+dx,chair.tileY*16+8+dy];
      const start=[seat[0]-dx*8,seat[1]-dy*8];
      let x=seat[0],y=seat[1],dir=facing,state='idle';
      if(phase==='approach'){x=start[0]+(x-start[0])*t;y=start[1]+(y-start[1])*t;state='moving';}
      if(phase==='sit'||phase==='end')state='sitting';
      if(phase==='eat')state='eating';
      if(phase==='leave'){x=seat[0]+(start[0]-x)*t;y=seat[1]+(start[1]-y)*t;dir={up:'down',left:'right',right:'left',down:'up'}[facing];state='moving';}
      Object.assign(c,{x,y,dir,state,path:[],speech:null});
      q.animation=animation;
      if(phase==='eat'){
         const table=world.maps.adventurer_guild.furniture.find(f=>f.id==='qa-main');
         const x=table.tileX*16,y=table.tileY*16;
         const spot={left:[28,6],right:[4,6],down:[10,5],up:[22,8]}[facing];
         table.dishes=[];
         q.dishes.set('qa-main',[{sprite:(!animation||animation[1]<3)?'bread-plate':'empty-plate',foot:[x+spot[0],y+spot[1]],pivot:[9,6]}]);
      } else if(['end','stand','leave'].includes(phase)){
         const table=world.maps.adventurer_guild.furniture.find(f=>f.id==='qa-main');
         const x=table.tileX*16,y=table.tileY*16;
         const spot={left:[28,6],right:[4,6],down:[10,5],up:[22,8]}[facing];
         table.dishes=[];q.dishes.set('qa-main',[{sprite:'empty-plate',foot:[x+spot[0],y+spot[1]],pivot:[9,6]}]);
      }
      world.timeSec=t;
      return {phase,t,state,animation,seat:[...seat],character:[x,y],chair:chair.id,direction:dir};
   },`);
   await route.fulfill({response:res,body:t});
 });
 const page=await context.newPage(),errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto(game+'/',{waitUntil:'networkidle'});
 for(const name of ['게임 실행','새 게임 시작','스킵']){
   const b=page.getByRole('button',{name}).first();
   if(await b.waitFor({state:'visible',timeout:2400}).then(()=>true,()=>false))await b.click();
 }
 await page.getByRole('button',{name:'건설'}).first().waitFor({timeout:15000});
 await page.waitForFunction(()=>window.__DUNGEON_QA_TRACE__?.hardSetup);
 await page.evaluate(()=>window.__HARD_QA__.ready);
 const guide=page.getByText(/가이드 1\/5/).first();
 if(await guide.count()) await guide.evaluate(e=>{const button=e.closest('button');if(button)button.style.visibility='hidden';});
 await page.locator('button[title$=" (Space)"]').click();
 await page.addStyleTag({content:'button:has([class*="guide"]) {visibility:hidden!important}'});
 for(const node of await page.getByText(/가이드\s*1\/5/).all())await node.evaluate(e=>{(e.closest('button')??e).style.visibility='hidden';});
 
 const records=[];
 async function setup(mode,variant='',night=false){
   return page.evaluate(([m,v,n])=>window.__DUNGEON_QA_TRACE__.hardSetup(m,v,n),[mode,variant,night]);
 }
 async function ready(view){
   await page.evaluate(([zoom,x,y])=>{
      const api=window.__DUNGEON_QA_TRACE__,s=api.getSnapshot().camera.baseScale;
      api.setCamera(zoom,...(zoom===1?[0,0]:[(208-x)*s*zoom,(136-y)*s*zoom]));
   },view);
   await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
 }
 async function photo(file,view=[1,208,136],useCanvas=false,detail=null){
   await ready(view);
   const start=performance.now();
   const d=await page.evaluate((logicalClip)=>{
      const snap=window.__DUNGEON_QA_TRACE__.getSnapshot();
      const c=document.querySelector('canvas[data-guild-qa-canvas]'),b=c.getBoundingClientRect();
      const {scale,dpr,offsetX,offsetY}=snap.camera;
      const px=scale/dpr,left=b.left+offsetX/dpr,top=b.top+offsetY/dpr;
      const [cx,cy,cw,ch]=logicalClip??[0,0,416,272];
      const x=Math.max(0,Math.floor(left+cx*px)),y=Math.max(0,Math.floor(top+cy*px));
      const clip={x,y,width:Math.min(1100-x,Math.ceil(cw*px)),height:Math.min(770-y,Math.ceil(ch*px))};
      return {clip,camera:snap.camera,order:window.__HARD_QA__.marks,characters:snap.characters.map(c=>({id:c.entityId,name:c.name,action:c.action,asset:c.assetId,drawSize:c.drawSize,fallback:c.fallbackUsed,x:c.x,y:c.y}))};
   },detail);
   const png=await page.screenshot({path:join(trial,file),clip:d.clip});
   records.push({file,bytes:png.length,ms:Math.round(performance.now()-start),...d});
   console.log(file,png.length,d.characters.map(c=>c.asset).join(','));
 }
 async function sample(mode){
   const s=await page.evaluate(()=>new Promise(resolve=>{
      const frame=[]; const tick=t=>{frame.push(t); if(frame.length<48)requestAnimationFrame(tick);else resolve(frame.slice(1).map((n,i)=>n-frame[i]));};
      requestAnimationFrame(tick);
   }));
   s.sort((a,b)=>a-b);return {mode,frames:s.length,medianMs:s[23],p95Ms:s[44],maxMs:s.at(-1)};
 }
 const timing=[];
 if(suite==='all'||suite==='forest')for(const name of forestNames){
   await setup(name);await photo('05-maps/'+name+'-game.png');timing.push(await sample(name));
   const map=forests[name],a=map.actors[1];await photo('05-maps/'+name+'-occlusion.png',[1.7,a.foot[0]+45,a.foot[1]+35]);
 }
 if(suite==='all'||suite==='furniture'){
   for(const [variant,night] of [['old',false],['new',false],['new',true]]){
     await setup('dining',variant,night); await photo('02-dining/dining-'+(night?'night':variant)+'.png',[1.12,192,121],false,[50,37,326,197]);timing.push(await sample('dining-'+variant+(night?'-night':'')));
   }
   for(const variant of Object.keys(storage.plans)){
     await setup('storage',variant);await photo((variant.startsWith('side-')?'06-fix/':'04-storage/')+variant+'-game.png',[1.65,202,120],false,[141,72,121,78]);
   }
 }
 if(suite==='all'||suite==='motion'){
   for(const dir of ['down','left','right','up']){
     await setup('motion',dir);
     const other={up:'down',left:'right',right:'left',down:'up'}[dir];
     function walk(d,phase){return clips['walk-'+d].keys.map((_,i)=>[phase,i/5,['walk-'+d,i],106]);}
     const nativePhases=[['sit',0,null,280],['eat',0,null,220],['eat',.33,null,260],['eat',.65,null,260],['eat',.9,null,250],['end',.1,null,320],['stand',.2,null,260]];
     const sourcePhases=[];
     for(const [action,phase] of [['sit','sit'],['eat','eat'],['seated','end'],['stand','stand']]){
       for(const [i,ms] of clips[action].duration.entries()){
         if(action==='seated'&&i>0)break;
         sourcePhases.push([phase,i/6,[action,i],ms]);
       }
     }
     const phases=[...walk(dir,'approach'),...(dir==='left'?sourcePhases:nativePhases),...walk(other,'leave')];
     for(const [i,step] of phases.entries()){
       const [phase,t,animation,hold]=step;
       const contact=await page.evaluate(([p,t,f])=>window.__DUNGEON_QA_TRACE__.hardStep(p,t,f),[phase,t,animation]);
       await photo('03-dining-motion/'+dir+'-'+String(i).padStart(2,'0')+'.png',[1.40,208,140],false,[170,106,77,62]);
       const last=records.at(-1);
       last.contact=contact;last.holdMs=hold;
       if(animation)assert.ok(last.order.some(([k,v])=>k==='signed-frame'&&v===animation.join('_')));
     }

   }
 }
 const mode={gameCommit:process.env.QA_GAME_COMMIT,probe:'GameCanvas dev route fixture; real game draw, camera, scale and ordering. No source file changed.',suite,timing,errors,records};
 await writeFile(join(trial,'runtime-'+suite+'.json'),JSON.stringify(mode)+'\n');
 assert.deepEqual(errors,[]);
}finally{await browser.close();}
