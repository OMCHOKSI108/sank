'use client';

import { useState } from 'react';
import { ThumbsDown, ThumbsUp } from 'lucide-react';
import { saveMessageFeedback, type FeedbackData, type FeedbackReason } from '@/lib/chatApi';
import styles from '../chat.module.css';

const REASONS: Array<{ id: FeedbackReason; label: string }> = [
  { id: 'wrong', label: 'Wrong' },
  { id: 'outdated', label: 'Outdated' },
  { id: 'missing_source', label: 'Missing source' },
  { id: 'too_slow', label: 'Too slow' },
];

interface FeedbackBarProps {
  messageId?: string;
  initial?: FeedbackData | null;
  onSaved?: (fb: FeedbackData) => void;
}

export default function FeedbackBar({ messageId, initial, onSaved }: FeedbackBarProps) {
  const [rating, setRating] = useState<'up' | 'down' | null>(initial?.rating ?? null);
  const [reasons, setReasons] = useState<string[]>(initial?.reasons ?? []);
  const [showReasons, setShowReasons] = useState(false);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState(false);

  if (!messageId) return null;

  const persist = async (nextRating: 'up' | 'down', nextReasons: string[]) => {
    setSaving(true);
    try {
      const res = await saveMessageFeedback(
        messageId,
        nextRating,
        nextReasons as FeedbackReason[]
      );
      setRating(res.rating);
      setReasons(res.reasons);
      onSaved?.(res);
      setSavedMsg(true);
      window.setTimeout(() => setSavedMsg(false), 1800);
    } finally {
      setSaving(false);
    }
  };

  const handleThumb = (target: 'up' | 'down') => {
    if (target === 'down') {
      setRating('down');
      setShowReasons(true);
      void persist('down', reasons);
    } else {
      setRating('up');
      setReasons([]);
      setShowReasons(false);
      void persist('up', []);
    }
  };

  const toggleReason = (id: FeedbackReason) => {
    const next = reasons.includes(id) ? reasons.filter((r) => r !== id) : [...reasons, id];
    setReasons(next);
    void persist('down', next);
  };

  return (
    <div className={styles.feedbackWrap}>
      <div className={styles.feedbackBtns}>
        <button
          type="button"
          className={`${styles.thumbBtn} ${rating === 'up' ? styles.thumbActive : ''}`}
          onClick={() => handleThumb('up')}
          disabled={saving}
          aria-pressed={rating === 'up'}
          aria-label="Helpful answer"
          title="Helpful"
        >
          <ThumbsUp size={12} />
        </button>
        <button
          type="button"
          className={`${styles.thumbBtn} ${rating === 'down' ? styles.thumbActive : ''}`}
          onClick={() => handleThumb('down')}
          disabled={saving}
          aria-pressed={rating === 'down'}
          aria-label="Unhelpful answer"
          title="Needs work"
        >
          <ThumbsDown size={12} />
        </button>
        {savedMsg && <span className={styles.feedbackSaved}>Saved</span>}
      </div>

      {showReasons && rating === 'down' && (
        <div className={styles.reasonRow} role="group" aria-label="Optional feedback reasons">
          {REASONS.map((r) => {
            const active = reasons.includes(r.id);
            return (
              <button
                key={r.id}
                type="button"
                className={`${styles.reasonChip} ${active ? styles.reasonChipActive : ''}`}
                onClick={() => toggleReason(r.id)}
                aria-pressed={active}
              >
                {r.label}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
