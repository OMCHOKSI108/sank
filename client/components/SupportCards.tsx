import Link from 'next/link';
import { BookOpen } from 'lucide-react';
import { ArrowCircleBlueIcon, ArrowCircleOutlineMobileIcon } from './SharedIcons';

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
    videoSrc: '/videos/dbs-trim.mp4',
    videoLabel: 'DBS customer story video',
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
    videoSrc: '/videos/zillow-trim.mp4',
    videoLabel: 'Zillow customer story video',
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
    videoSrc: null,
    videoLabel: null,
  },
] as const;

export default function SupportCards() {
  return (
    <section className="section_homeexp_support">
      <div className="page-padding">
        <div className="container-large is-bordered-inline">
          <div className="homeexp_support-wrapper">
            <div className="homeexp_support-grid sank-support-grid">
              {SUPPORT_CARDS.map((card, idx) => (
                <article
                  key={card.id}
                  className={`homeexp_support-card sank-support-card${idx === SUPPORT_CARDS.length - 1 ? ' is-last' : ''}`}
                >
                  <div className="sank-support-card__media">
                    {card.videoSrc ? (
                      <video
                        src={card.videoSrc}
                        aria-label={card.videoLabel}
                        autoPlay
                        muted
                        loop
                        playsInline
                        controls
                        preload="metadata"
                        className="sank-support-video"
                      />
                    ) : (
                      <div className="sank-support-docs-preview" aria-hidden="true">
                        <BookOpen size={36} strokeWidth={1.6} />
                        <span className="sank-support-docs-preview__label">Documentation</span>
                      </div>
                    )}
                  </div>

                  <Link
                    data-event={card.event}
                    href={card.href}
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
                  </Link>
                  <div className={`support-card-hover-gradient${card.gradientClass ? ` ${card.gradientClass}` : ''}`} />
                </article>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
