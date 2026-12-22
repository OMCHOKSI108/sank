import { useEffect, useRef } from 'react';

const TYPE_MS = 55;
const DELETE_MS = 25;
const HOLD_TYPED_MS = 1800;
const HOLD_EMPTY_MS = 350;
const VARIANCE = 0.4;
const RESIZE_DEBOUNCE_MS = 100;

function randDelay(base: number, variance: number): number {
  return base * (1 - variance + Math.random() * 2 * variance);
}

export function useTypewriter(prompts: readonly string[]) {
  const viewportRef = useRef<HTMLDivElement>(null);
  const trackRef = useRef<HTMLDivElement>(null);
  const textRef = useRef<HTMLSpanElement>(null);
  const cursorRef = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    const viewport = viewportRef.current;
    const track = trackRef.current;
    const textEl = textRef.current;
    const cursor = cursorRef.current;
    if (!viewport || !track || !textEl || !cursor || prompts.length === 0) return;

    let promptIdx = 0;
    let charIdx = 0;
    let phase: 'type' | 'hold-typed' | 'delete' | 'hold-empty' = 'type';
    let timer: ReturnType<typeof setTimeout> | null = null;
    let resizeTimer: ReturnType<typeof setTimeout> | null = null;
    let active = true;

    const setBlink = (on: boolean) => {
      cursor.classList.toggle('homeexp_hero-blink', on);
    };

    const updateScroll = () => {
      const vw = viewport.clientWidth;
      const tw = track.scrollWidth;
      track.style.transform = tw > vw ? `translateX(${-(tw - vw + 4)}px)` : 'translateX(0)';
    };

    const tick = () => {
      if (!active) return;
      const current = prompts[promptIdx];
      if (!current) return;

      if (phase === 'type') {
        setBlink(false);
        if (charIdx < current.length) {
          charIdx++;
          textEl.textContent = current.slice(0, charIdx);
          updateScroll();
          timer = setTimeout(tick, randDelay(TYPE_MS, VARIANCE));
        } else {
          phase = 'hold-typed';
          setBlink(true);
          timer = setTimeout(tick, HOLD_TYPED_MS);
        }
      } else if (phase === 'hold-typed') {
        phase = 'delete';
        tick();
      } else if (phase === 'delete') {
        setBlink(false);
        if (charIdx > 0) {
          charIdx--;
          textEl.textContent = current.slice(0, charIdx);
          updateScroll();
          timer = setTimeout(tick, randDelay(DELETE_MS, VARIANCE * 0.5));
        } else {
          phase = 'hold-empty';
          setBlink(true);
          timer = setTimeout(tick, HOLD_EMPTY_MS);
        }
      } else {
        promptIdx = (promptIdx + 1) % prompts.length;
        phase = 'type';
        tick();
      }
    };

    let obs: IntersectionObserver | undefined;
    if ('IntersectionObserver' in window) {
      obs = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting && !active) {
              active = true;
              tick();
            } else if (!entry.isIntersecting && active) {
              active = false;
              if (timer) clearTimeout(timer);
            }
          });
        },
        { threshold: 0.05 }
      );
      obs.observe(viewport);
    }

    const onResize = () => {
      if (resizeTimer) clearTimeout(resizeTimer);
      resizeTimer = setTimeout(updateScroll, RESIZE_DEBOUNCE_MS);
    };
    window.addEventListener('resize', onResize, { passive: true });
    tick();

    return () => {
      active = false;
      if (timer) clearTimeout(timer);
      if (resizeTimer) clearTimeout(resizeTimer);
      obs?.disconnect();
      window.removeEventListener('resize', onResize);
    };
  }, [prompts]);

  return { viewportRef, trackRef, textRef, cursorRef };
}
