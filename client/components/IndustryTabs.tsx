'use client';

import { INDUSTRY_TABS } from '@/data/siteData';
import { useIndustryTabs } from '@/hooks/useIndustryTabs';

export default function IndustryTabs() {
  const rootRef = useIndustryTabs();

  return (
    <section id="industries" ref={rootRef} data-it="tabs" data-it-duration="9000" className="section_industry-tabs">
      <div data-it-flag="autoplay" className="industry-tabs_autoplay-flag" />
      <div className="padding-section-xslarge">
        <div className="page-padding">
          <div className="container-large">
            <div className="padding-section ph-small">
              <div className="industry-tabs_component">
                <div className="industry-tabs_header">
                  <h2 className="heading-md">Enterprise AI that speaks your industry&apos;s language.</h2>
                </div>
                <div role="tablist" aria-label="Industries" className="industry-tabs_menu">
                  {INDUSTRY_TABS.map((tab, idx) => (
                    <div
                      key={tab.index}
                      role="tab"
                      data-it-index={tab.index}
                      tabIndex={idx === 0 ? 0 : -1}
                      aria-selected={idx === 0 ? 'true' : 'false'}
                      className={`industry-tabs_tab${idx === 0 ? ' is-active' : ''}`}
                    >
                      <div className="industry-tabs_tab-text">{tab.name}</div>
                      <div className="industry-tabs_tab-line">
                        <div className="industry-tabs_tab-fill" />
                      </div>
                    </div>
                  ))}
                </div>

                <div className="industry-tabs_content">
                  {INDUSTRY_TABS.map((tab, idx) => (
                    <div
                      key={tab.index}
                      role="tabpanel"
                      data-it-index={tab.index}
                      className={`industry-tabs_pane${idx === 0 ? ' is-active' : ''}`}
                    >
                      <div data-ip="panel" className="industry-panel_component">
                        <div className="industry-panel_layout">
                          <div className="industry-panel_content">
                            <div className="industry-panel_card">
                              <h3 className="heading-sm">{tab.heading}</h3>
                              <div className="industry-panel_feature-list">
                                {tab.features.map((feat) => (
                                  <div key={feat.text} className="industry-panel_feature">
                                    <img
                                      src={feat.icon}
                                      loading="lazy"
                                      alt=""
                                      className="industry-panel_feature-icon"
                                    />
                                    <p className="industry-panel_feature-text">{feat.text}</p>
                                  </div>
                                ))}
                              </div>
                            </div>
                            <div className="industry-panel_quote">
                              <p className="industry-panel_quote-text">{tab.quote}</p>
                              <div className="industry-panel_quote-author">
                                <div className="industry-panel_quote-name">{tab.author}</div>
                                <div className="industry-panel_quote-role">{tab.role}</div>
                              </div>
                              <div className="industry-panel_quote-logo-wrapper">
                                <img
                                  src={tab.logo}
                                  loading="lazy"
                                  alt={tab.logoAlt}
                                  className="industry-panel_quote-logo"
                                />
                              </div>
                            </div>
                          </div>

                          <div data-ip-el="visual" className="industry-panel_visual">
                            <img
                              src={tab.visualBg}
                              loading="lazy"
                              alt=""
                              className="industry-panel_visual-image"
                            />
                            <div data-ip-el="prompt" className="industry-panel_prompt">
                              <img
                                src={tab.promptImg}
                                loading="lazy"
                                alt={tab.promptAlt}
                                className="industry-panel_prompt-image"
                              />
                            </div>
                            <div data-ip-el="answer" className="industry-panel_answer">
                              <div data-ip-el="typing" aria-hidden="true" className="industry-panel_typing">
                                <div className="industry-panel_typing-dot" />
                                <div className="industry-panel_typing-dot" />
                                <div className="industry-panel_typing-dot" />
                              </div>
                              <img
                                src={tab.answerImg}
                                loading="lazy"
                                alt={tab.answerAlt}
                                className="industry-panel_answer-image"
                              />
                            </div>
                            <img
                              src={tab.mobileImg}
                              loading="lazy"
                              alt={tab.mobileAlt}
                              className="industry-panel_visual-mobile"
                            />
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
