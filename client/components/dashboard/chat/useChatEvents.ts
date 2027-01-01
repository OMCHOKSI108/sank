'use client';

import { useEffect } from 'react';
import { authFetch } from '@/lib/authApi';

/**
 * Subscribes to /api/v1/chat/events via fetch SSE (Bearer auth) so new in-app
 * threads, messages, and approval drafts refresh live without reloading the page.
 */
export function useChatEvents(onEvent: (event: string, data: Record<string, unknown>) => void) {
  useEffect(() => {
    let active = true;
    let controller: AbortController | null = null;
    let timer: number | null = null;

    const connect = async () => {
      if (!active) return;
      controller = new AbortController();
      try {
        const res = await authFetch('/api/v1/chat/events', {
          headers: { Accept: 'text/event-stream' },
          signal: controller.signal,
        });
        if (!res.ok || !res.body) throw new Error('event stream unavailable');
        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buf = '';
        while (active) {
          const { done, value } = await reader.read();
          if (done) break;
          buf += decoder.decode(value, { stream: true });
          const frames = buf.split('\n\n');
          buf = frames.pop() ?? '';
          for (const frame of frames) {
            let ev = 'message';
            const dataLines: string[] = [];
            for (const line of frame.split('\n')) {
              if (line.startsWith('event:')) ev = line.slice(6).trim();
              else if (line.startsWith('data:')) dataLines.push(line.slice(5).trim());
            }
            if (!dataLines.length) continue;
            try {
              onEvent(ev, JSON.parse(dataLines.join('\n')) as Record<string, unknown>);
            } catch {
              // Skip malformed event frames.
            }
          }
        }
      } catch {
        // Reconnect softly after brief backoff unless unmounted.
      }
      if (active) {
        timer = window.setTimeout(() => void connect(), 3000);
      }
    };

    void connect();
    return () => {
      active = false;
      if (timer !== null) window.clearTimeout(timer);
      controller?.abort();
    };
  }, [onEvent]);
}
