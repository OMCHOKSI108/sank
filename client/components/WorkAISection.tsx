'use client';

import { useEffect, useRef } from 'react';
import Link from 'next/link';
import gsap from 'gsap';
import { WORK_AI_ITEMS } from '@/data/siteData';
import { WorkAIArrowIcon, WorkAIDotIcon } from './SharedIcons';

export default function WorkAISection() {
  const wrapRef = useRef<HTMLDivElement>(null);
  const collectionRef = useRef<HTMLDivElement>(null);
  const followerRef = useRef<HTMLDivElement>(null);
  const followerInnerRef = useRef<HTMLDivElement>(null);
  const itemRefs = useRef<(HTMLAnchorElement | null)[]>([]);

  useEffect(() => {
    const wrap = wrapRef.current;
    const collection = collectionRef.current;
    const follower = followerRef.current;
    const followerInner = followerInnerRef.current;
    if (!wrap || !collection || !follower || !followerInner) return;

    let prevIndex: number | null = null;
    let firstEntry = true;
    const offset = 100;
    const duration = 0.5;
    const ease = 'power2.inOut';

    gsap.set(follower, { yPercent: -50 });
    const yTo = gsap.quickTo(follower, 'y', { duration: 0.6, ease: 'power3' });

    const onMouseMove = (e: MouseEvent) => {
      const rect = wrap.getBoundingClientRect();
      yTo(e.clientY - rect.top);
    };
    window.addEventListener('mousemove', onMouseMove);

    const cleanups: (() => void)[] = [];

    itemRefs.current.forEach((item, index) => {
      if (!item) return;

      const onEnter = () => {
        const forward = prevIndex === null || index > prevIndex;
        prevIndex = index;

        follower.querySelectorAll('[data-follower-visual]').forEach((el) => {
          gsap.killTweensOf(el);
          gsap.to(el, {
            yPercent: forward ? -offset : offset,
            duration,
            ease,
            overwrite: 'auto',
            onComplete: () => el.remove(),
          });
        });

        const visual = item.querySelector('[data-follower-visual]');
        if (!visual) return;
        const clone = visual.cloneNode(true) as HTMLElement;
        followerInner.appendChild(clone);

        if (!firstEntry) {
          gsap.fromTo(
            clone,
            { yPercent: forward ? offset : -offset },
            { yPercent: 0, duration, ease, overwrite: 'auto' }
          );
        } else {
          firstEntry = false;
        }
      };

      const onLeave = () => {
        const el = follower.querySelector('[data-follower-visual]');
        if (!el) return;
        gsap.killTweensOf(el);
        gsap.to(el, {
          yPercent: -offset,
          duration,
          ease,
          overwrite: 'auto',
          onComplete: () => el.remove(),
        });
      };

      item.addEventListener('mouseenter', onEnter);
      item.addEventListener('mouseleave', onLeave);
      cleanups.push(() => {
        item.removeEventListener('mouseenter', onEnter);
        item.removeEventListener('mouseleave', onLeave);
      });
    });

    const onCollectionLeave = () => {
      follower.querySelectorAll('[data-follower-visual]').forEach((el) => {
        gsap.killTweensOf(el);
        gsap.to(el, {
          yPercent: -offset,
          duration,
          ease,
          overwrite: 'auto',
          onComplete: () => el.remove(),
        });
      });
      firstEntry = true;
      prevIndex = null;
    };

    collection.addEventListener('mouseleave', onCollectionLeave);

    return () => {
      window.removeEventListener('mousemove', onMouseMove);
      collection.removeEventListener('mouseleave', onCollectionLeave);
      cleanups.forEach((fn) => fn());
    };
  }, []);

  return (
    <section className="section_homeexp_workai">
      <div className="page-padding">
        <div className="container-xmedium">
          <div className="padding-section-xslarge">
            <div className="homeexp_workai-wrapper">
              <div className="homeexp_customers-eyebrowplusheader-wrap">
                <div className="homeexp_workai-eyebrowwrap">
                  <div className="homeexp-workai_eyebrowandlogo_wrap">
                    <p className="homeexp-workai_eyebrow">Leading voices in AI</p>
                    <img
                      src="/images/6127a8_6a0b1bd284042f5efcb6fc01_work-ai-small_logo-white.svg"
                      loading="lazy"
                      alt="Work AI mark"
                    />
                  </div>
                  <div className="homeexp_customers-divider" />
                </div>

                <div className="homeexp_workai-topcontainer">
                  <div className="homeexp_workai_top_left-wrap">
                    <img
                      src="/images/6127a8_697c3ff0c20c0446b39233a6_work-ai-logo-new.svg"
                      loading="lazy"
                      alt="Work AI Institute"
                      className="homeexp_workai_top_left-logo"
                    />
                    <h2 className="homeexp_workai-heading">We help you face the future of work.</h2>
                  </div>
                  <Link
                    data-event="home_discover_work_ai_click"
                    href="/work-ai-institute"
                    className="button-24 is-white w-button"
                  >
                    Discover Work AI Institute
                  </Link>
                </div>
              </div>

              <div ref={wrapRef} data-follower-wrap="true" className="homeexp_workai-grid-completewrap">
                <div ref={collectionRef} data-follower-collection="" className="w-layout-grid homeexp_workai-grid">
                  {WORK_AI_ITEMS.map((item, idx) => (
                    <Link
                      key={item.heading}
                      ref={(el) => {
                        itemRefs.current[idx] = el;
                      }}
                      data-event={item.event}
                      data-anim="fade-up"
                      data-anim-start="top 75%"
                      data-follower-item="true"
                      href={item.href}
                      className="homeexp_workai-grid-card w-inline-block"
                    >
                      <div className="homeexp_workai-grid-card-text-wrap">
                        <div className="homeexp_workai_grid_card-subtext">{item.subtext}</div>
                        <div className="homeexp_icon-middle w-embed">
                          <WorkAIDotIcon />
                        </div>
                        <div className="homeexp_workai_grid_card-heading">{item.heading}</div>
                      </div>
                      <div className="homeexp_workai-grid-card-cta-wrap">
                        <div className="homeexp_workai_grid_card-ctatext">{item.cta}</div>
                        <div className="homeexp_icon-isarrow w-embed">
                          <WorkAIArrowIcon />
                        </div>
                      </div>
                      <div data-follower-visual="true" className="homeexp_workai_card-image-wrap">
                        <img
                          src={item.image}
                          loading="lazy"
                          alt={item.heading}
                          className="homeexp_workai_grid_card-image"
                        />
                      </div>
                    </Link>
                  ))}
                </div>

                <div ref={followerRef} data-follower-cursor="true" className="homeexp_workai-follower">
                  <div ref={followerInnerRef} data-follower-cursor-inner="true" className="homeexp_workai-follower__inner" />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
