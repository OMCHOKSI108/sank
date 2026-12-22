import Link from 'next/link';
import { ArrowCircleBlueIcon, ArrowCircleOutlineMobileIcon } from './SharedIcons';

const SUPPORT_VIDEOS = [
  { src: '/videos/dbs-trim.mp4', label: 'DBS customer story video' },
  { src: '/videos/zillow-trim.mp4', label: 'Zillow customer story video' },
] as const;

const SUPPORT_CARDS = [
  {
    id: 'sankiverse',
    eyebrow: 'Sankiverse',
    heading: 'Learn from the Sank community',
    cta: 'Learn from the Sankiverse',
    href: '/community',
    event: 'home_explore_sankiverse_click',
    gradientClass: 'is-green',
    iconPrefix: 'sup-1',
  },
  {
    id: 'partners',
    eyebrow: 'Partners',
    heading: 'Expert help, from strategy to rollout',
    cta: 'Explore partners',
    href: '/partners',
    event: 'home_explore_partners_click',
    gradientClass: '',
    iconPrefix: 'sup-2',
  },
  {
    id: 'sank-docs',
    eyebrow: 'Sank Docs',
    heading: 'Answers when you need them',
    cta: 'View Sank Docs',
    href: '/docs',
    event: 'home_explore_sank_docs_click',
    gradientClass: 'is-blue',
    iconPrefix: 'sup-3',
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
                    preload="metadata"
                    className="sank-support-video"
                  />
                </div>
              ))}
            </div>

            <div className="homeexp_support-grid sank-support-grid">
              {SUPPORT_CARDS.map((card, idx) => (
                <Link
                  key={card.id}
                  data-event={card.event}
                  href={card.href}
                  className={`homeexp_support-card sank-support-card${
                    idx === SUPPORT_CARDS.length - 1 ? ' is-last' : ''
                  }`}
                >
                  <div
                    className={`homeexp_support-card-inner sank-support-card__body${
                      idx === SUPPORT_CARDS.length - 1 ? ' is-last' : ''
                    }`}
                  >
                    <div className="homeexp_support-card-inner-eyebrow">{card.eyebrow}</div>
                    <div className="homeexp_support-card-inner-divider" />
                    <h3 className="homeexp_support-card-inner-heading text-color-pure-black">
                      {card.heading}
                    </h3>
                    <div className="homeexp_support-link-btn">
                      <div className="icon-1x1-xsmall is-mobile-hidden w-embed">
                        <ArrowCircleBlueIcon idPrefix={card.iconPrefix} />
                      </div>
                      <div className="homeexp_hero-btn-text is-blue is-mobile-hidden">{card.cta}</div>
                      <div className="hide-desktop w-embed">
                        <ArrowCircleOutlineMobileIcon />
                      </div>
                    </div>
                  </div>
                  <div
                    className={`support-card-hover-gradient${card.gradientClass ? ` ${card.gradientClass}` : ''}`}
                  />
                </Link>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
