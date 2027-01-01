'use client';

import { useState } from 'react';
import { Check, ExternalLink, Loader2, Pencil, ShieldAlert, Trash2 } from 'lucide-react';
import {
  discardActionDraft,
  editActionDraft,
  postActionDraft,
  type ActionDraftDTO,
} from '@/lib/chatApi';
import { BrandIcon, brandLabel } from './BrandIcon';
import styles from '../chat.module.css';

interface ActionApprovalCardProps {
  draft: ActionDraftDTO;
  onUpdate: (next: ActionDraftDTO) => void;
}

export default function ActionApprovalCard({ draft, onUpdate }: ActionApprovalCardProps) {
  const [editing, setEditing] = useState(!draft.destination);
  const [destination, setDestination] = useState(draft.destination);
  const [text, setText] = useState(draft.payload_text);
  const [busy, setBusy] = useState<'save' | 'post' | 'discard' | null>(null);
  const [localError, setLocalError] = useState<string | null>(null);
  const [privacyConfirmed, setPrivacyConfirmed] = useState(!draft.privacy_warning);

  if (draft.status === 'posted') {
    const timeLabel = draft.posted_at
      ? new Date(draft.posted_at).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })
      : 'Just now';
    return (
      <div className={styles.actionReceipt} role="status">
        <Check size={14} className={styles.receiptCheck} aria-hidden="true" />
        <BrandIcon provider={draft.provider} size={14} />
        <span>
          <strong>Posted</strong> to {draft.destination} · {timeLabel}
        </span>
        {draft.external_url && (
          <a
            href={draft.external_url}
            target="_blank"
            rel="noopener noreferrer"
            className={styles.receiptLink}
          >
            <span>Open</span>
            <ExternalLink size={11} />
          </a>
        )}
      </div>
    );
  }

  if (draft.status === 'discarded') {
    return (
      <div className={styles.actionCancelled}>
        <BrandIcon provider={draft.provider} size={13} />
        <span>Discarded draft ({draft.action_label})</span>
      </div>
    );
  }

  const handleSave = async (): Promise<ActionDraftDTO | null> => {
    setBusy('save');
    setLocalError(null);
    try {
      const updated = await editActionDraft(draft.id, {
        destination: destination.trim(),
        payload_text: text.trim(),
      });
      onUpdate(updated);
      setEditing(false);
      return updated;
    } catch (err) {
      setLocalError(err instanceof Error ? err.message : 'Could not save draft.');
      return null;
    } finally {
      setBusy(null);
    }
  };

  const handlePost = async () => {
    setLocalError(null);
    const dest = destination.trim();
    const payload = text.trim();
    if (!dest || !payload) {
      setEditing(true);
      setLocalError('Enter a valid destination channel ID (starts with C or G) and message text.');
      return;
    }
    if (dest !== draft.destination || payload !== draft.payload_text) {
      const saved = await handleSave();
      if (!saved) return;
    }
    setBusy('post');
    try {
      onUpdate(await postActionDraft(draft.id));
    } catch (err) {
      setLocalError(err instanceof Error ? err.message : 'Could not post draft.');
    } finally {
      setBusy(null);
    }
  };

  const handleDiscard = async () => {
    setBusy('discard');
    setLocalError(null);
    try {
      onUpdate(await discardActionDraft(draft.id));
    } catch (err) {
      setLocalError(err instanceof Error ? err.message : 'Could not discard draft.');
    } finally {
      setBusy(null);
    }
  };

  const errMsg = localError || draft.error_message;
  const fixHint = draft.error_fix_hint;

  return (
    <section className={styles.actionCard} aria-label={`Draft approval: ${draft.action_label}`}>
      <div className={styles.actionHead}>
        <div className={styles.actionBadge}>
          <BrandIcon provider={draft.provider} size={16} />
          <span>{draft.action_label}</span>
        </div>
        <span className={styles.postingAs}>Posting as: {draft.posting_as}</span>
      </div>

      {draft.privacy_warning && (
        <div className={styles.privacyBanner} role="alert">
          <ShieldAlert size={14} aria-hidden="true" />
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
            <span>{draft.privacy_warning}</span>
            <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontWeight: 500, cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={privacyConfirmed}
                onChange={(e) => setPrivacyConfirmed(e.target.checked)}
              />
              <span>I confirm channel members are allowed to see this message.</span>
            </label>
          </div>
        </div>
      )}

      {editing ? (
        <>
          <label className={styles.actionField}>
            <span>Destination ({brandLabel(draft.provider)} channel ID)</span>
            <input
              type="text"
              value={destination}
              onChange={(e) => setDestination(e.target.value)}
              placeholder="C0123456789"
              disabled={busy !== null}
            />
          </label>
          <label className={styles.actionField}>
            <span>Message</span>
            <textarea
              rows={3}
              value={text}
              onChange={(e) => setText(e.target.value)}
              disabled={busy !== null}
            />
          </label>
        </>
      ) : (
        <div className={styles.draftPreview}>
          <div className={styles.draftDest}>
            To: <strong>{destination || 'No destination yet'}</strong>
          </div>
          <p>{text}</p>
        </div>
      )}

      {errMsg && (
        <div className={styles.actionErrorBox} role="alert">
          <strong>{errMsg}</strong>
          {fixHint && <span>How to fix: {fixHint}</span>}
        </div>
      )}

      <div className={styles.actionFoot}>
        <button
          type="button"
          className={styles.approveBtn}
          onClick={handlePost}
          disabled={busy !== null || !privacyConfirmed}
          title={!privacyConfirmed ? 'Confirm channel privacy before posting' : undefined}
        >
          {busy === 'post' && <Loader2 size={13} className={styles.spin} />}
          <span>{busy === 'post' ? 'Posting…' : 'Post'}</span>
        </button>
        {editing ? (
          <button type="button" className={styles.ghostBtn} onClick={handleSave} disabled={busy !== null}>
            {busy === 'save' ? 'Saving…' : 'Save edit'}
          </button>
        ) : (
          <button type="button" className={styles.ghostBtn} onClick={() => setEditing(true)} disabled={busy !== null}>
            <Pencil size={12} />
            <span>Edit</span>
          </button>
        )}
        <button type="button" className={styles.ghostDangerBtn} onClick={handleDiscard} disabled={busy !== null}>
          <Trash2 size={12} />
          <span>Discard</span>
        </button>
      </div>
    </section>
  );
}
