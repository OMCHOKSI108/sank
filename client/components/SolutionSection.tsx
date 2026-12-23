import Link from 'next/link';
import { ClickUpIcon, DiscordIcon, GmailIcon, GoogleChatIcon, GoogleDriveIcon, SlackIcon } from '@/components/icons/BrandIcons';

const IntegrationIcons = () => (
  <div className="homeexp_integration-icons">
    <GmailIcon className="homeexp_integration-icon" />
    <DiscordIcon className="homeexp_integration-icon" />
    <ClickUpIcon className="homeexp_integration-icon" />
    <GoogleChatIcon className="homeexp_integration-icon" />
    <GoogleDriveIcon className="homeexp_integration-icon" />
    <SlackIcon className="homeexp_integration-icon" />
  </div>
);

export default function SolutionSection() {
  return (
    <section id="solution" className="section_homeexp_whyitmatters">
      <div className="page-padding">
        <div className="container-large is-bordered-inline is-relative">
          <img
            className="homeexp_bfe-middle-gleem"
            src="/images/6127a8_6a0bb8a8f21817b15fd7b81f_a11353b66cef946300c92fe1f4c51f84_gleem_bfe.avif"
            alt=""
            data-anim-distance="-16"
            data-anim="parallax"
            data-anim-smoothing="1.5"
            loading="lazy"
          />
          <div className="homeexp_bfe-divider" />
          <div className="padding-section-medium">
            <div className="homeexp_whyitmatters-wrapper">
              <div className="homeexp_whyitmatter-leftcontainer">
                <div className="homeexp_bfe-leftcontainer-line" />
                <h2
                  data-anim-end="bottom 65%"
                  data-anim="scrub-words"
                  data-anim-to="#000000"
                  data-anim-from="#727272"
                  data-anim-stagger="0.4"
                  data-anim-start="top 75%"
                  className="homeexp_whyitmatters-heading is-muted"
                >
                  Sank turns company knowledge into action without runaway model spend.
                </h2>
                
                {/* Command bar preview */}
                <div className="homeexp_command-preview">
                  <div className="homeexp_command-bar">
                    <span className="homeexp_command-slash">/</span>
                    <span className="homeexp_command-text">sank summarize updates from...</span>
                  </div>
                </div>
                
                {/* Integration icons */}
                <IntegrationIcons />
                
                <div className="hide">
                  <Link href="/enterprise-ai" className="button-24 w-variant-215429e8-4f87-9171-6d6b-7f94d2e039cd w-button">
                    Sank for Enterprises
                  </Link>
                </div>
              </div>

              <div
                data-anim-start="top 85%"
                data-anim="stagger"
                data-anim-stagger="0.18"
                className="w-layout-grid homeexp_bfe-grid-gradient"
              >
                <div className="homeexp_bfe_gradient-card-container">
                  <div className="homeexp_bfe_gradient-card homeexp_bfe_gradient-card-neutral">
                    <div className="homeexp_icon-middle w-embed">
                      <svg width="13" height="19" viewBox="0 0 13 19" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                        <path
                          d="M5.299 17.6913C4.95867 17.3829 4.75642 16.9987 4.69225 16.5385H8.30775C8.24358 16.9987 8.04133 17.3829 7.701 17.6913C7.36067 17.9996 6.96033 18.1538 6.5 18.1538C6.03967 18.1538 5.63933 17.9996 5.299 17.6913ZM3 14.7693V13.7693H10V14.7693H3ZM3.05775 12C2.11292 11.3808 1.36708 10.5956 0.82025 9.64425C0.273417 8.69292 0 7.64483 0 6.5C0 4.68583 0.629833 3.149 1.8895 1.8895C3.149 0.629834 4.68583 0 6.5 0C8.31417 0 9.851 0.629834 11.1105 1.8895C12.3702 3.149 13 4.68583 13 6.5C13 7.64483 12.7266 8.69292 12.1798 9.64425C11.6329 10.5956 10.8871 11.3808 9.94225 12H3.05775ZM3.35 11H9.65C10.4 10.4667 10.9792 9.80833 11.3875 9.025C11.7958 8.24167 12 7.4 12 6.5C12 4.96667 11.4667 3.66667 10.4 2.6C9.33333 1.53333 8.03333 1 6.5 1C4.96667 1 3.66667 1.53333 2.6 2.6C1.53333 3.66667 1 4.96667 1 6.5C1 7.4 1.20417 8.24167 1.6125 9.025C2.02083 9.80833 2.6 10.4667 3.35 11Z"
                          fill="#1F1F1F"
                        />
                      </svg>
                    </div>
                    <div className="homeexp_bfe_gradient-card-itemwrap">
                      <div className="homeexp_bfe_gradient-card-num">01</div>
                      <div className="homeexp_bfe-card-heading">
                        Better answers.
                        <br />
                        <span className="homeexp_bfe-card-heading is-muted">Built on what your business knows.</span>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="homeexp_bfe_gradient-card-container">
                  <div className="homeexp_bfe_gradient-card homeexp_bfe_gradient-card-neutral">
                    <div className="homeexp_icon-middle w-embed">
                      <svg width="20" height="14" viewBox="0 0 20 14" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                        <path
                          d="M8.0365 11.9635C6.67883 10.6058 6 8.95133 6 7C6 5.04867 6.67883 3.39417 8.0365 2.0365C9.39417 0.678834 11.0487 0 13 0C14.9513 0 16.6058 0.678834 17.9635 2.0365C19.3212 3.39417 20 5.04867 20 7C20 8.95133 19.3212 10.6058 17.9635 11.9635C16.6058 13.3212 14.9513 14 13 14C11.0487 14 9.39417 13.3212 8.0365 11.9635ZM5 13.7115C3.48967 13.309 2.27875 12.484 1.36725 11.2365C0.45575 9.98917 0 8.577 0 7C0 5.423 0.45575 4.01083 1.36725 2.7635C2.27875 1.516 3.48967 0.690999 5 0.288499V1.35C3.8 1.76667 2.83333 2.49167 2.1 3.525C1.36667 4.55833 1 5.71667 1 7C1 8.28333 1.36667 9.44167 2.1 10.475C2.83333 11.5083 3.8 12.2333 5 12.65V13.7115ZM17.25 11.25C18.4167 10.0833 19 8.66667 19 7C19 5.33333 18.4167 3.91667 17.25 2.75C16.0833 1.58333 14.6667 1 13 1C11.3333 1 9.91667 1.58333 8.75 2.75C7.58333 3.91667 7 5.33333 7 7C7 8.66667 7.58333 10.0833 8.75 11.25C9.91667 12.4167 11.3333 13 13 13C14.6667 13 16.0833 12.4167 17.25 11.25Z"
                          fill="#1F1F1F"
                        />
                      </svg>
                    </div>
                    <div className="homeexp_bfe_gradient-card-itemwrap">
                      <div className="homeexp_bfe_gradient-card-num">02</div>
                      <div className="homeexp_bfe-card-heading">
                        Fewer tokens.
                        <br />
                        <span className="homeexp_bfe-card-heading is-muted">Less sent to the model.</span>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="homeexp_bfe_gradient-card-container">
                  <div className="homeexp_bfe_gradient-card homeexp_bfe_gradient-card-neutral">
                    <div className="homeexp_icon-middle w-embed">
                      <svg width="18" height="10" viewBox="0 0 18 10" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                        <path
                          d="M13 10V9H16.3307L10.3038 3.0615L6.30375 7.0615L0 0.707501L0.70775 0L6.30375 5.596L10.3038 1.596L17 8.29225V5H18V10H13Z"
                          fill="#1F1F1F"
                        />
                      </svg>
                    </div>
                    <div className="homeexp_bfe_gradient-card-itemwrap">
                      <div className="homeexp_bfe_gradient-card-num">03</div>
                      <div className="homeexp_bfe-card-heading">
                        Lower cost to serve.
                        <br />
                        <span className="homeexp_bfe-card-heading is-muted">More value from every query.</span>
                      </div>
                    </div>
                  </div>
                </div>

                <img
                  className="homeexp_bfe-middle-gleem is-mobile"
                  src="/images/6127a8_6a0e0426b026fd00e638f7ab_runaway-model-bg-mob.webp"
                  alt=""
                  data-anim-distance="-16"
                  data-anim="parallax"
                  data-anim-smoothing="1.5"
                  loading="lazy"
                />
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
