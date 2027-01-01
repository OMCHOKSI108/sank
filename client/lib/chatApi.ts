import { authFetch, extractErrorMessage } from './authApi';
import type { CitationItem, SourceTrace } from './memoryApi';

export type ThreadOrigin = 'web' | 'slack' | 'discord' | 'google_chat';
export type HistoryFilter = 'all' | 'web' | 'in_app';
export type FeedbackRating = 'up' | 'down';
export type FeedbackReason = 'wrong' | 'outdated' | 'missing_source' | 'too_slow';

export interface FeedbackData {
  rating: FeedbackRating;
  reasons: string[];
  note?: string | null;
}

export interface ActionDraftDTO {
  id: string;
  thread_id: string;
  message_id?: string | null;
  provider: string;
  action_type: string;
  action_label: string;
  destination: string;
  payload_text: string;
  posting_as: string;
  source_providers: string[];
  privacy_warning?: string | null;
  idempotency_key: string;
  status: 'draft' | 'sending' | 'posted' | 'discarded' | 'failed';
  external_url?: string | null;
  error_message?: string | null;
  error_fix_hint?: string | null;
  posted_at?: string | null;
  created_at: string;
}

export interface ChatMessageDTO {
  id: string;
  thread_id: string;
  client_request_id?: string | null;
  role: 'user' | 'assistant';
  content: string;
  status: 'streaming' | 'done' | 'stopped' | 'error';
  ttft_ms?: number | null;
  elapsed_ms?: number | null;
  is_retry: boolean;
  insufficient_evidence: boolean;
  meta: {
    routes?: Array<{ provider: string; mode: string; reason?: string; search_query?: string }>;
    retrieve?: {
      phase?: 'idle' | 'running' | 'done';
      sources?: Array<{ provider: string; mode: string; indexed_hits?: number; live_hits?: number; status?: string; error?: string | null }>;
      total_chunks?: number;
      elapsed_ms?: number | null;
    };
    calcs?: Array<{ expression: string; result: string; ok: boolean }>;
    citations?: CitationItem[];
    suggestions?: string[];
    errors?: Array<{ message: string; provider?: string; needs_reconnect?: boolean }>;
    sources_consulted?: SourceTrace[];
  };
  feedback?: FeedbackData | null;
  drafts: ActionDraftDTO[];
  created_at: string;
}

export interface ChatThreadSummary {
  id: string;
  title: string;
  origin: ThreadOrigin;
  has_pending_action: boolean;
  updated_at: string;
  created_at: string;
}

export interface ChatThreadDetail extends ChatThreadSummary {
  messages: ChatMessageDTO[];
}

export interface ChatMetrics {
  total_answers: number;
  total_feedback: number;
  thumbs_up_count: number;
  thumbs_down_count: number;
  thumbs_up_rate: number | null;
  retry_count: number;
  retry_rate: number | null;
  avg_ttft_ms: number | null;
  failed_posts: number;
  pending_approvals: number;
}

async function parseJson<T>(res: Response, fallback: string): Promise<T> {
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new Error(extractErrorMessage(data, fallback));
  return data as T;
}

export function listChatThreads(origin: HistoryFilter = 'all', q = ''): Promise<ChatThreadSummary[]> {
  const params = new URLSearchParams({ origin });
  if (q.trim()) params.set('q', q.trim());
  return authFetch(`/api/v1/chat/threads?${params}`).then((r) => parseJson(r, 'Could not load chat history.'));
}

export function getChatThread(threadId: string): Promise<ChatThreadDetail> {
  return authFetch(`/api/v1/chat/threads/${encodeURIComponent(threadId)}`).then((r) =>
    parseJson(r, 'Could not load conversation.')
  );
}

export function deleteChatThread(threadId: string): Promise<{ message: string }> {
  return authFetch(`/api/v1/chat/threads/${encodeURIComponent(threadId)}`, { method: 'DELETE' }).then((r) =>
    parseJson(r, 'Could not delete conversation.')
  );
}

export function listPendingDrafts(): Promise<ActionDraftDTO[]> {
  return authFetch('/api/v1/chat/drafts').then((r) => parseJson(r, 'Could not load pending approvals.'));
}

export function editActionDraft(
  draftId: string,
  payload: { destination?: string; payload_text?: string }
): Promise<ActionDraftDTO> {
  return authFetch(`/api/v1/chat/drafts/${encodeURIComponent(draftId)}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  }).then((r) => parseJson(r, 'Could not save draft changes.'));
}

export function postActionDraft(draftId: string): Promise<ActionDraftDTO> {
  return authFetch(`/api/v1/chat/drafts/${encodeURIComponent(draftId)}/post`, { method: 'POST' }).then((r) =>
    parseJson(r, 'Could not post draft.')
  );
}

export function discardActionDraft(draftId: string): Promise<ActionDraftDTO> {
  return authFetch(`/api/v1/chat/drafts/${encodeURIComponent(draftId)}/discard`, { method: 'POST' }).then((r) =>
    parseJson(r, 'Could not discard draft.')
  );
}

export function saveMessageFeedback(
  messageId: string,
  rating: FeedbackRating,
  reasons: FeedbackReason[] = [],
  note?: string
): Promise<FeedbackData> {
  return authFetch(`/api/v1/chat/messages/${encodeURIComponent(messageId)}/feedback`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ rating, reasons, ...(note ? { note } : {}) }),
  }).then((r) => parseJson(r, 'Could not save feedback.'));
}

export function getChatMetrics(): Promise<ChatMetrics> {
  return authFetch('/api/v1/chat/metrics').then((r) => parseJson(r, 'Could not load chat metrics.'));
}
