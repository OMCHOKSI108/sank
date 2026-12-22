'use client';

import { useEffect, useRef } from 'react';
import { formatTokenValue, getTokenCycle } from '@/lib/tokenCounter';

interface ReelCol {
  type: 'digit' | 'sep';
  el: HTMLSpanElement;
  reel?: HTMLSpanElement;
  digit?: number;
  char?: string;
}

export default function ProblemStatement() {
  const numberRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const numberEl = numberRef.current;
    if (!numberEl) return;

    const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (prefersReduced) {
      const initial = getTokenCycle(Date.now());
      numberEl.textContent = formatTokenValue(initial.startValue);
      return;
    }

    let currentCycle = -1;
    let columns: ReelCol[] = [];
    let rafId = 0;
    const nestedRafIds: number[] = [];
    const timeouts: ReturnType<typeof setTimeout>[] = [];

    const setReelInstant = (col: ReelCol, digit: number) => {
      if (!col.reel) return;
      col.reel.style.transition = 'none';
      col.reel.style.transform = `translateY(-${(10 + digit) * 1.05}em)`;
      col.digit = digit;
    };

    const buildReel = (startDigit: number): ReelCol => {
      const digitWrap = document.createElement('span');
      digitWrap.className = 'token-digit';
      const reel = document.createElement('span');
      reel.className = 'token-reel';

      for (let r = 0; r < 3; r++) {
        for (let i = 0; i < 10; i++) {
          const cell = document.createElement('span');
          cell.className = 'token-cell';
          cell.textContent = String(i);
          reel.appendChild(cell);
        }
      }

      digitWrap.appendChild(reel);
      const obj: ReelCol = { type: 'digit', el: digitWrap, reel, digit: startDigit };
      setReelInstant(obj, startDigit);
      return obj;
    };

    const buildSeparator = (char: string): ReelCol => {
      const sep = document.createElement('span');
      sep.className = 'token-sep';
      sep.textContent = char;
      return { type: 'sep', el: sep, char };
    };

    const ensureStructure = (str: string) => {
      const shape = str.replace(/[0-9]/g, '0');
      const currentShape = columns.map((c) => (c.type === 'digit' ? '0' : c.char || '')).join('');
      if (columns.length && currentShape === shape) return;

      numberEl.replaceChildren();
      columns = [];
      for (const ch of str) {
        if (/\d/.test(ch)) {
          const col = buildReel(Number(ch));
          columns.push(col);
          numberEl.appendChild(col.el);
        } else {
          const col = buildSeparator(ch);
          columns.push(col);
          numberEl.appendChild(col.el);
        }
      }
    };

    const animateReel = (col: ReelCol, targetDigit: number, duration: number, delay: number) => {
      if (!col.reel) return;
      const currentDigit = col.digit ?? 0;
      const steps = (targetDigit - currentDigit + 10) % 10;
      const targetIndex = 10 + currentDigit + steps;

      col.reel.style.transition = 'none';
      col.reel.style.transform = `translateY(-${(10 + currentDigit) * 1.05}em)`;

      const nestedId = requestAnimationFrame(() => {
        if (!col.reel) return;
        col.reel.style.transition = `transform ${duration}ms cubic-bezier(0.16, 1, 0.3, 1) ${delay}ms`;
        col.reel.style.transform = `translateY(-${targetIndex * 1.05}em)`;
      });
      nestedRafIds.push(nestedId);

      const t = setTimeout(() => setReelInstant(col, targetDigit), duration + delay + 40);
      timeouts.push(t);
    };

    const setInstantValue = (value: number) => {
      const str = formatTokenValue(value);
      ensureStructure(str);
      for (let i = 0; i < str.length; i++) {
        const ch = str[i];
        const col = columns[i];
        if (col && col.type === 'digit' && /\d/.test(ch)) {
          setReelInstant(col, Number(ch));
        }
      }
    };

    const animateToValue = (value: number, duration: number) => {
      const toStr = formatTokenValue(value);
      ensureStructure(toStr);
      for (let i = 0; i < toStr.length; i++) {
        const ch = toStr[i];
        const col = columns[i];
        if (!col || col.type !== 'digit' || !/\d/.test(ch)) continue;
        const placeFromRight = toStr.length - i - 1;
        const delay = Math.min(placeFromRight * 35, 180);
        animateReel(col, Number(ch), duration, delay);
      }
    };

    const tick = () => {
      const cycle = getTokenCycle(Date.now());
      if (currentCycle === -1) {
        currentCycle = cycle.cycleIndex;
        setInstantValue(cycle.startValue);
      }
      if (cycle.cycleIndex !== currentCycle) {
        currentCycle = cycle.cycleIndex;
        setInstantValue(cycle.startValue);
        animateToValue(cycle.endValue, cycle.animMs);
      }
      rafId = requestAnimationFrame(tick);
    };

    const initial = getTokenCycle(Date.now());
    currentCycle = initial.cycleIndex;
    setInstantValue(initial.startValue);
    animateToValue(initial.endValue, initial.animMs);
    rafId = requestAnimationFrame(tick);

    return () => {
      cancelAnimationFrame(rafId);
      nestedRafIds.forEach(cancelAnimationFrame);
      timeouts.forEach(clearTimeout);
    };
  }, []);

  return (
    <section id="problem-statement" className="section_homeexp_whymattersnow">
      <div className="page-padding">
        <div className="container-large is-bordered-inline">
          <div className="padding-section-xslarge is-custom-runaway">
            <div className="container-xmedium">
              <div className="homeexp_whymattersnow-wrapper">
                <div className="homeexp_whymattersnow-leftcontainer">
                  <h2
                    data-anim-end="bottom 55%"
                    data-anim="scrub-words"
                    data-anim-to="#000000"
                    data-anim-from="#727272"
                    data-anim-stagger="0.4"
                    data-anim-start="top 65%"
                    className="homeexp_whyitmatters-heading is-muted"
                  >
                    AI adoption is accelerating. <br />
                    AI costs are accelerating faster.
                    <br />
                    Sank is built for enterprise scale.
                  </h2>
                  <div id="token-savings" className="home_why_tokens">
                    <img
                      src="/images/6127a8_6a5f4e40dd2faeac3c7acafb_avg-tokens.svg"
                      loading="lazy"
                      alt="avg-tokens"
                      className="home_why_tokens_icon"
                    />
                    <div className="home_why_tokens_text-wrap">
                      <div className="home_why_tokens_heading">Average token savings YTD:</div>
                      <div ref={numberRef} className="home_why_tokens_numbers">
                        12,442,032,540
                      </div>
                    </div>
                  </div>
                </div>

                <div
                  data-anim-start="top 85%"
                  data-anim="stagger"
                  data-anim-stagger="0.12"
                  className="w-layout-grid homeexp_whymattersnow-grid"
                >
                  <div className="homeexp_whymattersnow-card">
                    <div className="homeexp_icon-middle w-embed">
                      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                        <path
                          d="M4 20V15H5V18.2923L8.6 14.6923L9.30775 15.4L5.70775 19H9V20H4ZM15 20V19H18.2923L14.6923 15.4L15.4 14.6923L19 18.2923V15H20V20H15ZM8.6 9.30775L5 5.70775V9H4V4H9V5H5.70775L9.30775 8.6L8.6 9.30775ZM15.4 9.30775L14.6923 8.6L18.2923 5H15V4H20V9H19V5.70775L15.4 9.30775ZM12 13.327C11.6295 13.327 11.3158 13.1984 11.0588 12.9412C10.8016 12.6842 10.673 12.3705 10.673 12C10.673 11.6295 10.8016 11.3157 11.0588 11.0587C11.3158 10.8016 11.6295 10.673 12 10.673C12.3705 10.673 12.6843 10.8016 12.9413 11.0587C13.1984 11.3157 13.327 11.6295 13.327 12C13.327 12.3705 13.1984 12.6842 12.9413 12.9412C12.6843 13.1984 12.3705 13.327 12 13.327Z"
                          fill="black"
                        />
                      </svg>
                    </div>
                    <div className="homeexp_whymattersnow-card-itemwrap">
                      <div className="homeexp_whymattersnow-card-heading">
                        Context.{' '}
                        <span className="homeexp_whymattersnow-card-heading is-muted">
                          Integrated across enterprise tools your business runs on.
                        </span>
                      </div>
                    </div>
                  </div>

                  <div className="homeexp_whymattersnow-card">
                    <div className="homeexp_icon-middle w-embed">
                      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                        <path
                          d="M5.12628 18.8743C4.88845 18.6364 4.76953 18.3451 4.76953 18.0003C4.76953 17.6554 4.88845 17.3641 5.12628 17.1263C5.36411 16.8884 5.65545 16.7695 6.00028 16.7695C6.34511 16.7695 6.63645 16.8884 6.87428 17.1263C7.11211 17.3641 7.23103 17.6554 7.23103 18.0003C7.23103 18.3451 7.11211 18.6364 6.87428 18.8743C6.63645 19.1121 6.34511 19.231 6.00028 19.231C5.65545 19.231 5.36411 19.1121 5.12628 18.8743ZM11.1263 18.8743C10.8884 18.6364 10.7695 18.3451 10.7695 18.0003C10.7695 17.6554 10.8884 17.3641 11.1263 17.1263C11.3641 16.8884 11.6554 16.7695 12.0003 16.7695C12.3451 16.7695 12.6364 16.8884 12.8743 17.1263C13.1121 17.3641 13.231 17.6554 13.231 18.0003C13.231 18.3451 13.1121 18.6364 12.8743 18.8743C12.6364 19.1121 12.3451 19.231 12.0003 19.231C11.6554 19.231 11.3641 19.1121 11.1263 18.8743ZM17.1263 18.8743C16.8884 18.6364 16.7695 18.3451 16.7695 18.0003C16.7695 17.6554 16.8884 17.3641 17.1263 17.1263C17.3641 16.8884 17.6554 16.7695 18.0003 16.7695C18.3451 16.7695 18.6364 16.8884 18.8743 17.1263C19.1121 17.3641 19.231 17.6554 19.231 18.0003C19.231 18.3451 19.1121 18.6364 18.8743 18.8743C18.6364 19.1121 18.3451 19.231 18.0003 19.231C17.6554 19.231 17.3641 19.1121 17.1263 18.8743ZM5.12628 12.8743C4.88845 12.6364 4.76953 12.3451 4.76953 12.0003C4.76953 11.6554 4.88845 11.3641 5.12628 11.1263C5.36411 10.8884 5.65545 10.7695 6.00028 10.7695C6.34511 10.7695 6.63645 10.8884 6.87428 11.1263C7.11211 11.3641 7.23103 11.6554 7.23103 12.0003C7.23103 12.3451 7.11211 12.6364 6.87428 12.8743C6.63645 13.1121 6.34511 13.231 6.00028 13.231C5.65545 13.231 5.36411 13.1121 5.12628 12.8743ZM11.1263 12.8743C10.8884 12.6364 10.7695 12.3451 10.7695 12.0003C10.7695 11.6554 10.8884 11.3641 11.1263 11.1263C11.3641 10.8884 11.6554 10.7695 12.0003 10.7695C12.3451 10.7695 12.6364 10.8884 12.8743 11.1263C13.1121 11.3641 13.231 11.6554 13.231 12.0003C13.231 12.3451 13.1121 12.6364 12.8743 12.8743C12.6364 13.1121 12.3451 13.231 12.0003 13.231C11.6554 13.231 11.3641 13.1121 11.1263 12.8743ZM17.1263 12.8743C16.8884 12.6364 16.7695 12.3451 16.7695 12.0003C16.7695 11.6554 16.8884 11.3641 17.1263 11.1263C17.3641 10.8884 17.6554 10.7695 18.0003 10.7695C18.3451 10.7695 18.6364 10.8884 18.8743 11.1263C19.1121 11.3641 19.231 11.6554 19.231 12.0003C19.231 12.3451 19.1121 12.6364 18.8743 12.8743C18.6364 13.1121 18.3451 13.231 18.0003 13.231C17.6554 13.231 17.3641 13.1121 17.1263 12.8743ZM5.12628 6.87428C4.88845 6.63645 4.76953 6.34511 4.76953 6.00028C4.76953 5.65545 4.88845 5.36411 5.12628 5.12628C5.36411 4.88845 5.65545 4.76953 6.00028 4.76953C6.34511 4.76953 6.63645 4.88845 6.87428 5.12628C7.11211 5.36411 7.23103 5.65545 7.23103 6.00028C7.23103 6.34511 7.11211 6.63645 6.87428 6.87428C6.63645 7.11211 6.34511 7.23103 6.00028 7.23103C5.65545 7.23103 5.36411 7.11211 5.12628 6.87428ZM11.1263 6.87428C10.8884 6.63645 10.7695 6.34511 10.7695 6.00028C10.7695 5.65545 10.8884 5.36411 11.1263 5.12628C11.3641 4.88845 11.6554 4.76953 12.0003 4.76953C12.3451 4.76953 12.6364 4.88845 12.8743 5.12628C13.1121 5.36411 13.231 5.65545 13.231 6.00028C13.231 6.34511 13.1121 6.63645 12.8743 6.87428C12.6364 7.11211 12.3451 7.23103 12.0003 7.23103C11.6554 7.23103 11.3641 7.11211 11.1263 6.87428ZM17.1263 6.87428C16.8884 6.63645 16.7695 6.34511 16.7695 6.00028C16.7695 5.65545 16.8884 5.36411 17.1263 5.12628C17.3641 4.88845 17.6554 4.76953 18.0003 4.76953C18.3451 4.76953 18.6364 4.88845 18.8743 5.12628C19.1121 5.36411 19.231 5.65545 19.231 6.00028C19.231 6.34511 19.1121 6.63645 18.8743 6.87428C18.6364 7.11211 18.3451 7.23103 18.0003 7.23103C17.6554 7.23103 17.3641 7.11211 17.1263 6.87428Z"
                          fill="black"
                        />
                      </svg>
                    </div>
                    <div className="homeexp_whymattersnow-card-itemwrap">
                      <div className="homeexp_whymattersnow-card-heading">
                        Intelligence.{' '}
                        <span className="homeexp_whymattersnow-card-heading is-muted">
                          The right model and level of reasoning for every task.
                        </span>
                      </div>
                    </div>
                  </div>

                  <div className="homeexp_whymattersnow-card">
                    <div className="homeexp_icon-middle w-embed">
                      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                        <path
                          d="M6.6155 21C6.168 21 5.78683 20.8427 5.472 20.528C5.15733 20.2132 5 19.832 5 19.3845V10.6155C5 10.168 5.15733 9.78683 5.472 9.472C5.78683 9.15733 6.168 9 6.6155 9H8V7C8 5.88583 8.38817 4.94067 9.1645 4.1645C9.94067 3.38817 10.8858 3 12 3C13.1142 3 14.0593 3.38817 14.8355 4.1645C15.6118 4.94067 16 5.88583 16 7V9H17.3845C17.832 9 18.2132 9.15733 18.528 9.472C18.8427 9.78683 19 10.168 19 10.6155V19.3845C19 19.832 18.8427 20.2132 18.528 20.528C18.2132 20.8427 17.832 21 17.3845 21H6.6155ZM6.6155 20H17.3845C17.564 20 17.7115 19.9423 17.827 19.827C17.9423 19.7115 18 19.564 18 19.3845V10.6155C18 10.436 17.9423 10.2885 17.827 10.173C17.7115 10.0577 17.564 10 17.3845 10H6.6155C6.436 10 6.2885 10.0577 6.173 10.173C6.05767 10.2885 6 10.436 6 10.6155V19.3845C6 19.564 6.05767 19.7115 6.173 19.827C6.2885 19.9423 6.436 20 6.6155 20ZM13.0663 16.0663C13.3554 15.7773 13.5 15.4218 13.5 15C13.5 14.5782 13.3554 14.2228 13.0663 13.9338C12.7773 13.6446 12.4218 13.5 12 13.5C11.5782 13.5 11.2228 13.6446 10.9338 13.9338C10.6446 14.2228 10.5 14.5782 10.5 15C10.5 15.4218 10.6446 15.7773 10.9338 16.0663C11.2228 16.3554 11.5782 16.5 12 16.5C12.4218 16.5 12.7773 16.3554 13.0663 16.0663ZM9 9H15V7C15 6.16667 14.7083 5.45833 14.125 4.875C13.5417 4.29167 12.8333 4 12 4C11.1667 4 10.4583 4.29167 9.875 4.875C9.29167 5.45833 9 6.16667 9 7V9Z"
                          fill="black"
                        />
                      </svg>
                    </div>
                    <div className="homeexp_whymattersnow-card-itemwrap">
                      <div className="homeexp_whymattersnow-card-heading">
                        Permissions.{' '}
                        <span className="homeexp_whymattersnow-card-heading is-muted">
                          Secure, permission-aware access built in from day one.
                        </span>
                      </div>
                    </div>
                  </div>

                  <div className="homeexp_whymattersnow-card">
                    <div className="homeexp_icon-middle w-embed">
                      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                        <path
                          d="M10.5505 18.2004L15.7255 12.0004H11.7255L12.4505 6.32541L7.82555 13.0004H11.3005L10.5505 18.2004ZM9.1543 20.8849L10.1543 14.0004H5.9043L13.385 3.21191H13.8468L12.866 11.0004H17.866L9.61605 20.8849H9.1543Z"
                          fill="black"
                        />
                      </svg>
                    </div>
                    <div className="homeexp_whymattersnow-card-itemwrap">
                      <div className="homeexp_whymattersnow-card-heading">
                        Efficiency.{' '}
                        <span className="homeexp_whymattersnow-card-heading is-muted">
                          Pre-connected enterprise context reduces token waste.
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
