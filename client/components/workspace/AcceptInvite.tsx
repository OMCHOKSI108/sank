'use client';

import { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, Loader2 } from 'lucide-react';
import { useRouter, useSearchParams } from 'next/navigation';
import { API_BASE } from '@/lib/authApi';
import styles from './workspace.module.css';

export default function AcceptInvite() {
  const router = useRouter();
  const params = useSearchParams();
  const token = params.get('token') || '';
  const [invite, setInvite] = useState<{ workspace_name: string; company_name: string; invited_email: string } | null>(null);
  const [data, setData] = useState({ first_name: '', last_name: '', password: '' });
  const [state, setState] = useState<'loading' | 'ready' | 'done' | 'error'>('loading');
  const [error, setError] = useState('');

  useEffect(() => { fetch(`${API_BASE}/api/v1/workspaces/invitations/${encodeURIComponent(token)}`).then(async (response) => { const body = await response.json(); if (!response.ok) throw new Error(body.detail || 'This invitation is invalid or expired.'); setInvite(body); setState('ready'); }).catch((err) => { setError(err instanceof Error ? err.message : 'This invitation is invalid or expired.'); setState('error'); }); }, [token]);

  const accept = async (event: React.FormEvent) => {
    event.preventDefault(); setError('');
    const response = await fetch(`${API_BASE}/api/v1/workspaces/invitations/${encodeURIComponent(token)}/accept`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
    const body = await response.json().catch(() => null);
    if (!response.ok) return setError(body?.detail || 'Could not accept this invitation.');
    setState('done');
  };

  if (state === 'loading') return <main className={styles.loading}><Loader2 size={22} className={styles.spin} /> Checking invitation…</main>;
  if (state === 'error') return <main className={styles.loading}><AlertCircle size={24} /><p>{error}</p></main>;
  if (state === 'done') return <main className={styles.loading}><CheckCircle2 size={28} color="#15803d" /><p>Your account is ready. <button className={styles.linkButton} type="button" onClick={() => router.replace('/auth?mode=signin')}>Sign in to Sank</button></p></main>;
  return <main className={styles.page}><form className={styles.inviteCard} onSubmit={accept}><p className={styles.eyebrow}>Sank workspace invitation</p><h1>Join {invite?.workspace_name}</h1><p className={styles.lede}>You&apos;ve been invited to {invite?.company_name}. Create your login to join the workspace.</p><div className={styles.formGrid}><label>First name<input autoFocus value={data.first_name} onChange={(e) => setData({ ...data, first_name: e.target.value })} required /></label><label>Last name<input value={data.last_name} onChange={(e) => setData({ ...data, last_name: e.target.value })} required /></label><label className={styles.full}>Email<input value={invite?.invited_email || ''} readOnly /></label><label className={styles.full}>Create password<input type="password" minLength={12} value={data.password} onChange={(e) => setData({ ...data, password: e.target.value })} required /></label></div>{error && <p className={styles.error}>{error}</p>}<button className={styles.continue} type="submit">Create account</button></form></main>;
}
