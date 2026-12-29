'use client';

import { useEffect, useMemo, useState } from 'react';
import { Building2, Check, ChevronRight, Loader2 } from 'lucide-react';
import { useRouter } from 'next/navigation';
import { completeOnboarding, getMe, type OnboardingPayload } from '@/lib/authApi';
import CalligraphyPillar from './CalligraphyPillar';
import styles from './onboarding.module.css';

const INDUSTRIES = ['Technology', 'Financial services', 'Healthcare', 'Education', 'Retail', 'Professional services', 'Other'];
const COMPANY_SIZES = ['1–10', '11–50', '51–200', '201–1,000', '1,001–5,000', '5,000+'];
const POSITIONS = ['Founder / CEO', 'Executive / VP', 'Engineering / Tech Lead', 'Product Manager', 'Operations', 'Designer', 'Team Member', 'Other'];
const USE_CASES = [
  ['Internal knowledge assistant', 'Help teams find trusted answers faster.'],
  ['Customer support automation', 'Resolve customer questions with better context.'],
  ['Business process automation', 'Turn repeatable work into reliable workflows.'],
  ['AI agents and workflows', 'Build agents that move work forward across tools.'],
  ['Custom use case', 'Tell us what you want to make possible with Sank.'],
];

const slugify = (value: string) => value.toLowerCase().trim().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 120);

export default function OnboardingFlow() {
  const router = useRouter();
  const [step, setStep] = useState<1 | 2>(1);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [transitioning, setTransitioning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<OnboardingPayload>({ workspace_name: '', company_name: '', industry: '', company_size: '', workspace_slug: '', primary_use_case: '', position: '' });

  useEffect(() => {
    getMe().then((user) => {
      if (user.onboarding_complete) router.replace('/dashboard');
      else if (user.workspace_id) router.replace('/member-setup');
      setLoading(false);
    }).catch(() => router.replace('/auth?mode=signin'));
  }, [router]);

  const update = (field: keyof OnboardingPayload, value: string) => setData((current) => ({ ...current, [field]: value }));
  const workspaceValid = data.workspace_name.trim() && data.company_name.trim() && data.industry && data.company_size && data.position;
  const canFinish = workspaceValid && data.primary_use_case;
  const progressLabel = useMemo(() => (step === 1 ? 'Workspace details' : 'Your focus'), [step]);

  const next = () => {
    if (!workspaceValid) return setError('Complete each workspace detail to continue.');
    setError(null);
    setStep(2);
  };

  const finish = async () => {
    if (!canFinish) return setError('Choose a primary use case to continue.');
    setSaving(true);
    setError(null);
    try {
      const baseSlug = slugify(data.workspace_name);
      const workspaceSlug = baseSlug.length >= 3 ? baseSlug : `${baseSlug || 'workspace'}-ws`.slice(0, 120);
      await completeOnboarding({
        ...data,
        workspace_name: data.workspace_name.trim(),
        company_name: data.company_name.trim(),
        workspace_slug: workspaceSlug,
        position: data.position?.trim() || undefined,
      });
      setTransitioning(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not create your workspace.');
    } finally {
      setSaving(false);
    }
  };

  useEffect(() => {
    if (!transitioning) return;
    const timer = window.setTimeout(() => {
      router.replace('/workspace-setup');
    }, 1500);
    return () => window.clearTimeout(timer);
  }, [transitioning, router]);

  if (transitioning) {
    return (
      <main className={styles.splash} aria-busy="true" aria-live="polite">
        <img src="/logo.png" alt="Sank" className={styles.splashLogo} />
        <p className={styles.splashText}>Preparing your workspace…</p>
      </main>
    );
  }

  if (loading) return <main className={styles.loading}><Loader2 className={styles.spin} size={22} /> Loading your setup…</main>;
  return <main className={styles.page}>
    <CalligraphyPillar side="left" className={`${styles.pillar} ${styles.pillarLeft}`} />
    <CalligraphyPillar side="right" className={`${styles.pillar} ${styles.pillarRight}`} />
    <section className={styles.card} aria-labelledby="onboarding-title">
      <div className={styles.brand}><img src="/logo.png" alt="Sank logo" className={styles.brandLogo} /><span className={styles.brandText}>Sank</span></div>
      <div className={styles.progress}><span className={styles.progressActive}>0{step}</span><span>/ 02</span><span className={styles.progressLabel}>{progressLabel}</span></div>
      {step === 1 ? <>
        <div className={styles.icon}><Building2 size={22} /></div>
        <h1 id="onboarding-title">Create your workspace</h1>
        <p className={styles.lede}>Welcome to Sank. Set up the organization where your team&apos;s AI knowledge and workflows will live.</p>
        <div className={styles.formGrid}>
          <label>Workspace name<input autoFocus value={data.workspace_name} onChange={(e) => update('workspace_name', e.target.value)} /></label>
          <label>Company name<input value={data.company_name} onChange={(e) => update('company_name', e.target.value)} /></label>
          <label>Industry<select value={data.industry} onChange={(e) => update('industry', e.target.value)}><option value="">Select an industry</option>{INDUSTRIES.map((item) => <option key={item}>{item}</option>)}</select></label>
          <label>Company size<select value={data.company_size} onChange={(e) => update('company_size', e.target.value)}><option value="">Select company size</option>{COMPANY_SIZES.map((item) => <option key={item}>{item} people</option>)}</select></label>
          <label className={styles.full}>Your position<select value={data.position || ''} onChange={(e) => update('position', e.target.value)}><option value="">Select your position</option>{POSITIONS.map((item) => <option key={item}>{item}</option>)}</select></label>
        </div>
        {error && <p className={styles.error}>{error}</p>}
        <button className={styles.primary} type="button" onClick={next}>Continue <ChevronRight size={17} /></button>
      </> : <>
        <h1 id="onboarding-title">Choose your primary use case</h1>
        <p className={styles.lede}>Understand what your organization wants to achieve with Sank.</p>
        <div className={styles.choices}>{USE_CASES.map(([title, description]) => <button type="button" key={title} className={`${styles.choice}${data.primary_use_case === title ? ` ${styles.choiceSelected}` : ''}`} onClick={() => update('primary_use_case', title)}><span><strong>{title}</strong><small>{description}</small></span>{data.primary_use_case === title && <Check size={18} />}</button>)}</div>
        {error && <p className={styles.error}>{error}</p>}
        <div className={styles.actions}><button className={styles.back} type="button" onClick={() => { setError(null); setStep(1); }}>Back</button><button className={styles.primary} type="button" onClick={finish} disabled={saving}>{saving ? <><Loader2 className={styles.spin} size={17} /> Creating…</> : <>Create workspace <ChevronRight size={17} /></>}</button></div>
      </>}
    </section>
  </main>;
}
