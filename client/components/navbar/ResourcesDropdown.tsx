import Link from 'next/link';
import { RESOURCES_ENGAGE_LINKS, RESOURCES_EXPLORE_LINKS, RESOURCES_SUPPORT_LINKS } from '@/data/siteData';
import { NavFeaturedArrowIcon, NavRightArrowIcon } from '@/components/NavIcons';

export default function ResourcesDropdown({
  isSweeping,
  onNavigate,
}: {
  isSweeping?: boolean;
  onNavigate?: () => void;
}) {
  return (
    <div className="nav26_resources_dpdown">
      <div className="page-padding is-mobile-0rem">
        <div className="container-large">
          <div className="nav26_resources_dpdown_wrap">
            <div className="nav26_resources_dpdown_left-wrap">
              <div className="nav26_resources_dpdow_col">
                <div className="margin-bottom margin-tiny">
                  <div className="nav26_dpdown-col-heading">EXPLORE</div>
                </div>
                <div className="margin-bottom margin-tiny">
                  <div className="nav26_solutions_dpdow_divider" />
                </div>
                <div className="nav26_resources_dpdow_contenthub-wrap">
                  <Link
                    data-event="nav25_resources_content_hub_click"
                    href="/content-hub"
                    onClick={onNavigate}
                    className="nav_department_dpdown-wrap is-contenthub w-inline-block"
                  >
                    <div className="nav_department_dpddown-imgwrap">
                      <img
                        src="/images/6127a8_6a7b5b27ce693adc4627a2c3_6c6c22f02b7d1c7c92d48673e3c53a0a_content-hub-navbar.webp"
                        loading="lazy"
                        alt="Content Hub"
                        className="nav_department_dpddown-img"
                      />
                    </div>
                  </Link>
                  <div className="nav26_resources_dpdow_secondary_col">
                    {RESOURCES_EXPLORE_LINKS.map((item) => (
                      <Link
                        key={item.label}
                        data-event={item.event}
                        href={item.href}
                        onClick={onNavigate}
                        className="nav_department_dpdown-wrap is-contenthub-secondary w-inline-block"
                      >
                        <div className="nav26_text_link is-nav-link-ga4 is-margin-0-5rem">{item.label}</div>
                        <div className="nav_department_dpdown_link_hover_icon w-embed">
                          <NavRightArrowIcon />
                        </div>
                      </Link>
                    ))}
                  </div>
                </div>
              </div>
              <div className="nav26_resources_dpdow_col">
                <div className="margin-bottom margin-tiny">
                  <div className="nav26_dpdown-col-heading">ENGAGE</div>
                </div>
                <div className="margin-bottom margin-tiny">
                  <div className="nav26_solutions_dpdow_divider" />
                </div>
                {RESOURCES_ENGAGE_LINKS.map((item) => (
                  <Link
                    key={item.label}
                    data-event={item.event}
                    href={item.href}
                    onClick={onNavigate}
                    className="nav_department_dpdown-wrap w-inline-block"
                  >
                    <div className="nav26_text_link is-nav-link-ga4">{item.label}</div>
                    <div className="nav_department_dpdown_link_hover_icon w-embed">
                      <NavRightArrowIcon />
                    </div>
                  </Link>
                ))}
              </div>
              <div className="nav26_resources_dpdow_col">
                <div className="margin-bottom margin-tiny">
                  <div className="nav26_dpdown-col-heading">SUPPORT &amp; SERVICES</div>
                </div>
                <div className="margin-bottom margin-tiny">
                  <div className="nav26_solutions_dpdow_divider" />
                </div>
                {RESOURCES_SUPPORT_LINKS.map((item) => (
                  <Link
                    key={item.label}
                    data-event={item.event}
                    href={item.href}
                    onClick={onNavigate}
                    className="nav_department_dpdown-wrap w-inline-block"
                  >
                    <div className="nav26_text_link is-nav-link-ga4">{item.label}</div>
                    <div className="nav_department_dpdown_link_hover_icon w-embed">
                      <NavRightArrowIcon />
                    </div>
                  </Link>
                ))}
              </div>
              <Link
                data-event="nav25_resources_work-ai_click"
                href="/work-ai-institute"
                onClick={onNavigate}
                className={`nav_resource-center_link is-nav26${isSweeping ? ' is-sweeping' : ''} w-inline-block`}
              >
                <div className="z-index-2">Work AI Institute</div>
                <div className="nav_resource-center_link_icon is-size-1rem w-embed">
                  <NavRightArrowIcon />
                </div>
              </Link>
            </div>
            <Link
              data-event="nav25_resources_whitepaper_click"
              href="/ai-token-economics"
              onClick={onNavigate}
              className="nav26_resources_dpdown_right-wrap w-inline-block"
            >
              <img
                alt="The AI Token Savings Story"
                src="/images/6127a8_6ac36b4293c31641549f6ad5_a981f6b78198565b366bb9236f2e5986_resources-dropdown-navbar.webp"
                loading="lazy"
                className="nav-resources-featured-resource-thumbnail"
              />
              <div className="nav26-resources-featured-resource-content_wrap">
                <div className="nav-resources-featured-resource-heading-wrap">
                  <div className="nav26-resources-featured-resource-heading">
                    The AI Token Savings Story
                    <br />
                  </div>
                  <div className="nav-featured-resource-subtext">
                    Explore how context and model routing affect token costs, output quality, and savings at scale.
                  </div>
                </div>
                <div className="nav-resources-featured-resource-download-wrap is-nav26">
                  <div>Explore the story</div>
                  <div className="icon-embed-xxsmall-14 w-embed">
                    <NavFeaturedArrowIcon />
                  </div>
                </div>
              </div>
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
