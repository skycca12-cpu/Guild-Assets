# Elena V2 — independent four-direction idle / walk audit

Status: **그래픽검수대기**. This report is an independent inspection of the existing source, not user approval, not a replacement sprite, and not proof of official game integration.

## Source and frame layout

- Source: `source/elena_v2_sheet.png`, 768×1824 RGBA.
- SHA-256: `47fe1ff6ce7e89384556e209fa9181b119e01c15add3160fe7909308e7185a4f`.
- Source pixels were not modified. The forty PNGs here are exact 96×96 crops.
- Frame rows 0–3: idle down, left, up, right; four slots per row.
- Frame rows 4–7: walk down, left, up, right; six slots per row.
- Parent's separate current-game source inspection confirmed idle down 4.5 FPS, other idle directions 4 FPS, all walk directions 9.5 FPS. The review GIF approximates 9.5 FPS with alternating 100/110 ms delays, 630 ms per cycle versus the engine's 631.58 ms.
- Renderer: 18 world-unit square draw from a 96×96 source cell, 16 world-unit floor tiles, image smoothing enabled with high quality, physical-pixel snapping and bottom offset +0.6. These are current rendering facts, not new approved style choices.

## Inspected evidence

- `contact_idle_2x.png`: all 16 idle slots at nearest-neighbor 2×, composited only for review.
- `contact_walk_2x.png`: all 24 walk slots at nearest-neighbor 2×.
- `feet_sequence.png`: all 24 lower-body poses at nearest-neighbor 3×.
- `walk_four_directions_audit.gif`: 4 directions played simultaneously with the actual walk cadence approximated in GIF format; review colors quantized by a common palette.
- `metrics.json`: per-frame source hashes, alpha bounds, transparency data, pairwise comparisons, exact mirror analysis, and head comparison.
- `walk_draw18_nearest.png`: **diagnostic nearest-neighbor reduction only**; it is not the smoothing-enabled game renderer and must not be represented as an in-game screenshot.
- `render_check.html`: ready-to-run browser comparison using the actual smoothing mode at 18 and 72 physical pixels. No screenshot was obtained here because the installed Chromium wrapper points to a missing executable.

## Structural result

All forty required source slots contain a visible character. None touches a 96×96 cell edge. Transparency is present and there is no opaque rectangular background. Visible bounds are 43–55 px wide and 84–89 px high, with an exclusive bottom bound of 92 or 93. At an 18-unit square draw, the visible body height is 15.75–16.69 world units. Do not confuse the full source cell or full render square with body height.

The foot baseline is consistent within one source pixel. One source pixel is 0.1875 world units at the 18-unit draw. The dominant hair, clothes, face, skin and outline palette remains recognizably Elena throughout these forty frames. There is no missing head, detached arm, opaque pasted rectangle, clipped limb or gross body collapse in the inspected still frames.

Partial-alpha edge pixels number 49–88 per frame. Visible colors number roughly 2,486–3,201, so pixel-difference counts alone do not establish a visual identity defect. This is a shaded SD source rendered into a small game sprite, not a hard-edged 16-color sprite.

## Direction-by-direction findings

| Direction | Idle | Walk | Remaining check |
| --- | --- | --- | --- |
| Down | Four distinct slots. Hair and clothes recognizable. | Six slots, visible alternating foot lift. Head region is exactly the idle0 head after small x/y translations in all six frames. | Actual ground speed versus foot timing; actual idle-to-walk and stop transition. |
| Left | Slots 0=3 and 1=2, so two distinct poses over four slots. This is compatible with a simple breathing loop and is not itself a defect. | Six distinct poses; knees, feet and arm swing change. Walking head is separately drawn and sits approximately two source pixels higher than the idle head. | Check the idle/walk head and neck change at normal camera zoom. |
| Up | Slots 0=3 and 1=2, two distinct poses. | Six slots; foot lifts alternate, but four phases are very close to neutral. Minimum exclusive bottom changes 92/93. Most head phases are identical to idle after translation. | Whether the small foot changes remain readable at actual zoom; any visible foot sliding during motion. |
| Right | Slots 0=3 and 1=2, two distinct poses. Right idle is a separately drawn source. | **All six walking frames are exact horizontal mirrors of the corresponding left walking frames.** Head is about three source pixels above the idle head before alignment. | Check idle/walk silhouette continuity, hair-side details and illumination. Mirroring alone does not prove failure, but must not be described as six separately authored right-facing poses. |

## Visual judgment and gate

The source is useful as a **size and silhouette reference** and is substantially more consistent than an arbitrary new redraw. Static frame inspection does not justify calling all four walks finally approved. Especially inspect side-facing idle→walk→idle transitions and walking foot contact in the real map, with the existing approved Elena appearance visible alongside.

No finished body-motion correction was made by this audit. No game code, approved sprite, schedule or remote lease was modified.

The source does not need to be replaced merely because the idle loop has duplicate slots. Likewise, differences in frame bounds cannot be fixed by individually stretching or normalizing every pose: that would erase intentional movement and change proportions. Use a common source cell, a single character-level scale and a stable foot pivot.

## Proposed common scale contract for other characters

- 96×96 source cells and a stable foot reference near (48, 92).
- 18 world-unit render square on 16-unit tiles, matching Elena V2's current pipeline.
- Small human characters should have a similar occupied **height range**, while retaining original body width, gender presentation, clothing, head shape and distinguishing silhouette.
- Do not make broad men, tall characters or non-humans identical to Elena's narrow body width. Any deliberate size exception should be explicit.
- Down/left/up/right real source rows; idle and walk state timings recorded separately.
- One constant scale/pivot per character, not a different transform per frame to hide drift.
- Preserve the approved character master and save new scale/layout outputs as candidates until normal-scale and transition review is complete.

## Browser execution limit

Direct Playwright launch failed with exit 127: `/usr/bin/chromium` invokes missing `/usr/lib/chromium/chromium`. Playwright's configured cache executable `/home/agent/.cache/ms-playwright/chromium-1234/chrome-linux64/chrome` is also absent. No in-game visual pass or browser pass is claimed. The parent was notified and may use an independently available browser.
