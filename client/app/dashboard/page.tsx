'use client';

import { useState } from 'react';
import { HelpCircle } from 'lucide-react';
import TopBar from '@/components/dashboard/TopBar';
import PromptComposer from '@/components/dashboard/PromptComposer';
import AgentCardsRow from '@/components/dashboard/AgentCardsRow';
import CategoryPills from '@/components/dashboard/CategoryPills';
import './dashboard.css';

export default function DashboardPage() {
  const [conversationActive, setConversationActive] = useState(false);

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
