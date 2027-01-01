'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { getMe, type AuthUser } from '@/lib/authApi';
import TopBar from '@/components/dashboard/TopBar';
import UnifiedChat from '@/components/dashboard/UnifiedChat';
import SyncRingLoader from '@/components/workspace/SyncRingLoader';
import '../dashboard.css';

export default function DashboardChatPage() {
  const router = useRouter();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let cancelled = false;
    getMe()
      .then((me) => {
        if (cancelled) return;
        if (!me.onboarding_complete) {
          router.replace(me.workspace_id ? '/member-setup' : '/onboarding');
          return;
        }
        setUser(me);
        setReady(true);
      })
      .catch(() => {
        if (!cancelled) router.replace('/auth?mode=signin');
      });
    return () => {
      cancelled = true;
    };
  }, [router]);

  if (!ready) return <SyncRingLoader />;

  return (
    <div className="dash-shell dash-chat-shell" data-ui-font="sans">
      <TopBar user={user} />
      <main className="dash-chat-main">
        <UnifiedChat />
      </main>
    </div>
  );
}
