'use client';

import { useEffect, useRef, useState } from 'react';
import { Mic, Plus, Send, Settings } from 'lucide-react';
import AgentGlyph from './AgentGlyph';
import ChatIntegrationIcons from './ChatIntegrationIcons';

interface ChatMessage {
  id: number;
  role: 'user' | 'assistant';
  text: string;
}

const MOCK_REPLIES = [
  "Here's a mock response — Super Agents has no backend wired up yet, so this is placeholder output.",
  'Got it. Once the agent backend is connected, a real response will appear here instead of this mock reply.',
  'Noted. This is a simulated reply so the chat interface can be reviewed before the backend is implemented.',
];

export default function PromptComposer({ onConversationChange }: { onConversationChange?: (active: boolean) => void }) {
  const [tab, setTab] = useState<'ask' | 'agents'>('agents');
  const [value, setValue] = useState('heyy');
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isTyping, setIsTyping] = useState(false);
  const threadRef = useRef<HTMLDivElement>(null);
  const nextId = useRef(0);

  useEffect(() => {
    onConversationChange?.(messages.length > 0);
  }, [messages.length, onConversationChange]);

  useEffect(() => {
    threadRef.current?.scrollTo({ top: threadRef.current.scrollHeight });
  }, [messages, isTyping]);

  const handleSend = () => {
    const text = value.trim();
    if (!text || isTyping) return;
    const reply = MOCK_REPLIES[messages.length % MOCK_REPLIES.length];
    setMessages((prev) => [...prev, { id: nextId.current++, role: 'user', text }]);
    setValue('');
    setIsTyping(true);
    setTimeout(() => {
      setMessages((cur) => [...cur, { id: nextId.current++, role: 'assistant', text: reply }]);
      setIsTyping(false);
    }, 700);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const hasMessages = messages.length > 0;

  return (
    <>
      {!hasMessages && (
        <div className="dash-hero">
          <AgentGlyph size={26} />
          <span className="dash-hero-title">
            Super Agents<span className="dash-hero-tm">™</span>
          </span>
        </div>
      )}

      <div className="dash-tabs">
        <button type="button" className={`dash-tab${tab === 'ask' ? ' is-active' : ''}`} onClick={() => setTab('ask')}>
          <Settings size={14} />
          Ask
        </button>
        <button type="button" className={`dash-tab${tab === 'agents' ? ' is-active' : ''}`} onClick={() => setTab('agents')}>
          <AgentGlyph size={13} />
          Agents
        </button>
      </div>

      {hasMessages && (
        <div className="dash-thread" ref={threadRef}>
          {messages.map((m) => (
            <div key={m.id} className={`dash-bubble-row${m.role === 'user' ? ' is-user' : ''}`}>
              <div className={`dash-bubble${m.role === 'user' ? ' is-user' : ''}`}>{m.text}</div>
            </div>
          ))}
          {isTyping && (
            <div className="dash-bubble-row">
              <div className="dash-bubble is-typing">
                <span />
                <span />
                <span />
              </div>
            </div>
          )}
        </div>
      )}

      <div className="dash-composer-frame">
        <div className="dash-composer">
          <textarea
            className="dash-composer-textarea"
            value={value}
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={handleKeyDown}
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
              <button
                type="button"
                className="dash-send-btn"
                aria-label="Send"
                onClick={handleSend}
                disabled={!value.trim() || isTyping}
              >
                <Send size={15} />
              </button>
            </div>
          </div>
        </div>
      </div>

      <ChatIntegrationIcons />
    </>
  );
}
