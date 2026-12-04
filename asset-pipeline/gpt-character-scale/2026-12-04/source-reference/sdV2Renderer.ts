import { Direction } from './types';

// ==================== ELENA v2 HIGH-FIDELITY 96x96 SD SPRITE ENGINE ====================
// Extracted directly from the studio Elena reference art at full 96x96/cell resolution
// Atlas: 8 cols x 19 rows = 768x1824 px (96 genuine frames)
// 100% locked 2.1-head proportions, outfit consistency, and foot anchors across all 19 actions.

export type ElenaV2AnimId =
  | 'idle_down'
  | 'idle_left'
  | 'idle_up'
  | 'idle_right'
  | 'walk_down'
  | 'walk_left'
  | 'walk_up'
  | 'walk_right'
  | 'sit_down'
  | 'seated_idle'
  | 'stand_up'
  | 'eat'
  | 'drink'
  | 'talk'
  | 'work'
  | 'sleep'
  | 'collapse'
  | 'get_up'
  | 'emote';

export type SdRenderFilterMode = 'pixel_snap' | 'nearest' | 'smooth_high';

export interface SdV2AnimSpec {
  id: ElenaV2AnimId;
  labelKo: string;
  row: number;
  frames: number;
  fps: number;
  loop: boolean;
}

export const ELENA_V2_SHEET_URL = '/assets/sd_v2/elena_v2_sheet.png?v=6';
export const ELENA_V2_CELL = 96;

export const ELENA_EMOTE_LABELS = ['기본', '기쁨', '놀람', '당황', '생각 중', '윙크'] as const;

export const ELENA_V2_ANIMS: Record<ElenaV2AnimId, SdV2AnimSpec> = {
  idle_down:   { id: 'idle_down',   labelKo: '대기 · 정면',      row: 0,  frames: 4, fps: 4.5, loop: true },
  idle_left:   { id: 'idle_left',   labelKo: '대기 · 좌측',      row: 1,  frames: 4, fps: 4.0, loop: true },
  idle_up:     { id: 'idle_up',     labelKo: '대기 · 후면',      row: 2,  frames: 4, fps: 4.0, loop: true },
  idle_right:  { id: 'idle_right',  labelKo: '대기 · 우측',      row: 3,  frames: 4, fps: 4.0, loop: true },
  walk_down:   { id: 'walk_down',   labelKo: '걷기 · 정면',      row: 4,  frames: 6, fps: 9.5, loop: true },
  walk_left:   { id: 'walk_left',   labelKo: '걷기 · 좌측',      row: 5,  frames: 6, fps: 9.5, loop: true },
  walk_up:     { id: 'walk_up',     labelKo: '걷기 · 후면',      row: 6,  frames: 6, fps: 9.5, loop: true },
  walk_right:  { id: 'walk_right',  labelKo: '걷기 · 우측',      row: 7,  frames: 6, fps: 9.5, loop: true },
  sit_down:    { id: 'sit_down',    labelKo: '앉기',             row: 8,  frames: 4, fps: 7.5, loop: false },
  seated_idle: { id: 'seated_idle', labelKo: '착석 유지',        row: 9,  frames: 4, fps: 4.0, loop: true },
  stand_up:    { id: 'stand_up',    labelKo: '일어서기',         row: 10, frames: 4, fps: 7.5, loop: false },
  eat:         { id: 'eat',         labelKo: '식사',             row: 11, frames: 6, fps: 5.5, loop: true },
  drink:       { id: 'drink',       labelKo: '음주',             row: 12, frames: 6, fps: 5.5, loop: true },
  talk:        { id: 'talk',        labelKo: '대화',             row: 13, frames: 4, fps: 5.5, loop: true },
  work:        { id: 'work',        labelKo: '접수 업무',        row: 14, frames: 6, fps: 5.5, loop: true },
  sleep:       { id: 'sleep',       labelKo: '수면 (침대)',      row: 15, frames: 4, fps: 2.8, loop: true },
  collapse:    { id: 'collapse',    labelKo: '쓰러지기',         row: 16, frames: 6, fps: 7.5, loop: false },
  get_up:      { id: 'get_up',      labelKo: '다시 일어나기',    row: 17, frames: 6, fps: 7.5, loop: false },
  emote:       { id: 'emote',       labelKo: '감정 표현 (6종)',  row: 18, frames: 6, fps: 1.5, loop: true },
};

// Calibrated 18px humanoid metrics (-25% from 24px; monsters preserve species hierarchy!)
export const SD_V2_METRICS = {
  humanoidDrawSize: 18,       // 96x96 high-detail art rendered crisply at 18x18 logical px (-25% vs 24px)
  managerDrawSize: 18.75,     // 25 -> 18.75 (-25%)
  sleepDrawSize: 22.5,        // Cozy tucked-in bed sprite matches 16x22 bed footprint cleanly
  monsterSizes: {
    slime: 18,
    standard: 24,
    minotaur: 28,
    giantBoss: 34,
  },
  // Calibrated furniture & interaction anchor offsets for full-body 18px 2.1-head characters on 16x16 tiles
  sitOffsetY: 1.0,            // Seated boots (y=90/96) rest naturally on the chair floor
  tableActionOffsetY: 1.0,    // Full-body seated Eat/Drink matches seated_idle exactly (zero vertical jump!)
  deskBehindOffsetY: 5.0,     // Full-body Work at y=62.5 behind y=64 desk: quill & hands rest above oak counter, boots hide naturally behind desk
  shadow: { outerRx: 4.6, outerRy: 1.9, innerRx: 3.0, innerRy: 1.25 },
  selectionRing: { rx: 6.8, ry: 3.0 },
  clickHitbox: { halfW: 10, topReach: 20, bottomReach: 4 }, // 20x24px
  collisionRadiusHumanoid: 4.6,
  collisionRadiusManager: 4.5,
  headTopRatio: 0.94,
  handProp: { sideX: 6.2, frontX: 5.2, y: -5.5 },
} as const;

