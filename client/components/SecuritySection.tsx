import Link from 'next/link';
import { SECURITY_BADGES } from '@/data/siteData';

export default function SecuritySection() {
  return (
    <section id="security" className="section_homeexp_bfe">
      <div className="page-padding">
        <div className="container-large is-bordered-inline is-relative">
          <img
            src="/images/6127a8_6a09ed883fa1c100b0bf239d_Letter-Dot-Grid---5-dpi.webp"
            loading="lazy"
            alt=""
            className="homeexp_middle-dotgrid is-right"
          />
          <div className="homeexp_bfe-divider" />
          <div className="padding-section-large is-mobile-low">
            <div className="container-xmedium">
              <div className="homeexp_bfe-wrapper">
                <div
                  data-anim-start="top 85%"
                  data-anim="stagger"
                  data-anim-stagger="0.18"
                  className="w-layout-grid homeexp_bfe-grid"
                >
                  <div className="homeexp_bfe-card">
                    <div className="homeexp_icon-middle w-embed">
                      <svg width="16" height="17" viewBox="0 0 16 17" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                        <path
                          d="M6.63951 16.9635C4.73397 16.398 3.151 15.2437 1.8906 13.5005C0.630201 11.7573 0 9.79376 0 7.60983V2.48057L6.63951 0L13.279 2.48057V7.60983C13.279 7.6767 13.2781 7.74357 13.2762 7.81044C13.2744 7.87731 13.2718 7.94418 13.2681 8.01105C13.1502 7.9916 13.0341 7.97706 12.9198 7.96742C12.8053 7.95761 12.688 7.95271 12.5677 7.95271C12.5243 7.95271 12.483 7.95453 12.4436 7.95817C12.4043 7.9618 12.3629 7.96726 12.3196 7.97453C12.3233 7.91383 12.3259 7.85454 12.3277 7.79669C12.3296 7.73899 12.3305 7.6767 12.3305 7.60983V3.12816L6.63951 1.01229L0.948502 3.12816V7.60983C0.948502 9.52264 1.48599 11.2616 2.56096 12.8266C3.63592 14.3916 4.99544 15.435 6.63951 15.9566C6.84597 15.8933 7.04745 15.8163 7.24395 15.7257C7.44044 15.6353 7.63418 15.5359 7.82514 15.4276V16.5075C7.6375 16.6088 7.44487 16.6975 7.24727 16.7735C7.04966 16.8496 6.84708 16.9129 6.63951 16.9635ZM10.7838 17C10.5624 17 10.3667 16.9149 10.1964 16.7446C10.0261 16.5744 9.94101 16.3786 9.94101 16.1573V13.5015C9.94101 13.2801 10.0261 13.0904 10.1964 12.9324C10.3667 12.7743 10.5624 12.6952 10.7838 12.6952H10.8895V11.7467C10.8895 11.2737 11.0509 10.8758 11.3737 10.553C11.6967 10.2301 12.0947 10.0686 12.5677 10.0686C13.0406 10.0686 13.4386 10.2301 13.7616 10.553C14.0844 10.8758 14.2458 11.2737 14.2458 11.7467V12.6952H14.3515C14.5779 12.6952 14.7719 12.7743 14.9335 12.9324C15.0952 13.0904 15.176 13.2801 15.176 13.5015V16.1573C15.176 16.3786 15.0952 16.5744 14.9335 16.7446C14.7719 16.9149 14.5779 17 14.3515 17H10.7838ZM11.6191 12.6952H13.5162V11.7467C13.5162 11.478 13.4253 11.2527 13.2435 11.0709C13.0617 10.8891 12.8364 10.7982 12.5677 10.7982C12.2989 10.7982 12.0736 10.8891 11.8918 11.0709C11.71 11.2527 11.6191 11.478 11.6191 11.7467V12.6952Z"
                          fill="#1F1F1F"
                        />
                      </svg>
                    </div>
                    <div className="homeexp_bfe-card-heading">
                      Enterprise-grade security.{' '}
                      <span className="homeexp_bfe-card-heading is-muted">
                        Users only see what they’re allowed to see.
                      </span>
                    </div>
                  </div>

                  <div className="homeexp_bfe-card">
                    <div className="homeexp_icon-middle w-embed">
                      <svg width="20" height="13" viewBox="0 0 20 13" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                        <path
                          d="M12.5143 9.08675C13.2226 8.37542 13.5768 7.51167 13.5768 6.4955C13.5768 5.47933 13.2211 4.61708 12.5097 3.90875C11.7984 3.20042 10.9347 2.84625 9.9185 2.84625C8.90233 2.84625 8.04008 3.20192 7.33175 3.91325C6.62342 4.62458 6.26925 5.48833 6.26925 6.5045C6.26925 7.52067 6.62492 8.38292 7.33625 9.09125C8.04758 9.79958 8.91133 10.1538 9.9275 10.1538C10.9437 10.1538 11.8059 9.79808 12.5143 9.08675ZM8.0105 8.4125C7.4855 7.8875 7.223 7.25 7.223 6.5C7.223 5.75 7.4855 5.1125 8.0105 4.5875C8.5355 4.0625 9.173 3.8 9.923 3.8C10.673 3.8 11.3105 4.0625 11.8355 4.5875C12.3605 5.1125 12.623 5.75 12.623 6.5C12.623 7.25 12.3605 7.8875 11.8355 8.4125C11.3105 8.9375 10.673 9.2 9.923 9.2C9.173 9.2 8.5355 8.9375 8.0105 8.4125ZM4.00375 11.2317C2.22175 10.0529 0.887167 8.47567 0 6.5C0.887167 4.52433 2.22083 2.94708 4.001 1.76825C5.78117 0.589416 7.75425 0 9.92025 0C12.0863 0 14.0603 0.589416 15.8422 1.76825C17.6243 2.94708 18.9588 4.52433 19.846 6.5C18.9588 8.47567 17.6252 10.0529 15.845 11.2317C14.0648 12.4106 12.0918 13 9.92575 13C7.75975 13 5.78575 12.4106 4.00375 11.2317ZM15.1105 10.5125C16.6855 9.52083 17.8897 8.18333 18.723 6.5C17.8897 4.81667 16.6855 3.47917 15.1105 2.4875C13.5355 1.49583 11.8063 1 9.923 1C8.03967 1 6.3105 1.49583 4.7355 2.4875C3.1605 3.47917 1.95633 4.81667 1.123 6.5C1.95633 8.18333 3.1605 9.52083 4.7355 10.5125C6.3105 11.5042 8.03967 12 9.923 12C11.8063 12 13.5355 11.5042 15.1105 10.5125Z"
                          fill="#1F1F1F"
                        />
                      </svg>
                    </div>
                    <div className="homeexp_bfe-card-heading">
                      Full observability.
                      <span className="homeexp_bfe-card-heading is-muted is-left-2px">
                        Track every query, answer, and action.
                      </span>
                    </div>
                  </div>

                  <div className="homeexp_bfe-card is-last">
                    <div className="homeexp_icon-middle w-embed">
                      <svg width="14" height="19" viewBox="0 0 14 19" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                        <path
                          d="M5.577 8.423C5.19233 8.0385 5 7.56417 5 7C5 6.43583 5.19233 5.9615 5.577 5.577C5.9615 5.19233 6.43583 5 7 5C7.56417 5 8.0385 5.19233 8.423 5.577C8.80767 5.9615 9 6.43583 9 7C9 7.56417 8.80767 8.0385 8.423 8.423C8.0385 8.80767 7.56417 9 7 9C6.43583 9 5.9615 8.80767 5.577 8.423ZM2 18.4615V11.8713C1.36667 11.2481 0.875 10.5186 0.525 9.68275C0.175 8.84675 0 7.9525 0 7C0 5.04867 0.678833 3.39417 2.0365 2.0365C3.39417 0.678834 5.04867 0 7 0C8.95133 0 10.6058 0.678834 11.9635 2.0365C13.3212 3.39417 14 5.04867 14 7C14 7.9525 13.825 8.84675 13.475 9.68275C13.125 10.5186 12.6333 11.2481 12 11.8713V18.4615L7 16.9615L2 18.4615ZM11.25 11.25C12.4167 10.0833 13 8.66667 13 7C13 5.33333 12.4167 3.91667 11.25 2.75C10.0833 1.58333 8.66667 1 7 1C5.33333 1 3.91667 1.58333 2.75 2.75C1.58333 3.91667 1 5.33333 1 7C1 8.66667 1.58333 10.0833 2.75 11.25C3.91667 12.4167 5.33333 13 7 13C8.66667 13 10.0833 12.4167 11.25 11.25ZM3 17.0443L7 15.923L11 17.0443V12.7135C10.4423 13.1237 9.82275 13.4407 9.14125 13.6645C8.45992 13.8882 7.74617 14 7 14C6.25383 14 5.54008 13.8882 4.85875 13.6645C4.17725 13.4407 3.55767 13.1237 3 12.7135V17.0443Z"
                          fill="#1F1F1F"
                        />
                      </svg>
                    </div>
                    <div className="homeexp_bfe-card-heading">
                      Best-in-class data governance.{' '}
                      <span className="homeexp_bfe-card-heading is-muted">
                        Built for compliance-heavy environments.
                      </span>
                    </div>
                  </div>
                </div>

                <div className="homeexp_bfe-leftcontainer">
                  <h2
                    data-anim-end="bottom 55%"
                    data-anim="scrub-words"
                    data-anim-to="#000000"
                    data-anim-from="#727272"
                    data-anim-stagger="0.4"
                    data-anim-start="top 65%"
                    className="homeexp_whyitmatters-heading is-muted"
                  >
                    Built for enterprise from day one. AI only works in the enterprise when answers are secure,
                    explainable, and permission-aware.
                  </h2>
                  <Link
                    data-event="home_sank_protect_click"
                    href="/platform/security"
                    className="button-24 is-black w-button"
                  >
                    Explore Sank Protect
                  </Link>
                </div>
              </div>
            </div>
          </div>

          <div className="container-large is-bordered-inline">
            <div className="homeexp_gleansecure_logos-wrapper">
              <div className="w-layout-grid homeexp_gleansecure_logos-grid">
                {SECURITY_BADGES.map((badge) => (
                  <div key={badge.label} className="homeexp_gleansecure_logos-imgwrap is-mobile-notop_margin">
                    <img
                      src={badge.src}
                      loading="lazy"
                      alt={badge.alt}
                      className="homeexp_gleansecure_logos-img"
                    />
                    <div className="homeexp_gleansecure_logos-text">{badge.label}</div>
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
