'use client';

import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { FOOTER_AWARD_BADGES } from '@/data/siteData';
import CookieConsentModal from './CookieConsentModal';

import FooterLinkColumns from './footer/FooterLinkColumns';
import FooterSocialLinks from './footer/FooterSocialLinks';
import FooterAiSummaryLinks from './footer/FooterAiSummaryLinks';

export default function Footer() {
  const yearRef = useRef<HTMLSpanElement>(null);
  const localeRef = useRef<HTMLDivElement>(null);
  const [localeOpen, setLocaleOpen] = useState(false);
  const [consentOpen, setConsentOpen] = useState(false);

  useEffect(() => {
    if (yearRef.current) {
      yearRef.current.textContent = String(new Date().getFullYear());
    }
  }, []);

  useEffect(() => {
    if (!localeOpen) return;
    const onDocClick = (e: MouseEvent) => {
      if (localeRef.current && !localeRef.current.contains(e.target as Node)) {
        setLocaleOpen(false);
      }
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setLocaleOpen(false);
    };
    document.addEventListener('mousedown', onDocClick);
    window.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onDocClick);
      window.removeEventListener('keydown', onKey);
    };
  }, [localeOpen]);

  return (
    <footer id="footer" className="footer26_component">
      <div className="page-padding">
        <div className="container-large">
          <div className="footer26_wrapper">
            <div className="footer26_top">
              <div className="footer26_brand">
                <Link
                  aria-label="Sank home"
                  data-event="footer_sank_logo_click"
                  href="/"
                  className="footer26_brand-link w-inline-block w--current"
                >
                  <div className="sank-footer-lockup">
                    <img src="/logo.png" alt="Sank logo" className="sank-footer-lockup__img" />
                    <span className="sank-footer-lockup__text">sank</span>
                  </div>
                </Link>
              </div>

              <div className="footer26_cta">
                <div className="footer26_cta-content">
                  <h2 className="footer26_cta-heading">See Enterprise AI in action</h2>
                  <Link href="/get-a-demo" className="primary-button new-button w-inline-block">
                    <div className="button_text-mask">
                      <div className="button_text-track">
                        <div>Get a demo</div>
                        <div>Get a demo</div>
                      </div>
                    </div>
                    <div className="primary-btn_download-icon w-embed">
                      <svg
                        xmlns="http://www.w3.org/2000/svg"
                        width="100%"
                        height="100%"
                        viewBox="0 0 16 16"
                        fill="none"
                        preserveAspectRatio="xMidYMid meet"
                        aria-hidden="true"
                      >
                        <path
                          d="M8 11.2083L3.75 6.95833L4.74167 5.96667L7.29167 8.51667V2H8.70833V8.51667L11.2583 5.96667L12.25 6.95833L8 11.2083Z"
                          fill="currentColor"
                        />
                        <path d="M2.6875 13.334H13.3125" stroke="currentColor" strokeWidth="1.41667" />
                      </svg>
                    </div>
                  </Link>
                </div>
                <div className="footer26_cta-visual">
                  <img
                    src="/images/6127a8_6a0ca21411c42ee07659798b_homeexp-cta-bg.webp"
                    loading="lazy"
                    alt=""
                    className="footer26_cta-image"
                  />
                  <img
                    src="/images/6127a8_6a0ca7344102654a63042835_cta-gleem.webp"
                    loading="lazy"
                    alt=""
                    className="footer26_cta-image is-mobile"
                  />
                </div>
              </div>
            </div>

            <div className="footer26_main">
              <div className="footer26_info">
                <FooterAiSummaryLinks />
                <div className="footer26_address">
                  Sank Enterprise HQ
                  <br />
                  San Francisco, CA
                  <br />
                  United States
                </div>

                <FooterSocialLinks />
                <div className="locale_switcher_component w-locales-list" ref={localeRef}>
                  <div className="locale_switcher_dpdown w-dropdown">
                    <button
                      type="button"
                      className={`locale_switcher_dpdown_toggle is-textblack w-dropdown-toggle${localeOpen ? ' w--open' : ''}`}
                      style={{ cursor: 'pointer' }}
                      onClick={() => setLocaleOpen((prev) => !prev)}
                      aria-expanded={localeOpen}
                    >
                      <div className="locale_switcher_map-pin w-embed">
                        <svg width="100%" height="100%" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
                          <path
                            d="M14 6.66666C14 11.3333 8 15.3333 8 15.3333C8 15.3333 2 11.3333 2 6.66666C2 5.07537 2.63214 3.54924 3.75736 2.42402C4.88258 1.29881 6.4087 0.666664 8 0.666664C9.5913 0.666664 11.1174 1.29881 12.2426 2.42402C13.3679 3.54924 14 5.07537 14 6.66666Z"
                            stroke="currentColor"
                            strokeWidth="0.666667"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                          />
                          <path
                            d="M8 8.66666C9.10457 8.66666 10 7.77123 10 6.66666C10 5.56209 9.10457 4.66666 8 4.66666C6.89543 4.66666 6 5.56209 6 6.66666C6 7.77123 6.89543 8.66666 8 8.66666Z"
                            stroke="currentColor"
                            strokeWidth="0.666667"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                          />
                        </svg>
                      </div>
                      <div>English</div>
                      <div className="locale_switcher_icon w-embed">
                        <svg width="100%" height="100%" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
                          <path
                            d="M12.3333 6L7.66667 10.6667L3 6"
                            stroke="currentColor"
                            strokeWidth="0.666667"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                          />
                        </svg>
                      </div>
                    </button>

                    <nav className={`locale_switcher_dpdown_list is-updated26styles w-dropdown-list${localeOpen ? ' w--open' : ''}`}>
                      <div role="list" className="locale_switcher_locale-list w-locales-items">
                        <div role="listitem" className="w-locales-item">
                          <Link
                            hrefLang="en-US"
                            href="/"
                            onClick={() => setLocaleOpen(false)}
                            className="locale_switcher_lang-link is-updatestyles-26 w--current"
                          >
                            English
                          </Link>
                        </div>
                        <div role="listitem" className="w-locales-item">
                          <Link
                            hrefLang="ja-JP"
                            href="/jp"
                            onClick={() => setLocaleOpen(false)}
                            className="locale_switcher_lang-link is-updatestyles-26"
                          >
                            Japanese
                          </Link>
                        </div>
                        <div role="listitem" className="w-locales-item">
                          <Link
                            hrefLang="fr-FR"
                            href="/fr"
                            onClick={() => setLocaleOpen(false)}
                            className="locale_switcher_lang-link is-updatestyles-26"
                          >
                            French
                          </Link>
                        </div>
                      </div>
                    </nav>
                  </div>
                </div>
              </div>

              <FooterLinkColumns />
            </div>

            <div className="footer26_accolades">
              <div className="footer26_accolades-label-wrapper">
                <div className="footer26_accolades-label">Award Highlights</div>
              </div>
              <div className="footer26_accolades-wrapper">
                <div className="footer26_accolades-list-wrapper w-dyn-list">
                  <div role="list" className="footer26_accolades-list w-dyn-items">
                    {FOOTER_AWARD_BADGES.map((badge) => (
                      <div key={badge.src} role="listitem" className="footer26_accolades-list-item w-dyn-item">
                        <div className="footer26_accolades-item">
                          <img src={badge.src} loading="lazy" alt={badge.alt} className="footer26_accolades-image" />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>

            <div className="footer26_bottom">
              <div className="footer26_copyright">
                © <span id="footer_year" ref={yearRef}>2026</span>, Sank Technologies, Inc.
              </div>
              <div className="footer26_legal-list">
                <button
                  type="button"
                  id="open-consent-manager"
                  className="footer26_legal-link"
                  style={{ background: 'transparent', border: 0, cursor: 'pointer', padding: 0 }}
                  onClick={() => setConsentOpen(true)}
                >
                  Cookie Preferences
                </button>
                <Link href="/website-terms" className="footer26_legal-link">Website Terms</Link>
                <Link href="/privacy" className="footer26_legal-link">Privacy</Link>
              </div>
            </div>
          </div>
        </div>
      </div>

      <CookieConsentModal open={consentOpen} onClose={() => setConsentOpen(false)} />
    </footer>
  );
}
