'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { TESTIMONIALS } from '@/data/siteData';
import TestimonialSlide from './testimonials/TestimonialSlide';

const PILL_DURATION_MS = 6000;
const RAIL_TRANSITION_MS = 500;
const TOTAL = TESTIMONIALS.length;

function modIndex(idx: number) {
  return ((idx % TOTAL) + TOTAL) % TOTAL;
}

export default function TestimonialsSlider() {
  const [isDesktop, setIsDesktop] = useState(true);
  const [virtualIndex, setVirtualIndex] = useState<number>(TOTAL);
  const [isSnapping, setIsSnapping] = useState(false);
  const [playingSlideKey, setPlayingSlideKey] = useState<string | null>(null);
  const [isInView, setIsInView] = useState(false);
  const [isHovered, setIsHovered] = useState(false);
  const [railOffsetPx, setRailOffsetPx] = useState(0);
  const [trackWidthPx, setTrackWidthPx] = useState<number | undefined>(undefined);
  const [expandedWidthPx, setExpandedWidthPx] = useState<number | undefined>(undefined);

  const sectionRef = useRef<HTMLElement>(null);
  const wrapRef = useRef<HTMLDivElement>(null);
  const listRef = useRef<HTMLDivElement>(null);
  const slideRefs = useRef<(HTMLDivElement | null)[]>([]);
  const videoRefs = useRef<(HTMLVideoElement | null)[]>([]);
  const pillFillRef = useRef<(HTMLDivElement | null)[]>([]);
  const touchStartXRef = useRef<number | null>(null);
  const snapRafIdsRef = useRef<number[]>([]);

  const realIndex = isDesktop ? modIndex(virtualIndex - TOTAL) : modIndex(virtualIndex);

  const extendedSlides = isDesktop
    ? [
        ...TESTIMONIALS.map((t) => ({ ...t, batch: 'prev' })),
        ...TESTIMONIALS.map((t) => ({ ...t, batch: 'main' })),
        ...TESTIMONIALS.map((t) => ({ ...t, batch: 'next' })),
      ]
    : TESTIMONIALS.map((t) => ({ ...t, batch: 'main' }));

  const measureRail = useCallback(
    (activeIdx: number) => {
      const wrap = wrapRef.current;
      const list = listRef.current;
      if (!wrap || !list || !wrap.parentElement) return;

      const parentRect = wrap.parentElement.getBoundingClientRect();
      const wrapRect = wrap.getBoundingClientRect();
      const leftPad = Math.max(0, parentRect.left - wrapRect.left);
      setTrackWidthPx(parentRect.width);

      if (isDesktop) {
        const rootFontSize = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
        const maxDesktopWidth = Math.round(60 * rootFontSize);
        const fittedWidth = Math.min(maxDesktopWidth, Math.max(320, Math.round(parentRect.width * 0.8)));
        setExpandedWidthPx((prev) => (prev !== fittedWidth ? fittedWidth : prev));
      } else {
        setExpandedWidthPx(undefined);
      }

      const activeSlide = slideRefs.current[activeIdx];
      const compactSlide = slideRefs.current.find((el, i) => el && i !== activeIdx);
      const compactW = compactSlide ? compactSlide.offsetWidth : 0;
      const peek = isDesktop ? compactW * 0.4 : 0;

      const cs = getComputedStyle(list);
      const gap = parseFloat(cs.columnGap) || parseFloat(cs.gap) || 0;
      const stepW = (isDesktop ? compactW : activeSlide?.offsetWidth ?? 0) + gap;
      setRailOffsetPx(leftPad + peek - activeIdx * stepW);
    },
    [isDesktop]
  );

  useEffect(() => {
    const mq = window.matchMedia('(min-width: 992px)');
    const update = () => {
      setIsDesktop(mq.matches);
      setVirtualIndex(mq.matches ? TOTAL : 0);
      setPlayingSlideKey(null);
    };
    update();
    mq.addEventListener('change', update);
    return () => mq.removeEventListener('change', update);
  }, []);

  useEffect(() => {
    const id = requestAnimationFrame(() => measureRail(virtualIndex));
    let timer: ReturnType<typeof setTimeout> | undefined;
    const onResize = () => {
      if (timer) clearTimeout(timer);
      timer = setTimeout(() => measureRail(virtualIndex), 100);
    };
    window.addEventListener('resize', onResize, { passive: true });
    return () => {
      cancelAnimationFrame(id);
      if (timer) clearTimeout(timer);
      window.removeEventListener('resize', onResize);
    };
  }, [virtualIndex, isDesktop, expandedWidthPx, measureRail]);

  useEffect(() => {
    const sec = sectionRef.current;
    if (!sec) return;
    const io = new IntersectionObserver(
      (entries) => setIsInView(entries.some((e) => e.isIntersecting)),
      { threshold: 0.15 }
    );
    io.observe(sec);
    return () => io.disconnect();
  }, []);

  useEffect(() => {
    videoRefs.current.forEach((vid, i) => {
      if (!vid) return;
      if (i === virtualIndex && !playingSlideKey && isInView) {
        // Ignore browser autoplay rejection (e.g. battery saver / muted policy)
        vid.play().catch(() => undefined);
      } else {
        vid.pause();
        if (vid.readyState >= 1 && vid.currentTime > 0) vid.currentTime = 0;
      }
    });
  }, [virtualIndex, playingSlideKey, isInView]);

  const goTo = useCallback(
    (delta: number) => {
      if (delta === 0) return;
      setPlayingSlideKey(null);
      if (!isDesktop) {
        setVirtualIndex((prev) => modIndex(prev + delta));
        return;
      }

      const next = virtualIndex + delta;
      if (next < TOTAL || next >= 2 * TOTAL) {
        snapRafIdsRef.current.forEach(cancelAnimationFrame);
        snapRafIdsRef.current.length = 0;
        const snapBase = delta < 0 ? virtualIndex + TOTAL : virtualIndex - TOTAL;
        setIsSnapping(true);
        setVirtualIndex(snapBase);
        const outerRaf = requestAnimationFrame(() => {
          measureRail(snapBase);
          const innerRaf = requestAnimationFrame(() => {
            setIsSnapping(false);
            setVirtualIndex(modIndex(next - TOTAL) + TOTAL);
          });
          snapRafIdsRef.current.push(innerRaf);
        });
        snapRafIdsRef.current.push(outerRaf);
      } else {
        setVirtualIndex(next);
      }
    },
    [isDesktop, virtualIndex, measureRail]
  );

  useEffect(() => {
    pillFillRef.current.forEach((el, i) => {
      if (!el) return;
      el.style.transition = 'none';
      el.style.width = '0%';
      if (i === realIndex && isInView && !playingSlideKey && !isHovered) {
        void el.offsetWidth;
        el.style.transition = `width ${PILL_DURATION_MS}ms linear`;
        el.style.width = '100%';
      }
    });
    if (!isInView || playingSlideKey || isHovered) return;
    const timer = setTimeout(() => goTo(1), PILL_DURATION_MS + RAIL_TRANSITION_MS);
    return () => clearTimeout(timer);
  }, [realIndex, isInView, playingSlideKey, isHovered, goTo]);

  useEffect(() => {
    const snapRafIds = snapRafIdsRef.current;
    const onKey = (e: KeyboardEvent) => {
      if (!isHovered) return;
      if (e.key === 'ArrowRight') {
        e.preventDefault();
        goTo(1);
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault();
        goTo(-1);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener('keydown', onKey);
      snapRafIds.forEach(cancelAnimationFrame);
    };
  }, [isHovered, goTo]);

  return (
    <section id="testimonial-v1-slider" ref={sectionRef} className="section_homeexp_testimonials-new">
      <div className="page-padding">
        <div className="container-large is-bordered-inline overflow-hidden">
          <div className="padding-section-xslarge">
            <div className="testimonial-v1_wrap">
              <div className="container-xmedium">
                <div className="testimonial-v1-heading_wrap">
                  <h2 className="testimonial-v1-heading">Trusted by today’s leaders</h2>
                  <div className="sank-testimonial-controls-row">
                    <div className="testimonial-slider-pills">
                      {TESTIMONIALS.map((t, i) => (
                        <button
                          key={t.id}
                          type="button"
                          aria-label={`View ${t.id} testimonial`}
                          className={`testimonial-slider-load-wrap${i === realIndex ? ' is-filling' : ' is-inactive'}`}
                          onClick={() => goTo((isDesktop ? TOTAL + i : i) - virtualIndex)}
                        >
                          <div ref={(el) => { pillFillRef.current[i] = el; }} className="testimonial-slider-load-cover" />
                        </button>
                      ))}
                    </div>
                    <div className="sank-testimonial-arrows">
                      <button type="button" data-testimonial-slider="prev" aria-label="Previous testimonial" className="sank-testimonial-arrow-btn" onClick={() => goTo(-1)}>
                        <ChevronLeft size={18} />
                      </button>
                      <button type="button" data-testimonial-slider="next" aria-label="Next testimonial" className="sank-testimonial-arrow-btn" onClick={() => goTo(1)}>
                        <ChevronRight size={18} />
                      </button>
                    </div>
                  </div>
                </div>
              </div>

              <div
                ref={wrapRef}
                tabIndex={0}
                className={`testimonial-v1-slider_wrap splide is-initialized${isSnapping ? ' is-snapping' : ''}`}
                style={expandedWidthPx ? ({ '--testimonial-expanded': `${expandedWidthPx}px` } as React.CSSProperties) : undefined}
                onMouseEnter={() => setIsHovered(true)}
                onMouseLeave={() => setIsHovered(false)}
                onTouchStart={(e) => { touchStartXRef.current = e.touches[0]?.clientX ?? null; }}
                onTouchEnd={(e) => {
                  if (touchStartXRef.current === null) return;
                  const diff = touchStartXRef.current - (e.changedTouches[0]?.clientX ?? touchStartXRef.current);
                  touchStartXRef.current = null;
                  if (Math.abs(diff) > 40) goTo(diff > 0 ? 1 : -1);
                }}
              >
                <div className="testimonial-v1-slider_wrapper splide__track w-dyn-list">
                  <div
                    ref={listRef}
                    role="list"
                    className="testimonial-v1-slider_list splide__list w-dyn-items"
                    style={{ width: trackWidthPx ? `${trackWidthPx}px` : undefined, transform: `translateX(${railOffsetPx}px)` }}
                  >
                    {extendedSlides.map((slide, idx) => {
                      const slideKey = `${slide.batch}-${slide.id}`;
                      const isActive = idx === virtualIndex;
                      return (
                        <TestimonialSlide
                          key={slideKey}
                          slide={slide}
                          isActive={isActive}
                          isCompact={isDesktop && !isActive}
                          isPlaying={playingSlideKey === slideKey}
                          onSelect={() => goTo(idx - virtualIndex)}
                          onPlay={() => {
                            if (!isActive) goTo(idx - virtualIndex);
                            setPlayingSlideKey(slideKey);
                          }}
                          onCloseVideo={() => setPlayingSlideKey(null)}
                          setSlideRef={(el) => { slideRefs.current[idx] = el; }}
                          setVideoRef={(el) => { videoRefs.current[idx] = el; }}
                        />
                      );
                    })}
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
