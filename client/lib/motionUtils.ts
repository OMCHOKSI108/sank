import type gsap from 'gsap';

export const MOTION_DEFAULTS = {
  duration: 0.9,
  ease: 'expo.out',
  start: 'top 85%',
  end: 'bottom 50%',
  stagger: 0.1,
  splitStagger: { lines: 0.08, words: 0.04, chars: 0.015 } as Record<string, number>,
  splitDuration: 1.0,
  scrubStart: 'top 80%',
  scrubEnd: 'bottom 50%',
  scrubSmoothing: 0.5,
  fadedAlpha: 0.22,
};

export const MOTION_VARIANTS: Record<string, gsap.TweenVars> = {
  fade: { opacity: 0 },
  'fade-up': { opacity: 0, y: 32 },
  'fade-down': { opacity: 0, y: -32 },
  'fade-left': { opacity: 0, x: -32 },
  'fade-right': { opacity: 0, x: 32 },
  scale: { opacity: 0, scale: 0.94 },
  blur: { opacity: 0, filter: 'blur(10px)' },
};

export const MOTION_TO_NEUTRAL: gsap.TweenVars = {
  opacity: 1,
  y: 0,
  x: 0,
  scale: 1,
  filter: 'blur(0px)',
};

export function toFaded(cssColor: string, alpha: number): string {
  const m = cssColor.match(/\d+(\.\d+)?/g);
  if (!m || m.length < 3) return `rgba(0, 0, 0, ${alpha})`;
  return `rgba(${m[0]}, ${m[1]}, ${m[2]}, ${alpha})`;
}

export function clearWillChange(target: Element | HTMLCollection): void {
  if (!target) return;
  if ('style' in target) {
    (target as HTMLElement).style.willChange = 'auto';
  } else if ('length' in target) {
    for (let i = 0; i < target.length; i++) {
      const child = target[i] as HTMLElement;
      if (child?.style) child.style.willChange = 'auto';
    }
  }
}
