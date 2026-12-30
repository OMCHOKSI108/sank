'use client';

import { useEffect, useRef, useState } from 'react';
import { usePathname } from 'next/navigation';
import Link from 'next/link';
import { useAuthUser } from '@/hooks/useAuthUser';
import CookieConsentModal from './CookieConsentModal';
import FooterAiSummaryLinks from './footer/FooterAiSummaryLinks';
import FooterLinkColumns from './footer/FooterLinkColumns';
import FooterSocialLinks from './footer/FooterSocialLinks';

export default function Footer() {
  const pathname = usePathname();
  const { isLoggedIn, hasToken } = useAuthUser();
  const showDemoCta = !isLoggedIn && !hasToken;
  const yearRef = useRef<HTMLSpanElement>(null);
  const [consentOpen, setConsentOpen] = useState(false);

  useEffect(() => {
    if (yearRef.current) {
      yearRef.current.textContent = String(new Date().getFullYear());
    }
  }, []);

  // Skip footer on standalone pages - they have their own shell
  if (
    pathname === '/auth' ||
    pathname?.startsWith('/magic-login') ||
    pathname?.startsWith('/dashboard') ||
    pathname?.startsWith('/onboarding') ||
    pathname?.startsWith('/member-setup') ||
    pathname?.startsWith('/workspace-setup') ||
    pathname?.startsWith('/accept-invite')
  ) {
    return null;
  }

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
                  {showDemoCta && (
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
                  )}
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
                <FooterSocialLinks />
              </div>
              <FooterLinkColumns />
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
                <Link href="/website-terms" className="footer26_legal-link">Terms of Service</Link>
                <Link href="/privacy" className="footer26_legal-link">Privacy Policy</Link>
              </div>
            </div>
          </div>
        </div>
      </div>

      <CookieConsentModal open={consentOpen} onClose={() => setConsentOpen(false)} />
    </footer>
  );
}
