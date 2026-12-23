export function positionNavDropdown(dropdown: HTMLElement | null, nav: HTMLElement | null, bg: HTMLElement | null): void {
  if (!dropdown || !nav || !bg) return;
  const d = dropdown.getBoundingClientRect();
  const n = nav.getBoundingClientRect();
  bg.style.width = `${d.width}px`;
  bg.style.height = `${d.height}px`;
  bg.style.transform = `translate(${d.left - n.left}px, ${d.top - n.top}px)`;
}
