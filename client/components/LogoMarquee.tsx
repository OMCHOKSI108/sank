'use client';

import { useEffect, useRef } from 'react';
import Splide from '@splidejs/splide';
import { AutoScroll } from '@splidejs/splide-extension-auto-scroll';
import { CUSTOMER_LOGOS } from '@/data/siteData';

export default function LogoMarquee() {
  const sliderRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const slider = sliderRef.current;
    if (!slider) return;

    const splide = new Splide(slider, {
      type: 'loop',
      autoWidth: true,
      arrows: false,
      pagination: false,
      gap: '3.75rem',
      drag: false,
      focus: 'center',
      autoScroll: {
        autoStart: true,
        speed: 0.4,
        pauseOnHover: false,
        pauseOnFocus: false,
      },
      breakpoints: {
        991: {
          gap: '2rem',
          autoScroll: {
            speed: 0.6,
          },
        },
        640: {
          gap: '1.5rem',
          autoScroll: {
            speed: 0.6,
          },
        },
      },
    });

    splide.mount({ AutoScroll });

    return () => {
      splide.destroy();
    };
  }, []);

  return (
    <section className="section_homeexp-logos">
      <div className="page-padding">
        <div className="container-large is-bordered-inline">
          <div className="homeexp-logos_complete-wrapper">
            <div className="homeexp-logos-heading-wrap">
              <h2 className="homeexp_logo-heading">The world&apos;s leading enterprises put AI to work with Sank.</h2>
            </div>
            <div className="homeexp-logos_slider">
              <div id="logos9" ref={sliderRef} className="splide">
                <div className="splide__track w-dyn-list">
                  <div role="list" className="splide__list is-home-logos-24 w-dyn-items">
                    {CUSTOMER_LOGOS.map((logo) => (
                      <div key={logo.alt} role="listitem" className="splide__slide w-dyn-item">
                        <img
                          alt={logo.alt}
                          loading="lazy"
                          src={logo.src}
                          className="home-logos-24_logo-img"
                        />
                      </div>
                    ))}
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
