import type { ReactNode } from 'react';
import { NAV_ICON_MAP_PART_1 } from './nav/NavIconMapPart1';
import { NAV_ICON_MAP_PART_2 } from './nav/NavIconMapPart2';

export function NavBannerArrowIcon() {
  return (<svg role="presentation" viewBox="0 0 14 12" fill="currentcolor" xmlns="http://www.w3.org/2000/svg">
<path d="M8 1L13 6M13 6L8 11M13 6H1" stroke="currentcolor" strokeLinecap="round" strokeLinejoin="round"/>
</svg>);
}

export function NavBannerCloseIcon() {
  return (<svg role="presentation" width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
<g clipPath="url(#nav_icon_cp_21)">
<path d="M12.5303 4.53033C12.8232 4.23744 12.8232 3.76256 12.5303 3.46967C12.2374 3.17678 11.7626 3.17678 11.4697 3.46967L8 6.93934L4.53033 3.46967C4.23744 3.17678 3.76256 3.17678 3.46967 3.46967C3.17678 3.76256 3.17678 4.23744 3.46967 4.53033L6.93934 8L3.46967 11.4697C3.17678 11.7626 3.17678 12.2374 3.46967 12.5303C3.76256 12.8232 4.23744 12.8232 4.53033 12.5303L8 9.06066L11.4697 12.5303C11.7626 12.8232 12.2374 12.8232 12.5303 12.5303C12.8232 12.2374 12.8232 11.7626 12.5303 11.4697L9.06066 8L12.5303 4.53033Z" fill="currentColor"/>
</g>
<defs>
<clipPath id="nav_icon_cp_21">
<rect width="16" height="16" fill="white"/>
</clipPath>
</defs>
</svg>);
}

export function NavDropdownCaretIcon() {
  return (<svg width="100%" height="100%" viewBox="0 0 11 7" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M6.24304 6.13828C5.92321 6.52178 5.33408 6.52178 5.01426 6.13828L1.09394 1.43737C0.659441 0.916364 1.02992 0.125 1.70833 0.125L9.54897 0.124999C10.2274 0.124999 10.5979 0.916362 10.1634 1.43737L6.24304 6.13828Z" fill="currentColor"/>
</svg>);
}

export function NavRightArrowIcon() {
  return (<svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M9.23083 11.7692L8.52817 11.0462L11.0743 8.5H3V7.5H11.0743L8.52817 4.95384L9.23083 4.23083L13 8L9.23083 11.7692Z" fill="currentColor"/>
</svg>);
}

export function NavQuizArrowIcon() {
  return (<svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M9.23083 11.769L8.52817 11.046L11.0743 8.49988H3V7.49988H11.0743L8.52817 4.95371L9.23083 4.23071L13 7.99988L9.23083 11.769Z" fill="#000000" />
</svg>);
}

export function NavMobileCloseIcon() {
  return (<svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M6 18L18 6M6 6L18 18" stroke="black" strokeLinecap="round" strokeLinejoin="round"/>
</svg>);
}

export function NavMobileBackIcon() {
  return (<svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M5.36172 8.61438C4.97822 8.29455 4.97822 7.70542 5.36172 7.38559L10.0626 3.46527C10.5836 3.03078 11.375 3.40126 11.375 4.07966L11.375 11.9203C11.375 12.5987 10.5836 12.9692 10.0626 12.5347L5.36172 8.61438Z" fill="black" fillOpacity="0.4"/>
</svg>);
}

export function NavMobileSignInUserIcon() {
  return (<svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M14.4331 13.75C14.3892 13.826 14.3261 13.8891 14.2501 13.933C14.174 13.9769 14.0878 14 14 14H2.00001C1.91228 13.9999 1.82612 13.9767 1.75019 13.9328C1.67425 13.8889 1.6112 13.8258 1.56738 13.7498C1.52355 13.6738 1.5005 13.5876 1.50052 13.4999C1.50054 13.4121 1.52364 13.326 1.56751 13.25C2.51938 11.6044 3.98626 10.4244 5.69813 9.86499C4.85136 9.3609 4.19347 8.59279 3.8255 7.67861C3.45752 6.76444 3.39981 5.75474 3.66122 4.80459C3.92263 3.85444 4.48871 3.01636 5.27252 2.41907C6.05634 1.82178 7.01455 1.49829 8.00001 1.49829C8.98546 1.49829 9.94368 1.82178 10.7275 2.41907C11.5113 3.01636 12.0774 3.85444 12.3388 4.80459C12.6002 5.75474 12.5425 6.76444 12.1745 7.67861C11.8065 8.59279 11.1487 9.3609 10.3019 9.86499C12.0138 10.4244 13.4806 11.6044 14.4325 13.25C14.4765 13.3259 14.4997 13.4121 14.4998 13.4999C14.4999 13.5877 14.4769 13.6739 14.4331 13.75Z" fill="currentColor"/>
</svg>);
}

export function NavFeaturedArrowIcon() {
  return (
    <svg width="100%" height="100%" viewBox="0 0 16 16" fill="none" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
      <path d="M13.8538 8.35375L9.35375 12.8538C9.25993 12.9476 9.13268 13.0003 9 13.0003C8.86732 13.0003 8.74007 12.9476 8.64625 12.8538C8.55243 12.7599 8.49972 12.6327 8.49972 12.5C8.49972 12.3673 8.55243 12.2401 8.64625 12.1463L12.2931 8.5H2.5C2.36739 8.5 2.24021 8.44733 2.14645 8.35356C2.05268 8.25979 2 8.13261 2 8C2 7.86739 2.05268 7.74022 2.14645 7.64645C2.24021 7.55268 2.36739 7.5 2.5 7.5H12.2931L8.64625 3.85375C8.55243 3.75993 8.49972 3.63269 8.49972 3.5C8.49972 3.36732 8.55243 3.24007 8.64625 3.14625C8.74007 3.05243 8.86732 2.99973 9 2.99973C9.13268 2.99973 9.25993 3.05243 9.35375 3.14625L13.8538 7.64625C13.9002 7.69269 13.9371 7.74783 13.9623 7.80853C13.9874 7.86923 14.0004 7.9343 14.0004 8C14.0004 8.06571 13.9874 8.13077 13.9623 8.19147C13.9371 8.25217 13.9002 8.30732 13.8538 8.35375Z" fill="currentColor" />
    </svg>
  );
}

const NAV_ICON_MAP: Record<string, () => ReactNode> = {
  ...NAV_ICON_MAP_PART_1,
  ...NAV_ICON_MAP_PART_2,
};

export function NavItemIcon({ iconKey }: { iconKey: string }) {
  const render = NAV_ICON_MAP[iconKey];
  return render ? <>{render()}</> : null;
}
