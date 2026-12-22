import Link from 'next/link';

// Official brand SVG icons for integrations
const IntegrationIcons = () => (
  <div className="homeexp_integration-icons">
    {/* Gmail */}
    <svg className="homeexp_integration-icon" width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <path d="M22.1 8.73721L12 15.875L1.9 8.73721L1 9.57501L12 17.5L23 9.57501L22.1 8.73721Z" fill="#EA4335"/>
      <path d="M1 7.57501L12 13.625L23 7.57501" stroke="#C5221F" strokeWidth="1.5"/>
      <path d="M1 7.57501L1 16.425L23 16.425L23 7.57501" stroke="#C5221F" strokeWidth="1.5"/>
      <path d="M1 7.57501L12 1.5L23 7.57501" stroke="#C5221F" strokeWidth="1.5"/>
    </svg>
    
    {/* Discord */}
    <svg className="homeexp_integration-icon" width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <path d="M20.317 4.37a19.7913 19.7913 0 00-4.8851-1.5152.0741.0741 0 00-.0785.0371c-.211.3753-.4447.8648-.6083 1.2495-1.8447-.2762-3.68-.2762-5.4868 0-.1636-.3933-.4058-.8742-.6177-1.2495a.077.077 0 00-.0785-.037 19.7363 19.7363 0 00-4.8852 1.515.0699.0699 0 00-.0321.0277C.5334 9.0458-.319 13.5799.0992 18.0578a.0824.0824 0 00.0312.0561c2.0528 1.5076 4.0413 2.4228 5.9929 3.0294a.0777.0777 0 00.0842-.0276c.4616-.6304.8731-1.2952 1.226-1.9942a.076.076 0 00-.0416-.1057c-.6528-.2476-1.2743-.5495-1.8722-.8923a.077.077 0 01-.0076-.1277c.1258-.0943.2517-.1923.3718-.2914a.0743.0743 0 01.0776-.0105c3.9278 1.7933 8.18 1.7933 12.0614 0a.0739.0739 0 01.0785.0095c.1202.099.246.1981.3728.2924a.077.077 0 01-.0066.1276 12.2986 12.2986 0 01-1.873.8914.0766.0766 0 00-.0407.1067c.3604.698.7719 1.3628 1.225 1.9932a.076.076 0 00.0842.0286c1.961-.6067 3.9495-1.5219 6.0023-3.0294a.077.077 0 00.0313-.0552c.5004-5.177-.8382-9.6739-3.5485-13.6604a.061.061 0 00-.0312-.0286zM8.4474 15.9518c-1.2825 0-2.4468-.4845-3.3324-1.2497a.077.077 0 01.0416-.1056c.6754.4755 1.3142.8148 1.9164 1.0187a.0766.0766 0 01.0416.1057c-.2253.2943-.4762.5953-.7416.8743a.076.076 0 01-.0785.0372c-.0234.001-.0468.0019-.0702.0019a.077.077 0 01-.0713-.0019.077.077 0 01-.0785-.0372c-.2654-.279-.5163-.58-1.0172-.8743a.077.077 0 01.0416-.1057c.599-.2029 1.2378-.5422 1.9134-1.0178a.076.076 0 01.0416.1056c.8877.7652 1.952 1.2497 3.2344 1.2497a.076.076 0 01.0785.0371c.0162.001.0324.0019.0486.0019a.077.077 0 01.0713-.0019.077.077 0 01.0785-.0371c.211-.3753.4447-.8648.6083-1.2495a.076.076 0 01.0785-.0371c.0162.001.0324.0019.0486.0019a.077.077 0 01.0713-.0019.077.077 0 01.0785-.0371c.211-.3753.4447-.8648.6083-1.2495a.077.077 0 01.0416-.1056c.6754-.4755 1.3142-.8148 1.9164-1.0187a.0766.0766 0 01.0416.1056c.8877.7652 1.952 1.2497 3.2344 1.2497a.076.076 0 01.0785.0371c.0162.001.0324.0019.0486.0019a.077.077 0 01.0713-.0019.077.077 0 01.0785-.0371c.211-.3753.4447-.8648.6083-1.2495a.076.076 0 01.0416-.1056c.6754-.4755 1.3142-.8148 1.9164-1.0187a.0766.0766 0 01.0416.1056C18.5963 10.4845 19.7606 10.969 20.9468 10.969c.0162.001.0324.0019.0486.0019a.077.077 0 01.0713-.0019.077.077 0 01.0785-.0371c.211-.3753.4447-.8648.6083-1.2495a.076.076 0 01.0416-.1056c.6754-.4755 1.3142-.8148 1.9164-1.0187a.0766.0766 0 01.0416.1056" fill="#FFFFFF"/>
    </svg>
    
    {/* ClickUp */}
    <svg className="homeexp_integration-icon" width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <path d="M12 2L2 7v10l10 5 10-5V7L12 2z" fill="#7B68EE"/>
      <path d="M2 7l10 5 10-5M2 17l10-5 10 5" stroke="#FFFFFF" strokeWidth="1.5"/>
    </svg>
    
    {/* Google Chat */}
    <svg className="homeexp_integration-icon" width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 17.93c-3.94-.49-7-3.85-7-7.93 0-.62.08-1.21.21-1.79L9 15v1c0 1.1.9 2 2 2v1.93zm6.9-2.54c-.26-.81-1-1.39-1.9-1.39h-1v-3c0-.55-.45-1-1-1H8v-2h2c.55 0 1-.45 1-1V7h2c1.1 0 2-.9 2-2v-.41c2.93 1.19 5 4.06 5 7.41 0 2.08-.8 3.97-2.1 5.39z" fill="#1F1F1F"/>
    </svg>
    
    {/* Google Drive */}
    <svg className="homeexp_integration-icon" width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <path d="M21.65 7.25L12.95 2.25L4.35 7.25C2.85 8.25 2 9.75 2 11.5V20.5C2 21.88 2.85 22.5 4.35 22.5H19.65C21.15 22.5 22 21.88 22 20.5V11.5C22 9.75 21.15 8.25 19.65 7.25H21.65Z" fill="#4285F4"/>
      <path d="M12.95 2.25L12.95 11.5" stroke="#FFFFFF" strokeWidth="1.5"/>
      <path d="M19.65 7.25L12.95 11.5L6.25 7.25" stroke="#FFFFFF" strokeWidth="1.5"/>
    </svg>
    
    {/* Slack */}
    <svg className="homeexp_integration-icon" width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <path d="M4.855 12.339C4.855 13.373 4.019 14.209 2.984 14.209C1.949 14.209 1.113 13.373 1.113 12.339C1.113 11.304 1.949 10.468 2.984 10.468H4.855V12.339ZM5.791 12.339C5.791 11.304 6.627 10.468 7.661 10.468C8.696 10.468 9.532 11.304 9.532 12.339V17.016C9.532 18.05 8.696 18.887 7.661 18.887C6.627 18.887 5.791 18.05 5.791 17.016V12.339Z" fill="#E01E5A"/>
      <path d="M7.662 4.828C6.627 4.828 5.791 3.992 5.791 2.957C5.791 1.922 6.627 1.086 7.662 1.086C8.696 1.086 9.532 1.922 9.532 2.957V4.828H7.662ZM7.662 5.777C8.696 5.777 9.532 6.613 9.532 7.648C9.532 8.683 8.696 9.519 7.662 9.519H2.971C1.936 9.519 1.1 8.683 1.1 7.648C1.1 6.613 1.936 5.777 2.971 5.777H7.662Z" fill="#36C5F0"/>
      <path d="M15.159 7.648C15.159 6.613 15.995 5.777 17.029 5.777C18.064 5.777 18.9 6.613 18.9 7.648C18.9 8.683 18.064 9.519 17.029 9.519H15.159V7.648ZM14.223 7.648C14.223 8.683 13.387 9.519 12.352 9.519C11.317 9.519 10.481 8.683 10.481 7.648V2.957C10.481 1.922 11.317 1.086 12.352 1.086C13.387 1.086 14.223 1.922 14.223 2.957V7.648Z" fill="#2EB67D"/>
      <path d="M12.352 15.145C13.387 15.145 14.223 15.981 14.223 17.016C14.223 18.05 13.387 18.887 12.352 18.887C11.317 18.887 10.481 18.05 10.481 17.016V15.145H12.352ZM12.352 14.21C11.317 14.21 10.481 13.374 10.481 12.339C10.481 11.304 11.317 10.468 12.352 10.468H17.044C18.078 10.468 18.914 11.304 18.914 12.339C18.914 13.374 18.078 14.21 17.044 14.21H12.352Z" fill="#ECB22E"/>
    </svg>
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
