'use client';

import { useEffect, useRef } from 'react';
import { Clock, PanelLeftClose, Plus, Search, Trash2 } from 'lucide-react';
import type { ActionDraftDTO, ChatMetrics, ChatThreadSummary, HistoryFilter } from '@/lib/chatApi';
import { BrandIcon, brandLabel } from './BrandIcon';
import styles from '../chat.module.css';

interface ChatSidebarProps {
  open: boolean;
  loading: boolean;
  threads: ChatThreadSummary[];
  pendingDrafts: ActionDraftDTO[];
  metrics: ChatMetrics | null;
  activeThreadId: string;
  filter: HistoryFilter;
  search: string;
  onFilterChange: (next: HistoryFilter) => void;
  onSearchChange: (next: string) => void;
  onSelectThread: (id: string) => void;
  onNewChat: () => void;
  onDeleteThread: (id: string) => void;
  onClose: () => void;
}

const FILTER_TABS: Array<{ id: HistoryFilter; label: string }> = [
  { id: 'all', label: 'All' },
  { id: 'web', label: 'Web' },
  { id: 'in_app', label: 'In-app' },
];

function groupByDate(items: ChatThreadSummary[]) {
  const now = new Date();
  const startToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  const day = 86_400_000;
  const buckets: Array<{ label: string; rows: ChatThreadSummary[] }> = [
    { label: 'Today', rows: [] },
    { label: 'Yesterday', rows: [] },
    { label: 'Previous 7 days', rows: [] },
    { label: 'Older', rows: [] },
  ];
  for (const t of items) {
    const ts = new Date(t.updated_at).getTime();
    if (ts >= startToday) buckets[0].rows.push(t);
    else if (ts >= startToday - day) buckets[1].rows.push(t);
    else if (ts >= startToday - 7 * day) buckets[2].rows.push(t);
    else buckets[3].rows.push(t);
  }
  return buckets.filter((b) => b.rows.length > 0);
}

export default function ChatSidebar({
  open,
  loading,
  threads,
  pendingDrafts,
  metrics,
  activeThreadId,
  filter,
  search,
  onFilterChange,
  onSearchChange,
  onSelectThread,
  onNewChat,
  onDeleteThread,
  onClose,
}: ChatSidebarProps) {
  const searchRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        searchRef.current?.focus();
      } else if (e.key === 'Escape' && open && window.innerWidth <= 960) {
        onClose();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  if (!open) return null;
  const groups = groupByDate(threads);

  return (
    <aside className={styles.sidebar} aria-label="Chat history">
      <div className={styles.sidebarHead}>
        <button type="button" className={styles.newChatBtn} onClick={onNewChat}>
          <Plus size={14} aria-hidden="true" />
          <span>New chat</span>
        </button>
        <button
          type="button"
          className={styles.iconBtn}
          onClick={onClose}
          title="Close history"
          aria-label="Close history"
        >
          <PanelLeftClose size={15} />
        </button>
      </div>

      <div className={styles.searchWrap}>
        <Search size={13} className={styles.searchIcon} aria-hidden="true" />
        <input
          ref={searchRef}
          type="search"
          className={styles.searchInput}
          placeholder="Search history…"
          value={search}
          onChange={(e) => onSearchChange(e.target.value)}
          aria-label="Search chat history"
        />
        <kbd className={styles.searchKbd}>⌘K</kbd>
      </div>

      <div className={styles.filterTabs} role="tablist" aria-label="Thread origin filter">
        {FILTER_TABS.map((tab) => (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={filter === tab.id}
            className={`${styles.filterTab} ${filter === tab.id ? styles.filterTabActive : ''}`}
            onClick={() => onFilterChange(tab.id)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {pendingDrafts.length > 0 && (
        <section className={styles.approvalPinned} aria-label="Needs your approval">
          <div className={styles.approvalPinnedHead}>
            <Clock size={12} aria-hidden="true" />
            <span>Needs your approval ({pendingDrafts.length})</span>
          </div>
          {pendingDrafts.map((d) => (
            <button
              key={d.id}
              type="button"
              className={styles.approvalItem}
              onClick={() => onSelectThread(d.thread_id)}
            >
              <BrandIcon provider={d.provider} size={13} />
              <span className={styles.approvalText}>
                {d.destination || brandLabel(d.provider)}: {d.payload_text.slice(0, 32)}
              </span>
            </button>
          ))}
        </section>
      )}

      <div className={styles.threadList}>
        {loading ? (
          <p className={styles.sidebarEmpty}>Loading history…</p>
        ) : groups.length === 0 ? (
          <p className={styles.sidebarEmpty}>
            {search.trim()
              ? 'No matching conversations. Try another keyword.'
              : filter === 'in_app'
                ? 'In-app threads from Slack, Discord, or Google Chat appear here automatically.'
                : 'No chats yet. Pick a starter card or ask a question.'}
          </p>
        ) : (
          groups.map((g) => (
            <div key={g.label} className={styles.threadGroup}>
              <div className={styles.threadGroupLabel}>{g.label}</div>
              {g.rows.map((t) => (
                <div
                  key={t.id}
                  className={`${styles.threadRow} ${t.id === activeThreadId ? styles.threadRowActive : ''}`}
                >
                  <button
                    type="button"
                    className={styles.threadBtn}
                    onClick={() => onSelectThread(t.id)}
                  >
                    <BrandIcon provider={t.origin} size={14} />
                    <span className={styles.threadTitle}>{t.title}</span>
                    {t.has_pending_action && (
                      <span className={styles.actionDot} title="Needs your approval" />
                    )}
                  </button>
                  <button
                    type="button"
                    className={styles.threadDelBtn}
                    onClick={() => onDeleteThread(t.id)}
                    aria-label={`Delete ${t.title}`}
                    title="Delete chat"
                  >
                    <Trash2 size={12} />
                  </button>
                </div>
              ))}
            </div>
          ))
        )}
      </div>

      {metrics && metrics.total_answers > 0 && (
        <div className={styles.metricsFoot} aria-label="Chat quality metrics">
          <span>
            👍 {metrics.thumbs_up_rate !== null ? `${Math.round(metrics.thumbs_up_rate * 100)}%` : '—'}
          </span>
          <span>
            Retry {metrics.retry_rate !== null ? `${Math.round(metrics.retry_rate * 100)}%` : '—'}
          </span>
          <span>
            TTFT {metrics.avg_ttft_ms !== null ? `${Math.round(metrics.avg_ttft_ms)}ms` : '—'}
          </span>
          {metrics.failed_posts > 0 && <span>⚠ {metrics.failed_posts} failed</span>}
        </div>
      )}
    </aside>
  );
}
