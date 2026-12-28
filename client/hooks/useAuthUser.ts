'use client';

import { useEffect, useState, useSyncExternalStore } from 'react';
import { usePathname } from 'next/navigation';
import { getAccessToken, getMe, SESSION_CHANGE_EVENT, type AuthUser } from '@/lib/authApi';

function subscribeToSession(onStoreChange: () => void): () => void {
  window.addEventListener(SESSION_CHANGE_EVENT, onStoreChange);
  window.addEventListener('storage', onStoreChange);
  return () => {
    window.removeEventListener(SESSION_CHANGE_EVENT, onStoreChange);
    window.removeEventListener('storage', onStoreChange);
  };
}

function getSessionSnapshot(): boolean {
  return !!getAccessToken();
}

function getServerSessionSnapshot(): boolean {
  return false;
}

export function useHasAccessToken(): boolean {
  return useSyncExternalStore(subscribeToSession, getSessionSnapshot, getServerSessionSnapshot);
}

export function useAuthUser() {
  const pathname = usePathname();
  const hasToken = useHasAccessToken();
  const [user, setUser] = useState<AuthUser | null>(null);

  useEffect(() => {
    let cancelled = false;

    if (!hasToken) {
      queueMicrotask(() => {
        if (!cancelled) setUser(null);
      });
      return;
    }

    getMe()
      .then((me) => {
        if (!cancelled) setUser(me);
      })
      .catch(() => {
        if (!cancelled) setUser(null);
      });

    return () => {
      cancelled = true;
    };
  }, [pathname, hasToken]);

  return { user, isLoggedIn: !!user, hasToken };
}
