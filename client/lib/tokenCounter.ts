export const TOKEN_COUNTER_CONFIG = {
  anchorTotal: 12442032540,
  anchorMs: Date.parse('2026-07-21T00:00:00Z'),
  dailyRate: 60950000,
  variance: 0.08,
  cycleMs: 3500,
  minAnimMs: 900,
  maxAnimMs: 1700,
} as const;

const SECONDS_PER_DAY = 86400;
const BASE_PER_SEC = TOKEN_COUNTER_CONFIG.dailyRate / SECONDS_PER_DAY;
const TAU = Math.PI * 2;

function hash01(n: number): number {
  const x = Math.sin(n * 12.9898 + 78.233) * 43758.5453123;
  return x - Math.floor(x);
}

function integratedTotal(elapsedSec: number): number {
  const a1 = TOKEN_COUNTER_CONFIG.variance * 0.65;
  const a2 = TOKEN_COUNTER_CONFIG.variance * 0.35;
  const p1 = 67;
  const p2 = 19;
  const phase2 = 1.2;

  const wobble1 = a1 * (p1 / TAU) * (1 - Math.cos((TAU * elapsedSec) / p1));
  const wobble2 =
    a2 * (p2 / TAU) * (Math.cos(phase2) - Math.cos((TAU * elapsedSec) / p2 + phase2));

  return TOKEN_COUNTER_CONFIG.anchorTotal + BASE_PER_SEC * elapsedSec + BASE_PER_SEC * (wobble1 + wobble2);
}

export function formatTokenValue(value: number): string {
  return Math.floor(value).toLocaleString('en-US');
}

export interface TokenCycle {
  cycleIndex: number;
  animMs: number;
  startValue: number;
  endValue: number;
}

export function getTokenCycle(nowMs: number): TokenCycle {
  const { anchorMs, cycleMs, minAnimMs, maxAnimMs } = TOKEN_COUNTER_CONFIG;
  const elapsedMs = Math.max(0, nowMs - anchorMs);
  const cycleIndex = Math.floor(elapsedMs / cycleMs);
  const cycleStartMs = anchorMs + cycleIndex * cycleMs;
  const cycleEndMs = cycleStartMs + cycleMs;
  const animMs = minAnimMs + hash01(cycleIndex) * (maxAnimMs - minAnimMs);

  return {
    cycleIndex,
    animMs,
    startValue: integratedTotal((cycleStartMs - anchorMs) / 1000),
    endValue: integratedTotal((cycleEndMs - anchorMs) / 1000),
  };
}
