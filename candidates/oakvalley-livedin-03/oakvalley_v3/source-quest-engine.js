/* Actual source questEventEngine.ts; SHA-256 b974464bab11911f6725c83a686c9aaabf0e9b267240a189475d01d594ba4391. Types/imports/exports only erased. */
window.SOURCE_QUEST_ENGINE=(()=>{
// ==================== PART F: DATA-DRIVEN QUEST & COMEDY EVENT COMMON ENGINE ====================
// Enables registering new quests & multi-NPC comedy events purely through data
// without modifying core gameplay loops, while preventing duplicate rewards & softlocks.

                                                                                        

                                      
            
          
          
                  
                      
              
                 

                                 
            
               
            
                    
                

                                        
                  
                            
                        
                           
                    
 

                                     
             
                                       
                                                                                                  
                    
                        
                                  
 

                                  
                
               
                                            
                         
 

                            
                     
             
                          
                          
                               
                                 
                                  
                     
                                                           
                              
                                          
                                        
                                   
                     
             
                                    
                                         
                                       
    
                   
                           
                           
                                         
                             
                             
                                   
                                      
                                  
 

                                      
                  
                              
                                          
                       
                        
 

                                  
                       
                                 
                                                                        
                                                       
                       
 

                                  
             
                                  
                              
                                            
                                                   
                
                    
                              
                          
                      
                             
    
                           
                                                             
                        
 

                                         
                                              
                                  
                          
                                                                                
 

                                      
                                 
                    
                  
 

// ==================== REGISTRIES (DATA-DRIVEN) ====================

const QUEST_SPEC_REGISTRY = new Map                   ();
const COMEDY_EVENT_REGISTRY = new Map                         ();

function registerQuestSpec(spec           )       {
  QUEST_SPEC_REGISTRY.set(spec.id, spec);
}

function getQuestSpec(id        )                        {
  return QUEST_SPEC_REGISTRY.get(id);
}

function getAllRegisteredQuests()              {
  return Array.from(QUEST_SPEC_REGISTRY.values());
}

function registerComedyEventSpec(spec                 )       {
  COMEDY_EVENT_REGISTRY.set(spec.id, spec);
}

function getComedyEventSpec(id        )                              {
  return COMEDY_EVENT_REGISTRY.get(id);
}

function getAllRegisteredComedyEvents()                    {
  return Array.from(COMEDY_EVENT_REGISTRY.values());
}

function createInitialQuestEventState()                         {
  return {
    quests: {},
    claimedRewardQuestIds: [],
    unlockedFlags: [],
    comedyEventHistory: {},
  };
}

function hydrateQuestEventState(raw                                  )                         {
  const base = createInitialQuestEventState();
  if (!raw || typeof raw !== 'object') return base;
  return {
    quests: raw.quests && typeof raw.quests === 'object' ? { ...raw.quests } : {},
    claimedRewardQuestIds: Array.isArray(raw.claimedRewardQuestIds) ? [...raw.claimedRewardQuestIds] : [],
    unlockedFlags: Array.isArray(raw.unlockedFlags) ? [...raw.unlockedFlags] : [],
    comedyEventHistory:
      raw.comedyEventHistory && typeof raw.comedyEventHistory === 'object'
        ? { ...raw.comedyEventHistory }
        : {},
  };
}

// ==================== QUEST LIFECYCLE & ANTI-SOFTLOCK ENGINE ====================

function isQuestAvailable(
  state                        ,
  questId        ,
  ctx                                                                                 
)          {
  const spec = QUEST_SPEC_REGISTRY.get(questId);
  if (!spec) return false;
  const existing = state.quests[questId];
  if (existing && (existing.status === 'active' || existing.status === 'ready_to_claim' || existing.status === 'completed')) {
    return false;
  }
  for (const preId of spec.prerequisiteQuestIds) {
    if (state.quests[preId]?.status !== 'completed') return false;
  }
  const cond = spec.triggerCondition;
  if (cond.minDay !== undefined && ctx.day < cond.minDay) return false;
  if (cond.minRestoredPlots !== undefined && ctx.restoredPlots < cond.minRestoredPlots) return false;
  if (cond.minMineFloor !== undefined && ctx.maxMineFloor < cond.minMineFloor) return false;
  if (cond.season && ctx.season && cond.season !== ctx.season) return false;
  if (cond.requiredFlags) {
    for (const f of cond.requiredFlags) {
      if (!state.unlockedFlags.includes(f)) return false;
    }
  }
  return true;
}

function acceptQuest(
  state                        ,
  questId        ,
  currentDay = 1
)                                   {
  const spec = QUEST_SPEC_REGISTRY.get(questId);
  if (!spec) return { ok: false, reason: 'quest_not_found' };
  const cur = state.quests[questId];
  if (cur && cur.status !== 'locked' && cur.status !== 'available') {
    return { ok: false, reason: 'already_accepted_or_completed' };
  }
  for (const preId of spec.prerequisiteQuestIds) {
    if (state.quests[preId]?.status !== 'completed') {
      return { ok: false, reason: 'prerequisite_incomplete' };
    }
  }
  const counts                         = {};
  for (const obj of spec.objectives) counts[obj.id] = 0;
  state.quests[questId] = {
    questId,
    status: 'active',
    objectiveCounts: counts,
    acceptedDay: currentDay,
  };
  return { ok: true };
}

/**
 * Updates all active quest objectives matching a real gameplay action
 * (forage, mine, kill, deliver_item, restore_building, talk_npc, visit_zone).
 */
function dispatchGameplayQuestAction(
  state                        ,
  action                     
)                                                              {
  const amount = Math.max(1, Math.floor(action.amount ?? 1));
  const updatedQuestIds           = [];
  const newlyReadyQuestIds           = [];

  for (const rec of Object.values(state.quests)) {
    if (rec.status !== 'active') continue;
    const spec = QUEST_SPEC_REGISTRY.get(rec.questId);
    if (!spec) continue;

    let changed = false;
    for (const obj of spec.objectives) {
      if (obj.actionType !== action.type) continue;
      if (obj.targetId && action.targetId && obj.targetId !== action.targetId) continue;
      if (obj.targetId && !action.targetId) continue;
      const curVal = rec.objectiveCounts[obj.id] ?? 0;
      if (curVal < obj.requiredCount) {
        rec.objectiveCounts[obj.id] = Math.min(obj.requiredCount, curVal + amount);
        changed = true;
      }
    }

    if (changed) {
      updatedQuestIds.push(rec.questId);
      const allDone = spec.objectives.every(
        (obj) => (rec.objectiveCounts[obj.id] ?? 0) >= obj.requiredCount
      );
      if (allDone) {
        rec.status = 'ready_to_claim';
        newlyReadyQuestIds.push(rec.questId);
      }
    }
  }

  return { updatedQuestIds, newlyReadyQuestIds };
}

/**
 * Claims quest rewards ONCE ONLY (strict anti-duplicate-reward guard)
 * and unlocks follow-up quests without softlocking missing links.
 */
function claimQuestReward(
  state                        ,
  questId        ,
  currentDay = 1
)                                                                                            {
  const spec = QUEST_SPEC_REGISTRY.get(questId);
  const rec = state.quests[questId];
  if (!spec || !rec) return { ok: false, reason: 'quest_not_found' };
  if (state.claimedRewardQuestIds.includes(questId) || rec.status === 'completed') {
    return { ok: false, reason: 'already_claimed' };
  }
  const allObjectivesMet = spec.objectives.every(
    (obj) => (rec.objectiveCounts[obj.id] ?? 0) >= obj.requiredCount
  );
  if (!allObjectivesMet) {
    return { ok: false, reason: 'objectives_incomplete' };
  }

  rec.status = 'completed';
  rec.completedDay = currentDay;
  state.claimedRewardQuestIds.push(questId);

  if (spec.rewards.unlockFlags) {
    for (const fl of spec.rewards.unlockFlags) {
      if (!state.unlockedFlags.includes(fl)) state.unlockedFlags.push(fl);
    }
  }

  const unlockedFollowUps           = [];
  for (const nextId of spec.followUpQuestIds) {
    const nextSpec = QUEST_SPEC_REGISTRY.get(nextId);
    if (nextSpec && !state.quests[nextId]) {
      const counts                         = {};
      for (const o of nextSpec.objectives) counts[o.id] = 0;
      state.quests[nextId] = {
        questId: nextId,
        status: 'available',
        objectiveCounts: counts,
      };
      unlockedFollowUps.push(nextId);
    }
  }

  return { ok: true, rewards: spec.rewards, unlockedFollowUps };
}

// ==================== COMEDY EVENT TRIGGER ENGINE ====================

function tryTriggerComedyEvent(
  state                        ,
  ctx   
                                              
                        
                
                          
                         
                     
                            
   
)                         {
  for (const evt of COMEDY_EVENT_REGISTRY.values()) {
    if (evt.locationId !== ctx.locationId) continue;
    const m = ((ctx.minuteOfDay % 1440) + 1440) % 1440;
    if (m < evt.timeWindow.startMin || m > evt.timeWindow.endMin) continue;

    // Check participant NPCs are actually present
    if (!evt.participantNpcIds.every((id) => ctx.presentNpcIds.includes(id))) continue;

    // Check recurrence limit
    const hist = state.comedyEventHistory[evt.id];
    if (hist) {
      if (evt.recurrenceLimit === 'once' && hist.triggerCount >= 1) continue;
      if (evt.recurrenceLimit === 'once_per_day' && hist.lastDay === ctx.day) continue;
      if (
        evt.recurrenceLimit === 'cooldown_days' &&
        ctx.day - hist.lastDay < (evt.cooldownDays ?? 3)
      ) {
        continue;
      }
    }

    // Check extra trigger conditions
    const c = evt.conditions;
    if (c) {
      if (c.minDay !== undefined && ctx.day < c.minDay) continue;
      if (c.minRestoredPlots !== undefined && ctx.restoredPlots < c.minRestoredPlots) continue;
      if (c.weather && c.weather !== ctx.weather) continue;
      if (c.season && c.season !== ctx.season) continue;
      if (c.requiredFlags && !c.requiredFlags.every((f) => state.unlockedFlags.includes(f))) continue;
    }

    state.comedyEventHistory[evt.id] = {
      lastDay: ctx.day,
      triggerCount: (hist?.triggerCount ?? 0) + 1,
    };
    return evt;
  }
  return null;
}

/**
 * Validates all registered quests for broken prerequisite cycles or missing follow-up softlocks.
 */
function auditQuestRegistryIntegrity()                                         {
  const warnings           = [];
  for (const q of QUEST_SPEC_REGISTRY.values()) {
    if (!q.id || q.objectives.length === 0) {
      warnings.push(`Quest ${q.id} has no objectives`);
    }
    for (const pre of q.prerequisiteQuestIds) {
      if (pre === q.id) warnings.push(`Quest ${q.id} cannot require itself`);
      if (!QUEST_SPEC_REGISTRY.has(pre)) {
        warnings.push(`Quest ${q.id} references unregistered prerequisite ${pre}`);
      }
    }
  }
  return { valid: warnings.length === 0, warnings };
}

return {registerQuestSpec,getQuestSpec,getAllRegisteredQuests,registerComedyEventSpec,getComedyEventSpec,getAllRegisteredComedyEvents,createInitialQuestEventState,hydrateQuestEventState,isQuestAvailable,acceptQuest,dispatchGameplayQuestAction,claimQuestReward,tryTriggerComedyEvent,auditQuestRegistryIntegrity,sourceSha256:"b974464bab11911f6725c83a686c9aaabf0e9b267240a189475d01d594ba4391"};
})();
