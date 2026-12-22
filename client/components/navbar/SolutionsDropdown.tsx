import Link from 'next/link';
import {
  NavLinkItem,
  SOLUTIONS_DEPT_COL_1,
  SOLUTIONS_DEPT_COL_2,
  SOLUTIONS_IND_COL_1,
  SOLUTIONS_IND_COL_2,
} from '@/data/siteData';
import { NavItemIcon, NavQuizArrowIcon, NavRightArrowIcon } from '@/components/NavIcons';

function SolutionsLinkItem({ item, onNavigate }: { item: NavLinkItem; onNavigate?: () => void }) {
  return (
    <Link
      data-event={item.event}
      href={item.href}
      onClick={onNavigate}
      className="nav_department_dpdown-wrap w-inline-block"
    >
      <div className="nav_department_dpdown-content">
        <div className="nav_department_dpdown_link_icon_wrap">
          {item.isChild ? (
            <div className="nav_department_dpdown_hover_link_icon_placeholder-wrap" />
          ) : (
            <div className="nav_department_dpdown_link_icon is-width-none w-embed">
              {item.iconKey && <NavItemIcon iconKey={item.iconKey} />}
            </div>
          )}
        </div>
        <div className={`nav26_text_link ${item.href === '/solutions/all-teams' ? 'is-nav-link-ga4' : 'is-nav-link-solutions'}`}>
          {item.label}
        </div>
      </div>
      <div className="nav_department_dpdown_link_hover_icon w-embed">
        <NavRightArrowIcon />
      </div>
    </Link>
  );
}

export default function SolutionsDropdown({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <div className="nav-26latest_solutions_dpdown">
      <div className="page-padding is-mobile-0rem">
        <div className="container-large">
          <div className="nav26_solutions_dpdown_wrap">
            <div className="nav_solutions_dpdown_left-wrap is-nav26">
              <div className="nav_solutions_dpdow_col is-nav26">
                <div className="margin-bottom margin-xstiny">
                  <div className="nav26_dpdown-col-heading">DEPARTMENTS</div>
                </div>
                <div className="margin-bottom margin-tiny">
                  <div className="nav26_solutions_dpdow_divider" />
                </div>
                <div className="nav_solutions_dpdow_col_incontainer">
                  <div className="nav_solutions_dpdow_col_inner-col">
                    {SOLUTIONS_DEPT_COL_1.map((item) => (
                      <SolutionsLinkItem key={item.label} item={item} onNavigate={onNavigate} />
                    ))}
                  </div>
                  <div className="nav_solutions_dpdow_col_inner-col">
                    {SOLUTIONS_DEPT_COL_2.map((item) => (
                      <SolutionsLinkItem key={item.label} item={item} onNavigate={onNavigate} />
                    ))}
                  </div>
                </div>
              </div>
              <div className="nav_solutions_dpdow_col is-nav26">
                <div className="margin-bottom margin-xstiny">
                  <div className="nav26_dpdown-col-heading">INDUSTRIES</div>
                </div>
                <div className="margin-bottom margin-tiny">
                  <div className="nav26_solutions_dpdow_divider" />
                </div>
                <div className="nav_solutions_dpdow_col_incontainer">
                  <div className="nav_solutions_dpdow_col_inner-col">
                    {SOLUTIONS_IND_COL_1.map((item) => (
                      <SolutionsLinkItem key={item.label} item={item} onNavigate={onNavigate} />
                    ))}
                  </div>
                  <div className="nav_solutions_dpdow_col_inner-col">
                    {SOLUTIONS_IND_COL_2.map((item) => (
                      <SolutionsLinkItem key={item.label} item={item} onNavigate={onNavigate} />
                    ))}
                  </div>
                </div>
              </div>
            </div>
            <Link
              data-event="nav25_solutions_webinar_click"
              href="/resources/quiz/eng-ai-stack-performance-benchmark"
              onClick={onNavigate}
              className="nav_solutions_dpdown_right-wrap is-guiz-card w-inline-block"
            >
              <div className="nav_solutions_dpdown_quiz-image-wrap">
                <img
                  src="/images/6127a8_6a6d120cb6a3f86f4a3d49b6_ai-engineering.webp"
                  loading="lazy"
                  alt=""
                  className="hide-desktop"
                />
                <img
                  src="/images/6127a8_6a6bcaf8518ead2f9ba02f71_ai-for-engineering.webp"
                  loading="lazy"
                  alt=""
                  className="hide-tablet"
                />
              </div>
              <div className="nav_solutions_dpdown_quiz-content">
                <div className="nav_solutions_dpdown_quiz-text-wrap">
                  <div className="nav_solutions_dpdown_quiz-title">
                    What’s the state of your AI stack for software engineering?
                  </div>
                  <div className="hide-tablet">
                    <div className="nav_solutions_dpdown_quiz-mobile-cta-wrap">
                      <div>Take the quiz</div>
                      <div className="nav_solutions_dpdown_quiz-cta-icon w-embed">
                        <NavQuizArrowIcon />
                      </div>
                    </div>
                  </div>
                </div>
                <div className="nav_solutions_dpdown_quiz-sub-text">
                  See how your engineering AI stack performs across delivery speed, incident response, and context
                  access. Get your AI Stack Score and next-step recommendations.
                </div>
                <div className="hide-desktop">
                  <div className="nav_solutions_dpdown_quiz-mobile-cta-wrap">
                    <div>Take the quiz</div>
                    <div className="nav_solutions_dpdown_quiz-cta-icon w-embed">
                      <NavQuizArrowIcon />
                    </div>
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
