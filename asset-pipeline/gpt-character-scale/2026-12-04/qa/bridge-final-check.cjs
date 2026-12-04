const fs=require('fs'),path=require('path'),vm=require('vm'),crypto=require('crypto');
const {createCanvas,Image}=require('@napi-rs/canvas');
const ROOT=path.resolve(__dirname,'..');
const GAME=path.resolve(ROOT,'../character_game_copy');
const checks=[];
const check=(name,pass,detail)=>{checks.push({name,pass:Boolean(pass),...(detail?{detail}:{})});};
const hash=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
(async()=>{
  const originals=[],traces=[],setters=[],appended=[];
  const sd={drawSdCharacter:(...args)=>{originals.push(args[1]);return {handled:true,original:true};},
    setActiveProtagonistCustomization:custom=>{setters.push(custom);}};
  const baseline={hoodStyle:'classic_pointed',cloakStyle:'guild_mantle',primaryColor:'#4A1D6E',trimColor:'#E5B85B',accessory:'gold_clasp'};
  const context={Image,console,Promise,Set,Map,Math,
    document:{createElement:()=>({style:{}}),body:{appendChild:n=>appended.push(n)}},
    __pilotRequire:id=>{
      if(id.endsWith('/sdCharacters.js'))return sd;
      if(id.endsWith('/rpgSystem.js'))return {DEFAULT_PROTAGONIST_CUSTOMIZATION:baseline};
      if(id.endsWith('/renderAssetTracker.js'))return {recordCharacterRenderTrace:t=>traces.push(t)};
      throw Error(id);
    }};
  context.globalThis=context;vm.createContext(context);
  for(const name of ['embedded-assets.js','character-trial-renderer.js','candidate_renderer_bridge.js'])
    vm.runInContext(fs.readFileSync(path.join(ROOT,'src',name),'utf8'),context,{filename:name});
  await vm.runInContext(fs.readFileSync(path.join(ROOT,'src/install-game-trial.js'),'utf8'),context,{filename:'install-game-trial.js'});
  const canvas=createCanvas(200,200),ctx=canvas.getContext('2d');
  let ellipses=0;const ellipse=ctx.ellipse.bind(ctx);ctx.ellipse=(...args)=>{ellipses++;return ellipse(...args);};
  const actor=(extra={})=>({id:'qa',name:'QA',role:'fixed_npc',fixedId:'receptionist_b',state:'idle',dir:'down',animTimer:0.26,x:48,y:48,...extra});
  const draw=(char,moving=false)=>sd.drawSdCharacter(ctx,char,1.25,48,48,moving,0,1);
  check('installer completes and trial notice is visibly labeled',Boolean(context.__characterScaleTrial)&&appended.length===1&&appended[0].textContent.includes('정식 통합 아님'));
  for(const fixedId of ['receptionist_a'])check('protected '+fixedId+' retains original renderer',draw(actor({fixedId}),true).original);
  check('monster retains original renderer',draw(actor({role:'monster',species:'slime',fixedId:undefined}),true).original);
  check('untargeted adventurer retains original renderer',draw(actor({role:'adventurer',advClass:'knight',fixedId:undefined}),true).original);
  check('untargeted fixed NPC retains original renderer',draw(actor({fixedId:'unselected_npc'}),true).original);
  const furnishingStates=['sitting','resting','eating','drinking','reading','working','cooking','bathing','sleeping'];
  check('non-moving furniture states retain original renderer',furnishingStates.every(state=>draw(actor({state})).original),furnishingStates);
  check('unknown manager appearance remains protected',draw(actor({fixedId:'manager'}),true).original);
  sd.setActiveProtagonistCustomization({...baseline});
  const defaultManager=draw(actor({fixedId:'manager'}),true);
  check('observed default manager uses 18px candidate',!defaultManager.original&&defaultManager.drawSize===18&&defaultManager.id==='player');
  const custom={...baseline,primaryColor:'#135791'};sd.setActiveProtagonistCustomization(custom);
  check('observed custom manager remains protected',draw(actor({fixedId:'manager'}),true).original);
  check('customization setter forwards the exact original argument',setters.length===2&&setters[1]===custom);
  ellipses=0;draw(actor(),true);
  check('live candidate renderer does not duplicate the outer game ground shadow',ellipses===0);
  const mapping={sophia:'receptionist_b',lilith:'receptionist_c',belpina:'caretaker_b',marta:'chef',bram:'bram',kyle:'kyle',ethan:'ethan',karen:'scouter'};
  const known=[];
  const manifest=context.CHARACTER_TRIAL_DATA.manifest;
  for(const [id,a] of Object.entries(manifest.actors))for(const dir of a.blockedDirections.walk) {
    const out=draw(actor({fixedId:mapping[id],dir,state:'moving'}),true);const trace=traces.at(-1);
    known.push({id,dir,staticOnly:out.staticOnly,direction:out.direction,traceStatic:trace.fallbackUsed,traceReason:trace.fallbackReason});
  }
  check('all five known-bad walk directions are quarantined to the exact-direction static frame',known.length===5&&known.every(x=>x.staticOnly&&x.direction===x.dir&&x.traceStatic&&x.traceReason==='same_direction_static_no_walk'),known);
  const karen=['down','left','up','right'].map(dir=>draw(actor({fixedId:'scouter',dir,state:'moving'}),true));
  check('Karen missing walk stays static in each requested direction',karen.every((x,i)=>x.staticOnly&&x.direction===['down','left','up','right'][i]));
  check('trial traces never claim approval',traces.every(t=>t.renderTier==='gpt_candidate_trial'&&t.isDevTemporaryFallback));
  const expected=['js/game.js','character-trial/src/embedded-assets.js','character-trial/src/character-trial-renderer.js','character-trial/src/candidate_renderer_bridge.js','character-trial/src/install-game-trial.js'];
  for(const entry of [path.join(GAME,'START_CHARACTER_TRIAL.html'),path.join(ROOT,'game-overlay/START_CHARACTER_TRIAL.html')]) {
    const html=fs.readFileSync(entry,'utf8'),scripts=[...html.matchAll(/<script src="([^"]+)"/g)].map(m=>m[1]);
    check('script load order '+path.relative(ROOT,entry),expected.every((s,i)=>scripts.indexOf(s)>=0&&(i===0||scripts.indexOf(s)>scripts.indexOf(expected[i-1]))));
  }
  const synced=['character-trial-renderer.js','candidate_renderer_bridge.js','install-game-trial.js'].map(name=>({name,sha256:hash(path.join(ROOT,'src',name)),overlay:hash(path.join(ROOT,'game-overlay/character-trial/src',name)),game:hash(path.join(GAME,'character-trial/src',name))}));
  check('root/overlay/game-copy sources are byte-identical',synced.every(s=>s.sha256===s.overlay&&s.sha256===s.game),synced);
  check('original game bundle is unchanged',hash(path.join(GAME,'js/game.js'))===hash(path.resolve(ROOT,'../source/extracted/playtest/js/game.js')));
  check('protected Elena PNG is unchanged',hash(path.join(GAME,'assets/sd_v2/elena_v2_sheet.png'))===hash(path.resolve(ROOT,'../source/elena_v2_sheet.png')));
  const result={reviewer:'independent game_runtime_audit agent',runtime:'Node VM + @napi-rs/canvas; no browser',browserVerified:false,visualApproved:false,userApproved:false,fixes:[{issue:'Double ground shadow in actual game path',fix:'drawShadow:false only in live install hook; standalone preview unchanged'},{issue:'Untargeted adventurers/NPCs replaced with static fallback',fix:'Trial restricted to explicit candidateKeys; untargeted actors delegate to original renderer'}],checks,passed:checks.filter(x=>x.pass).length,failed:checks.filter(x=>!x.pass).length,remainingLimitations:['Browser could not run in this environment; load order and routing are code/Node checks, not a browser pass.','Known-bad or missing walk clips deliberately display same-direction static frames; sliding while moving is expected and is not a finished walk.','Unknown/default manager remains on the original render route until customization state is observed; size may temporarily remain the original 18.75.','Original furniture-action art and logic are preserved, not newly approved by this basic idle/walk trial.']};
  fs.writeFileSync(path.join(ROOT,'qa/bridge-final-review.json'),JSON.stringify(result,null,2));
  console.log(JSON.stringify({passed:result.passed,failed:result.failed,checks:checks.map(c=>({name:c.name,pass:c.pass}))},null,2));
  if(result.failed)process.exitCode=1;
})();
