import Link from 'next/link';
import {
  NavLinkItem,
  PRODUCT_AGENTS_LINKS,
  PRODUCT_ASSISTANT_LINKS,
  PRODUCT_LEFT_COLUMN_1,
  PRODUCT_LEFT_COLUMN_2,
} from '@/data/siteData';
import { NavItemIcon, NavRightArrowIcon } from '@/components/NavIcons';

function ProductSideListItem({ item, onNavigate }: { item: NavLinkItem; onNavigate?: () => void }) {
  return (
    <Link
      data-event={item.event}
      href={item.href}
      onClick={onNavigate}
      className={`nav_product_dpdown_v2_sidelist_item${item.isChild ? ' is-tree-child' : ''} w-inline-block`}
    >
      <div className="nav_product_dpdown_v2_sidelist_itemicon_wrap">
        {item.iconKey && (
          <div className={`nav_product_dpdown_v2_link-icon${item.isChild ? ' is-child' : ''} w-embed`}>
            <NavItemIcon iconKey={item.iconKey} />
          </div>
        )}
        <div className="nav_text_link_v2_label">
          <div className="nav_text_link_v2_wrapper">
            <div className="nav_text_link_v2_label">{item.label}</div>
            <div className="nav_text_link_v2_arrow">
              <NavRightArrowIcon />
            </div>
          </div>
          {item.sublabel && <div className="nav_text_link_v2_sub">{item.sublabel}</div>}
        </div>
      </div>
    </Link>
  );
}

function ProductRightColumnItem({ item, onNavigate }: { item: NavLinkItem; onNavigate?: () => void }) {
  return (
    <Link href={item.href} data-event={item.event} onClick={onNavigate} className="nav_text_link_v2 w-inline-block">
      <div className="nav_product_dpdown_v2_linkicon-wrap">
        {item.iconKey && (
          <div className="nav_product_dpdown_v2_link-icon w-embed">
            <NavItemIcon iconKey={item.iconKey} />
          </div>
        )}
        <div className="nav_text_link_v2_label">
          <div className="nav_text_link_v2_wrapper">
            <div className="nav_text_link_v2_label">{item.label}</div>
            <div className="nav_text_link_v2_arrow">
              <NavRightArrowIcon />
            </div>
          </div>
          {item.sublabel && <div className="nav_text_link_v2_sub">{item.sublabel}</div>}
        </div>
      </div>
    </Link>
  );
}

export default function ProductDropdown({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <div className="nav_product_dpdown_v2">
      <div className="page-padding is-mobile-0rem">
        <div className="container-large">
          <div className="nav_product_dpdown_v2_wrap">
            <div className="nav_product_dpdown_v2_left-wrap">
              <Link
                data-event="nav25_product_platform-overview_click"
                href="/platform"
                onClick={onNavigate}
                className="nav_product_dpdown_v2_hero w-inline-block"
              >
                <div>
                  <div className="nav_product_dpdown_v2_hero_title">Platform overview</div>
                  <div className="nav_product_dpdown_v2_hero_subtitle">See how Sank works.</div>
                </div>
                <div className="nav_product_dpdown_v2_hero_arrow">
                  <NavRightArrowIcon />
                </div>
              </Link>
              <div className="nav_product_dpdown_textdivider">
                <div className="nav_product_dpdown_textdivider-text">Built for enterprise AI.</div>
                <div className="nav_product_dpdown_textdivider-innerdivider" />
              </div>
              <div className="nav_product_dpdown_v2_sidelist-wrap">
                <div className="nav_product_dpdown_v2_sidelist">
                  {PRODUCT_LEFT_COLUMN_1.map((item) => (
                    <ProductSideListItem key={item.label} item={item} onNavigate={onNavigate} />
                  ))}
                </div>
                <div className="nav_product_dpdown_v2_sidelist">
                  {PRODUCT_LEFT_COLUMN_2.map((item) => (
                    <ProductSideListItem key={item.label} item={item} onNavigate={onNavigate} />
                  ))}
                </div>
              </div>
            </div>
            <div className="nav_product_dpdown_v2_right-wrap">
              <div className="nav_product_dpdown_v2_right-top is-2-col">
                <div className="nav_product_dpdown_v2_col">
                  <Link
                    href="/ai-assistant"
                    data-event="nav25_product_sank-assistant_click"
                    onClick={onNavigate}
                    className="nav_product_dpdown_v2_heading-wrap w-inline-block"
                  >
                    <div className="navbar-glow-box" />
                    <div className="nav_product_dpdown_v2_heading_icon w-embed">
                      <NavItemIcon iconKey="ai_assistant" />
                    </div>
                    <div className="nav_product_dpdown_v2_heading_text">
                      <div className="nav_product_dpdown_v2_heading_title">Sank Assistant</div>
                      <div className="nav_product_dpdown_v2_heading_subtitle">Your enterprise AI coworker</div>
                    </div>
                  </Link>
                  {PRODUCT_ASSISTANT_LINKS.map((item) => (
                    <ProductRightColumnItem key={item.label} item={item} onNavigate={onNavigate} />
                  ))}
                </div>
                <div className="nav_product_dpdown_v2_col">
                  <Link
                    href="/ai-agents"
                    data-event="nav_product_agents_click"
                    onClick={onNavigate}
                    className="nav_product_dpdown_v2_heading-wrap w-inline-block"
                  >
                    <div className="navbar-glow-box" />
                    <div className="nav_product_dpdown_v2_heading_icon w-embed">
                      <NavItemIcon iconKey="ai_agents" />
                    </div>
                    <div className="nav_product_dpdown_v2_heading_text">
                      <div className="nav_product_dpdown_v2_heading_title">Sank Agents</div>
                      <div className="nav_product_dpdown_v2_heading_subtitle">Build and manage agents</div>
                    </div>
                  </Link>
                  {PRODUCT_AGENTS_LINKS.map((item) => (
                    <ProductRightColumnItem key={item.label} item={item} onNavigate={onNavigate} />
                  ))}
                </div>
              </div>
              <div className="nav_product_dpdown_v2_bottom-strip is-seperateblock-2">
                <div className="hide-7">
                  <div className="horizontal-line-product">
                    <div className="nav26_solutions_dpdow_divider" />
                  </div>
                </div>
                <Link
                  href="/transform"
                  data-event="nav25_product_transform_click"
                  onClick={onNavigate}
                  className="nav_product_dpdown_v2_bottom-link is-left-paddingextra w-inline-block"
                >
                  <div className="nav_product_dpdown_v2_linkicon-wrap is-center-align is-flex-wrap-mob">
                    <div className="navbar_comingsoon-tag-wrap">
                      <div className="navbar_comingsoon-tag">Coming soon</div>
                    </div>
                    <div className="nav_text_link_v2_label">
                      <div className="nav_text_link_v2_wrapper">
                        <div className="nav_text_link_v2_label">
                          <span>Sank Transform</span>
                        </div>
                        <div className="nav_text_link_v2_arrow">
                          <NavRightArrowIcon />
                        </div>
                      </div>
                      <div className="nav_text_link_v2_sub-always-open">See where AI can make the biggest impact</div>
                    </div>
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
