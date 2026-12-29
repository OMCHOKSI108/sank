'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { HelpCircle } from 'lucide-react';
import { getMe } from '@/lib/authApi';
import TopBar from '@/components/dashboard/TopBar';
import PromptComposer from '@/components/dashboard/PromptComposer';
import AgentCardsRow from '@/components/dashboard/AgentCardsRow';
import CategoryPills from '@/components/dashboard/CategoryPills';
import './dashboard.css';

export default function DashboardPage() {
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const [conversationActive, setConversationActive] = useState(false);

  useEffect(() => {
    let cancelled = false;
    getMe()
      .then((user) => {
        if (cancelled) return;
        if (!user.onboarding_complete) {
          router.replace(user.workspace_id ? '/member-setup' : '/onboarding');
          return;
        }
        setReady(true);
      })
      .catch(() => {
        if (!cancelled) router.replace('/auth?mode=signin');
      });
    return () => {
      cancelled = true;
    };
  }, [router]);

  if (!ready) return null;

  return (
    <div className="dash-shell">
      <TopBar />
      <div className="dash-glow" />

      <div className="dash-main">
        <div className="dash-secondary-actions">
          <button type="button" className="dash-help-link">
            <HelpCircle size={15} />
            Get help
          </button>
          <button type="button" className="dash-scratch-btn">
            Start from scratch
          </button>
        </div>

        <div className={`dash-center-col${conversationActive ? ' is-chatting' : ''}`}>
          <PromptComposer onConversationChange={setConversationActive} />
          {!conversationActive && <AgentCardsRow />}
        </div>
      </div>

      <CategoryPills />
    </div>
  );
}
