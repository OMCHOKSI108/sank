import Link from 'next/link';
import { COMPANY_LINKS } from '@/data/siteData';

export default function CompanyDropdown({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <div className="nav_company_dpdown">
      <div className="page-padding is-company-dpdown">
        <div className="container-large is-company-dpdown">
          <div className="nav_company_dpdown_wrap">
            {COMPANY_LINKS.map((item) => (
              <Link
                key={item.label}
                data-event={item.event}
                href={item.href}
                onClick={onNavigate}
                className="nav_company_dpdown-wrap w-inline-block"
              >
                <div className="nav26_text_link is-nav-link-ga4">{item.label}</div>
              </Link>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
