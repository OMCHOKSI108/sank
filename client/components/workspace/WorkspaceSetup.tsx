'use client';

import { useCallback, useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, ChevronRight, Loader2, Plus, Send, Trash2, UserPlus } from 'lucide-react';
import { useRouter } from 'next/navigation';
import {
  getWorkspace, inviteTeamMembersBatch, listWorkspaceMembers, revokeWorkspaceMemberInvitation,
  SESSION_CHANGE_EVENT, type WorkspaceMemberSummary, type WorkspaceMemberSummaryCounts, type WorkspaceSummary,
} from '@/lib/authApi';
import AdminOnlyNotice from './AdminOnlyNotice';
import MemberTrackingPanel from './MemberTrackingPanel';
import SyncRingLoader from './SyncRingLoader';
import styles from './workspace.module.css';

interface PendingDraft {
  email: string;
  selected: boolean;
}

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function WorkspaceSetup() {
  const router = useRouter();
  const [workspace, setWorkspace] = useState<WorkspaceSummary | null>(null);
  const [email, setEmail] = useState('');
  const [drafts, setDrafts] = useState<PendingDraft[]>([]);
  const [trackedMembers, setTrackedMembers] = useState<WorkspaceMemberSummary[]>([]);
  const [summary, setSummary] = useState<WorkspaceMemberSummaryCounts>({
    totalInvited: 0, pendingInvitations: 0, acceptedInvitations: 0, profileSetupPending: 0, activeMembers: 0,
  });
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [busyEmail, setBusyEmail] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const refreshMembers = useCallback(async () => {
    const overview = await listWorkspaceMembers();
    setTrackedMembers(overview.members);
    setSummary(overview.summary);
  }, []);

  useEffect(() => {
    let cancelled = false;
    const load = () => {
      Promise.all([getWorkspace(), listWorkspaceMembers()])
        .then(([ws, overview]) => {
          if (cancelled) return;
          setWorkspace(ws);
          setTrackedMembers(overview.members);
          setSummary(overview.summary);
          setError(null);
        })
        .catch((err) => {
          if (cancelled) return;
          setWorkspace(null);
          setTrackedMembers([]);
          setError(err instanceof Error ? err.message : 'Could not load workspace setup.');
        })
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    };
    load();
    window.addEventListener(SESSION_CHANGE_EVENT, load);
    window.addEventListener('storage', load);
    return () => {
      cancelled = true;
      window.removeEventListener(SESSION_CHANGE_EVENT, load);
      window.removeEventListener('storage', load);
    };
  }, []);

  const addDraft = () => {
    const normalized = email.trim().toLowerCase();
    if (!normalized) return setError('Enter a teammate email address.');
    if (!EMAIL_PATTERN.test(normalized)) return setError('Enter a valid email address (for example, alex@company.com).');
    if (workspace?.admin_email && normalized === workspace.admin_email.trim().toLowerCase()) {
      return setError('You cannot invite your own admin email address.');
    }
    if (drafts.some((i) => i.email === normalized) || trackedMembers.some((i) => i.email.toLowerCase() === normalized)) {
      return setError('This email address is already in the workspace list.');
    }
    setError(null);
    setNotice(null);
    setDrafts((current) => [...current, { email: normalized, selected: true }]);
    setEmail('');
  };

  const toggleDraft = (targetEmail: string) => {
    setDrafts((current) =>
      current.map((item) => (item.email === targetEmail ? { ...item, selected: !item.selected } : item))
    );
  };

  const allDraftsSelected = drafts.length > 0 && drafts.every((item) => item.selected);
  const toggleAllDrafts = () => setDrafts((c) => c.map((i) => ({ ...i, selected: !allDraftsSelected })));
  const removeDraft = (targetEmail: string) => { setError(null); setDrafts((c) => c.filter((i) => i.email !== targetEmail)); };

  const selectedToSend = drafts.filter((item) => item.selected).map((item) => item.email);

  const sendSelected = async () => {
    if (selectedToSend.length === 0) return;
    setSending(true);
    setError(null);
    setNotice(null);
    try {
      const result = await inviteTeamMembersBatch(selectedToSend);
      const sentSet = new Set(result.invited_emails.map((addr) => addr.toLowerCase()));
      setDrafts((current) => current.filter((item) => !sentSet.has(item.email)));
      await refreshMembers();
      const count = result.invited_emails.length;
      setNotice(`Invitations sent to ${count} team ${count === 1 ? 'member' : 'members'}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not send invitations. Please try again.');
    } finally {
      setSending(false);
    }
  };

  const resendInvite = async (targetEmail: string) => {
    setBusyEmail(targetEmail);
    setError(null);
    setNotice(null);
    try {
      await inviteTeamMembersBatch([targetEmail]);
      await refreshMembers();
      setNotice(`Invitation resent to ${targetEmail}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not resend invitation.');
    } finally {
      setBusyEmail(null);
    }
  };

  const revokeInvite = async (targetEmail: string) => {
    setBusyEmail(targetEmail);
    setError(null);
    setNotice(null);
    try {
      await revokeWorkspaceMemberInvitation(targetEmail);
      await refreshMembers();
      setNotice(`Invitation revoked for ${targetEmail}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not revoke invitation.');
    } finally {
      setBusyEmail(null);
    }
  };

  if (loading) return <SyncRingLoader />;
  if (!workspace || workspace.workspace_role !== 'admin') return <AdminOnlyNotice message={error} />;

  return (
    <main className={styles.page}>
      <section className={styles.wideShell} aria-labelledby="workspace-ready-heading">
        <header className={styles.centeredHeader}>
          <h1 id="workspace-ready-heading">{workspace?.name || 'Your workspace'} is ready.</h1>
          <p className={styles.lede}>
            Invite teammates to collaborate in your workspace and track their onboarding progress.
          </p>
        </header>

        <section className={styles.panel} aria-labelledby="add-member-heading">
          <div className={styles.panelTitle}>
            <span className={styles.panelIcon} aria-hidden="true">
              <UserPlus size={18} />
            </span>
            <div>
              <h2 id="add-member-heading">Add team members</h2>
              <p>Each invited member receives login credentials and a one-click sign-in link via email.</p>
            </div>
          </div>

          <div className={styles.inviteRow}>
            <label htmlFor="invite-email-input" className={styles.srOnly}>
              Teammate email address
            </label>
            <input
              id="invite-email-input"
              type="email"
              value={email}
              disabled={sending}
              aria-invalid={Boolean(error)}
              onChange={(e) => {
                setEmail(e.target.value);
                if (error) setError(null);
              }}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  e.preventDefault();
                  addDraft();
                }
              }}
              placeholder="teammate@company.com"
            />
            <button type="button" className={styles.addBtn} onClick={addDraft} disabled={sending || !email.trim()}>
              <Plus size={15} aria-hidden="true" />
              <span>Add</span>
            </button>
          </div>

          {error && (
            <div className={styles.errorBanner} role="alert">
              <AlertCircle size={15} aria-hidden="true" />
              <span>{error}</span>
            </div>
          )}

          {notice && (
            <div className={styles.successBanner} role="status">
              <CheckCircle2 size={15} aria-hidden="true" />
              <span>{notice}</span>
            </div>
          )}

          {drafts.length > 0 && (
            <div className={styles.listSection}>
              <div className={styles.listHeader}>
                <span className={styles.listCount}>
                  Ready to send ({selectedToSend.length} of {drafts.length} selected)
                </span>
                {drafts.length > 1 && (
                  <button type="button" className={styles.selectAllBtn} onClick={toggleAllDrafts} disabled={sending}>
                    {allDraftsSelected ? 'Deselect all' : 'Select all'}
                  </button>
                )}
              </div>

              <ul className={styles.memberList}>
                {drafts.map((item) => (
                  <li key={item.email} className={`${styles.memberRow}${item.selected ? ` ${styles.memberRowSelected}` : ''}`}>
                    <label className={styles.memberLabel}>
                      <input
                        type="checkbox"
                        checked={item.selected}
                        disabled={sending}
                        aria-label={`Select ${item.email}`}
                        onChange={() => toggleDraft(item.email)}
                      />
                      <span className={styles.memberEmail}>{item.email}</span>
                    </label>
                    <button
                      type="button"
                      className={styles.removeBtn}
                      aria-label={`Remove ${item.email}`}
                      disabled={sending}
                      onClick={() => removeDraft(item.email)}
                    >
                      <Trash2 size={14} aria-hidden="true" />
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className={styles.cardFooter}>
            <button
              type="button"
              className={styles.sendBtn}
              disabled={sending || selectedToSend.length === 0}
              onClick={sendSelected}
            >
              {sending ? (
                <>
                  <Loader2 size={15} className={styles.spin} aria-hidden="true" />
                  <span>Sending Invitations…</span>
                </>
              ) : (
                <>
                  <Send size={15} aria-hidden="true" />
                  <span>Send Invitations{selectedToSend.length > 0 ? ` (${selectedToSend.length})` : ''}</span>
                </>
              )}
            </button>
          </div>
        </section>

        <MemberTrackingPanel
          summary={summary}
          members={trackedMembers}
          busyEmail={busyEmail}
          onResend={resendInvite}
          onRevoke={revokeInvite}
        />

        <div className={styles.centeredActions}>
          <button className={styles.skipBtn} type="button" disabled={sending} onClick={() => router.replace('/dashboard')}>
            <span>Skip for now</span>
            <ChevronRight size={15} aria-hidden="true" />
          </button>
        </div>
      </section>
    </main>
  );
}
