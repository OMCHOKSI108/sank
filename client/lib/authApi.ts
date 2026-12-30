export const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';

export function validatePassword(password: string): string | null {
  if (password.length < 12) return 'Password must be at least 12 characters';
  if (password.length > 128) return 'Password must be at most 128 characters';
  if (!/[A-Z]/.test(password)) return 'Password must contain at least one uppercase letter';
  if (!/[a-z]/.test(password)) return 'Password must contain at least one lowercase letter';
  if (!/[0-9]/.test(password)) return 'Password must contain at least one number';
  if (!/[^A-Za-z0-9]/.test(password)) return 'Password must contain at least one special character';
  return null;
}

export interface SignupPayload {
  first_name: string;
  last_name: string;
  email: string;
  password: string;
  organization_name?: string | null;
}

export interface OnboardingPayload {
  workspace_name: string;
  company_name: string;
  industry: string;
  company_size: string;
  workspace_slug: string;
  primary_use_case: string;
  position?: string;
}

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
}

export interface IntegrationSummary {
  provider: string;
  status: string;
  provider_username?: string | null;
}

export interface LoginPayload {
  identifier: string;
  password: string;
}

export interface AuthUser {
  id: string;
  email: string;
  username: string | null;
  role: string | null;
  is_active: boolean;
  onboarding_complete?: boolean;
  workspace_id?: string | null;
  first_name?: string;
  last_name?: string;
  secondary_email?: string | null;
  profile_photo?: string | null;
  integrations_setup_complete?: boolean;
  integrations_skipped?: boolean;
}

export interface LoginResult {
  access_token: string;
  refresh_token?: string | null;
  token_type: string;
  expires_in: number;
  refresh_expires_in?: number | null;
  user: AuthUser;
}

interface MessageResult {
  message: string;
}

export interface VerifyOtpResult {
  message: string;
  reset_token?: string | null;
}

function extractErrorMessage(data: unknown, fallback: string): string {
  const detail = (data as { detail?: unknown } | null)?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0] as { msg?: string };
    if (typeof first?.msg === 'string') return first.msg;
  }
  return fallback;
}

async function postJson<T>(path: string, payload: unknown, fallbackError: string): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(extractErrorMessage(data, fallbackError));
  }
  return data as T;
}

export function signup(payload: SignupPayload): Promise<MessageResult> {
  return postJson<MessageResult>('/auth/signup', payload, 'Signup failed. Please try again.');
}

export function login(payload: LoginPayload): Promise<LoginResult> {
  return postJson<LoginResult>('/auth/login', payload, 'Invalid credentials. Please try again.');
}

export function completeOnboarding(payload: OnboardingPayload): Promise<{ message: string; onboarding_complete: boolean }> {
  return authFetch('/auth/onboarding', {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  }).then(async (response) => {
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(extractErrorMessage(data, 'Could not create your workspace.'));
    return data as { message: string; onboarding_complete: boolean };
  });
}

export function getWorkspace(): Promise<WorkspaceSummary> {
  return authFetch('/api/v1/workspaces/me').then(async (response) => {
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(extractErrorMessage(data, 'Could not load your workspace.'));
    return data as WorkspaceSummary;
  });
}

export function inviteTeamMember(email: string): Promise<{ message: string; email: string }> {
  return authFetch('/api/v1/workspaces/me/invitations', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, role: 'team_member' }),
  }).then(async (response) => {
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(extractErrorMessage(data, 'Could not send invitation.'));
    return data as { message: string; email: string };
  });
}

export function inviteTeamMembersBatch(emails: string[]): Promise<{ message: string; invited_emails: string[] }> {
  return authFetch('/api/v1/workspaces/me/members/invite-batch', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ emails }),
  }).then(async (response) => {
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(extractErrorMessage(data, 'Could not send team member credentials.'));
    return data as { message: string; invited_emails: string[] };
  });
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

export function listWorkspaceMembers(): Promise<WorkspaceMembersOverview> {
  return authFetch('/api/v1/workspaces/me/members').then(async (response) => {
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(extractErrorMessage(data, 'Could not load workspace members.'));
    return data as WorkspaceMembersOverview;
  });
}

export function revokeWorkspaceMemberInvitation(email: string): Promise<{ message: string }> {
  return authFetch(`/api/v1/workspaces/me/members/${encodeURIComponent(email)}`, {
    method: 'DELETE',
  }).then(async (response) => {
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(extractErrorMessage(data, 'Could not revoke invitation.'));
    return data as { message: string };
  });
}

export function startMemberSetup(): Promise<{ message: string }> {
  return authFetch('/auth/member-setup/start', {
    method: 'POST',
  }).then(async (response) => {
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(extractErrorMessage(data, 'Could not start member setup.'));
    return data as { message: string };
  });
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
  }).then(async (response) => {
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(extractErrorMessage(data, 'Could not save your profile.'));
    return data as { message: string; onboarding_complete: boolean };
  });
}

const inflightMagicLogins = new Map<string, Promise<LoginResult>>();

