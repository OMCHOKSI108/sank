import Link from 'next/link';
import { CUSTOMERS_NAV_ITEMS } from '@/data/siteData';
import { NavRightArrowIcon } from '@/components/NavIcons';

export default function CustomersDropdown({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <div className="nav_customer-story_dpdown">
      <div className="page-padding is-company-dpdown">
        <div className="container-large is-customers-dpdown">
          <div className="nav_customers_dpdown_outer-wrap">
            <div className="nav_customers_dpdown_wrap">
              <div className="margin-bottom margin-tiny">
                <div className="nav26_dpdown-col-heading is-customer-heading">FEATURED STORIES</div>
              </div>
              <div className="margin-bottom margin-tiny">
                <div className="nav26_solutions_dpdow_divider" />
              </div>
              <div className="nav_customers_dpdown">
                {CUSTOMERS_NAV_ITEMS.map((c) => (
                  <Link
                    key={c.name}
                    data-event={c.event}
                    href={c.href}
                    onClick={onNavigate}
                    className="nav_text_link_v2 is-company-link w-inline-block"
                  >
                    <div className="nav_customer_dpdown_linkicon-wrap">
                      <img loading="lazy" src={c.icon} alt="" className="nav_customer_dpdown_link-icon" />
                      <div className="nav_text_link_v2_label">
                        <div className="nav_text_link_v2_wrapper">
                          <div className="nav_text_link_v2_label">{c.name}</div>
                        </div>
                      </div>
                    </div>
                  </Link>
                ))}
              </div>
            </div>
            <div className="nav_customer_dpdown_right-wrap">
              <div className="nav_customers_dpdown_v2_bottom-strip">
                <Link
                  data-event="nav_customers_see-all_click"
                  href="/resources/customer-stories"
                  onClick={onNavigate}
                  className="nav_customer_dpdown_bottom-link w-inline-block"
                >
                  <div className="nav_product_dpdown_v2_linkicon-wrap is-center-align">
                    <div className="nav_text_link_v2_label">
                      <span>See all customer stories</span>
                    </div>
                  </div>
                  <div className="nav_text_link_v2_arrow-is-vis">
                    <NavRightArrowIcon />
                  </div>
                </Link>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
