'use client';

import { useEffect, useRef } from 'react';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { ScrollToPlugin } from 'gsap/ScrollToPlugin';

const RAIL_ITEMS = [
  { href: '#problem-statement', label: 'Problem Statement', key: 'problem' },
  { href: '#solution', label: 'Solution', key: 'solution' },
  { href: '#security', label: 'Security', key: 'security' },
  { href: '#statistics', label: 'Statistics', key: 'statistics' },
  { href: '#industries', label: 'Industries', key: 'industries' },
  { href: '#customers', label: 'Customers', key: 'customers' },
  { href: '#platform', label: 'Platform', key: 'platform' },
];

export default function SideNavRail() {
  const railRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const rail = railRef.current;
    if (!rail) return;

    gsap.registerPlugin(ScrollTrigger, ScrollToPlugin);

    const GAP = '0.625rem';
    const OFFSET = 80;
    const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    const pairs: {
      row: HTMLAnchorElement;
      section: HTMLElement;
      icon: HTMLElement | null;
      label: HTMLElement | null;
    }[] = [];

    rail.querySelectorAll<HTMLAnchorElement>('a[href^="#"]').forEach((row) => {
      const targetSel = row.getAttribute('href') || '';
      const section = targetSel ? document.querySelector<HTMLElement>(targetSel) : null;
      if (!section) {
        row.style.display = 'none';
        return;
      }
      pairs.push({
        row,
        section,
        icon: row.querySelector('.sidenav_icon'),
        label: row.querySelector('.sidenav_label'),
      });
    });

    if (!pairs.length) return;

    const labels = pairs.map((p) => p.label).filter((l): l is HTMLElement => Boolean(l));

    gsap.set(rail, { autoAlpha: 0, x: -16 });
    gsap.set(labels, { width: 0, opacity: 0, marginLeft: 0, overflow: 'hidden' });

    const setActive = (n: number) => {
      pairs.forEach((p, i) => {
        const on = i === n;
        p.row.classList.toggle('is-active', on);
        p.icon?.classList.toggle('is-active', on);
        p.label?.classList.toggle('is-active', on);
        if (on) p.row.setAttribute('aria-current', 'true');
        else p.row.removeAttribute('aria-current');
      });
    };

    const triggers: ScrollTrigger[] = [];
    const clickHandlers: { row: HTMLAnchorElement; fn: (e: MouseEvent) => void }[] = [];

    pairs.forEach((p, i) => {
      const st = ScrollTrigger.create({
        trigger: p.section,
        start: 'top 50%',
        end: 'bottom 50%',
        onEnter: () => setActive(i),
        onEnterBack: () => setActive(i),
      });
      triggers.push(st);

      const onClick = (e: MouseEvent) => {
        e.preventDefault();
        e.stopPropagation();
        gsap.to(window, {
          duration: still ? 0 : 0.9,
          ease: 'power2.inOut',
          scrollTo: { y: p.section, offsetY: OFFSET },
        });
        p.section.setAttribute('tabindex', '-1');
        p.section.focus({ preventScroll: true });
      };
      p.row.addEventListener('click', onClick);
      clickHandlers.push({ row: p.row, fn: onClick });
    });

    const startEl = pairs[0].section;
    const endEl = pairs[pairs.length - 1].section;

    const reveal = gsap.to(rail, {
      autoAlpha: 1,
      x: 0,
      duration: still ? 0 : 0.45,
      ease: 'power2.out',
      paused: true,
    });

    const spanTrigger = ScrollTrigger.create({
      trigger: startEl,
      endTrigger: endEl,
      start: 'top 80%',
      end: 'bottom 80%',
      onToggle: (self) => {
        if (self.isActive) reveal.play();
        else reveal.reverse();
      },
    });
    triggers.push(spanTrigger);

    const open = gsap.to(labels, {
      width: 'auto',
      opacity: 1,
      marginLeft: GAP,
      duration: still ? 0 : 0.3,
      ease: 'power2.out',
      stagger: 0.02,
      paused: true,
    });

    const onEnter = () => open.play();
    const onLeave = () => open.reverse();
    const onFocusIn = () => open.play();
    const onFocusOut = (e: FocusEvent) => {
      if (!rail.contains(e.relatedTarget as Node)) open.reverse();
    };

    rail.addEventListener('mouseenter', onEnter);
    rail.addEventListener('mouseleave', onLeave);
    rail.addEventListener('focusin', onFocusIn);
    rail.addEventListener('focusout', onFocusOut);

    ScrollTrigger.refresh();
    if (spanTrigger.isActive) reveal.play();

    return () => {
      triggers.forEach((t) => t.kill());
      clickHandlers.forEach(({ row, fn }) => row.removeEventListener('click', fn));
      rail.removeEventListener('mouseenter', onEnter);
      rail.removeEventListener('mouseleave', onLeave);
      rail.removeEventListener('focusin', onFocusIn);
      rail.removeEventListener('focusout', onFocusOut);
      reveal.kill();
      open.kill();
    };
  }, []);

  return (
    <div ref={railRef} data-sidenav="rail" role="navigation" aria-label="Section navigation" className="sidenav_rail">
      <div data-sidenav="list" className="sidenav_list">
        {RAIL_ITEMS.map((item, idx) => (
          <a key={item.key} href={item.href} className="sidenav_item w-inline-block">
            <div data-sidenav="icon" className={`sidenav_icon${idx === 0 ? ' is-active' : ''}`}>
              <div className="sidenav_icon-svg w-embed">
                {item.key === 'problem' && (
                  <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                    <path
                      d="M2.05029 11.7962V13.5892C2.05029 13.697 2.08445 13.7823 2.15088 13.849C2.21752 13.9155 2.30277 13.9495 2.41064 13.9495H4.20361V14.7171H2.41064C2.09148 14.7171 1.82238 14.6092 1.60693 14.3939C1.39144 14.1784 1.28369 13.9085 1.28369 13.5892V11.7962H2.05029ZM14.7173 11.7962V13.5892C14.7173 13.9085 14.6095 14.1784 14.394 14.3939C14.1785 14.6094 13.9087 14.7171 13.5894 14.7171H11.7964V13.9495H13.5894C13.6972 13.9495 13.7825 13.9155 13.8491 13.849C13.9157 13.7823 13.9497 13.697 13.9497 13.5892V11.7962H14.7173ZM8.3833 11.2318V11.9984H7.6167V11.2318H8.3833ZM8.3833 4.0013V9.43489H7.6167V4.0013H8.3833ZM4.20361 1.28352V2.05013H2.41064C2.30279 2.05013 2.21752 2.08418 2.15088 2.15071C2.08435 2.21735 2.05029 2.30262 2.05029 2.41048V4.20345H1.28369V2.41048C1.28369 2.09115 1.39144 1.82226 1.60693 1.60677C1.82243 1.39127 2.09132 1.28352 2.41064 1.28352H4.20361ZM13.5894 1.28352C13.9087 1.28352 14.1785 1.39127 14.394 1.60677C14.6093 1.82221 14.7173 2.09131 14.7173 2.41048V4.20345H13.9497V2.41048C13.9497 2.30261 13.9157 2.21736 13.8491 2.15071C13.7825 2.08428 13.6971 2.05013 13.5894 2.05013H11.7964V1.28352H13.5894Z"
                      fill="currentColor"
                      stroke="currentColor"
                      strokeWidth="0.1"
                    />
                  </svg>
                )}
                {item.key === 'solution' && (
                  <svg width="18" height="18" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                    <path
                      d="M7.77413 13.2116C7.4385 13.2116 7.15263 13.0936 6.9165 12.8574C6.6805 12.6214 6.5625 12.3356 6.5625 12V10.5433C5.91725 10.1231 5.41219 9.57975 5.04731 8.91338C4.68244 8.24713 4.5 7.53081 4.5 6.76444C4.5 5.51344 4.93725 4.44831 5.81175 3.56906C6.68625 2.68969 7.749 2.25 9 2.25C10.251 2.25 11.3137 2.68725 12.1883 3.56175C13.0627 4.43625 13.5 5.499 13.5 6.75C13.5 7.526 13.3176 8.24644 12.9527 8.91131C12.5878 9.57619 12.0828 10.1202 11.4375 10.5433V12C11.4375 12.3356 11.3195 12.6214 11.0835 12.8574C10.8474 13.0936 10.5615 13.2116 10.2259 13.2116H7.77413ZM7.77413 12.4616H10.2259C10.3605 12.4616 10.4711 12.4183 10.5578 12.3317C10.6443 12.2452 10.6875 12.1346 10.6875 12V10.1452L11.1375 9.825C11.6404 9.46538 12.0349 9.01613 12.321 8.47725C12.607 7.93825 12.75 7.3625 12.75 6.75C12.75 5.7125 12.3844 4.82812 11.6531 4.09688C10.9219 3.36563 10.0375 3 9 3C7.9625 3 7.07812 3.36563 6.34688 4.09688C5.61563 4.82812 5.25 5.7125 5.25 6.75C5.25 7.3625 5.393 7.93825 5.679 8.47725C5.96513 9.01613 6.35963 9.46538 6.8625 9.825L7.3125 10.1452V12C7.3125 12.1346 7.35575 12.2452 7.44225 12.3317C7.52888 12.4183 7.6395 12.4616 7.77413 12.4616ZM7.62975 15.75C7.523 15.75 7.43381 15.7142 7.36219 15.6426C7.29056 15.5709 7.25475 15.4818 7.25475 15.375V15H10.7453V15.375C10.7453 15.4818 10.7094 15.5709 10.6378 15.6426C10.5662 15.7142 10.477 15.75 10.3703 15.75H7.62975Z"
                      fill="currentColor"
                    />
                  </svg>
                )}
                {item.key === 'security' && (
                  <svg width="18" height="18" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                    <path
                      d="M9 15.7211C7.49325 15.274 6.24156 14.3613 5.24494 12.9829C4.24831 11.6045 3.75 10.0519 3.75 8.325V4.26919L9 2.30775L14.25 4.26919V8.325C14.25 8.37788 14.2493 8.43075 14.2478 8.48363C14.2464 8.5365 14.2443 8.58938 14.2414 8.64225C14.1481 8.62688 14.0563 8.61538 13.9659 8.60775C13.8754 8.6 13.7826 8.59613 13.6875 8.59613C13.6533 8.59613 13.6206 8.59756 13.5894 8.60044C13.5583 8.60331 13.5256 8.60763 13.4914 8.61338C13.4943 8.56538 13.4964 8.5185 13.4978 8.47275C13.4993 8.42713 13.5 8.37788 13.5 8.325V4.78125L9 3.10819L4.5 4.78125V8.325C4.5 9.8375 4.925 11.2125 5.775 12.45C6.625 13.6875 7.7 14.5125 9 14.925C9.16325 14.8749 9.32256 14.814 9.47794 14.7424C9.63331 14.6709 9.7865 14.5923 9.9375 14.5067V15.3606C9.78913 15.4407 9.63681 15.5108 9.48056 15.5709C9.32431 15.6311 9.16413 15.6811 9 15.7211ZM12.2769 15.75C12.1019 15.75 11.9471 15.6827 11.8125 15.5481C11.6779 15.4134 11.6106 15.2586 11.6106 15.0836V12.9836C11.6106 12.8086 11.6779 12.6586 11.8125 12.5336C11.9471 12.4086 12.1019 12.3461 12.2769 12.3461H12.3606V11.5961C12.3606 11.2221 12.4882 10.9075 12.7434 10.6523C12.9988 10.3969 13.3135 10.2692 13.6875 10.2692C14.0615 10.2692 14.3762 10.3969 14.6316 10.6523C14.8868 10.9075 15.0144 11.2221 15.0144 11.5961V12.3461H15.0981C15.2771 12.3461 15.4304 12.4086 15.5582 12.5336C15.6861 12.6586 15.75 12.8086 15.75 12.9836V15.0836C15.75 15.2586 15.6861 15.4134 15.5582 15.5481C15.4304 15.6827 15.2771 15.75 15.0981 15.75H12.2769ZM12.9375 12.3461H14.4375V11.5961C14.4375 11.3836 14.3656 11.2055 14.2219 11.0618C14.0781 10.918 13.9 10.8461 13.6875 10.8461C13.475 10.8461 13.2969 10.918 13.1531 11.0618C13.0094 11.2055 12.9375 11.3836 12.9375 11.5961V12.3461Z"
                      fill="currentColor"
                    />
                  </svg>
                )}
                {item.key === 'statistics' && (
                  <svg width="18" height="18" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                    <path
                      d="M2.625 15.375V14.4086L3.375 13.6586V15.375H2.625ZM5.625 15.375V11.4086L6.375 10.6586V15.375H5.625ZM8.625 15.375V10.6586L9.375 11.4274V15.375H8.625ZM11.625 15.375V11.4274L12.375 10.6774V15.375H11.625ZM14.625 15.375V8.40863L15.375 7.65863V15.375H14.625ZM2.625 10.9601V9.90863L7.5 5.03363L10.5 8.03363L15.375 3.15863V4.21013L10.5 9.08513L7.5 6.08513L2.625 10.9601Z"
                      fill="currentColor"
                    />
                  </svg>
                )}
                {item.key === 'industries' && (
                  <svg width="18" height="18" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                    <path
                      d="M4.73096 41.1543V6.1543H23.3655V14.3273H43.269V41.1543H4.73096ZM6.99996 38.8848H21.096V32.9618H6.99996V38.8848ZM6.99996 30.6928H21.096V24.7888H6.99996V30.6928ZM6.99996 22.5193H21.096V16.5963H6.99996V22.5193ZM6.99996 14.3273H21.096V8.4233H6.99996V14.3273ZM23.3655 38.8848H41V16.5963H23.3655V38.8848ZM27.75 24.7888V22.5193H35.327V24.7888H27.75ZM27.75 32.9618V30.6928H35.327V32.9618H27.75Z"
                      fill="currentColor"
                    />
                  </svg>
                )}
                {item.key === 'customers' && (
                  <svg width="18" height="18" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                    <path
                      d="M2.97134 13.5C2.48196 13.5 2.08559 13.3483 1.78221 13.0449C1.47884 12.7416 1.32715 12.3452 1.32715 11.8558V6.14419C1.32715 5.65481 1.47884 5.25844 1.78221 4.95506C2.08559 4.65169 2.48196 4.5 2.97134 4.5H8.68296C9.17234 4.5 9.56871 4.65169 9.87209 4.95506C10.1755 5.25844 10.3271 5.65481 10.3271 6.14419V11.8558C10.3271 12.3452 10.1755 12.7416 9.87209 13.0449C9.56871 13.3483 9.17234 13.5 8.68296 13.5H2.97134ZM2.07715 11.5703C2.62715 11.2164 3.21465 10.9399 3.83965 10.7409C4.46465 10.5418 5.12715 10.4423 5.82715 10.4423C6.52715 10.4423 7.18965 10.5418 7.81465 10.7409C8.43965 10.9399 9.02715 11.2164 9.57715 11.5703V6.14419C9.57715 5.89419 9.49059 5.68269 9.31746 5.50969C9.14446 5.33656 8.93296 5.25 8.68296 5.25H2.97134C2.72134 5.25 2.50984 5.33656 2.33684 5.50969C2.16371 5.68269 2.07715 5.89419 2.07715 6.14419V11.5703ZM5.82715 11.1923C5.24727 11.1923 4.66552 11.2812 4.0819 11.4591C3.49827 11.6369 2.93965 11.9086 2.40602 12.2741C2.4349 12.4279 2.52865 12.5456 2.68727 12.6274C2.8459 12.7091 3.00696 12.75 3.17046 12.75H8.48384C8.65696 12.75 8.81802 12.7091 8.96702 12.6274C9.11602 12.5456 9.23384 12.4279 9.32046 12.2741C8.79634 11.9375 8.23527 11.6731 7.63727 11.4808C7.03915 11.2884 6.43577 11.1923 5.82715 11.1923ZM4.53265 9.1695C4.17452 8.81125 3.99546 8.37975 3.99546 7.875C3.99546 7.37025 4.17452 6.93875 4.53265 6.5805C4.89077 6.22238 5.32227 6.04331 5.82715 6.04331C6.3319 6.04331 6.7634 6.22238 7.12165 6.5805C7.47977 6.93875 7.65884 7.37025 7.65884 7.875C7.65884 8.37975 7.47977 8.81125 7.12165 9.1695C6.7634 9.52763 6.3319 9.70669 5.82715 9.70669C5.32227 9.70669 4.89077 9.52763 4.53265 9.1695ZM5.82715 8.98275C6.13002 8.98275 6.39034 8.87381 6.60809 8.65594C6.82596 8.43819 6.9349 8.17788 6.9349 7.875C6.9349 7.57213 6.82596 7.31181 6.60809 7.09406C6.39034 6.87619 6.13002 6.76725 5.82715 6.76725C5.52427 6.76725 5.26396 6.87619 5.04621 7.09406C4.82834 7.31181 4.7194 7.57213 4.7194 7.875C4.7194 8.17788 4.82834 8.43819 5.04621 8.65594C5.26396 8.87381 5.52427 8.98275 5.82715 8.98275ZM12.7502 13.5V4.5H13.5002V13.5H12.7502ZM15.9233 13.5V4.5H16.6733V13.5H15.9233Z"
                      fill="currentColor"
                    />
                  </svg>
                )}
                {item.key === 'platform' && (
                  <svg width="18" height="18" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                    <path
                      d="M9.00021 10.0384L1.51465 6.14419L9.00021 2.25L16.5002 6.14419L9.00021 10.0384ZM9.00021 12.8942L1.9459 9.22931L2.72759 8.79956L9.00021 12.039L15.2873 8.79956L16.069 9.22931L9.00021 12.8942ZM9.00021 15.75L1.9459 12.0851L2.72759 11.6554L9.00021 14.8946L15.2873 11.6554L16.069 12.0851L9.00021 15.75ZM9.00021 9.18319L14.9411 6.14419L9.00021 3.10537L3.07371 6.14419L9.00021 9.18319Z"
                      fill="currentColor"
                    />
                  </svg>
                )}
              </div>
            </div>
            <div data-sidenav="label" className={`sidenav_label${idx === 0 ? ' is-active' : ''}`}>
              {item.label}
            </div>
          </a>
        ))}
      </div>
    </div>
  );
}
