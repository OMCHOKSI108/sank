import { authFetch, extractErrorMessage } from './authApi';

export interface WorkspaceSummary {
  id: string;
  name: string;
  company_name: string;
  slug: string;
  industry: string;
  company_size: string;
  primary_use_case: string;
  admin_name: string;
  admin_email?: string;
  admin_username?: string | null;
  member_count: number;
  workspace_role?: string | null;
}

export interface IntegrationSummary {
  provider: string;
  status: string;
  scopes?: string | null;
  provider_username?: string | null;
  external_workspace_name?: string | null;
  external_workspace_id?: string | null;
}

export type MemberLifecycleStatus =
  | 'INVITED'
  | 'ACCEPTED'
  | 'PROFILE_SETUP_PENDING'
  | 'ACTIVE'
  | 'INVITATION_EXPIRED';

export interface WorkspaceMemberSummary {
  email: string;
  name: string;
  role: string;
  status: MemberLifecycleStatus;
  profileSetupStatus: 'NOT_STARTED' | 'IN_PROGRESS' | 'COMPLETED';
  onboarding_complete: boolean;
  invitationSentAt: string | null;
  invitationAcceptedAt: string | null;
  firstLoginAt: string | null;
  lastLoginAt: string | null;
  profileCompletedAt: string | null;
  workspaceJoinedAt: string | null;
  loginCount: number;
  canResend: boolean;
  canRevoke: boolean;
}

export interface WorkspaceMemberSummaryCounts {
  totalInvited: number;
  pendingInvitations: number;
  acceptedInvitations: number;
  profileSetupPending: number;
  activeMembers: number;
}

export interface WorkspaceMembersOverview {
  summary: WorkspaceMemberSummaryCounts;
  members: WorkspaceMemberSummary[];
}

async function parseJson<T>(response: Response, fallback: string): Promise<T> {
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(extractErrorMessage(data, fallback));
  return data as T;
}

export function getWorkspace(): Promise<WorkspaceSummary> {
  return authFetch('/api/v1/workspaces/me').then((r) =>
    parseJson<WorkspaceSummary>(r, 'Could not load your workspace.')
  );
}

export function inviteTeamMember(email: string): Promise<{ message: string; email: string }> {
  return authFetch('/api/v1/workspaces/me/invitations', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, role: 'team_member' }),
  }).then((r) => parseJson(r, 'Could not send invitation.'));
}

export function inviteTeamMembersBatch(emails: string[]): Promise<{ message: string; invited_emails: string[] }> {
  return authFetch('/api/v1/workspaces/me/members/invite-batch', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ emails }),
  }).then((r) => parseJson(r, 'Could not send team member credentials.'));
}

export function listWorkspaceMembers(): Promise<WorkspaceMembersOverview> {
  return authFetch('/api/v1/workspaces/me/members').then((r) =>
    parseJson<WorkspaceMembersOverview>(r, 'Could not load workspace members.')
  );
}

export function revokeWorkspaceMemberInvitation(email: string): Promise<{ message: string }> {
  return authFetch(`/api/v1/workspaces/me/members/${encodeURIComponent(email)}`, {
    method: 'DELETE',
  }).then((r) => parseJson(r, 'Could not revoke invitation.'));
}

export function startMemberSetup(): Promise<{ message: string }> {
  return authFetch('/auth/member-setup/start', { method: 'POST' }).then((r) =>
    parseJson(r, 'Could not start member setup.')
  );
}

export function completeMemberProfile(payload: {
  name: string;
  secondary_email?: string;
  profile_photo?: string;
}): Promise<{ message: string; onboarding_complete: boolean }> {
  return authFetch('/auth/member-profile', {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  }).then((r) => parseJson(r, 'Could not save your profile.'));
}

export function listIntegrations(): Promise<IntegrationSummary[]> {
  return authFetch('/api/v1/integrations').then((r) =>
    parseJson<IntegrationSummary[]>(r, 'Could not load integrations.')
  );
}

export function connectIntegration(provider: string, apps?: string[]): Promise<{ authorize_url: string }> {
  const params = apps ? `?apps=${encodeURIComponent(apps.join(","))}` : "";
  return authFetch(`/api/v1/integrations/${provider}/connect${params}`).then((r) =>
    parseJson(r, `Could not connect ${provider}.`)
  );
}

export function verifyIntegration(
  provider: string
): Promise<{ provider: string; status: string; verified: boolean; message: string }> {
  return authFetch(`/api/v1/integrations/${provider}/verify`).then((r) =>
    parseJson(r, `Could not verify ${provider}.`)
  );
}

export function disconnectIntegration(provider: string): Promise<{ message: string }> {
  return authFetch(`/api/v1/integrations/${provider}`, { method: 'DELETE' }).then((r) =>
    parseJson(r, `Could not disconnect ${provider}.`)
  );
}

export function finishMemberIntegrations(skipped: boolean): Promise<{ message: string }> {
  return authFetch(`/auth/member-setup/integrations?skipped=${skipped ? 'true' : 'false'}`, {
    method: 'POST',
  }).then((r) => parseJson(r, 'Could not complete integrations step.'));
}

export function syncIntegration(provider: string) {
  return authFetch(`/api/v1/memory/sources/${provider}/sync`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ limit: 30 }),
  }).then((r) => parseJson<{ items_fetched: number; failed_apps: string[] }>(r, 'Could not sync this source.'));
}

export function sendSlackMessage(channel: string, text: string) {
  return authFetch('/api/v1/integrations/slack/messages', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ channel, text }),
  }).then((r) => parseJson<{ message: string }>(r, 'Delivery unconfirmed. Check Slack before retrying.'));
}
