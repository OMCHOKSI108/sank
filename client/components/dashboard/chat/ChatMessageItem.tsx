'use client';

import Link from 'next/link';
import { BookOpen, Check, Copy, RefreshCw, WifiOff } from 'lucide-react';
import type { ActionDraftDTO, FeedbackData } from '@/lib/chatApi';
import type { CitationItem } from '@/lib/memoryApi';
import ActionApprovalCard from './ActionApprovalCard';
import { BrandIcon, brandLabel } from './BrandIcon';
import FeedbackBar from './FeedbackBar';
import MessageContent from './MessageContent';
import SseStatusStepper from './SseStatusStepper';
import type { ChatMessage } from './types';
import styles from '../chat.module.css';

interface ChatMessageItemProps {
  msg: ChatMessage;
  copied: boolean;
  onCopy: () => void;
  onRetry: () => void;
  onReconnect: () => void;
  onOpenCitation: (citation: CitationItem, index: number) => void;
  onInspectSources: (citations: CitationItem[]) => void;
  onUpdateDraft: (updated: ActionDraftDTO) => void;
  onFeedbackSaved: (fb: FeedbackData) => void;
}

export default function ChatMessageItem({
  msg,
  copied,
  onCopy,
  onRetry,
  onReconnect,
  onOpenCitation,
  onInspectSources,
  onUpdateDraft,
  onFeedbackSaved,
}: ChatMessageItemProps) {
  if (msg.role === 'user') {
    return (
      <div className={styles.userRow}>
        <div className={styles.userBubble}>{msg.text}</div>
      </div>
    );
  }

  return (
    <article className={styles.assistantRow}>
      <SseStatusStepper
        routes={msg.routes}
        retrieve={msg.retrieve}
        calcs={msg.calcs}
        streaming={msg.streaming}
        hasText={Boolean(msg.text)}
      />

      {msg.text && (
        <MessageContent
          text={msg.text}
          citations={msg.citations}
          onOpenCitation={onOpenCitation}
        />
      )}

      {!msg.streaming && msg.suggestions && msg.suggestions.length > 0 && (
        <div className={styles.guidanceBox}>
          <strong>Not enough evidence yet</strong>
          <ul>
            {msg.suggestions.map((tip) => (
              <li key={tip}>{tip}</li>
            ))}
          </ul>
          <Link href="/member-setup/integrations" className={styles.guidanceLink}>
            Connect or manage apps →
          </Link>
        </div>
      )}

      {msg.errors?.map((err, idx) => (
        <div key={`err-${idx}`} className={styles.errorCard} role="alert">
          <div className={styles.errorText}>
            <WifiOff size={14} aria-hidden="true" />
            <span>{err.message}</span>
          </div>
          {err.needs_reconnect && err.provider ? (
            <Link href="/member-setup/integrations" className={styles.reconnectBtn}>
              Reconnect {brandLabel(err.provider)}
            </Link>
          ) : (
            !msg.streaming && (
              <button type="button" className={styles.reconnectBtn} onClick={onReconnect}>
                Reconnect
              </button>
            )
          )}
        </div>
      ))}

      {msg.drafts?.map((draft) => (
        <ActionApprovalCard key={draft.id} draft={draft} onUpdate={onUpdateDraft} />
      ))}

      {!msg.streaming && msg.citations && msg.citations.length > 0 && (
        <div className={styles.sourceStripRow}>
          {msg.citations.slice(0, 6).map((c, cIdx) => (
            <span key={`${c.source_provider}-${c.external_item_id}-${cIdx}`} style={{ display: 'inline-flex', alignItems: 'center', gap: 3 }}>
              <button
                type="button"
                className={styles.sourceChipBtn}
                onClick={() => onOpenCitation(c, cIdx + 1)}
              >
                <BrandIcon provider={c.source_provider} size={12} />
                <span>[{cIdx + 1}] {c.title || brandLabel(c.source_provider)}</span>
              </button>
              {c.url && (
                <a
                  href={c.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className={styles.sourceChipBtn}
                  style={{ padding: '4px 6px', textDecoration: 'none' }}
                  aria-label={`Open ${brandLabel(c.source_provider)} source ${cIdx + 1}`}
                  title="Open original"
                >
                  ↗
                </a>
              )}
            </span>
          ))}
        </div>
      )}

      {!msg.streaming && (msg.text || msg.status === 'stopped') && (
        <div className={styles.msgFooter}>
          <div className={styles.msgActions}>
            <button type="button" onClick={onCopy}>
              {copied ? <Check size={12} /> : <Copy size={12} />}
              <span>{copied ? 'Copied' : 'Copy'}</span>
            </button>
            <button type="button" onClick={onRetry}>
              <RefreshCw size={12} />
              <span>Retry</span>
            </button>
            {msg.citations && msg.citations.length > 0 && (
              <button type="button" onClick={() => onInspectSources(msg.citations!)}>
                <BookOpen size={12} />
                <span>Sources ({msg.citations.length})</span>
              </button>
            )}
          </div>
          <FeedbackBar
            messageId={msg.persistedId}
            initial={msg.feedback}
            onSaved={onFeedbackSaved}
          />
        </div>
      )}
    </article>
  );
}
