'use client';

import { useEffect } from 'react';

const CHANNEL_NAME = 'sank:integrations';
const STORAGE_KEY = 'sank:integration-sync';

export interface IntegrationSyncEvent {
  provider: string;
  status: string;
  reason?: string | null;
  ts: number;
}

/**
 * Coordinates OAuth callback tabs with the main Sank integrations tab.
 * Works even when `window.opener` is null via BroadcastChannel + localStorage.
 */
export function useIntegrationSync(params: {
  providerParam: string | null;
  statusParam: string | null;
  reasonParam: string | null;
  onSync: (evt?: IntegrationSyncEvent) => void;
}) {
  const { providerParam, statusParam, reasonParam, onSync } = params;

  // Callback tab: notify the main tab immediately and auto-close if opened as a popup.
  useEffect(() => {
    if (!providerParam || !statusParam) return;
    const payload: IntegrationSyncEvent = {
      provider: providerParam,
      status: statusParam,
      reason: reasonParam,
      ts: Date.now(),
    };
    try {
      const ch = new BroadcastChannel(CHANNEL_NAME);
      ch.postMessage(payload);
      ch.close();
    } catch {
      // BroadcastChannel unavailable; fall back to localStorage event below.
    }
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
    } catch {
      // Storage blocked.
    }
    // Strip query params so refreshing doesn't replay the banner, then close popup tab if allowed.
    const cleanUrl = window.location.pathname;
    window.history.replaceState({}, '', cleanUrl);
    if (statusParam === 'connected') {
      window.setTimeout(() => {
        try {
          window.close();
        } catch {
          // Browser may block closing non-script-opened tabs.
        }
      }, 600);
    }
  }, [providerParam, statusParam, reasonParam]);

  // Main tab: immediately refresh when callback broadcasts, storage changes, or tab regains focus.
  useEffect(() => {
    let ch: BroadcastChannel | null = null;
    try {
      ch = new BroadcastChannel(CHANNEL_NAME);
      ch.onmessage = (event) => onSync(event.data as IntegrationSyncEvent);
    } catch {
      ch = null;
    }
    const onStorage = (e: StorageEvent) => {
      if (e.key !== STORAGE_KEY || !e.newValue) return;
      try {
        onSync(JSON.parse(e.newValue) as IntegrationSyncEvent);
      } catch {
        onSync();
      }
    };
    const onFocus = () => onSync();
    const onVisible = () => {
      if (document.visibilityState === 'visible') onSync();
    };
    window.addEventListener('storage', onStorage);
    window.addEventListener('focus', onFocus);
    document.addEventListener('visibilitychange', onVisible);
    return () => {
      if (ch) ch.close();
      window.removeEventListener('storage', onStorage);
      window.removeEventListener('focus', onFocus);
      document.removeEventListener('visibilitychange', onVisible);
    };
  }, [onSync]);
}
