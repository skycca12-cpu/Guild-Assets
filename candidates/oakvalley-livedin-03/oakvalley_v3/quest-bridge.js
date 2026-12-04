/* Isolated world-review adapter around the actual source quest engine.
 * Inventory, journal and save state belong only to this candidate. */
window.WorldQuestBridge={create(config){
  'use strict';
  const E=window.SOURCE_QUEST_ENGINE;if(!E)throw new Error('Actual source quest engine is missing.');
  const copy=x=>JSON.parse(JSON.stringify(x)),specs=config.quests||[];
  for(const q of specs)E.registerQuestSpec(copy(q));
  const byId=new Map(specs.map(q=>[q.id,q]));
  let state=E.createInitialQuestEventState(),inventory=copy(config.initialInventory||{}),economy={gold:0,exp:0},context={day:1,restoredPlots:0,maxMineFloor:0,season:'spring',...(config.initialContext||{})},ledger=[];
  // The supplied simulation.ts auto-accepts G02 in an official new game.
  function autoAccept(){for(const id of config.autoAcceptQuestIds||['q_g02_guild_cleanup_opening'])if(E.isQuestAvailable(state,id,context))E.acceptQuest(state,id,context.day);}
  autoAccept();
  const title=q=>q?.title?.ko||q?.id||'';
  function status(id){
    const rec=state.quests[id];
    if(rec&&['active','ready_to_claim','completed'].includes(rec.status))return rec.status;
    return E.isQuestAvailable(state,id,context)?'available':'locked';
  }
  function blockedReasons(id){
    const q=byId.get(id);if(!q)return ['원본 퀘스트 정의가 없습니다.'];
    const reasons=[];
    for(const p of q.prerequisiteQuestIds||[])if(state.quests[p]?.status!=='completed')reasons.push(`선행 의뢰: ${title(byId.get(p))||p}`);
    const c=q.triggerCondition||{};
    if(c.minDay>context.day)reasons.push(`${c.minDay}일차부터`);
    if(c.minRestoredPlots>context.restoredPlots)reasons.push(`복구 ${c.minRestoredPlots}곳 필요`);
    if(c.minMineFloor>context.maxMineFloor)reasons.push(`광산 ${c.minMineFloor}층 도달 필요`);
    if(c.season&&context.season&&c.season!==context.season)reasons.push(`계절: ${c.season}`);
    const flagNames={guild_first_opening_done:'길드의 첫 영업 완료',staff_scouter_recruited:'수인 정찰병 구출',staff_elena_recruited:'엘레나 구출',staff_lilith_recruited:'리리스의 봉인 해제'};
    for(const f of c.requiredFlags||[])if(!state.unlockedFlags.includes(f))reasons.push(flagNames[f]||'이전 이야기의 조건을 먼저 마쳐야 합니다.');
    return reasons;
  }
  function accept(id,npcId){
    const q=byId.get(id);if(!q)return {ok:false,reason:'quest_not_found'};
    if(q.giverNpcId!==npcId)return {ok:false,reason:'wrong_quest_giver'};
    if(!E.isQuestAvailable(state,id,context))return {ok:false,reason:'prerequisite_or_trigger_incomplete',message:blockedReasons(id).join(' · ')};
    const result=E.acceptQuest(state,id,context.day);return {...result,message:result.ok?`${title(q)} 의뢰를 받았습니다.`:result.reason};
  }
  function grant(id,npcId){
    const q=byId.get(id);if(!q)return {ok:false,reason:'quest_not_found'};
    if(q.completionMode!=='auto'&&!canTurnIn(id,npcId))return {ok:false,reason:'return_to_quest_giver'};
    const result=E.claimQuestReward(state,id,context.day);
    if(!result.ok)return result;
    const rewards=result.rewards||{};economy.gold+=rewards.gold||0;economy.exp+=rewards.exp||0;
    for(const i of rewards.items||[])inventory[i.itemId]=(inventory[i.itemId]||0)+i.qty;
    ledger.push({questId:id,day:context.day,rewards:copy(rewards)});
    return {...result,message:q.dialogue?.complete?.ko||`${title(q)} 완료`};
  }
  function action(action,proof){
    if(!action||!['forage','mine','kill','deliver_item','restore_building','talk_npc','visit_zone'].includes(action.type))return {updatedQuestIds:[],newlyReadyQuestIds:[],autoClaims:[]};
    const result=E.dispatchGameplayQuestAction(state,action),autoClaims=[];
    for(const id of result.newlyReadyQuestIds)if(byId.get(id)?.completionMode==='auto'){const r=grant(id,null);if(r.ok)autoClaims.push({questId:id,...r});}
    return {...result,autoClaims,proof:proof||null};
  }
  function collect(itemId,amount=1,event,proof){
    if(!itemId||!Number.isInteger(amount)||amount<=0)return {ok:false,reason:'invalid_resource'};
    inventory[itemId]=(inventory[itemId]||0)+amount;
    return {ok:true,itemId,amount,...action(event,proof)};
  }
  function deliver(id,npcId){
    const q=byId.get(id),rec=state.quests[id];
    if(!q||!canTurnIn(id,npcId)||!rec||rec.status!=='active')return {ok:false,reason:'quest_not_active_at_giver'};
    const targets=q.objectives.filter(o=>o.actionType==='deliver_item'&&(rec.objectiveCounts[o.id]||0)<o.requiredCount);
    if(!targets.length)return {ok:false,reason:'nothing_to_deliver'};
    const needed={};for(const o of targets)needed[o.targetId]=(needed[o.targetId]||0)+o.requiredCount-(rec.objectiveCounts[o.id]||0);
    if(Object.entries(needed).some(([item,n])=>(inventory[item]||0)<n))return {ok:false,reason:'items_missing',needed};
    for(const [item,n]of Object.entries(needed)){inventory[item]-=n;action({type:'deliver_item',targetId:item,amount:n},{questId:id,giver:npcId,consumed:n});}
    return {ok:true,needed,message:'의뢰 물품을 전달했습니다.'};
  }
  function snapshot(){return {sourceEngineSha256:E.sourceSha256,state:copy(state),inventory:copy(inventory),economy:copy(economy),context:copy(context),rewardLedger:copy(ledger)};}
  function restore(raw){
    if(!raw||typeof raw!=='object')throw new Error('퀘스트 저장 데이터가 없습니다.');
    if(raw.sourceEngineSha256!==E.sourceSha256)throw new Error('현재 원본 의뢰 규칙과 다른 진행 파일입니다.');
    const candidate=E.hydrateQuestEventState(copy(raw.state));
    for(const [id,r]of Object.entries(candidate.quests)){
      const q=byId.get(id);if(!q)throw new Error(`알 수 없는 퀘스트: ${id}`);
      if(!['locked','available','active','ready_to_claim','completed'].includes(r.status))throw new Error(`잘못된 퀘스트 상태: ${id}`);
      for(const o of q.objectives){const n=r.objectiveCounts?.[o.id]??0;if(!Number.isInteger(n)||n<0||n>o.requiredCount)throw new Error(`잘못된 목표 수량: ${id}`);}
      if(r.status==='completed'&&!candidate.claimedRewardQuestIds.includes(id))throw new Error(`보상 기록이 없는 완료 의뢰: ${id}`);
    }
    const inv=raw.inventory||{};for(const [id,n]of Object.entries(inv))if(!Number.isInteger(n)||n<0)throw new Error(`잘못된 소지품: ${id}`);
    if(!Number.isFinite(raw.economy?.gold)||raw.economy.gold<0||!Number.isFinite(raw.economy?.exp)||raw.economy.exp<0)throw new Error('잘못된 후보 보상 기록입니다.');
    state=candidate;inventory=copy(inv);economy=copy(raw.economy);context={...context,...raw.context};ledger=copy(raw.rewardLedger||[]);
  }
  function list(){return specs.map(q=>({spec:copy(q),status:status(q.id),progress:copy(state.quests[q.id]?.objectiveCounts||{}),blockedReasons:blockedReasons(q.id),binding:copy(config.questBindings?.[q.id]||{})}));}
  function hasFlag(flag){return state.unlockedFlags.includes(flag);}
  function canTurnIn(id,npcId){const q=byId.get(id);return Boolean(q&&(config.questBindings?.[id]?.turnInNpcIds||[q.giverNpcId]).includes(npcId));}
  function buy(item,proof){
    const quantity=item.quantity??1,price=item.priceGold;
    if(!item.itemId||!Number.isInteger(quantity)||quantity<1||!Number.isInteger(price)||price<0)return {ok:false,reason:'invalid_shop_item'};
    if(economy.gold<price)return {ok:false,reason:'insufficient_gold',message:'소지금이 부족합니다.'};
    economy.gold-=price;inventory[item.itemId]=(inventory[item.itemId]||0)+quantity;
    ledger.push({kind:'purchase',itemId:item.itemId,quantity,priceGold:price,proof:copy(proof||{})});
    return {ok:true,itemId:item.itemId,quantity,priceGold:price,message:`${item.label||item.itemId} ×${quantity} 구입 · ${price}G`};
  }
  function reset(){state=E.createInitialQuestEventState();inventory=copy(config.initialInventory||{});economy={gold:0,exp:0};context={day:1,restoredPlots:0,maxMineFloor:0,season:'spring',...(config.initialContext||{})};ledger=[];autoAccept();}
  function setContext(values){for(const k of ['day','restoredPlots','maxMineFloor'])if(Number.isInteger(values[k])&&values[k]>=0)context[k]=values[k];if(values.season)context.season=values.season;}
  return {accept,grant,action,collect,deliver,buy,snapshot,restore,list,status,hasFlag,canTurnIn,setContext,reset,getInventory:()=>copy(inventory),getEconomy:()=>copy(economy),getContext:()=>copy(context),spec:id=>byId.get(id),sourceEngineSha256:E.sourceSha256};
}};
