'use client';

import { useEffect } from 'react';
import { usePathname } from 'next/navigation';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { SplitText } from 'gsap/SplitText';
import {
  clearWillChange,
  MOTION_DEFAULTS as DEFAULTS,
  MOTION_TO_NEUTRAL as TO_NEUTRAL,
  MOTION_VARIANTS as VARIANTS,
  toFaded,
} from '@/lib/motionUtils';

export default function MotionController() {
  const pathname = usePathname();

  useEffect(() => {
    gsap.registerPlugin(ScrollTrigger, SplitText);

    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const splits: SplitText[] = [];
    const triggers: ScrollTrigger[] = [];
    const boundElements: HTMLElement[] = [];

    const prepSplit = (el: HTMLElement, type: 'lines' | 'words' | 'chars') => {
      if (!el.hasAttribute('aria-label')) {
        el.setAttribute('aria-label', (el.textContent || '').trim());
      }
      const split = SplitText.create(el, {
        type,
        mask: type,
        autoSplit: type === 'lines',
        linesClass: 'motion-line',
        wordsClass: 'motion-word',
        charsClass: 'motion-char',
        onSplit:
          type === 'lines'
            ? (self) => {
                gsap.set(self.lines, { yPercent: el.dataset.animPlayed === '1' ? 0 : 100 });
              }
            : undefined,
      });
      gsap.set(split[type], { yPercent: 100 });
      gsap.set(el, { opacity: 1 });
      splits.push(split);
      (el as HTMLElement & { _motionSplit?: SplitText })._motionSplit = split;
      return split;
    };

    const animateEl = (el: HTMLElement) => {
      if (el.dataset.animDone === '1') return;
      el.dataset.animDone = '1';
      const ds = el.dataset;
      const variant = ds.anim;
      const delay = parseFloat(ds.animDelay || '0') || 0;

      if (variant && variant.startsWith('split-')) {
        const type = variant.replace('split-', '') as 'lines' | 'words' | 'chars';
        const split = (el as HTMLElement & { _motionSplit?: SplitText })._motionSplit;
        if (!split) {
          return gsap.fromTo(el, VARIANTS['fade-up'], {
            ...TO_NEUTRAL,
            duration: DEFAULTS.duration,
            delay,
            ease: DEFAULTS.ease,
            onComplete: () => clearWillChange(el),
          });
        }
        const duration = parseFloat(ds.animDuration || '') || DEFAULTS.splitDuration;
        const stagger = parseFloat(ds.animStagger || '') || DEFAULTS.splitStagger[type];
        ds.animPlayed = '1';
        return gsap.to(split[type], {
          yPercent: 0,
          duration,
          delay,
          ease: DEFAULTS.ease,
          stagger,
          overwrite: 'auto',
          onComplete: () => clearWillChange(el),
        });
      }

      const duration = parseFloat(ds.animDuration || '') || DEFAULTS.duration;

      if (variant === 'stagger') {
        const stagger = parseFloat(ds.animStagger || '') || DEFAULTS.stagger;
        if (!el.children.length) return;
        const kids = el.children;
        return gsap.fromTo(
          kids,
          { opacity: 0, y: 24 },
          {
            ...TO_NEUTRAL,
            duration,
            delay,
            ease: DEFAULTS.ease,
            stagger,
            overwrite: 'auto',
            onComplete: () => clearWillChange(kids),
          }
        );
      }

      const from = (variant && VARIANTS[variant]) || VARIANTS['fade-up'];
      return gsap.fromTo(el, from, {
        ...TO_NEUTRAL,
        duration,
        delay,
        ease: DEFAULTS.ease,
        overwrite: 'auto',
        onComplete: () => clearWillChange(el),
      });
    };

    const setupScrub = (el: HTMLElement, variant: string) => {
      const ds = el.dataset;
      const computedTo = getComputedStyle(el).color;
      const toColor = ds.animTo || computedTo;
      const fromColor = ds.animFrom || toFaded(computedTo, DEFAULTS.fadedAlpha);
      const start = ds.animStart || DEFAULTS.scrubStart;
      const end = ds.animEnd || DEFAULTS.scrubEnd;
      const stagger = parseFloat(ds.animStagger || '0.1') || 0.1;
      const smoothing = parseFloat(ds.animSmoothing || '') || DEFAULTS.scrubSmoothing;

      if (variant === 'scrub-words') {
        if (!el.hasAttribute('aria-label')) {
          el.setAttribute('aria-label', (el.textContent || '').trim());
        }
        const split = SplitText.create(el, {
          type: 'words',
          wordsClass: 'motion-word',
          autoSplit: true,
          onSplit: (self) => {
            gsap.set(self.words, { color: fromColor });
            const tween = gsap.to(self.words, {
              color: toColor,
              ease: 'none',
              stagger,
              scrollTrigger: {
                trigger: el,
                start,
                end,
                scrub: smoothing,
                invalidateOnRefresh: true,
              },
            });
            if (tween.scrollTrigger) triggers.push(tween.scrollTrigger);
            return tween;
          },
        });
        splits.push(split);
        gsap.set(el, { opacity: 1 });
        return;
      }

      gsap.set(el, { color: fromColor, opacity: 1 });
      const tween = gsap.to(el, {
        color: toColor,
        ease: 'none',
        scrollTrigger: { trigger: el, start, end, scrub: smoothing },
      });
      if (tween.scrollTrigger) triggers.push(tween.scrollTrigger);
    };

    const setupParallax = (el: HTMLElement) => {
      const ds = el.dataset;
      const distance = parseFloat(ds.animDistance || '-10') || -10;
      const smoothing = parseFloat(ds.animSmoothing || '') || DEFAULTS.scrubSmoothing;
      const start = ds.animStart || 'top bottom';
      const end = ds.animEnd || 'bottom top';

      gsap.set(el, { opacity: 1 });
      const tween = gsap.to(el, {
        yPercent: distance,
        ease: 'none',
        scrollTrigger: {
          trigger: el,
          start,
          end,
          scrub: smoothing,
          invalidateOnRefresh: true,
        },
      });
      if (tween.scrollTrigger) triggers.push(tween.scrollTrigger);
    };

    let disposed = false;
    let initRaf1 = 0;
    let initRaf2 = 0;
    let refreshTimer: ReturnType<typeof setTimeout> | undefined;

    const bindAll = () => {
      if (disposed) return;
      document.documentElement.classList.add('motion-ready');
      const els = document.querySelectorAll<HTMLElement>('[data-anim]:not([data-anim-bound])');
      els.forEach((el) => {
        el.setAttribute('data-anim-bound', '');
        boundElements.push(el);
        const variant = el.dataset.anim || '';

        if (reduceMotion) {
          gsap.set(el, { clearProps: 'all' });
          return;
        }

        if (variant.startsWith('scrub-')) {
          setupScrub(el, variant);
          return;
        }

        if (variant === 'parallax') {
          setupParallax(el);
          return;
        }

        if (variant.startsWith('split-')) {
          const type = variant.replace('split-', '') as 'lines' | 'words' | 'chars';
          prepSplit(el, type);
        }

        const trigger = el.dataset.animOn || 'scroll';
        if (trigger === 'load' || el.getBoundingClientRect().top <= window.innerHeight * 0.92) {
          animateEl(el);
        } else {
          const st = ScrollTrigger.create({
            trigger: el,
            start: el.dataset.animStart || DEFAULTS.start,
            once: true,
            onEnter: () => animateEl(el),
            onEnterBack: () => animateEl(el),
          });
          triggers.push(st);
        }
      });
      ScrollTrigger.refresh();
    };

    const debouncedRefresh = () => {
      if (disposed) return;
      if (refreshTimer) clearTimeout(refreshTimer);
      refreshTimer = setTimeout(() => {
        if (!disposed) ScrollTrigger.refresh();
      }, 150);
    };

    // Defer GSAP/SplitText DOM mutations until after React hydration completes.
    const initTimer = setTimeout(() => {
      initRaf1 = requestAnimationFrame(() => {
        initRaf2 = requestAnimationFrame(bindAll);
      });
    }, 0);

    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(debouncedRefresh);
    }
    window.addEventListener('orientationchange', debouncedRefresh, { passive: true });

    return () => {
      disposed = true;
      clearTimeout(initTimer);
      cancelAnimationFrame(initRaf1);
      cancelAnimationFrame(initRaf2);
      if (refreshTimer) clearTimeout(refreshTimer);
      window.removeEventListener('orientationchange', debouncedRefresh);
      triggers.forEach((t) => t.kill());
      splits.forEach((s) => s.revert());
      boundElements.forEach((el) => {
        el.removeAttribute('data-anim-bound');
        delete el.dataset.animPlayed;
        delete el.dataset.animDone;
        gsap.set(el, { clearProps: 'opacity,transform,filter,willChange' });
        if (el.dataset.anim === 'stagger') {
          Array.from(el.children).forEach((child) => {
            gsap.set(child, { clearProps: 'opacity,transform,filter,willChange' });
          });
        }
      });
    };
  }, [pathname]);

  return null;
}
