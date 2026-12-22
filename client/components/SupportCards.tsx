import Link from 'next/link';
import { ArrowCircleBlueIcon, ArrowCircleOutlineMobileIcon } from './SharedIcons';

const SUPPORT_VIDEOS = [
  {
    src: '/videos/dbs-trim.mp4',
    label: 'DBS customer story video',
  },
  {
    src: '/videos/zillow-trim.mp4',
    label: 'Zillow customer story video',
  },
] as const;

export default function SupportCards() {
  return (
    <section className="section_homeexp_support">
      <div className="page-padding">
        <div className="container-large is-bordered-inline">
          <div className="homeexp_support-wrapper">
            <div className="sank-support-videos">
              {SUPPORT_VIDEOS.map((video) => (
                <div key={video.src} className="sank-support-video-cell">
                  <video
                    src={video.src}
                    aria-label={video.label}
                    autoPlay
                    muted
                    loop
                    playsInline
                    controls
                    preload="metadata"
                    className="sank-support-video"
                  />
                </div>
              ))}
            </div>
            <div className="w-layout-grid homeexp_support-grid">
              <img
                src="/images/6127a8_6a0c58462cc91b030aa0cb26_f1943a8add2cf38718254067571fa323_support-gleam.avif"
                alt=""
                loading="lazy"
                className="homeexp_support-bg"
              />

              <Link
                data-event="home_explore_sankiverse_click"
                href="/community"
                className="homeexp_support-card w-inline-block"
              >
                <div className="homeexp_support-card-inner">
                  <div className="homeexp_support-card-inner-eyebrow">Sankiverse</div>
                  <div className="homeexp_support-card-inner-divider" />
                  <h3 className="homeexp_support-card-inner-heading text-color-pure-black">
                    Learn from the Sank community
                  </h3>
                  <div className="homeexp_support-link-btn">
                    <div className="icon-1x1-xsmall is-mobile-hidden w-embed">
                      <ArrowCircleBlueIcon idPrefix="sup-1" />
                    </div>
                    <div className="homeexp_hero-btn-text is-blue is-mobile-hidden">Learn from the Sankiverse</div>
                    <div className="hide-desktop w-embed">
                      <ArrowCircleOutlineMobileIcon />
                    </div>
                  </div>
                </div>
                <div className="support-card-hover-gradient is-green" />
              </Link>

              <Link
                data-event="home_explore_partners_click"
                href="/partners"
                className="homeexp_support-card w-inline-block"
              >
                <div className="homeexp_support-card-inner">
                  <div className="homeexp_support-card-inner-eyebrow">Partners</div>
                  <div className="homeexp_support-card-inner-divider" />
                  <h3 className="homeexp_support-card-inner-heading text-color-pure-black">
                    Expert help, from strategy to rollout
                  </h3>
                  <div className="homeexp_support-link-btn">
                    <div className="icon-1x1-xsmall is-mobile-hidden w-embed">
                      <ArrowCircleBlueIcon idPrefix="sup-2" />
                    </div>
                    <div className="homeexp_hero-btn-text is-blue is-mobile-hidden">Explore partners</div>
                    <div className="hide-desktop w-embed">
                      <ArrowCircleOutlineMobileIcon />
                    </div>
                  </div>
                </div>
                <div className="support-card-hover-gradient" />
              </Link>

              <Link
                data-event="home_explore_sank_docs_click"
                href="/docs"
                className="homeexp_support-card is-last w-inline-block"
              >
                <div className="homeexp_support-card-inner is-last">
                  <div className="homeexp_support-card-inner-eyebrow">Sank Docs</div>
                  <div className="homeexp_support-card-inner-divider" />
                  <h3 className="homeexp_support-card-inner-heading text-color-pure-black">
                    Answers when you need them
                  </h3>
                  <div className="homeexp_support-link-btn">
                    <div className="icon-1x1-xsmall is-mobile-hidden w-embed">
                      <ArrowCircleBlueIcon idPrefix="sup-3" />
                    </div>
                    <div className="homeexp_hero-btn-text is-blue is-mobile-hidden">View Sank Docs</div>
                    <div className="hide-desktop w-embed">
                      <ArrowCircleOutlineMobileIcon />
                    </div>
                  </div>
                </div>
                <div className="support-card-hover-gradient is-blue" />
              </Link>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
