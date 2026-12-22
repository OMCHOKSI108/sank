'use client';

import { useState } from 'react';
import Link from 'next/link';
import { CUSTOMER_ACCORDION_ITEMS } from '@/data/siteData';
import { ArrowCircleBlueIcon } from './SharedIcons';

export default function CustomersAccordion() {
  const [openIndex, setOpenIndex] = useState<number | null>(0);

  const toggleItem = (idx: number) => {
    setOpenIndex((prev) => (prev === idx ? null : idx));
  };

  return (
    <section id="customers" className="section_homeexp_customers">
      <div className="page-padding">
        <div className="container-large is-bordered-inline">
          <div className="container-xmedium">
            <div className="padding-section-xslarge">
              <div className="homeexp_customers-wrapper">
                <div className="homeexp_customers-eyebrowplusheader-wrap">
                  <div className="homeexp_customers-eyebrowwrap">
                    <p className="homeexp-customer_eyebrow">One platform. Every team.</p>
                    <div className="homeexp_customers-divider" />
                  </div>
                  <div className="homeexp_customers-topcontainer">
                    <h2 className="homeexp_howgleansolves-heading">Transforming every department with Enterprise AI.</h2>
                    <div className="homeexp_customers-top-subheading">
                      From engineering to sales to support to HR — Sank helps every department move faster with
                      trusted AI.
                    </div>
                    <div className="homeexp_customers-btn-wrapper">
                      <Link
                        data-event="home_all_customers_click"
                        href="/resources/customer-stories"
                        className="button-24 is-black w-button"
                      >
                        See customer stories
                      </Link>
                    </div>
                  </div>
                </div>

                <div className="w-layout-grid homeexp_whyitmatters-grid is-flex">
                  <div className="homeexp_customer-accordion_component">
                    {CUSTOMER_ACCORDION_ITEMS.map((item, idx) => {
                      const isOpen = openIndex === idx;
                      const isLast = idx === CUSTOMER_ACCORDION_ITEMS.length - 1;
                      const headerId = `accordion-header-${idx + 1}`;
                      const contentId = `accordion-content-${idx + 1}`;

                      return (
                        <div
                          key={item.id}
                          className={`homeexp_customer_accordion_item${isOpen ? ' is-open' : ''}`}
                        >
                          <div
                            id={headerId}
                            tabIndex={0}
                            role="button"
                            aria-controls={contentId}
                            aria-expanded={isOpen}
                            className={`homeexp_customer-accordion-header${isLast ? ' is-last' : ''}`}
                            onClick={() => toggleItem(idx)}
                            onKeyDown={(e) => {
                              if (e.key === 'Enter' || e.key === ' ') {
                                e.preventDefault();
                                toggleItem(idx);
                              }
                            }}
                          >
                            <svg
                              xmlns="http://www.w3.org/2000/svg"
                              width="100%"
                              viewBox="0 0 32 32"
                              fill="none"
                              className="customers-accordion-icon hide-tablet"
                              aria-hidden="true"
                            >
                              <rect
                                x="0.5"
                                y="0.5"
                                width="31"
                                height="31"
                                rx="15.5"
                                stroke="black"
                                strokeOpacity="0.3"
                              />
                              <path
                                d="M16 11V21M11 16H21"
                                stroke="currentColor"
                                strokeWidth="1.6"
                                strokeLinecap="round"
                              />
                            </svg>

                            <div className="homeexp_accordion-headerpluslogo-wrap">
                              <img src={item.logo} loading="lazy" alt="" className={item.logoClass} />
                              <div className="homeexp_customer_accordion-heading">{item.headline}</div>
                            </div>

                            <svg
                              xmlns="http://www.w3.org/2000/svg"
                              width="100%"
                              viewBox="0 0 24 24"
                              fill="none"
                              className="customers-accordion-icon is-mobile"
                              aria-hidden="true"
                            >
                              <circle
                                cx="12"
                                cy="12"
                                r="11.75"
                                transform="matrix(-4.37114e-08 1 1 4.37114e-08 1.04907e-06 0)"
                                stroke="currentColor"
                                strokeWidth="0.5"
                              />
                              <path
                                d="M7.5 12.3945L12 16.3945L16.5 12.3945"
                                stroke="currentColor"
                                strokeWidth="0.5"
                                strokeMiterlimit="10"
                              />
                              <path
                                d="M12 7.39453L12 16.6045"
                                stroke="currentColor"
                                strokeWidth="0.5"
                                strokeMiterlimit="10"
                              />
                            </svg>
                          </div>

                          <div id={contentId} aria-labelledby={headerId} className="homeexp_accordion_content">
                            <div className="homeexp_accordion_body">
                              <div className="homeexp_customers-accordion-content">
                                <div className="homeexp_accordion-details-left">
                                  <div className="homeexp_accordion-metrics">
                                    {item.metrics.map((metric) => (
                                      <h3
                                        key={metric.label}
                                        className={`homeexp_accordion-stats-heading${metric.isLast ? ' is-last' : ''}`}
                                      >
                                        {metric.value}{' '}
                                        <span className="homeexp_accordion-stats-heading is-muted">
                                          {metric.label}
                                        </span>
                                      </h3>
                                    ))}
                                  </div>
                                  <div className="max-width-420">
                                    <p className="homeexp_accordion_paragraph">{item.description}</p>
                                  </div>
                                  <Link
                                    data-event={item.event}
                                    href={item.href}
                                    className="homeexp_customers-accordion-link w-inline-block"
                                  >
                                    <div className="icon-1x1-xsmall w-embed">
                                      <ArrowCircleBlueIcon idPrefix={`cust-${item.id}`} />
                                    </div>
                                    <div className="homeexp_hero-btn-text is-blue">See customer story</div>
                                  </Link>
                                </div>
                                <div className="homeexp_accordion-details-right">
                                  <img src={item.thumb} loading="lazy" alt="" />
                                </div>
                              </div>
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
