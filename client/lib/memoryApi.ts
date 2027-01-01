import { authFetch, extractErrorMessage } from './authApi';

export interface ActiveMemorySource {
  provider: string;
  display_name: string;
  description: string;
  supports_indexed_memory: boolean;
  supports_live_fetch: boolean;
  rag_enabled: boolean;
  live_query_enabled: boolean;
  has_indexed_chunks: boolean;
  indexed_chunk_count: number;
  last_indexed_at: string | null;
}

export interface SourceTrace {
  provider: string;
  mode: string;
  indexed_hits: number;
  live_hits: number;
  status: string;
  error: string | null;
}

export interface CitationItem {
  source_provider: string;
  external_item_id: string;
  origin: 'indexed' | 'live';
  snippet: string;
  score: number | null;
  title?: string | null;
  url?: string | null;
  author?: string | null;
  timestamp?: string | null;
  container?: string | null;
}

export interface MemoryQueryResult {
  answer: string;
  sources_consulted: SourceTrace[];
  citations: CitationItem[];
}

export interface SourceSyncResult {
  provider: string;
  items_fetched: number;
  chunks_stored: number;
  embedding_model: string;
  last_indexed_at: string | null;
}

async function parseJson<T>(response: Response, fallback: string): Promise<T> {
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(extractErrorMessage(data, fallback));
  return data as T;
}

export function listMemorySources(): Promise<ActiveMemorySource[]> {
  return authFetch('/api/v1/memory/sources').then((r) =>
    parseJson<ActiveMemorySource[]>(r, 'Could not load connected sources.')
  );
}

export function syncMemorySource(provider: string, limit = 50): Promise<SourceSyncResult> {
  return authFetch(`/api/v1/memory/sources/${encodeURIComponent(provider)}/sync`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ limit }),
  }).then((r) => parseJson<SourceSyncResult>(r, `Could not sync ${provider}.`));
}

export function queryMemory(
  question: string,
  topK = 6,
  providers?: string[]
): Promise<MemoryQueryResult> {
  return authFetch('/api/v1/memory/query', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, top_k: topK, ...(providers ? { providers } : {}) }),
  }).then((r) => parseJson<MemoryQueryResult>(r, 'Could not query Sank right now.'));
}

export function postSlackMessage(channel: string, text: string): Promise<{ message: string }> {
  return authFetch('/api/v1/integrations/slack/messages', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ channel, text }),
  }).then((r) => parseJson<{ message: string }>(r, 'Could not send Slack message.'));
}
