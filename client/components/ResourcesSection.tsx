import Link from 'next/link';
import { RESOURCE_CARDS } from '@/data/siteData';
import { ArrowCircleBlueIcon } from './SharedIcons';

export default function ResourcesSection() {
  return (
    <section className="section_homeexp_resources">
      <div className="page-padding">
        <div className="container-large is-bordered-inline">
          <div className="padding-section-xslarge">
            <div className="container-xmedium">
              <div className="homeexp_resources-wrapper">
                <div className="homeexp_resources_heading-wrapper">
                  <h2 className="homeexp_resources-heading">Latest and greatest from Sank</h2>
                </div>
                <div className="w-dyn-list">
                  <div role="list" className="w-dyn-items">
                    <div role="listitem" className="homeexp_resources-grid w-dyn-item">
                      {RESOURCE_CARDS.map((card, i) => (
                        <Link
                          key={card.href}
                          data-event={card.event}
                          href={card.href}
                          className={`homexp_resources-card${card.isLast ? ' is-last' : ''} w-inline-block`}
                        >
                          <div className="homexp_resources-card-img-wrap">
                            <img
                              width={354}
                              height={160}
                              alt={card.title}
                              loading="lazy"
                              src={card.img}
                              className="homexp_resources-thumbnail"
                            />
                          </div>
                          <div className="homeexp_resources-card_bottom">
                            <div className="homexp_resources-card-subtext">{card.subtext}</div>
                            <h3 className="homexp_resources-card-title text-color-pure-black">{card.title}</h3>
                            <div className="homeexp_resources-link-btn">
                              <div className="icon-1x1-xsmall w-embed">
                                <ArrowCircleBlueIcon idPrefix={`res-${i}`} />
                              </div>
                              <div className="homeexp_hero-btn-text is-blue">Read more</div>
                            </div>
                          </div>
                        </Link>
                      ))}
                    </div>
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
