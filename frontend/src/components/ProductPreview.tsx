import { IntegrationLogo } from "@/components/IntegrationLogo";

export function ProductPreview() {
  return (
    <div className="overflow-hidden rounded-[1.75rem] border border-[var(--line)] bg-[#f7f7f4] shadow-[0_24px_80px_rgba(35,36,50,0.12)]">
      <div className="flex items-center justify-between border-b border-[var(--line)] bg-white px-5 py-4">
        <div className="flex items-center gap-2"><span className="h-2 w-2 rounded-full bg-[#d8fd49]" /><span className="font-mono text-[10px] uppercase tracking-[0.16em] text-[var(--muted)]">Sank workspace</span></div>
        <span className="text-xs text-[var(--muted)]">Today, 9:42 AM</span>
      </div>
      <div className="grid gap-px bg-[var(--line)] md:grid-cols-[1.15fr_0.85fr]">
        <div className="bg-[#14151b] p-6 text-white sm:p-9">
          <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-white/45">Ask your enterprise</p>
          <p className="mt-5 max-w-xl text-2xl leading-snug sm:text-3xl">What did we confirm about the Fixobese launch?</p>
          <div className="mt-8 rounded-2xl border border-white/10 bg-white/[0.04] p-5">
            <p className="text-sm leading-7 text-white/75">The client approved the implementation approach and the revised delivery scope. The next review covers pending deliverables.</p>
            <p className="mt-5 font-mono text-[10px] uppercase tracking-[0.14em] text-[#d8fd49]">3 authorized sources · cited answer</p>
          </div>
        </div>
        <div className="space-y-6 bg-white p-6 sm:p-9">
          <div><p className="eyebrow">Decision history</p><p className="mt-3 text-sm leading-6 text-[var(--ink)]">Implementation scope confirmed by Product and Engineering.</p></div>
          <div><p className="eyebrow">Conflict alerts</p><div className="mt-3 rounded-xl bg-[#fff4ee] px-4 py-3 text-sm text-[#9c4b29]">1 conflicting delivery date needs review.</div></div>
          <div><p className="eyebrow">Connected sources</p><div className="mt-3 flex flex-wrap gap-2"><IntegrationLogo name="Drive" src="/integrations/google-drive.svg" /><IntegrationLogo name="Slack" src="/integrations/slack.svg" /><IntegrationLogo name="Jira" src="/integrations/jira.svg" /></div></div>
        </div>
      </div>
    </div>
  );
}
