import Link from 'next/link';
import { PLATFORM_CARDS } from '@/data/siteData';

export default function PlatformGrid() {
  return (
    <section id="platform" className="section_homeexp_products">
      <div className="page-padding">
        <div className="container-large is-bordered-tablet">
          <div className="padding-section-xslarge">
            <div className="homeexp_products-wrapper">
              <div className="container-xmedium">
                <div className="homeexp_product-topcontainer">
                  <h2
                    data-anim-smoothing="0.8"
                    data-anim="scrub-words"
                    data-anim-to="#000000"
                    data-anim-from="#727272"
                    data-anim-stagger="0.15"
                    data-anim-start="top 80%"
                    data-anim-end="bottom 70%"
                    className="homeexp_whyitmatters-heading is-muted is-max-width-sm"
                  >
                    From knowledge to action. One platform for Enterprise AI.
                  </h2>
                  <div
                    data-anim-delay="0.1"
                    data-anim="fade-up"
                    data-anim-start="top 75%"
                    className="homeexp_customers-btn-wrapper is-mobile-hide"
                  >
                    <Link
                      data-event="home_explore_platform_click"
                      href="/platform"
                      className="button-24 is-black w-button"
                    >
                      Explore the platform
                    </Link>
                  </div>
                </div>
              </div>

              <div
                data-anim-start="top 80%"
                data-anim="stagger"
                data-anim-stagger="0.18"
                className="sank-platform-grid"
              >
                {PLATFORM_CARDS.map((card) => (
                  <article key={card.id} className="sank-platform-card">
                    <div className="sank-platform-card__body">
                      <h3 className="sank-platform-card__title">
                        {card.title}{' '}
                        <span className="sank-platform-card__subtitle">{card.subtitle}</span>
                      </h3>
                    </div>
                    <div className="sank-platform-card__media">
                      <img
                        src={card.mobileImg}
                        loading="lazy"
                        alt=""
                        className="sank-platform-card__img sank-platform-card__img--mobile"
                      />
                      <img
                        src={card.desktopImg}
                        loading="lazy"
                        alt={card.alt}
                        className="sank-platform-card__img sank-platform-card__img--desktop"
                      />
                    </div>
                  </article>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
