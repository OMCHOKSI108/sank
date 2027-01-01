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

function getTokenSnapshot(): string | null {
  return getAccessToken();
}

function getServerTokenSnapshot(): string | null {
  return null;
}

export function useHasAccessToken(): boolean {
  return !!useSyncExternalStore(subscribeToSession, getTokenSnapshot, getServerTokenSnapshot);
}

export function useAuthUser() {
  const pathname = usePathname();
  const token = useSyncExternalStore(subscribeToSession, getTokenSnapshot, getServerTokenSnapshot);
  const [user, setUser] = useState<AuthUser | null>(null);

  useEffect(() => {
    let cancelled = false;

    if (!token) {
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
  }, [pathname, token]);

  return { user, isLoggedIn: !!user, hasToken: !!token };
}
