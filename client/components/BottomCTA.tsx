'use client';

import Link from 'next/link';
import { useAuthUser } from '@/hooks/useAuthUser';

export default function BottomCTA() {
  const { isLoggedIn, hasToken } = useAuthUser();
  const showDemoCta = !isLoggedIn && !hasToken;
  return (
    <section className="section_homeexp_cta">
      <div className="page-padding">
        <div className="container-large is-bordered-inline">
          <div className="homeexp_cta-wrapper">
            <div className="container-xmedium">
              <div className="homeexp_cta_heading-wrapper">
                <h2 className="homeexp_resources-heading">See Enterprise AI in action</h2>
                {showDemoCta && (
                  <Link
                    data-event="cta_section_get_a_demo_click"
                    href="/get-a-demo"
                    className="button-24 is-black home-exp_demo-button w-button"
                  >
                    Get a demo
                  </Link>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
