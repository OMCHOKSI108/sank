import { useEffect, useRef } from 'react';
import { createPanelController, waitForImageLoad, type PanelState } from '@/lib/industryPanelAnim';

const DEFAULT_DURATION = 9000;

export function useIndustryTabs() {
  const rootRef = useRef<HTMLElement>(null);

  useEffect(() => {
    const root = rootRef.current;
    if (!root) return;

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const compact = window.matchMedia('(max-width: 991px)');
    const saveData = !!(navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData;
    const all = (scope: ParentNode, sel: string) => Array.from(scope.querySelectorAll<HTMLElement>(sel));
    const shown = (el: HTMLElement) => !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length);

    const panelStates = new WeakMap<HTMLElement, PanelState>();
    const ctrl = createPanelController(panelStates, compact, reduced);

    const menu = root.querySelector<HTMLElement>('.industry-tabs_menu');
    const content = root.querySelector<HTMLElement>('.industry-tabs_content');
    const visibleTabs = all(root, '.industry-tabs_tab').filter(shown);
    const tabs = visibleTabs.length ? visibleTabs : all(root, '.industry-tabs_tab');
    if (!tabs.length) return;

    const panesByIndex: Record<string, HTMLElement> = {};
    all(root, '.industry-tabs_pane').forEach((p) => {
      const idx = p.getAttribute('data-it-index');
      if (idx) panesByIndex[idx] = p;
    });

    const items = tabs.map((tab) => {
      const idx = tab.getAttribute('data-it-index') || '';
      const pane = panesByIndex[idx] || null;
      return { tab, pane, panels: pane ? all(pane, '.industry-panel_component') : [] };
    });

    const visualIO = new IntersectionObserver(
      (entries) => {
        entries.forEach((e) => {
          const panel = e.target.closest<HTMLElement>('.industry-panel_component');
          if (!panel) return;
          const st = ctrl.getState(panel);
          st.visible = e.isIntersecting && e.intersectionRatio >= 0.05;
          if (st.visible && st.pending) ctrl.play(panel);
        });
      },
      { threshold: [0, 0.05, 0.2] }
    );
    all(root, '.industry-panel_visual').forEach((v) => visualIO.observe(v));

    const duration = Math.max(parseInt(root.getAttribute('data-it-duration') || '', 10) || DEFAULT_DURATION, 3000);
    let autoplay = items.length > 1 && !reduced;
    root.setAttribute('data-it-autoplay', autoplay ? 'on' : 'off');

    let current = -1;
    let preloadToken = 0;
    let inView = false;
    let hovering = false;
    let focused = false;
    let lastPointer = '';
    let elapsed = 0;
    let startedAt = 0;
    let running = false;
    let timer: ReturnType<typeof setTimeout> | null = null;

    const fillOf = (i: number) =>
      items[i] ? items[i].tab.querySelector<HTMLElement>('.industry-tabs_tab-fill') : null;

    const paint = (i: number, p: number, ms: number) => {
      const f = fillOf(i);
      if (!f) return;
      f.style.transition = ms ? `transform ${ms}ms linear` : 'none';
      f.style.transform = `scaleX(${p})`;
    };

    const scrollTab = (tab: HTMLElement) => {
      if (!menu || menu.scrollWidth <= menu.clientWidth) return;
      const left = tab.offsetLeft - (menu.clientWidth - tab.offsetWidth) / 2;
      menu.scrollTo({ left: Math.max(left, 0), behavior: reduced ? 'auto' : 'smooth' });
    };

    const preloadNext = (i: number) => {
      const token = ++preloadToken;
      if (saveData || items.length < 2 || !items[i].pane) return;
      Promise.all(ctrl.layers(items[i].pane!).map(waitForImageLoad)).then(() => {
        if (token !== preloadToken) return;
        const nxt = items[(i + 1) % items.length];
        if (nxt?.pane) {
          ctrl.layers(nxt.pane).forEach((img) => {
            if (img.loading === 'lazy') img.loading = 'eager';
          });
        }
      });
    };

    const pause = () => {
      if (!running) return;
      running = false;
      elapsed += performance.now() - startedAt;
      if (timer) {
        clearTimeout(timer);
        timer = null;
      }
      paint(current, Math.min(elapsed / duration, 1), 0);
    };

    const resume = () => {
      if (!autoplay || running || hovering || focused || !inView || document.hidden) return;
      running = true;
      startedAt = performance.now();
      const left = Math.max(duration - elapsed, 0);
      paint(current, Math.min(elapsed / duration, 1), 0);
      const f = fillOf(current);
      if (f) void f.offsetWidth;
      paint(current, 1, left);
      timer = setTimeout(() => {
        timer = null;
        running = false;
        activate((current + 1) % items.length, false);
      }, left);
    };

    const restart = () => {
      if (timer) {
        clearTimeout(timer);
        timer = null;
      }
      running = false;
      elapsed = 0;
      resume();
    };

    const stopAutoplay = () => {
      if (!autoplay) return;
      autoplay = false;
      if (timer) {
        clearTimeout(timer);
        timer = null;
      }
      running = false;
      root.setAttribute('data-it-autoplay', 'off');
      paint(current, 1, 0);
    };

    const activate = (i: number, user: boolean) => {
      if (i !== current) {
        const prev = current;
        current = i;
        items.forEach((it, n) => {
          const on = n === i;
          it.tab.classList.toggle('is-active', on);
          it.tab.setAttribute('aria-selected', on ? 'true' : 'false');
          it.tab.setAttribute('tabindex', on ? '0' : '-1');
          paint(n, on && !autoplay ? 1 : 0, 0);
          if (it.pane) it.pane.classList.toggle('is-active', on);
        });
        if (prev > -1) items[prev].panels.forEach(ctrl.stop);
        items[i].panels.forEach(ctrl.queue);
        preloadNext(i);
        if (user || inView) scrollTab(items[i].tab);
      }
      restart();
    };

    const cleanups: (() => void)[] = [];
    items.forEach((it, i) => {
      const tid = `it-tab-${i}`;
      const pid = `it-panel-${i}`;
      it.tab.id = tid;
      it.tab.setAttribute('role', 'tab');
      if (it.pane) {
        it.pane.id = pid;
        it.pane.setAttribute('role', 'tabpanel');
        it.pane.setAttribute('aria-labelledby', tid);
        it.tab.setAttribute('aria-controls', pid);
      }
      const onPointerDown = (e: PointerEvent) => { lastPointer = e.pointerType; };
      const onClick = () => {
        if (lastPointer === 'touch' || lastPointer === 'pen') stopAutoplay();
        lastPointer = '';
        activate(i, true);
      };
      const onKeyDown = (e: KeyboardEvent) => {
        const k = e.key;
        if (k === 'Enter' || k === ' ' || k === 'Spacebar') {
          e.preventDefault();
          activate(i, true);
          return;
        }
        let next: number | null = null;
        if (k === 'ArrowRight' || k === 'ArrowDown') next = (i + 1) % items.length;
        else if (k === 'ArrowLeft' || k === 'ArrowUp') next = (i - 1 + items.length) % items.length;
        else if (k === 'Home') next = 0;
        else if (k === 'End') next = items.length - 1;
        if (next === null) return;
        e.preventDefault();
        activate(next, true);
        items[next].tab.focus();
      };
      const onPointerEnter = (e: PointerEvent) => { if (e.pointerType === 'mouse') { hovering = true; pause(); } };
      const onPointerLeave = (e: PointerEvent) => { if (e.pointerType === 'mouse') { hovering = false; resume(); } };

      it.tab.addEventListener('pointerdown', onPointerDown);
      it.tab.addEventListener('click', onClick);
      it.tab.addEventListener('keydown', onKeyDown);
      it.tab.addEventListener('pointerenter', onPointerEnter);
      it.tab.addEventListener('pointerleave', onPointerLeave);
      cleanups.push(() => {
        it.tab.removeEventListener('pointerdown', onPointerDown);
        it.tab.removeEventListener('click', onClick);
        it.tab.removeEventListener('keydown', onKeyDown);
        it.tab.removeEventListener('pointerenter', onPointerEnter);
        it.tab.removeEventListener('pointerleave', onPointerLeave);
      });
    });

    if (menu) {
      const onFocusIn = (e: FocusEvent) => {
        const kb = (e.target as Element).matches?.(':focus-visible') ?? true;
        if (kb) { focused = true; pause(); }
      };
      const onFocusOut = (e: FocusEvent) => {
        if (menu.contains(e.relatedTarget as Node)) return;
        focused = false;
        resume();
      };
      menu.addEventListener('focusin', onFocusIn);
      menu.addEventListener('focusout', onFocusOut);
      cleanups.push(() => {
        menu.removeEventListener('focusin', onFocusIn);
        menu.removeEventListener('focusout', onFocusOut);
      });
    }

    const onVisChange = () => (document.hidden ? pause() : resume());
    document.addEventListener('visibilitychange', onVisChange);
    cleanups.push(() => document.removeEventListener('visibilitychange', onVisChange));

    const menuIO = new IntersectionObserver(
      (entries) => {
        const e = entries[entries.length - 1];
        const v = e.isIntersecting && e.intersectionRatio >= 0.2;
        if (v === inView) return;
        inView = v;
        if (inView) resume();
        else pause();
      },
      { threshold: [0, 0.2, 0.5] }
    );
    menuIO.observe(menu || content || root);

    const onMode = () => {
      if (current > -1) {
        items[current].panels.forEach(ctrl.queue);
        preloadNext(current);
      }
    };
    compact.addEventListener('change', onMode);
    root.setAttribute('data-it-ready', '');
    activate(0, false);

    return () => {
      if (timer) clearTimeout(timer);
      visualIO.disconnect();
      menuIO.disconnect();
      compact.removeEventListener('change', onMode);
      cleanups.forEach((fn) => fn());
      items.forEach((it) => it.panels.forEach(ctrl.stop));
    };
  }, []);

  return rootRef;
}
