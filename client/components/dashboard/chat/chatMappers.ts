import type { ChatMessageDTO } from '@/lib/chatApi';
import type { ChatMessage } from './types';

export const STARTER_CARDS = [
  { providers: ['slack', 'google_workspace'], label: 'Read across apps', prompt: "Summarize today's Slack + Gmail updates" },
  { providers: ['notion', 'clickup'], label: 'Plan & verify', prompt: 'Find action items in Notion notes and check ClickUp status' },
  { providers: ['slack'], label: 'Draft & approve', prompt: 'Draft a Slack status update about recent progress' },
  { providers: ['google_chat', 'discord'], label: 'Catch up fast', prompt: 'What key decisions were made in Google Chat or Discord?' },
];

export function dtoToMessage(m: ChatMessageDTO): ChatMessage {
  return {
    id: m.id,
    persistedId: m.id,
    clientRequestId: m.client_request_id ?? undefined,
    role: m.role,
    text: m.content,
    createdAt: m.created_at,
    status: m.status,
    ttftMs: m.ttft_ms,
    elapsedMs: m.elapsed_ms,
    isRetry: m.is_retry,
    insufficientEvidence: m.insufficient_evidence,
    routes: m.meta.routes ?? [],
    retrieve: m.meta.retrieve
      ? {
          phase: m.meta.retrieve.phase ?? 'done',
          sources: m.meta.retrieve.sources ?? [],
          totalChunks: m.meta.retrieve.total_chunks ?? 0,
          elapsedMs: m.meta.retrieve.elapsed_ms ?? null,
        }
      : undefined,
    calcs: m.meta.calcs ?? [],
    citations: m.meta.citations ?? [],
    suggestions: m.meta.suggestions ?? [],
    errors: m.meta.errors ?? [],
    sources: m.meta.sources_consulted ?? [],
    feedback: m.feedback ?? null,
    drafts: m.drafts ?? [],
  };
}
