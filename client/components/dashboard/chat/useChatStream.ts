'use client';

import { useCallback, useRef, useState } from 'react';
import { authFetch, extractErrorMessage } from '@/lib/authApi';
import type { ActionDraftDTO } from '@/lib/chatApi';
import type { CitationItem, SourceTrace } from '@/lib/memoryApi';
import type { CalcEventItem, ChatMessage, RouteSelectionEvent } from './types';

interface SseFrame {
  id: number | null;
  event: string;
  data: Record<string, unknown>;
}

function parseFrame(raw: string): SseFrame | null {
  let id: number | null = null;
  let event = 'message';
  const lines: string[] = [];
  for (const row of raw.split('\n')) {
    const line = row.trimEnd();
    if (line.startsWith('id:')) {
      const n = Number(line.slice(3).trim());
      if (Number.isFinite(n)) id = n;
    } else if (line.startsWith('event:')) {
      event = line.slice(6).trim();
    } else if (line.startsWith('data:')) {
      lines.push(line.slice(5).trim());
    }
  }
  if (!lines.length) return null;
  try {
    return { id, event, data: JSON.parse(lines.join('\n')) as Record<string, unknown> };
  } catch {
    return null;
  }
}

interface StreamOptions {
  question: string;
  threadId?: string;
  providers?: string[];
  clientRequestId?: string;
  isRetry?: boolean;
  onThreadBound?: (threadId: string) => void;
  onUserMessage: (msg: ChatMessage) => void;
  onAssistantStart: (msg: ChatMessage) => void;
  onAssistantPatch: (id: string, patch: (cur: ChatMessage) => ChatMessage) => void;
  onDraft?: (draft: ActionDraftDTO) => void;
  onComplete?: (threadId: string | undefined) => void;
}

