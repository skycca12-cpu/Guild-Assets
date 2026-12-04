# Elena-size character runtime audit — REGION-PILOT-04 copy

Scope: attached game copy only. Original source art, game main, remote review jobs, and approval records were not modified. This report does not certify the current official game build or user approval.

## Confirmed implementation differences

| Path | Source layout | World draw size | Origin relative to character foot | Timing | Motion source |
|---|---|---:|---|---|---|
| Protected Elena V2 | 96×96, 8 columns × 19 rows | 18×18 | x−9, y+0.6−18 | idle down 4.5 fps, other idle 4; walk 9.5 | 4 idle + 6 walk frames per direction |
| External character renderer | sheets divided by manifest frame count | **20.7×20.7** from 18×1.15 | x−10.35, y+2−20.7 | idle 3.2 fps; walk 7; source duration JSON ignored | downloaded directional sheet; fallback can mirror or hold another available frame |
| Local SD static sheet fallback | 384×96, one frame per direction | humanoids 18; manager 18.75 | y+1−size, plus state offsets | synthetic 4-step cycle at 8 fps | image lower 21% split into left/right bands, translated; idle scales body by about 1.4% |
| Procedural fallback | generated 40×48 canvas | about 18×21 | y−height+2+breathing | procedural | body drawn from primitive shapes |

The 15% external size addition, different foot offsets, ignored metadata timing, and fallback motion method are concrete causes of inconsistent display. Merely putting all sheets in a 96×96 cell cannot remove these differences.

## Actual routing and mapping

`sdCharacters.drawSdCharacter` protects Elena before checking any external asset. Other supported NPCs and adventurers first try `externalAssetSync.tryDrawApprovedExternalCharacter`; local SD/procedural paths are fallbacks. It would be inaccurate to claim all characters currently use sliced-image walking.

The local external mapping is receptionist_c→lilith, caretaker_b→belpina, chef→marta, bram→bram, kyle→kyle, ethan→ethan. It returns `null` for receptionist_b despite current remote Sophia assets, and has no manager/player or scouter/Karen case. Elena maps to elena but is normally intercepted by the protected V2 route.

External assets are loaded through `/api/guild-assets/manifest` (or `/release-bundle/manifest.json` in release mode). Only `stateItems` with `status=complete`, `quality.fileCheck=passed`, and `quality.visualCheck=passed` become approved renderer entries. Trial candidates must not be inserted using fake passed flags.

`source/remote_baseline` metadata observed for Sophia walk preserves 130/120/110/130/120/110 ms, 720 ms total, 96×96 frames, footAnchor(48,92), drawSize18, tile16, nearest sampler. This differs from Elena V2's 631.58 ms total and high-quality snapped sampler. The candidate renderer should preserve that source metadata and label any trial timing/sampling override separately.

## Non-destructive integration option

The copied bundle exports its module loader as `globalThis.__pilotRequire`. Modules call the mutable exports object, so the exact live GameCanvas draw route can be tested by wrapping `__pilotRequire('/src/game/sdCharacters.js').drawSdCharacter` after the bundle loads.

`candidate_renderer_bridge.js` implements this trial-only bridge. It leaves Elena on the original function and uses the parent-authored `renderCandidate` for selected characters. It supplies common 18 px draw size, y+0.6 origin, 9.5 fps walking target, the actual direction and elapsed time. Source metadata is not rewritten. A missing candidate may only use the same-direction static frame; it cannot mirror, cut body parts, or stretch a character to fake walking. Existing furniture states delegate to the untouched source renderer. Manager override requires explicit `includeProtectedManager:true`, with optional custom-manager protection. `uninstall()` restores the original export.

No fixture metadata is stamped approved, and render traces are labeled `gpt_candidate_trial`/`trial_unapproved`. The bridge does not update official code and is not itself an asset approval.

## Executed verification and limits

- Exact source module bodies and their hashes are in `original_module_manifest.json` and `original_*.js`.
- `static_sheet_inventory.json` measures the actual 24 local SD PNGs and four directional alpha bounds. Those source sheets each contain one image per direction, not walk cycles.
- `candidate_renderer_bridge.js` passed Node syntax validation. `bridge_logic_results.json` records seven executed logic checks: mapping/common size, protected Elena, missing-walk static-only behavior, preserving furniture states, manager opt-in, duration boundaries, reversible installation.
- The **unchanged** `sdV2Renderer` module executed using Node VM and `@napi-rs/canvas`; all 40 idle/walk frames were rendered at 18 world pixels and 4× camera. `elena_actual_renderer_nodecanvas.png` is this output. All eight clip indexing/loop tests passed (`nodecanvas_results.json`). This is a standalone execution of the real render function, **not a full in-game/browser test**.
- Local Chromium could not start: `/usr/bin/chromium` is a wrapper with missing `/usr/lib/chromium/chromium` executable, exit 127. Playwright's browser caches were absent. Installing Chromium from the official Playwright CDN returned HTTP 403 Site Unavailable; repeated attempts were stopped. `browser_blocker.json` records the cause. `browser_runtime_audit.py` is ready but has not passed in this environment.
- Visual identity/quality, foot sliding during actual movement, every transition, save/load, multiplayer, current official integration, and user acceptance are separate gates. No browser PASS or graphic approval is claimed here.

## Recommended checks when a browser is available

Use actual rendered traces to confirm every candidate's exact direction and source URL. Compare Elena/candidate side by side at 18 logical px, default camera and magnified camera. Check down→left→up→right→idle transitions without art generation changes. Verify right-facing accessory orientation, feet near the common baseline, constant body proportions, and no missing/held/mirrored substitute frames. Inspect walk loop last→first in motion. Keep original 720 ms and trial 631.58 ms playback available for review; don't silently convert metadata.
