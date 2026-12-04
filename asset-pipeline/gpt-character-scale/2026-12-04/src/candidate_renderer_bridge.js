/* Trial-only bridge for the unchanged REGION-PILOT-04 bundle.
 * Load AFTER js/game.js, before exercising the candidate preview.
 * It patches the module export object only; production files and approval data
 * are not changed. Every drawing route must report its actual review status.
 */
(function (global) {
  'use strict';
  const aliases = Object.freeze({
    receptionist_b: 'sophia', receptionist_c: 'lilith',
    caretaker_b: 'belpina', chef: 'marta', bram: 'bram',
    kyle: 'kyle', ethan: 'ethan', scouter: 'karen', manager: 'player',
  });
  const directions = ['down', 'left', 'up', 'right'];

  function frameAtDuration(durations, order, elapsedSeconds) {
    const total = durations.reduce((a, b) => a + b, 0);
    if (!Number.isFinite(total) || total <= 0) throw Error('Invalid frame durations');
    let t = ((Math.max(0, elapsedSeconds) * 1000) % total + total) % total;
    for (let i = 0; i < durations.length; i++) {
      if (t < durations[i]) return order ? order[i] : i;
      t -= durations[i];
    }
    return order ? order[0] : 0;
  }

  function install(options) {
    if (typeof global.__pilotRequire !== 'function') throw Error('REGION-PILOT-04 bundle not loaded');
    if (!options || typeof options.renderCandidate !== 'function') throw Error('renderCandidate required');
    const module = global.__pilotRequire('/src/game/sdCharacters.js');
    const tracker = global.__pilotRequire('/src/game/renderAssetTracker.js');
    const drawOriginal = module.drawSdCharacter;
    const candidateKeys = new Set(options.candidateKeys || []);
    const allowManager = options.includeProtectedManager === true;
    const cache = new Map();
    let installed = true;

    const report = (char, action, result, drawSize, sourceUrl) => {
      const rec = {
        entityId: char.id, name: char.name, role: char.role,
        subType: char.fixedId || char.advClass || 'unknown', location: char.location,
        x: char.x, y: char.y, state: char.state, action, direction: char.dir,
        renderTier: 'gpt_candidate_trial', assetId: 'candidate:' + result.id,
        assetVersion: options.version || 'elena-scale-review-1', sourceUrl,
        fallbackUsed: Boolean(result.staticOnly),
        fallbackReason: result.staticOnly ? 'same_direction_static_no_walk' : 'trial_unapproved',
        isDevTemporaryFallback: true, drawSize,
      };
      tracker.recordCharacterRenderTrace(rec);
      if (typeof options.onTrace === 'function') options.onTrace(rec);
    };

    const staticOnly = (ctx, char, x, y, drawSize) => {
      const key = char.role === 'fixed_npc' ? 'npc_' + char.fixedId : 'adv_' + char.advClass;
      const url = (options.staticRoot || './assets/sd_sprites/') + key + '.png';
      let img = cache.get(url);
      if (!img) { img = new Image(); img.src = url; cache.set(url, img); }
      const dirIndex = directions.indexOf(char.dir);
      if (dirIndex < 0) throw Error('Unknown four-direction value: ' + char.dir);
      if (img.complete && img.naturalWidth === 384 && img.naturalHeight === 96) {
        const transform = ctx.getTransform();
        const scale = Math.hypot(transform.a, transform.b) || 1;
        const dx = Math.round((x - drawSize / 2) * scale) / scale;
        const dy = Math.round((y + 0.6 - drawSize) * scale) / scale;
        const size = Math.round(drawSize * scale) / scale;
        ctx.save(); ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
        ctx.drawImage(img, dirIndex * 96 + 0.2, 0.2, 95.6, 95.6, dx, dy, size, size);
        ctx.restore();
      }
      report(char, 'static:' + char.dir, { id: key, staticOnly: true }, drawSize, url);
      return { handled: true, headTopOffset: Math.round(drawSize * 0.94) };
    };

    function trialDraw(ctx, char, time, x, y, moving, sitOffset, scaleOverride = 1) {
      if (!installed) return drawOriginal.apply(this, arguments);
      // Elena remains the unchanged visible reference, including her original art.
      if (char.role === 'fixed_npc' && char.fixedId === 'receptionist_a')
        return drawOriginal.apply(this, arguments);
      if (char.role !== 'fixed_npc' && char.role !== 'adventurer')
        return drawOriginal.apply(this, arguments);
      // Furniture actions are explicitly outside this trial. Do not make them
      // appear newly verified through a basic idle/walk renderer.
      const basic = moving || ['idle', 'standing', 'waiting'].includes(char.state);
      if (!basic) return drawOriginal.apply(this, arguments);
      if (char.fixedId === 'manager' && (!allowManager ||
          (typeof options.isCustomManager === 'function' && options.isCustomManager(char))))
        return drawOriginal.apply(this, arguments);
      const key = char.role === 'fixed_npc' ? aliases[char.fixedId] : 'adv_' + char.advClass;
      // Only explicitly selected, reviewed candidates belong to this trial.
      // Untargeted adventurers/NPCs keep their existing production render route.
      if (!key || !candidateKeys.has(key)) return drawOriginal.apply(this, arguments);
      const drawSize = 18 * scaleOverride;
      if (key && candidateKeys.has(key)) {
        const result = options.renderCandidate(ctx, {
          id: key, char, action: moving ? 'walk' : 'idle', direction: char.dir,
          elapsedSec: moving ? Math.max(0, char.animTimer || 0) : Math.max(0, time || 0),
          x, y, drawSize, originOffsetY: 0.6, sampler: 'pixel_snap_high',
          sourceTimingMode: options.timingMode || 'elena_reference',
          // Preserve raw source durations in source metadata; a trial can compare
          // original 720 ms timing against the 6/9.5 second Elena cycle.
          trialWalkFps: 9.5, trialIdleFps: char.dir === 'down' ? 4.5 : 4,
        });
        if (result && result.handled) {
          report(char, (moving ? 'walk' : 'idle') + ':' + char.dir,
            { id: key, staticOnly: Boolean(result.staticOnly) }, drawSize, result.sourceUrl || 'trial-local');
          return result;
        }
      }
      // No anatomical slicing, no mirrored direction, no artificial body stretch.
      // An absent candidate can only show its exact same-direction static frame.
      return staticOnly(ctx, char, x, y, drawSize);
    }
    module.drawSdCharacter = trialDraw;
    return { aliases, uninstall() { if (module.drawSdCharacter === trialDraw) module.drawSdCharacter = drawOriginal; installed = false; } };
  }
  global.installCharacterScaleTrialBridge = install;
  global.characterTrialFrameAtDuration = frameAtDuration;
})(globalThis);