export function magicLogin(token: string): Promise<LoginResult> {
  const existing = inflightMagicLogins.get(token);
  if (existing) return existing;

  const request = fetch(`${API_BASE}/auth/magic-login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ token }),
  }).then(async (response) => {
    const data = await response.json().catch(() => null);
    if (!response.ok) {
      throw new Error(extractErrorMessage(data, 'Sign-in link is invalid or expired.'));
    }
    return data as LoginResult;
  });

  inflightMagicLogins.set(token, request);
  return request;
}

export function listIntegrations(): Promise<IntegrationSummary[]> {
  return authFetch('/api/v1/integrations').then(async (response) => {
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(extractErrorMessage(data, 'Could not load integrations.'));
    return data as IntegrationSummary[];
  });
}

export function connectIntegration(provider: string): Promise<{ authorize_url: string }> {
  return authFetch(`/api/v1/integrations/${provider}/connect`).then(async (response) => {
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(extractErrorMessage(data, `Could not connect ${provider}.`));
    return data as { authorize_url: string };
  });
}

export function verifyIntegration(provider: string): Promise<{ provider: string; status: string; verified: boolean; message: string }> {
  return authFetch(`/api/v1/integrations/${provider}/verify`).then(async (response) => {
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(extractErrorMessage(data, `Could not verify ${provider}.`));
    return data as { provider: string; status: string; verified: boolean; message: string };
  });
}

export function disconnectIntegration(provider: string): Promise<{ message: string }> {
  return authFetch(`/api/v1/integrations/${provider}`, {
    method: 'DELETE',
  }).then(async (response) => {
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(extractErrorMessage(data, `Could not disconnect ${provider}.`));
    return data as { message: string };
  });
}

export function finishMemberIntegrations(skipped: boolean): Promise<{ message: string }> {
  return authFetch(`/auth/member-setup/integrations?skipped=${skipped ? 'true' : 'false'}`, {
    method: 'POST',
  }).then(async (response) => {
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(extractErrorMessage(data, 'Could not complete integrations step.'));
    return data as { message: string };
  });
}

export function verifyOtp(email: string, otp: string): Promise<VerifyOtpResult> {
  return postJson<VerifyOtpResult>('/auth/verify-otp', { email, otp }, 'Verification failed. Please try again.');
}

export function resendVerification(email: string): Promise<MessageResult> {
  return postJson<MessageResult>('/auth/resend-verification', { email }, 'Could not resend the code. Please try again.');
}

export function forgotPassword(email: string): Promise<MessageResult> {
  return postJson<MessageResult>('/auth/forgot-password', { email }, 'Could not send reset code. Please try again.');
}

export function resetPassword(resetToken: string, newPassword: string): Promise<MessageResult> {
  return postJson<MessageResult>(
    '/auth/reset-password',
    { reset_token: resetToken, new_password: newPassword, confirm_password: newPassword },
    'Could not reset password. Please try again.',
  );
}

// --- Session storage -------------------------------------------------

const ACCESS_TOKEN_KEY = 'access_token';
const REFRESH_TOKEN_KEY = 'refresh_token';
export const SESSION_CHANGE_EVENT = 'sank:session-change';

function notifySessionChange(): void {
  window.dispatchEvent(new Event(SESSION_CHANGE_EVENT));
}

export function storeSession(result: LoginResult): void {
  localStorage.setItem(ACCESS_TOKEN_KEY, result.access_token);
  if (result.refresh_token) {
    localStorage.setItem(REFRESH_TOKEN_KEY, result.refresh_token);
  }
  notifySessionChange();
}

export function clearSession(): void {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  notifySessionChange();
}

export function getAccessToken(): string | null {
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

async function refreshSession(): Promise<string | null> {
  const refreshToken = localStorage.getItem(REFRESH_TOKEN_KEY);
  if (!refreshToken) return null;
  try {
    const result = await postJson<LoginResult>('/auth/refresh', { refresh_token: refreshToken }, 'Session expired.');
    storeSession(result);
    return result.access_token;
  } catch {
    clearSession();
    return null;
  }
}

// Authenticated request helper: attaches the bearer token and retries once
// after a silent refresh if the access token has expired (401).
async function authFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const run = (token: string | null) =>
    fetch(`${API_BASE}${path}`, {
      ...init,
      headers: { ...init.headers, ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    });

  let response = await run(getAccessToken());
  if (response.status === 401) {
    const refreshed = await refreshSession();
    if (refreshed) response = await run(refreshed);
  }
  return response;
}

export function getMe(): Promise<AuthUser> {
  return authFetch('/auth/me').then(async (response) => {
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(extractErrorMessage(data, 'Could not load profile.'));
    return data as AuthUser;
  });
}

export async function logout(): Promise<void> {
  const refreshToken = localStorage.getItem(REFRESH_TOKEN_KEY);
  if (refreshToken) {
    await postJson<MessageResult>('/auth/logout', { refresh_token: refreshToken }, '').catch(() => null);
  }
  clearSession();
}
