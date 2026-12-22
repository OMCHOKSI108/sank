import type { MenuKey } from '@/components/navbar/types';

export function positionNavDropdown(
  key: MenuKey,
  item: HTMLElement | null,
  nav: HTMLElement | null,
  bg: HTMLElement | null
): void {
  if (!item || !nav) return;

  const dropdown = item.querySelector<HTMLElement>('.nav-25_dpdown');
  const toggle = item.querySelector<HTMLElement>('.nav-25_dpdown-toggle');
  if (!dropdown) return;

  if (key === 'company' || key === 'customers') {
    const panel = dropdown.querySelector<HTMLElement>('.nav_company_dpdown, .nav_customer-story_dpdown');
    if (panel && toggle) {
      const VIEWPORT_MARGIN = 16;
      const GAP_REM = 0.5;
      const rootFontSize = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
      const row =
        toggle.closest<HTMLElement>('.nav-25_container') ||
        toggle.closest<HTMLElement>('.nav-25_middle_wrap') ||
        item.closest<HTMLElement>('.nav-25_component');

      dropdown.style.transition = 'none';
      dropdown.style.position = 'fixed';
      dropdown.style.transform = 'none';
      dropdown.style.width = 'max-content';
      dropdown.style.maxWidth = `${document.documentElement.clientWidth - VIEWPORT_MARGIN * 2}px`;

      const t = toggle.getBoundingClientRect();
      const w = dropdown.offsetWidth;
      let targetLeft = t.left + t.width / 2 - w / 2;
      const minL = VIEWPORT_MARGIN;
      const maxL = document.documentElement.clientWidth - w - VIEWPORT_MARGIN;
      if (targetLeft > maxL) targetLeft = maxL;
      if (targetLeft < minL) targetLeft = minL;

      dropdown.style.top = '0px';
      dropdown.style.left = '0px';
      const cardOffset = panel.getBoundingClientRect().top - dropdown.getBoundingClientRect().top;
      const rowBottom = row ? row.getBoundingClientRect().bottom : t.bottom;
      const targetTop = rowBottom - cardOffset + GAP_REM * rootFontSize;

      dropdown.style.top = `${targetTop}px`;
      dropdown.style.left = `${targetLeft}px`;
      const r = dropdown.getBoundingClientRect();
      const dy = r.top - targetTop;
      const dx = r.left - targetLeft;
      if (dy || dx) {
        dropdown.style.top = `${targetTop - dy}px`;
        dropdown.style.left = `${targetLeft - dx}px`;
      }
      dropdown.style.transition = '';
    }
  } else {
    dropdown.style.top = '';
    dropdown.style.left = '';
    dropdown.style.width = '';
    dropdown.style.maxWidth = '';
    dropdown.style.position = '';
    dropdown.style.transform = '';
  }

  if (bg) {
    const d = dropdown.getBoundingClientRect();
    const n = nav.getBoundingClientRect();
    bg.style.width = `${d.width}px`;
    bg.style.height = `${d.height}px`;
    bg.style.transform = `translate(${d.left - n.left}px, ${d.top - n.top}px)`;
  }
}
