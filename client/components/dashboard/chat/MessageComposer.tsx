'use client';

import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { ArrowUp, Loader2, RefreshCw, Square } from 'lucide-react';
import type { ActiveMemorySource } from '@/lib/memoryApi';
import { BrandIcon, brandLabel, brandMention } from './BrandIcon';
import styles from '../chat.module.css';

interface MessageComposerProps {
  sources: ActiveMemorySource[];
  loadingSources: boolean;
  disabledProviders: Set<string>;
  syncingProvider: string | null;
  question: string;
  streaming: boolean;
  onQuestionChange: (next: string) => void;
  onToggleProvider: (provider: string) => void;
  onSyncProvider: (provider: string) => void;
  onInspectSync: (provider: string) => void;
  onSend: () => void;
  onStop: () => void;
}

function formatLastSync(iso: string | null): string {
  if (!iso) return 'Not synced yet';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return 'Recently';
  return d.toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
}

export default function MessageComposer({
  sources,
  loadingSources,
  disabledProviders,
  syncingProvider,
  question,
  streaming,
  onQuestionChange,
  onToggleProvider,
  onSyncProvider,
  onInspectSync,
  onSend,
  onStop,
}: MessageComposerProps) {
  const inputRef = useRef<HTMLTextAreaElement | null>(null);
  const [hoveredProvider, setHoveredProvider] = useState<string | null>(null);
  const [mentionQuery, setMentionQuery] = useState<string | null>(null);

  useEffect(() => {
    const el = inputRef.current;
    if (!el) return;
    el.style.height = 'auto';
    el.style.height = `${Math.min(el.scrollHeight, 152)}px`;
  }, [question]);

  const handleChange = (value: string) => {
    onQuestionChange(value);
    const cursor = inputRef.current?.selectionStart ?? value.length;
    const prefix = value.slice(0, cursor);
    const match = /(?:^|\s)@([a-z0-9_]*)$/i.exec(prefix);
    setMentionQuery(match ? match[1].toLowerCase() : null);
  };

  const insertMention = (provider: string) => {
    const tag = `${brandMention(provider)} `;
    const el = inputRef.current;
    const cursor = el?.selectionStart ?? question.length;
    const prefix = question.slice(0, cursor).replace(/@[a-z0-9_]*$/i, tag);
    const suffix = question.slice(cursor);
    onQuestionChange(prefix + suffix);
    setMentionQuery(null);
    if (disabledProviders.has(provider)) onToggleProvider(provider);
    requestAnimationFrame(() => el?.focus());
  };

  const mentionItems =
    mentionQuery === null
      ? []
      : sources.filter((s) => {
          const m = brandMention(s.provider).slice(1).toLowerCase();
          return (
            !mentionQuery ||
            m.includes(mentionQuery) ||
            s.display_name.toLowerCase().includes(mentionQuery)
          );
        });

  return (
    <div className={styles.composerZone}>
      <div className={styles.composerFade} aria-hidden="true" />
      <div className={styles.composerInner}>
        {mentionItems.length > 0 && (
          <div className={styles.mentionPopover} role="listbox" aria-label="Target an app">
            {mentionItems.map((src) => (
              <button
                key={src.provider}
                type="button"
                className={styles.mentionOption}
                onMouseDown={(e) => {
                  e.preventDefault();
                  insertMention(src.provider);
                }}
              >
                <BrandIcon provider={src.provider} size={15} />
                <span className={styles.mentionTag}>{brandMention(src.provider)}</span>
                <span className={styles.mentionName}>{src.display_name}</span>
              </button>
            ))}
          </div>
        )}

        <div className={styles.sourceStrip} aria-label="Source scope controls">
          {loadingSources ? (
            <span className={styles.sourcePillMuted}>
              <Loader2 size={12} className={styles.spin} /> Loading apps…
            </span>
          ) : sources.length === 0 ? (
            <Link href="/member-setup/integrations" className={styles.sourcePillLink}>
              Connect an app in Integrations →
            </Link>
          ) : (
            sources.map((src) => {
              const active = !disabledProviders.has(src.provider);
              const isHover = hoveredProvider === src.provider;
              const isSyncing = syncingProvider === src.provider;
              return (
                <div
                  key={src.provider}
                  className={styles.pillWrap}
                  onMouseEnter={() => setHoveredProvider(src.provider)}
                  onMouseLeave={() => setHoveredProvider(null)}
                >
                  <button
                    type="button"
                    aria-pressed={active}
                    className={`${styles.sourcePill} ${active ? styles.sourcePillActive : styles.sourcePillOff}`}
                    onClick={() => onToggleProvider(src.provider)}
                    title={`${active ? 'Exclude' : 'Include'} ${src.display_name}`}
                  >
                    <BrandIcon provider={src.provider} size={14} />
                    <span>{brandLabel(src.provider)}</span>
                  </button>

                  {isHover && (
                    <div className={styles.pillTooltip} role="tooltip">
                      <div className={styles.tooltipHead}>
                        <BrandIcon provider={src.provider} size={13} />
                        <strong>{src.display_name}</strong>
                      </div>
                      <div className={styles.tooltipMeta}>
                        {src.indexed_chunk_count} indexed · {formatLastSync(src.last_indexed_at)}
                      </div>
                      <div className={styles.tooltipActions}>
                        {src.supports_indexed_memory && (
                          <button
                            type="button"
                            className={styles.tooltipSyncBtn}
                            onClick={() => onSyncProvider(src.provider)}
                            disabled={isSyncing}
                          >
                            <RefreshCw size={11} className={isSyncing ? styles.spin : ''} />
                            <span>{isSyncing ? 'Syncing…' : 'Sync now'}</span>
                          </button>
                        )}
                        <button
                          type="button"
                          className={styles.tooltipInfoBtn}
                          onClick={() => onInspectSync(src.provider)}
                        >
                          Details
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>

        <form
          className={styles.composerBox}
          onSubmit={(e) => {
            e.preventDefault();
            if (!streaming) onSend();
          }}
        >
          <textarea
            ref={inputRef}
            className={styles.composerInput}
            rows={1}
            placeholder="Ask Sank anything or type @ to target Slack, Notion, ClickUp…"
            value={question}
            onChange={(e) => handleChange(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Escape' && mentionQuery !== null) {
                setMentionQuery(null);
              } else if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                if (!streaming) onSend();
              }
            }}
          />
          {streaming ? (
            <button
              type="button"
              className={styles.stopBtn}
              onClick={onStop}
              aria-label="Stop generating"
              title="Stop generating"
            >
              <Square size={12} fill="currentColor" />
            </button>
          ) : (
            <button
              type="submit"
              className={styles.sendBtn}
              disabled={!question.trim()}
              aria-label="Send message"
              title="Send message"
            >
              <ArrowUp size={16} strokeWidth={2.2} />
            </button>
          )}
        </form>
      </div>
    </div>
  );
}
