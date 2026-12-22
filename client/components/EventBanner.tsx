import Link from 'next/link';
import { ArrowRight } from 'lucide-react';

export default function EventBanner() {
  return (
    <section className="section_homeexp_whymattersnow">
      <div className="page-padding">
        <div className="container-large is-bordered-inline">
          <div className="home_banner_outerwrap">
            <div className="featured_banner_component">
              <div className="featured_glean-go26_left-wrap">
                <div className="popup_glean-go26_logo is-desktop">
                  <div className="sank-go-lockup">
                    <img src="/logo.png" alt="Sank logo" className="sank-go-lockup__mark" />
                    <span className="sank-go-lockup__word">sank</span>
                    <span className="sank-go-lockup__tag">GO 2026</span>
                  </div>
                </div>
                <div className="popup_glean-go26_logo is-mobile">
                  <div className="sank-go-lockup">
                    <img src="/logo.png" alt="Sank logo" className="sank-go-lockup__mark" />
                    <span className="sank-go-lockup__word">sank</span>
                    <span className="sank-go-lockup__tag">GO 2026</span>
                  </div>
                </div>
              </div>
              <div className="featured_glean-go26_content">
                <p className="popup_glean-go26_heading">Elevate your AI expertise</p>
                <p className="popup_glean-go26_subtext">
                  See how teams are deploying agents and building AI-native workflows to run real work.
                </p>
                <div className="button-group is-gap-small">
                  <Link
                    data-event="go_26_home-banner_primary_ctaclick"
                    href="/events/sank-go-2026"
                    className="button-24 is-icon w-inline-block"
                  >
                    <div>Register for Sank:GO replays</div>
                    <div className="arrow-lottie is-small">
                      <span className="sank-banner-arrow-nudge" aria-hidden="true">
                        <ArrowRight size={16} strokeWidth={2} />
                      </span>
                    </div>
                  </Link>
                  <Link
                    data-event="go_26_home-banner_secondary_ctaclick"
                    href="/blog/intelligent-secure-proactive-ai"
                    className="button-24 is-go-26 w-inline-block"
                  >
                    <div>Read the announcement blog</div>
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
