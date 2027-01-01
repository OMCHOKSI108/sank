import type { ActionDraftDTO, FeedbackData, ThreadOrigin } from '@/lib/chatApi';
import type { CitationItem, SourceTrace } from '@/lib/memoryApi';

export type { HistoryFilter, ThreadOrigin } from '@/lib/chatApi';

export interface RouteSelectionEvent {
  provider: string;
  mode: string;
  reason?: string;
  search_query?: string;
}

export interface RetrieveEventState {
  phase: 'idle' | 'running' | 'done';
  sources: Array<{
    provider: string;
    mode: string;
    indexed_hits?: number;
    live_hits?: number;
    status?: string;
    error?: string | null;
  }>;
  totalChunks: number;
  elapsedMs: number | null;
}

export interface CalcEventItem {
  expression: string;
  result: string;
  ok: boolean;
}

export interface ChatErrorItem {
  message: string;
  provider?: string;
  needs_reconnect?: boolean;
}

export interface ChatMessage {
  id: string;
  persistedId?: string;
  clientRequestId?: string;
  role: 'user' | 'assistant';
  text: string;
  createdAt: string;
  streaming?: boolean;
  status?: 'streaming' | 'done' | 'stopped' | 'error';
  routes?: RouteSelectionEvent[];
  retrieve?: RetrieveEventState;
  calcs?: CalcEventItem[];
  sources?: SourceTrace[];
  citations?: CitationItem[];
  suggestions?: string[];
  drafts?: ActionDraftDTO[];
  feedback?: FeedbackData | null;
  errors?: ChatErrorItem[];
  ttftMs?: number | null;
  elapsedMs?: number | null;
  insufficientEvidence?: boolean;
  isRetry?: boolean;
}

export interface ChatThreadView {
  id: string;
  title: string;
  origin: ThreadOrigin;
  updatedAt: string;
  hasPendingAction: boolean;
  isDraft?: boolean;
  messages: ChatMessage[];
}

export type DrawerState =
  | { kind: 'citation'; citation: CitationItem; index: number }
  | { kind: 'sources'; citations: CitationItem[]; messageId?: string }
  | { kind: 'sync'; provider: string }
  | null;
