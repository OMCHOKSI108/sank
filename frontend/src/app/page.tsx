"use client";

import { useEffect, useState } from "react";

import { FeatureCard } from "@/components/FeatureCard";
import { IntegrationLogo } from "@/components/IntegrationLogo";
import { ProductPreview } from "@/components/ProductPreview";
import { SankNavbar } from "@/components/SankNavbar";
import { checkHealth } from "@/lib/api";
import { navigation } from "@/lib/navigation";

const integrations = [
  ["Google Drive", "/integrations/google-drive.svg"],
  ["Slack", "/integrations/slack.svg"],
  ["Jira", "/integrations/jira.svg"],
  ["Confluence", "/integrations/confluence.svg"],
] as const;

export default function Home() {
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);

  useEffect(() => {
    checkHealth().then(setBackendOnline);
  }, []);

  return (
    <div id="top" className="min-h-screen overflow-hidden bg-white text-[var(--ink)]">
      <SankNavbar />

      <section className="bg-white py-20 px-5 sm:px-8 lg:px-12">
        <div className="mx-auto max-w-[1440px] text-center">
          <p className="text-sm font-medium tracking-[0.16em] text-[#6b7280] uppercase">Enterprise AI that understands your company</p>
          <h1 className="mt-6 text-4xl sm:text-5xl lg:text-6xl font-semibold text-[#111827] leading-tight tracking-[-0.02em]">
            Complete context that makes AI<br />
            work at enterprise scale.
          </h1>
          <div className="mt-10 flex items-center justify-center gap-4">
            <a href="#demo" className="inline-flex items-center gap-2 rounded-full bg-[#4145e8] px-6 py-3 text-white font-semibold text-sm hover:bg-[#373bc4] transition-colors">
              Get a demo
            </a>
            <a href="#demo" className="flex items-center gap-2 text-[#111827] font-medium text-sm hover:text-[#4145e8] transition-colors">
              <div className="flex h-6 w-6 items-center justify-center rounded-full bg-[#4145e8]">
                <svg className="h-3 w-3 text-white" fill="currentColor" viewBox="0 0 20 20">
                  <path d="M6.3 2.841A1.5 1.5 0 004 4.11V15.89a1.5 1.5 0 002.3 1.269l9.344-5.89a1.5 1.5 0 000-2.538L6.3 2.84z" />
                </svg>
              </div>
              See how it works
            </a>
          </div>
        </div>
      </section>

      <main>
        <section className="relative bg-white">
          <div className="mx-auto grid min-h-[650px] max-w-[1440px] items-center gap-14 px-5 py-20 sm:px-8 lg:grid-cols-[1fr_0.78fr] lg:px-12 lg:py-24">
            <div className="animate-fade-up max-w-3xl">
              <div className="mb-8 inline-flex items-center gap-2 rounded-full border border-[var(--line)] bg-white px-4 py-2 font-mono text-[11px] tracking-[0.05em] text-[var(--muted)]">
                <span className="h-2 w-2 rounded-full bg-[var(--lime)]" />
                The enterprise context layer
              </div>
              <h2 className="display-heading max-w-4xl text-6xl sm:text-7xl lg:text-[6.5rem]">Agentic knowledge fabric for enterprise</h2>
              <p className="mt-8 max-w-xl text-lg leading-8 text-[var(--muted)] sm:text-xl">Sank connects every team to the knowledge, context, and authorized actions they need to move work forward.</p>
              <div className="mt-10 flex flex-wrap items-center gap-4">
                <a href="#demo" className="button-primary px-6 py-3.5 text-sm">Get a demo</a>
                <a href="#product" className="button-secondary px-6 py-3.5 text-sm">Explore Sank</a>
              </div>
              <div className="mt-10 flex items-center gap-3 text-sm text-[var(--muted)]">
                <span className={`h-2 w-2 rounded-full ${backendOnline ? "bg-emerald-500" : "bg-[var(--muted)]"}`} />
                {backendOnline === null ? "Connecting to Sank" : backendOnline ? "Sank backend online" : "Built for secure enterprise work"}
              </div>
            </div>

            <div className="animate-fade-up animation-delay-150 relative mx-auto w-full max-w-[460px] lg:mt-16">
              <div className="relative overflow-hidden rounded-[1.75rem] border border-[#282936] bg-[#14151b] p-5 shadow-[0_24px_70px_rgba(35,36,50,0.18)] sm:p-7">
                <div className="flex items-center justify-between border-b border-white/10 pb-5">
                  <span className="font-mono text-[10px] tracking-[0.12em] text-white/50">Sank workspace</span>
                  <span className="flex items-center gap-2 font-mono text-[10px] text-[#d8fd49]"><i className="h-1.5 w-1.5 rounded-full bg-[#d8fd49]" /> Live context</span>
                </div>
                <div className="py-8">
                  <p className="font-mono text-[10px] tracking-[0.12em] text-white/40">Ask across your enterprise</p>
                  <p className="mt-5 text-2xl leading-snug text-white">What did we confirm about the Fixobese launch?</p>
                  <div className="mt-7 space-y-3">
                    {integrations.slice(0, 3).map(([name, src]) => <div key={name} className="flex items-center justify-between rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3 text-sm text-white/70"><span className="flex items-center gap-3"><img src={src} alt="" className="h-4 w-4" />{name}</span><span className="text-[#d8fd49]">✓</span></div>)}
                  </div>
                </div>
                <div className="border-t border-white/10 pt-5 font-mono text-[10px] tracking-[0.1em] text-white/40">Permission-aware · cited · ready to act</div>
              </div>
              <div className="testimonial-bubble absolute -bottom-12 -left-5 hidden max-w-[235px] rounded-2xl border border-[var(--line)] bg-white p-4 shadow-xl sm:block">
                <p className="text-sm leading-5">“Sank makes the right context available exactly when teams need it.”</p>
                <p className="mt-3 font-mono text-[10px] text-[var(--muted)]">— Enterprise operations lead</p>
              </div>
            </div>
          </div>
        </section>

        <section id="customers" className="border-y border-[var(--line)] bg-[#fafaf8]">
          <div className="mx-auto flex max-w-[1440px] flex-col gap-6 px-5 py-10 sm:px-8 lg:flex-row lg:items-center lg:gap-12 lg:px-12">
            <p className="shrink-0 font-mono text-[11px] tracking-[0.08em] text-[var(--muted)]">Trusted by teams building with</p>
            <div className="flex flex-wrap gap-3">{integrations.map(([name, src]) => <IntegrationLogo key={name} name={name} src={src} />)}</div>
          </div>
        </section>

        <section className="border-b border-[var(--line)] bg-white">
          <div className="mx-auto grid max-w-[1440px] gap-px bg-[var(--line)] sm:grid-cols-3">
            {[["90%", "faster knowledge retrieval"], ["3×", "less duplicate work"], ["50+", "enterprise integrations"]].map(([value, label]) => <div key={label} className="bg-white px-5 py-12 sm:px-10"><p className="display-heading text-5xl">{value}</p><p className="mt-3 text-sm text-[var(--muted)]">{label}</p></div>)}
          </div>
        </section>

        <section id="product" className="bg-white">
          <div className="mx-auto max-w-[1440px] px-5 py-24 sm:px-8 lg:px-12">
            <div className="mb-14 grid gap-8 lg:grid-cols-[0.75fr_1.25fr] lg:items-end">
              <p className="eyebrow">One fabric. Every answer.</p>
              <h2 className="section-heading max-w-3xl">The intelligence layer that makes enterprise AI useful.</h2>
            </div>
            <div className="grid gap-px overflow-hidden rounded-3xl border border-[var(--line)] bg-[var(--line)] md:grid-cols-2 lg:grid-cols-4">
              <FeatureCard eyebrow="Source of truth" title="Single source of truth" description="Search across authorized company knowledge with answers grounded in context your teams already trust." accent="bg-[#343ced]" />
              <FeatureCard eyebrow="Decisions" title="Auto decision capture" description="Turn important conversations into structured decisions that stay discoverable and connected to the work." accent="bg-[#d8fd49]" />
              <FeatureCard eyebrow="Clarity" title="Conflict alerts" description="Surface contradictory dates, plans, and commitments before they become expensive surprises." accent="bg-[#ff8a65]" />
              <FeatureCard eyebrow="Governance" title="PII masking + RBAC" description="Keep sensitive context protected with permission-aware retrieval and clear access boundaries." accent="bg-[#b7a1ff]" />
            </div>
          </div>
        </section>

        <section className="bg-[#fafaf8] px-5 py-12 sm:px-8 lg:px-12">
          <div className="mx-auto max-w-[1280px]"><div className="mb-8 flex items-end justify-between"><div><p className="eyebrow">Sank in action</p><h2 className="mt-3 text-3xl font-semibold tracking-[-0.04em]">Your enterprise, with the thread intact.</h2></div><span className="hidden font-mono text-[10px] tracking-[0.12em] text-[var(--muted)] sm:block">PRODUCT PREVIEW</span></div><ProductPreview /></div>
        </section>

        <section className="bg-[#d8fd49] px-5 py-24 sm:px-8 lg:px-12">
          <div className="mx-auto grid max-w-[1440px] gap-12 lg:grid-cols-[1fr_0.8fr] lg:items-center">
            <p className="display-heading max-w-3xl text-5xl sm:text-6xl">Every team gets more done with context.</p>
            <div><p className="max-w-lg text-lg leading-8 text-[#232432]">Sank brings together your sources, identities, and permissions so employees can ask, discover, and execute without losing the thread.</p><a href="#demo" className="mt-8 inline-flex text-sm font-semibold transition hover:underline">See Sank in action</a></div>
          </div>
        </section>

        <section className="border-t border-[var(--line)] bg-white px-5 py-24 sm:px-8 lg:px-12">
          <div className="mx-auto max-w-4xl text-center"><p className="eyebrow">A clearer way to work</p><blockquote className="display-heading mt-6 text-4xl sm:text-5xl">“Sank cut our onboarding time from two weeks to two days.”</blockquote><p className="mt-6 text-sm text-[var(--muted)]">— Maya Shah, VP of Operations</p></div>
        </section>

        <section id="demo" className="bg-[#232432] px-5 py-20 text-white sm:px-8 lg:px-12">
          <div className="mx-auto flex max-w-[1440px] flex-col gap-8 lg:flex-row lg:items-center lg:justify-between"><div><p className="eyebrow text-[#d8fd49]">Build with context</p><h2 className="section-heading mt-4 max-w-2xl text-white">Ready to unify your enterprise knowledge?</h2></div><div className="flex flex-wrap gap-3"><a href="mailto:hello@sank.ai" className="button-primary bg-[#d8fd49] px-6 py-3.5 text-sm text-[#232432] hover:bg-white">Get a demo</a><a href="mailto:sales@sank.ai" className="button-secondary border-white/25 px-6 py-3.5 text-sm text-white hover:border-white">Talk to sales</a></div></div>
        </section>
      </main>

      <footer id="company" className="bg-[#171820] text-white">
        <div className="mx-auto max-w-[1440px] px-5 py-14 sm:px-8 lg:px-12"><div className="flex flex-col gap-10 border-b border-white/10 pb-12 lg:flex-row lg:items-start lg:justify-between"><div><p className="text-xl font-semibold tracking-[-0.04em]">sank</p><p className="mt-3 max-w-xs text-sm leading-6 text-white/50">Agentic knowledge fabric for enterprise.</p></div><div className="grid grid-cols-2 gap-x-16 gap-y-4 text-sm text-white/60 sm:grid-cols-4">{navigation.map((item) => <a key={item} href={`#${item.toLowerCase()}`} className="transition hover:text-white">{item}</a>)}</div></div><div className="flex flex-col gap-3 pt-6 font-mono text-[10px] tracking-[0.12em] text-white/35 sm:flex-row sm:justify-between"><span>© 2026 sank</span><span>Knowledge, governed.</span></div></div>
      </footer>
    </div>
  );
}
