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
                className="w-layout-grid homeexp_products-grid"
              >
                {PLATFORM_CARDS.map((card) => (
                  <div
                    key={card.id}
                    className={`homeexp_products-card${card.isLarge ? ' is-large' : ''}`}
                  >
                    <div className="homeexp_products-card-heading">
                      {card.title}{' '}
                      <span className="homeexp_products-card-heading is-muted">{card.subtitle}</span>
                    </div>
                    <img
                      src={card.mobileImg}
                      loading="lazy"
                      width={card.width}
                      alt=""
                      className="homeexp_product-card-bg is-product-mobile"
                    />
                    <img
                      src={card.desktopImg}
                      loading="lazy"
                      width={card.width}
                      alt={card.alt}
                      className="homeexp_product-card-bg"
                    />
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
