'use client';

import { Ban, Loader2, RotateCw } from 'lucide-react';
import type {
  MemberLifecycleStatus,
  WorkspaceMemberSummary,
  WorkspaceMemberSummaryCounts,
} from '@/lib/authApi';
import styles from './workspace.module.css';

interface MemberTrackingPanelProps {
  summary: WorkspaceMemberSummaryCounts;
  members: WorkspaceMemberSummary[];
  busyEmail: string | null;
  onResend: (email: string) => void;
  onRevoke: (email: string) => void;
}

const STATUS_LABELS: Record<MemberLifecycleStatus, string> = {
  INVITED: 'Invited',
  ACCEPTED: 'Accepted',
  PROFILE_SETUP_PENDING: 'Profile Setup Pending',
  ACTIVE: 'Active',
  INVITATION_EXPIRED: 'Invitation Expired',
};

const PROFILE_STATUS_LABELS: Record<WorkspaceMemberSummary['profileSetupStatus'], string> = {
  NOT_STARTED: 'Not started',
  IN_PROGRESS: 'In progress',
  COMPLETED: 'Completed',
};

function formatDateTime(value: string | null): string {
  if (!value) return '—';
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return '—';
  return parsed.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export default function MemberTrackingPanel({
  summary,
  members,
  busyEmail,
  onResend,
  onRevoke,
}: MemberTrackingPanelProps) {
  return (
    <section className={styles.trackingPanel} aria-labelledby="onboarding-tracking-heading">
      <div className={styles.trackingHeader}>
        <div>
          <h2 id="onboarding-tracking-heading">Member Onboarding Status</h2>
          <p>Live invitation, authentication, and profile setup progress.</p>
        </div>
      </div>

      <div className={styles.summaryGrid}>
        <div className={styles.summaryCard}>
          <span>Total invited</span>
          <strong>{summary.totalInvited}</strong>
        </div>
        <div className={styles.summaryCard}>
          <span>Pending</span>
          <strong>{summary.pendingInvitations}</strong>
        </div>
        <div className={styles.summaryCard}>
          <span>Accepted</span>
          <strong>{summary.acceptedInvitations}</strong>
        </div>
        <div className={styles.summaryCard}>
          <span>Setup pending</span>
          <strong>{summary.profileSetupPending}</strong>
        </div>
        <div className={styles.summaryCard}>
          <span>Active</span>
          <strong>{summary.activeMembers}</strong>
        </div>
      </div>

      {members.length === 0 ? (
        <p className={styles.emptyState}>No team members have been invited yet.</p>
      ) : (
        <div className={styles.tableWrap}>
          <table className={styles.trackingTable}>
            <thead>
              <tr>
                <th>Member</th>
                <th>Invitation</th>
                <th>Profile Setup</th>
                <th>Sent</th>
                <th>First Login</th>
                <th>Last Login</th>
                <th>Logins</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {members.map((member) => (
                <tr key={member.email}>
                  <td>
                    <div className={styles.memberCell}>
                      <strong>{member.name}</strong>
                      <span>{member.email}</span>
                    </div>
                  </td>
                  <td>
                    <span className={`${styles.statusBadge} ${styles[`status_${member.status}`]}`}>
                      {STATUS_LABELS[member.status]}
                    </span>
                  </td>
                  <td>{PROFILE_STATUS_LABELS[member.profileSetupStatus]}</td>
                  <td>{formatDateTime(member.invitationSentAt)}</td>
                  <td>{formatDateTime(member.firstLoginAt)}</td>
                  <td>{formatDateTime(member.lastLoginAt)}</td>
                  <td>{member.loginCount}</td>
                  <td>
                    <div className={styles.rowActions}>
                      {member.canResend && (
                        <button
                          type="button"
                          className={styles.resendBtn}
                          disabled={busyEmail === member.email}
                          onClick={() => onResend(member.email)}
                        >
                          {busyEmail === member.email ? (
                            <Loader2 size={12} className={styles.spin} aria-hidden="true" />
                          ) : (
                            <RotateCw size={12} aria-hidden="true" />
                          )}
                          <span>Resend</span>
                        </button>
                      )}
                      {member.canRevoke && (
                        <button
                          type="button"
                          className={styles.revokeBtn}
                          disabled={busyEmail === member.email}
                          onClick={() => onRevoke(member.email)}
                        >
                          <Ban size={12} aria-hidden="true" />
                          <span>Revoke</span>
                        </button>
                      )}
                      {!member.canResend && !member.canRevoke && (
                        <span className={styles.mutedDash}>—</span>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
