(async function(global){
  'use strict';
  const renderer=global.CharacterTrial.createRenderer(global.CHARACTER_TRIAL_DATA);
  await renderer.ready;
  const traces=[];
  const sd=global.__pilotRequire('/src/game/sdCharacters.js');
  const rpg=global.__pilotRequire('/src/game/rpgSystem.js');
  const originalCustomizationSetter=sd.setActiveProtagonistCustomization;
  // Until the live game's current customization is observed, retain its
  // original renderer. An unknown appearance is never replaced by the default.
  let protectCustomManager=true;
  sd.setActiveProtagonistCustomization=function(custom){
    const baseline=rpg.DEFAULT_PROTAGONIST_CUSTOMIZATION;
    const current={...baseline,...custom};
    protectCustomManager=['hoodStyle','cloakStyle','primaryColor','trimColor','accessory']
      .some(key=>current[key]!==baseline[key]);
    return originalCustomizationSetter.apply(this,arguments);
  };
  global.__characterScaleTrial=global.installCharacterScaleTrialBridge({
    version:'2026-12-04-elena-scale-1',
    candidateKeys:['sophia','lilith','belpina','marta','bram','kyle','ethan','player','karen'],
    includeProtectedManager:true,
    isCustomManager:()=>protectCustomManager,
    // sprites.drawCharacter already draws the live character's ground shadow.
    // Standalone previews keep their own shadow; the game hook must not double it.
    renderCandidate:(ctx,params)=>renderer.draw(ctx,{...params,allowKnownDefects:false,drawShadow:false}),
    onTrace:trace=>{traces.push(trace);if(traces.length>120)traces.shift();},
  });
  global.__characterScaleTrialRenderer=renderer;
  global.__characterScaleTrialTraces=traces;
  const banner=document.createElement('div');
  banner.id='character-scale-trial-notice';
  banner.style.cssText='position:fixed;bottom:6px;left:6px;z-index:2147483647;background:#1b2921ed;color:#f2dfb2;font:12px sans-serif;border:1px solid #a98b54;padding:8px 12px;border-radius:6px;pointer-events:none;max-width:75vw';
  banner.textContent='캐릭터 크기 시험본 · 96셀 / 18표시 · 승인 원본 보존 · 리리스/마르타/에단 일부 걷기 수정 대기 · 정식 통합 아님';
  document.body.appendChild(banner);
})(globalThis).catch(error=>{console.error('Character scale trial failed',error);});
