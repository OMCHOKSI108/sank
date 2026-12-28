'use client';

import { useState } from 'react';
import Link from 'next/link';
import { HERO_PILLS, HERO_PROMPTS } from '@/data/siteData';
import { useAuthUser } from '@/hooks/useAuthUser';
import { useTypewriter } from '@/hooks/useTypewriter';
import VideoModal from './VideoModal';

export default function Hero() {
  const [videoOpen, setVideoOpen] = useState(false);
  const { viewportRef, trackRef, textRef, cursorRef } = useTypewriter(HERO_PROMPTS);
  const { isLoggedIn, hasToken } = useAuthUser();
  const showDemoCta = !isLoggedIn && !hasToken;

  return (
    <section className="section_homeexp_hero">
      <div className="page-padding">
        <div className="container-large">
          <div className="margin-top-nav">
            <div className="padding-section-xslarge adjusted-padding">
              <div className="homeexp_hero-completewrapper">
                <div className="container-xmedium">
                  <div className="homeexp_hero-wrapper">
                    <p data-anim-on="load" data-anim="fade-up" className="homeexp-hero_eyebrow">
                      Enterprise AI that understands your company
                    </p>
                    <h1 data-anim-delay="0.12" data-anim="fade-up" data-anim-on="load" className="homeexp-hero_heading">
                      Complete context that makes AI work at enterprise scale.
                    </h1>
                    <div className="home_hero_g2_wrap">
                      <img
                        src="/images/6127a8_6ae3632212d939118335f158_G2-Logo-Monochrome.svg"
                        loading="lazy"
                        alt="G2 Logo Monochrome"
                        className="home_hero_g2_logo"
                      />
                      <div className="home_hero_g2_stars_wrap">
                        <img
                          src="/images/6127a8_6ae36322f8a2f22a4c87cf32_G2-Stars.svg"
                          loading="lazy"
                          alt="G2 Stars"
                          className="home_hero_g2_stars"
                        />
                        <div className="home_hero_g2_text">4.7</div>
                      </div>
                      <div className="home_hero_g2_divider" />
                      <div className="home_hero_g2_text">336 Reviews</div>
                    </div>
                    <div
                      data-anim="fade-up"
                      data-anim-on="load"
                      data-anim-delay="0.26"
                      className="homehero_buttons-wrapper"
                    >
                      {showDemoCta && (
                        <div className="homeexp_hero-btn-container">
                          <Link
                            data-event="home_hero_get_a_demo_click"
                            href="/get-a-demo"
                            className="button-24 w-button"
                          >
                            Get a demo
                          </Link>
                        </div>
                      )}
                      <button
                        type="button"
                        data-event="home_hero_watch_video_click"
                        className="home_hero_secondary_cta w-inline-block w-lightbox"
                        style={{ background: 'transparent', border: 0, cursor: 'pointer', padding: 0 }}
                        onClick={() => setVideoOpen(true)}
                      >
                        <div className="button-24 is-link is-icon is-homeexp">
                          <div className="icon-1x1-custom1 w-embed">
                            <svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg">
                              <circle cx="10" cy="10" r="10" fill="#000000" />
                              <path
                                d="M12.3728 10.8333L9.15245 12.9698C8.48775 13.4108 7.59961 12.9342 7.59961 12.1365V7.86351C7.59961 7.06582 8.48775 6.58923 9.15245 7.03022L12.3728 9.16671C12.969 9.56227 12.969 10.4377 12.3728 10.8333Z"
                                fill="#FEFEFE"
                              />
                            </svg>
                          </div>
                          <div className="homeexp_hero-btn-text">See how it works</div>
                        </div>
                      </button>
                    </div>
                  </div>
                </div>
                <div
                  data-anim-duration="1.2"
                  data-anim="fade-up"
                  data-anim-on="load"
                  data-anim-delay="0.18"
                  className="homeexp_hero-image_wrapper"
                >
                  <div className="homeexp_hero-search-wrapper">
                    <div className="homeexp_hero-glass">
                      <div className="homeexp_hero-card">
                        <div className="homeexp_hero-search">
                          <svg
                            xmlns="http://www.w3.org/2000/svg"
                            width="100%"
                            viewBox="0 0 16 16"
                            fill="none"
                            className="homeexp_hero-plus"
                            aria-hidden="true"
                          >
                            <path
                              fillRule="evenodd"
                              clipRule="evenodd"
                              d="M8 2.58301C8.41421 2.58301 8.75 2.91879 8.75 3.33301V12.6663C8.75 13.0806 8.41421 13.4163 8 13.4163C7.58579 13.4163 7.25 13.0806 7.25 12.6663V3.33301C7.25 2.91879 7.58579 2.58301 8 2.58301Z"
                              fill="currentColor"
                            />
                            <path
                              fillRule="evenodd"
                              clipRule="evenodd"
                              d="M2.58301 8C2.58301 7.58579 2.91879 7.25 3.33301 7.25H12.6663C13.0806 7.25 13.4163 7.58579 13.4163 8C13.4163 8.41421 13.0806 8.75 12.6663 8.75H3.33301C2.91879 8.75 2.58301 8.41421 2.58301 8Z"
                              fill="currentColor"
                            />
                          </svg>
                          <div aria-hidden="true" className="homeexp_hero-viewport" ref={viewportRef}>
                            <div className="homeexp_hero-track" ref={trackRef}>
                              <span className="homeexp_hero-text" ref={textRef} />
                              <span className="homeexp_hero-cursor" ref={cursorRef} />
                            </div>
                          </div>
                          <div className="homeexp_hero-actions" aria-hidden="true">
                            <svg
                              xmlns="http://www.w3.org/2000/svg"
                              width="100%"
                              viewBox="0 0 16 16"
                              fill="none"
                              className="homeexp_hero-btn"
                            >
                              <path
                                d="M1.75 3.25L3.62247 3.25M7.5 3.25H14.25M1.75 12.25H3.5M7.5 12.25H14.25M14.25 7.75H12.4483M8.58228 7.75H1.75M7 3.5C7 4.32843 6.32843 5 5.5 5C4.67157 5 4 4.32843 4 3.5C4 2.67157 4.67157 2 5.5 2C6.32843 2 7 2.67157 7 3.5ZM7 12.5C7 13.3284 6.32843 14 5.5 14C4.67157 14 4 13.3284 4 12.5C4 11.6716 4.67157 11 5.5 11C6.32843 11 7 11.6716 7 12.5ZM9 7.5C9 6.67157 9.67157 6 10.5 6C11.3284 6 12 6.67157 12 7.5C12 8.32843 11.3284 9 10.5 9C9.67157 9 9 8.32843 9 7.5Z"
                                stroke="currentColor"
                                strokeWidth="1.5"
                              />
                            </svg>
                            <svg
                              xmlns="http://www.w3.org/2000/svg"
                              width="100%"
                              viewBox="0 0 34 34"
                              fill="none"
                              className="homeexp_hero-btn homeexp_hero-btn-voice"
                            >
                              <path
                                d="M8.38464 15.2769V17.8615M11.8308 11.8307V21.3076M15.2769 9.24609V24.7538M18.7231 13.5538V19.5845M22.1692 10.9692V22.1691M25.6154 15.2769V17.8615"
                                stroke="currentColor"
                                strokeWidth="1.72307"
                                strokeLinecap="round"
                                strokeLinejoin="round"
                              />
                            </svg>
                          </div>
                        </div>
                        <div className="homeexp_hero-pills">
                          {HERO_PILLS.map((pill) => (
                            <div key={pill.name} className="homeexp_hero-pill">
                              <img
                                src={pill.icon}
                                loading="lazy"
                                width={24}
                                height={24}
                                alt={pill.alt}
                                className="homeexp_hero_pill-logo"
                              />
                              <div className="homeexp_hero-pill is-text">{pill.name}</div>
                            </div>
                          ))}
                          <svg
                            xmlns="http://www.w3.org/2000/svg"
                            width="100%"
                            viewBox="0 0 16 16"
                            fill="none"
                            className="homeexp_hero-more"
                            aria-hidden="true"
                          >
                            <path
                              fillRule="evenodd"
                              clipRule="evenodd"
                              d="M6.58337 8.00029C6.58337 7.21788 7.21764 6.58362 8.00004 6.58362C8.78244 6.58362 9.41671 7.21788 9.41671 8.00029C9.41671 8.78269 8.78244 9.41695 8.00004 9.41695C7.21764 9.41695 6.58337 8.78269 6.58337 8.00029Z"
                              fill="currentColor"
                            />
                            <path
                              fillRule="evenodd"
                              clipRule="evenodd"
                              d="M6.58337 3.33366C6.58337 2.55126 7.21764 1.91699 8.00004 1.91699C8.78244 1.91699 9.41671 2.55126 9.41671 3.33366C9.41671 4.11606 8.78244 4.75033 8.00004 4.75033C7.21764 4.75033 6.58337 4.11606 6.58337 3.33366Z"
                              fill="currentColor"
                            />
                            <path
                              fillRule="evenodd"
                              clipRule="evenodd"
                              d="M6.58337 12.667C6.58337 11.8846 7.21764 11.2503 8.00004 11.2503C8.78244 11.2503 9.41671 11.8846 9.41671 12.667C9.41671 13.4494 8.78244 14.0836 8.00004 14.0836C7.21764 14.0836 6.58337 13.4494 6.58337 12.667Z"
                              fill="currentColor"
                            />
                          </svg>
                        </div>
                      </div>
                    </div>
                  </div>
                  <img
                    className="homeexp_hero-image-bg"
                    src="/images/6127a8_6a043d7504d9c6465590e3eb_Hero-Sank-Bg.webp"
                    width={1032}
                    height={384}
                    alt="Sank enterprise workspace preview"
                    loading="eager"
                    fetchPriority="high"
                  />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
      <VideoModal
        youtubeId={videoOpen ? 'PVyKbl5ClQQ' : null}
        title="See how Sank works"
        onClose={() => setVideoOpen(false)}
      />
    </section>
  );
}