let elenaSheetImg: HTMLImageElement | null = null;

export function getElenaV2Sheet(): HTMLImageElement | null {
  if (typeof window === 'undefined') return null;
  if (!elenaSheetImg) {
    elenaSheetImg = new Image();
    elenaSheetImg.src = ELENA_V2_SHEET_URL;
  }
  return elenaSheetImg.complete && elenaSheetImg.naturalWidth > 0 ? elenaSheetImg : null;
}

export function getDirectionalAnim(base: 'idle' | 'walk', dir: Direction): ElenaV2AnimId {
  return `${base}_${dir}` as ElenaV2AnimId;
}

export function computeAnimFrameIndex(animId: ElenaV2AnimId, elapsedSec: number): number {
  const spec = ELENA_V2_ANIMS[animId];
  const raw = Math.floor(Math.max(0, elapsedSec) * spec.fps);
  return spec.loop ? raw % spec.frames : Math.min(spec.frames - 1, raw);
}

/**
 * Draws the high-fidelity 96x96 Elena v2 sprite onto a world-space Canvas context
 * with device-pixel-snapped crisp high-quality filtering so facial details, eyes,
 * hair shading, and dark-brown outlines stay crystal clear at every zoom level.
 */
export function drawElenaV2Sprite(
  ctx: CanvasRenderingContext2D,
  animId: ElenaV2AnimId,
  frameIdx: number,
  x: number,
  y: number,
  drawSize: number,
  filterMode: SdRenderFilterMode,
  options?: {
    drawShadow?: boolean;
    yOffset?: number;
  }
): { headTopOffset: number } {
  const img = getElenaV2Sheet();
  const spec = ELENA_V2_ANIMS[animId];
  const f = Math.max(0, Math.min(spec.frames - 1, frameIdx));
  const isSleep = animId === 'sleep';
  const effectiveSize = isSleep
    ? Math.round(drawSize * (SD_V2_METRICS.sleepDrawSize / SD_V2_METRICS.humanoidDrawSize) * 10) / 10
    : drawSize;
  const drawShadow = options?.drawShadow ?? !isSleep;
  const yOffset = options?.yOffset ?? 0;

  if (drawShadow) {
    const isFlat = (animId === 'collapse' && f >= 3) || (animId === 'get_up' && f <= 1);
    const rxMult = isFlat ? 1.45 : 1.0;
    const s = SD_V2_METRICS.shadow;
    const scaleRatio = drawSize / SD_V2_METRICS.humanoidDrawSize;
    ctx.save();
    ctx.fillStyle = 'rgba(18, 9, 6, 0.24)';
    ctx.beginPath();
    ctx.ellipse(x, y + 0.6, s.outerRx * scaleRatio * rxMult, s.outerRy * scaleRatio, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = 'rgba(12, 6, 4, 0.35)';
    ctx.beginPath();
    ctx.ellipse(x, y + 0.6, s.innerRx * scaleRatio * rxMult, s.innerRy * scaleRatio, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  if (!img) {
    return { headTopOffset: Math.round(effectiveSize * SD_V2_METRICS.headTopRatio) };
  }

  const destX = x - effectiveSize / 2;
  const destY = y + 0.6 + yOffset - effectiveSize;
  const srcX = f * ELENA_V2_CELL;
  const srcY = spec.row * ELENA_V2_CELL;

  ctx.save();
  if (filterMode === 'nearest') {
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(img, srcX, srcY, ELENA_V2_CELL, ELENA_V2_CELL, destX, destY, effectiveSize, effectiveSize);
  } else if (filterMode === 'smooth_high') {
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(
      img,
      srcX + 0.25,
      srcY + 0.25,
      ELENA_V2_CELL - 0.5,
      ELENA_V2_CELL - 0.5,
      destX,
      destY,
      effectiveSize,
      effectiveSize
    );
  } else {
    // 'pixel_snap' — device-pixel-locked high-quality resampling for 96x96 hi-bit pixel art
    // Preserves crisp eyes, soft hair shading & dark-brown outlines without nearest-neighbor pixel dropping!
    const m = ctx.getTransform();
    const curScale = Math.hypot(m.a, m.b) || 1;
    const physSize = effectiveSize * curScale;

    const snappedX = Math.round(destX * curScale) / curScale;
    const snappedY = Math.round(destY * curScale) / curScale;
    const snappedSize = Math.round(physSize) / curScale;

    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(
      img,
      srcX + 0.2,
      srcY + 0.2,
      ELENA_V2_CELL - 0.4,
      ELENA_V2_CELL - 0.4,
      snappedX,
      snappedY,
      snappedSize,
      snappedSize
    );
  }
  ctx.restore();

  return { headTopOffset: Math.round(effectiveSize * SD_V2_METRICS.headTopRatio) };
}

/**
 * Subtle warm floor contact shadow under the reconstructed pixel-art sleep bed
 * so the tucked-in Elena bed sprite blends seamlessly onto the guild floor planks.
 */
export function drawSleepBedGrounding(
  ctx: CanvasRenderingContext2D,
  bedCenterX: number,
  bedBaseY: number
) {
  ctx.save();
  ctx.fillStyle = 'rgba(14, 7, 5, 0.30)';
  ctx.beginPath();
  ctx.ellipse(bedCenterX, bedBaseY + 0.5, 9.5, 3.2, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

