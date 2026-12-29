'use client';

import { useEffect, useState } from 'react';
import { Camera, ChevronRight, Loader2, ShieldCheck, UserCheck } from 'lucide-react';
import { useRouter } from 'next/navigation';
import {
  completeMemberProfile,
  getMe,
  getWorkspace,
  startMemberSetup,
  type AuthUser,
  type WorkspaceSummary,
} from '@/lib/authApi';
import styles from './workspace.module.css';

export default function MemberSetup() {
  const router = useRouter();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [workspace, setWorkspace] = useState<WorkspaceSummary | null>(null);
  const [name, setName] = useState('');
  const [secondaryEmail, setSecondaryEmail] = useState('');
  const [profilePhoto, setProfilePhoto] = useState<string>('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [transitioning, setTransitioning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([getMe(), getWorkspace()])
      .then(([me, ws]) => {
        if (me.onboarding_complete) {
          router.replace('/dashboard');
          return;
        }
        startMemberSetup().catch(() => {});
        setUser(me);
        setWorkspace(ws);
        const fullName = [me.first_name, me.last_name].filter(Boolean).join(' ').trim();
        setName(fullName);
        setSecondaryEmail(me.secondary_email || '');
        setProfilePhoto(me.profile_photo || '');
      })
      .catch(() => router.replace('/auth?mode=signin'))
      .finally(() => setLoading(false));
  }, [router]);

  const handlePhotoChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 1_000_000) {
      setError('Please choose a profile photo smaller than 1 MB.');
      return;
    }
    setError(null);
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        setProfilePhoto(reader.result);
      }
    };
    reader.readAsDataURL(file);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) {
      setError('Please enter your name.');
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await completeMemberProfile({
        name: name.trim(),
        secondary_email: secondaryEmail.trim() || undefined,
        profile_photo: profilePhoto || undefined,
      });
      setTransitioning(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save your profile.');
    } finally {
      setSaving(false);
    }
  };

  useEffect(() => {
    if (!transitioning) return;
    const timer = window.setTimeout(() => {
      router.replace('/member-setup/integrations');
    }, 1400);
    return () => window.clearTimeout(timer);
  }, [transitioning, router]);

  if (transitioning) {
    return (
      <main className={styles.splash} aria-busy="true" aria-live="polite">
        <img src="/logo.png" alt="Sank" className={styles.splashLogo} />
        <p className={styles.splashText}>Setting up your profile…</p>
      </main>
    );
  }

  if (loading) {
    return (
      <main className={styles.loading}>
        <Loader2 size={22} className={styles.spin} /> Loading your workspace…
      </main>
    );
  }

  return (
    <main className={styles.page}>
      <section className={styles.centeredShell}>
        <div className={styles.centeredHeader}>
          <h1>Welcome to {workspace?.name || 'your workspace'}</h1>
          <p className={styles.lede}>
            Review your workspace admin details and complete your profile to get started.
          </p>
        </div>

        <section className={styles.adminCard}>
          <div className={styles.panelTitle}>
            <ShieldCheck size={18} />
            <div>
              <h2>Workspace Admin Details</h2>
              <p>You were invited to join this organization on Sank.</p>
            </div>
          </div>
          <div className={styles.adminGrid}>
            <div>
              <span className={styles.adminLabel}>Workspace</span>
              <strong>{workspace?.name || '—'}</strong>
            </div>
            <div>
              <span className={styles.adminLabel}>Company</span>
              <strong>{workspace?.company_name || '—'}</strong>
            </div>
            <div>
              <span className={styles.adminLabel}>Admin</span>
              <strong>
                {workspace?.admin_name || '—'}
                {workspace?.admin_username ? ` (@${workspace.admin_username})` : ''}
              </strong>
            </div>
            <div>
              <span className={styles.adminLabel}>Admin Email</span>
              <strong>{workspace?.admin_email || '—'}</strong>
            </div>
          </div>
        </section>

        <form className={styles.panel} onSubmit={handleSubmit} style={{ marginTop: 16 }}>
          <div className={styles.panelTitle}>
            <UserCheck size={18} />
            <div>
              <h2>Your Information</h2>
              <p>Add your details so your team can recognize you.</p>
            </div>
          </div>

          <div className={styles.profilePhotoRow}>
            <div className={styles.avatarPreview}>
              {profilePhoto ? (
                <img src={profilePhoto} alt="Profile preview" />
              ) : (
                <Camera size={22} color="#71717a" />
              )}
            </div>
            <label className={styles.uploadLabel}>
              Profile photo
              <input type="file" accept="image/*" onChange={handlePhotoChange} />
            </label>
          </div>

          <div className={styles.profileFields}>
            <label>
              Name
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </label>
            <label>
              Email
              <input type="email" value={user?.email || ''} readOnly className={styles.readOnlyInput} />
            </label>
            <label>
              Secondary email
              <input
                type="email"
                value={secondaryEmail}
                onChange={(e) => setSecondaryEmail(e.target.value)}
                placeholder="optional@domain.com"
              />
            </label>
          </div>

          {error && <p className={styles.error}>{error}</p>}

          <div className={styles.sendRow}>
            <button type="submit" className={styles.sendBtn} disabled={saving}>
              {saving ? <Loader2 size={15} className={styles.spin} /> : null}
              Continue to Sank <ChevronRight size={16} />
            </button>
          </div>
        </form>
      </section>
    </main>
  );
}
