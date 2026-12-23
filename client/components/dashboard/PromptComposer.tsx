'use client';

import { useState } from 'react';
import { Mic, Plus, Send, Settings } from 'lucide-react';
import AgentGlyph from './AgentGlyph';

export default function PromptComposer() {
  const [tab, setTab] = useState<'ask' | 'agents'>('agents');
  const [value, setValue] = useState('heyy');

  return (
    <>
      <div className="dash-hero">
        <AgentGlyph size={26} />
        <span className="dash-hero-title">
          Super Agents<span className="dash-hero-tm">™</span>
        </span>
      </div>

      <div className="dash-tabs">
        <button type="button" className={`dash-tab${tab === 'ask' ? ' is-active' : ''}`} onClick={() => setTab('ask')}>
          <Settings size={14} />
          Ask
        </button>
        <button
          type="button"
          className={`dash-tab${tab === 'agents' ? ' is-active' : ''}`}
          onClick={() => setTab('agents')}
        >
          <AgentGlyph size={13} />
          Agents
        </button>
      </div>

      <div className="dash-composer-frame">
        <div className="dash-composer">
          <textarea
            className="dash-composer-textarea"
            value={value}
            onChange={(e) => setValue(e.target.value)}
            placeholder="Ask anything or describe a task..."
          />
          <div className="dash-composer-toolbar">
            <button type="button" className="dash-plus-btn" aria-label="Add attachment">
              <Plus size={18} />
            </button>
            <div className="dash-composer-toolbar-right">
              <button type="button" className="dash-mic-btn" aria-label="Voice input">
                <Mic size={17} />
              </button>
              <button type="button" className="dash-send-btn" aria-label="Send">
                <Send size={15} />
              </button>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
