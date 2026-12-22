'use client';

import { useEffect, useRef } from 'react';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

interface Segment {
  type: 'digit' | 'static';
  char: string;
  startDigit?: number;
}

const ODO_DEFAULTS = {
  duration: 1,
  ease: 'power3.out',
  elementStagger: 0.1,
  digitStagger: 0.04,
  triggerStart: 'top 80%',
  digitCycles: 2,
};

export default function StatisticsSection() {
  const groupRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const group = groupRef.current;
    if (!group) return;

    const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (prefersReduced) return;

    gsap.registerPlugin(ScrollTrigger);

    const elements = Array.from(group.querySelectorAll<HTMLElement>('[data-odometer-element]'));
    if (!elements.length) return;

    const getLineHeightRatio = (el: HTMLElement) => {
      const cs = getComputedStyle(el);
      const lh = cs.lineHeight;
      if (lh === 'normal') return 1.2;
      return parseFloat(lh) / parseFloat(cs.fontSize);
    };

    const parseSegments = (text: string): Segment[] =>
      [...text].map((char) => ({ type: /\d/.test(char) ? 'digit' : 'static', char }));

    const mapStartDigits = (segments: Segment[], startValue: number): Segment[] => {
      const digitSlots = segments.filter((s) => s.type === 'digit');
      const padded = String(Math.floor(Math.abs(startValue)))
        .padStart(digitSlots.length, '0')
        .slice(-digitSlots.length);
      let di = 0;
      return segments.map((s) => (s.type === 'digit' ? { ...s, startDigit: parseInt(padded[di++], 10) } : s));
    };

    const elementData = elements.map((el) => {
      const originalText = (el.textContent || '').trim();
      el.setAttribute('aria-label', originalText);

      const startValue = parseFloat(el.getAttribute('data-odometer-start') || '0') || 0;
      const duration = parseFloat(el.getAttribute('data-odometer-duration') || '') || ODO_DEFAULTS.duration;
      const step = getLineHeightRatio(el);

      const segments = mapStartDigits(parseSegments(originalText), startValue);

      el.replaceChildren();
      el.style.height = '';
      const rollers: { roller: HTMLSpanElement; targetPos: number }[] = [];
      const totalCells = 10 * ODO_DEFAULTS.digitCycles;

      segments.forEach((seg) => {
        if (seg.type === 'static') {
          const span = document.createElement('span');
          span.setAttribute('data-odometer-part', 'static');
          span.setAttribute('aria-hidden', 'true');
          span.style.height = `${step}em`;
          span.style.lineHeight = String(step);
          span.textContent = seg.char;
          el.appendChild(span);
          return;
        }
        const mask = document.createElement('span');
        mask.setAttribute('data-odometer-part', 'mask');
        mask.setAttribute('aria-hidden', 'true');
        mask.style.height = `${step}em`;
        mask.style.lineHeight = String(step);
        const roller = document.createElement('span');
        roller.setAttribute('data-odometer-part', 'roller');
        roller.style.lineHeight = String(step);
        const digits = [];
        for (let d = 0; d < totalCells; d++) digits.push(d % 10);
        roller.textContent = digits.join('\n');
        mask.appendChild(roller);
        el.appendChild(mask);

        const startDigit = seg.startDigit || 0;
        gsap.set(roller, { y: `${-startDigit * step}em` });
        const endDigit = parseInt(seg.char, 10);
        const targetPos = endDigit > startDigit ? endDigit : 10 + endDigit;
        rollers.push({ roller, targetPos });
      });

      return { el, rollers, duration, step, originalText };
    });

    const tl = gsap.timeline({
      scrollTrigger: { trigger: group, start: ODO_DEFAULTS.triggerStart, once: true },
      onComplete() {
        elementData.forEach(({ el, originalText }) => {
          el.textContent = originalText;
          el.style.overflow = '';
          el.style.height = '';
          el.style.width = '';
        });
      },
    });

    elementData.forEach(({ rollers, duration, step }, orderIdx) => {
      const offset = orderIdx * ODO_DEFAULTS.elementStagger;
      rollers.forEach(({ roller, targetPos }, digitIdx) => {
        const reversedIdx = rollers.length - 1 - digitIdx;
        tl.to(
          roller,
          { y: `${-targetPos * step}em`, duration, ease: ODO_DEFAULTS.ease, force3D: true },
          offset + reversedIdx * ODO_DEFAULTS.digitStagger
        );
      });
    });

    if (group.getBoundingClientRect().top <= window.innerHeight * 0.9) {
      tl.play();
    } else {
      ScrollTrigger.refresh();
    }

    return () => {
      tl.scrollTrigger?.kill();
      tl.kill();
      elementData.forEach(({ el, originalText }) => {
        el.textContent = originalText;
      });
    };
  }, []);

  return (
    <section id="statistics" className="section_homeexp_stats">
      <div className="page-padding">
        <div className="container-large is-bordered-inline">
          <div className="padding-section-xslarge">
            <div className="container-xmedium">
              <div className="homeexp_stats-wrapper">
                <div className="homeexp_stats_heading-wrapper">
                  <h2
                    data-anim-end="bottom 50%"
                    data-anim="scrub-words"
                    data-anim-to="#000000"
                    data-anim-from="#727272"
                    data-anim-stagger="0.4"
                    data-anim-start="top 65%"
                    className="homeexp_stats-heading is-muted"
                  >
                    Enterprise AI people actually use. Flexible across models, trusted across the enterprise.
                  </h2>
                </div>
                <div ref={groupRef} data-odometer-stagger-order="left" data-odometer-group="" className="w-layout-grid homeexp_stats-grid">
                  <p className="sr-only"> Sank supports </p>
                  <div className="homeexp_stats-card is-1">
                    <h3 className="homeexp_stats-card-heading">
                      <span data-odometer-element="" className="homeexp_stats-card-heading">40</span>
                      <span className="homeexp_stats-card-heading">+</span>{' '}
                      <span className="homeexp_stats-card-heading is-muted">Unique LLMs (and growing!)</span>
                    </h3>
                  </div>
                  <p className="sr-only">, delivers a</p>
                  <div className="homeexp_stats-card is-2">
                    <h3 className="homeexp_stats-card-heading">
                      <span data-odometer-element="" className="homeexp_stats-card-heading">110</span>
                      <span> </span>hours <span className="homeexp_stats-card-heading is-muted">Saved per user/year</span>
                    </h3>
                  </div>
                  <p className="sr-only">, drives </p>
                  <div className="homeexp_stats-card is-3">
                    <h3 className="homeexp_stats-card-heading">
                      <span data-odometer-element="" className="homeexp_stats-card-heading">93</span>%{' '}
                      <span className="homeexp_stats-card-heading is-muted">Enterprise adoption in &lt; 2 years</span>
                    </h3>
                  </div>
                  <p className="sr-only">, offers </p>
                  <div className="homeexp_stats-card is-4">
                    <h3 className="homeexp_stats-card-heading">
                      <span data-odometer-element="" className="homeexp_stats-card-heading">275</span>
                      <span className="homeexp_stats-card-heading">+</span>{' '}
                      <span className="homeexp_stats-card-heading is-muted">Connects to work apps and data sources</span>
                    </h3>
                  </div>
                  <p className="sr-only">, powers </p>
                  <div className="homeexp_stats-card is-5">
                    <h3 className="homeexp_stats-card-heading">
                      <span data-odometer-element="" className="homeexp_stats-card-heading">3</span>
                      <span className="homeexp_stats-card-heading">+</span> billion{' '}
                      <span className="homeexp_stats-card-heading is-muted">
                        Searches across documents and knowledge objects
                      </span>
                    </h3>
                  </div>
                  <p className="sr-only">, and reaches </p>
                  <div className="homeexp_stats-card is-6">
                    <h3 className="homeexp_stats-card-heading">
                      <span data-odometer-element="" className="homeexp_stats-card-heading">99.9</span>
                      <span className="homeexp_stats-card-heading">%+</span>{' '}
                      <span className="homeexp_stats-card-heading is-muted">
                        Uptime across core search and AI services
                      </span>
                    </h3>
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