export function useChatStream() {
  const [streaming, setStreaming] = useState(false);
  const [connectionState, setConnectionState] = useState<'idle' | 'live' | 'reconnecting' | 'error'>('idle');
  const abortRef = useRef<AbortController | null>(null);
  const lastReqRef = useRef<StreamOptions | null>(null);

  const stop = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    setStreaming(false);
    setConnectionState('idle');
  }, []);

  const runStream = useCallback(async (opts: StreamOptions, attempt = 0) => {
    const q = opts.question.trim();
    if (!q) return;
    lastReqRef.current = opts;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setStreaming(true);
    setConnectionState(attempt > 0 ? 'reconnecting' : 'live');

    const reqId = opts.clientRequestId ?? `req-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    const assistantId = `a-${reqId}`;
    const now = new Date().toISOString();

    if (attempt === 0) {
      opts.onUserMessage({
        id: `u-${reqId}`,
        clientRequestId: reqId,
        role: 'user',
        text: q,
        createdAt: now,
      });
      opts.onAssistantStart({
        id: assistantId,
        clientRequestId: reqId,
        role: 'assistant',
        text: '',
        createdAt: now,
        streaming: true,
        status: 'streaming',
        isRetry: opts.isRetry,
        routes: [],
        retrieve: { phase: 'idle', sources: [], totalChunks: 0, elapsedMs: null },
        calcs: [],
        citations: [],
        suggestions: [],
        drafts: [],
        errors: [],
      });
    } else {
      opts.onAssistantPatch(assistantId, (cur) => ({ ...cur, text: '', streaming: true, status: 'streaming', errors: [] }));
    }

    let boundThreadId = opts.threadId;
    let lastSeq = 0;

    try {
      const response = await authFetch('/api/v1/memory/query/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
        body: JSON.stringify({
          question: q,
          top_k: 6,
          client_request_id: reqId,
          is_retry: Boolean(opts.isRetry),
          ...(boundThreadId ? { thread_id: boundThreadId } : {}),
          ...(opts.providers ? { providers: opts.providers } : {}),
        }),
        signal: controller.signal,
      });

      if (!response.ok || !response.body) {
        const body = await response.json().catch(() => null);
        throw new Error(extractErrorMessage(body, `Request failed (${response.status}).`));
      }

      setConnectionState('live');
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buf = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const frames = buf.split('\n\n');
        buf = frames.pop() ?? '';

        for (const raw of frames) {
          const parsed = parseFrame(raw);
          if (!parsed) continue;
          if (parsed.id !== null) {
            if (parsed.id <= lastSeq) continue;
            lastSeq = parsed.id;
          }
          const { event, data } = parsed;
          if (event === 'init') {
            if (typeof data.thread_id === 'string') {
              boundThreadId = data.thread_id;
              opts.onThreadBound?.(data.thread_id);
            }
            const persistedId = typeof data.message_id === 'string' ? data.message_id : undefined;
            opts.onAssistantPatch(assistantId, (cur) => ({ ...cur, persistedId }));
          } else if (event === 'route') {
            opts.onAssistantPatch(assistantId, (cur) => ({
              ...cur,
              routes: (data.selected as RouteSelectionEvent[] | undefined) ?? [],
            }));
          } else if (event === 'retrieve') {
            opts.onAssistantPatch(assistantId, (cur) => ({
              ...cur,
              retrieve: {
                phase: data.phase === 'done' ? 'done' : 'running',
                sources: (data.sources as Array<{ provider: string; mode: string; indexed_hits?: number; live_hits?: number; status?: string; error?: string | null }>) ?? [],
                totalChunks: Number(data.total_chunks ?? cur.retrieve?.totalChunks ?? 0),
                elapsedMs: typeof data.elapsed_ms === 'number' ? data.elapsed_ms : cur.retrieve?.elapsedMs ?? null,
              },
            }));
          } else if (event === 'calc') {
            opts.onAssistantPatch(assistantId, (cur) => ({
              ...cur,
              calcs: [...(cur.calcs ?? []), data as unknown as CalcEventItem],
            }));
          } else if (event === 'token') {
            const piece = String(data.text ?? '');
            opts.onAssistantPatch(assistantId, (cur) => ({ ...cur, text: cur.text + piece }));
          } else if (event === 'citations') {
            opts.onAssistantPatch(assistantId, (cur) => ({
              ...cur,
              citations: (data.items as CitationItem[] | undefined) ?? [],
            }));
          } else if (event === 'suggestions') {
            opts.onAssistantPatch(assistantId, (cur) => ({
              ...cur,
              suggestions: (data.items as string[] | undefined) ?? [],
              insufficientEvidence: true,
            }));
          } else if (event === 'action_proposal') {
            const draft = data as unknown as ActionDraftDTO;
            opts.onAssistantPatch(assistantId, (cur) => ({
              ...cur,
              drafts: [...(cur.drafts ?? []).filter((d) => d.id !== draft.id), draft],
            }));
            opts.onDraft?.(draft);
          } else if (event === 'error') {
            opts.onAssistantPatch(assistantId, (cur) => ({
              ...cur,
              errors: [...(cur.errors ?? []), {
                message: String(data.message ?? 'Unexpected error.'),
                provider: typeof data.provider === 'string' ? data.provider : undefined,
                needs_reconnect: Boolean(data.needs_reconnect),
              }],
            }));
          } else if (event === 'done') {
            opts.onAssistantPatch(assistantId, (cur) => ({
              ...cur,
              streaming: false,
              status: cur.errors?.length && !cur.text ? 'error' : 'done',
              ttftMs: typeof data.ttft_ms === 'number' ? data.ttft_ms : cur.ttftMs,
              elapsedMs: typeof data.elapsed_ms === 'number' ? data.elapsed_ms : cur.elapsedMs,
              sources: (data.sources_consulted as SourceTrace[] | undefined) ?? cur.sources,
            }));
          }
        }
      }
      opts.onAssistantPatch(assistantId, (cur) => ({ ...cur, streaming: false, status: cur.status === 'streaming' ? 'done' : cur.status }));
      setConnectionState('idle');
      opts.onComplete?.(boundThreadId);
    } catch (err) {
      if ((err as { name?: string })?.name === 'AbortError') {
        opts.onAssistantPatch(assistantId, (cur) => ({ ...cur, streaming: false, status: 'stopped', text: cur.text || 'Generation stopped.' }));
        setConnectionState('idle');
      } else if (attempt === 0 && !controller.signal.aborted) {
        // Automatic single reconnect attempt without duplicating streamed text.
        await runStream({ ...opts, clientRequestId: reqId, threadId: boundThreadId }, 1);
      } else {
        setConnectionState('error');
        opts.onAssistantPatch(assistantId, (cur) => ({
          ...cur,
          streaming: false,
          status: 'error',
          errors: [...(cur.errors ?? []), { message: err instanceof Error ? err.message : 'Connection lost.' }],
        }));
      }
    } finally {
      if (abortRef.current === controller) {
        abortRef.current = null;
        setStreaming(false);
      }
    }
  }, []);

  const reconnect = useCallback(() => {
    if (lastReqRef.current) void runStream(lastReqRef.current, 1);
  }, [runStream]);

  return { streaming, connectionState, send: (opts: StreamOptions) => runStream(opts, 0), stop, reconnect };
}
