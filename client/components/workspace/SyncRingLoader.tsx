'use client';

import { useEffect, useState } from 'react';

interface SyncRingLoaderProps {
  progress?: number;
  label?: string;
  size?: number;
  durationMs?: number;
  fullscreen?: boolean;
}

const TOTAL_TICKS = 24;

export default function SyncRingLoader({
  progress,
  label = 'SYNC',
  size = 132,
  durationMs = 2400,
  fullscreen = true,
}: SyncRingLoaderProps) {
  const isControlled = typeof progress === 'number';
  const [internal, setInternal] = useState(0);
  const [sweepIndex, setSweepIndex] = useState(0);
  const [prefersReducedMotion, setPrefersReducedMotion] = useState(false);

  // Track prefers-reduced-motion inside useEffect so SSR and initial hydration match
  useEffect(() => {
    const mediaQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
    const syncPreference = () => setPrefersReducedMotion(mediaQuery.matches);
    queueMicrotask(syncPreference);
    mediaQuery.addEventListener('change', syncPreference);
    return () => mediaQuery.removeEventListener('change', syncPreference);
  }, []);

  // Auto-cycle progress smoothly with requestAnimationFrame when uncontrolled
  useEffect(() => {
    if (isControlled) return;
    let rafId = 0;
    const start = performance.now();
    const holdMs = 500;
    const cycleMs = durationMs + holdMs;

    const tick = (now: number) => {
      const elapsed = (now - start) % cycleMs;
      setInternal(Math.min(100, (elapsed / durationMs) * 100));
      rafId = requestAnimationFrame(tick);
    };

    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
  }, [isControlled, durationMs]);

  // Ambient clockwise sweep across unfilled ticks (suppressed under reduced motion)
  useEffect(() => {
    if (prefersReducedMotion) return;
    const id = window.setInterval(() => {
      setSweepIndex((prev) => (prev + 1) % TOTAL_TICKS);
    }, 65);
    return () => window.clearInterval(id);
  }, [prefersReducedMotion]);

  const value = Math.max(0, Math.min(100, isControlled ? progress : internal));
  const filledTicks = Math.round((value / 100) * TOTAL_TICKS);

  return (
    <main
      aria-busy="true"
      aria-live="polite"
      style={{
        minHeight: fullscreen ? '100vh' : '220px',
        width: '100%',
        display: 'grid',
        placeItems: 'center',
        background: '#0A0A0A',
        color: '#FFF4E3',
      }}
    >
      <div
        role="progressbar"
        aria-valuenow={Math.round(value)}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={label}
        style={{
          position: 'relative',
          width: size,
          height: size,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          userSelect: 'none',
        }}
      >
        <svg viewBox="0 0 120 120" style={{ width: '100%', height: '100%' }} aria-hidden="true">
          {Array.from({ length: TOTAL_TICKS }).map((_, i) => {
            const isCardinal = i % 6 === 0;
            const rInner = isCardinal ? 38 : 42;
            const rOuter = 50;
            const angle = (i / TOTAL_TICKS) * Math.PI * 2 - Math.PI / 2;
            const x1 = (60 + rInner * Math.cos(angle)).toFixed(2);
            const y1 = (60 + rInner * Math.sin(angle)).toFixed(2);
            const x2 = (60 + rOuter * Math.cos(angle)).toFixed(2);
            const y2 = (60 + rOuter * Math.sin(angle)).toFixed(2);

            const isFilled = i < filledTicks;
            const dist = (sweepIndex - i + TOTAL_TICKS) % TOTAL_TICKS;

            let stroke = 'rgba(255, 244, 227, 0.16)';
            if (isFilled) {
              stroke = '#FFF4E3';
            } else if (!prefersReducedMotion && dist < 4) {
              stroke = `rgba(255, 244, 227, ${(0.55 - dist * 0.11).toFixed(2)})`;
            }

            return (
              <line
                key={i}
                x1={x1}
                y1={y1}
                x2={x2}
                y2={y2}
                stroke={stroke}
                strokeWidth={isCardinal ? 1.8 : 1.3}
                strokeLinecap="round"
                style={prefersReducedMotion ? undefined : { transition: 'stroke 120ms linear' }}
              />
            );
          })}
        </svg>

        <div
          style={{
            position: 'absolute',
            inset: 0,
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <span
            style={{
              fontSize: 15,
              fontWeight: 500,
              fontVariantNumeric: 'tabular-nums',
              color: '#FFF4E3',
            }}
          >
            {Math.round(value)}%
          </span>
          <span
            style={{
              marginTop: 2,
              fontSize: 9,
              textTransform: 'uppercase',
              letterSpacing: '0.22em',
              color: 'rgba(255, 244, 227, 0.45)',
            }}
          >
            {label}
          </span>
        </div>
      </div>
    </main>
  );
}
