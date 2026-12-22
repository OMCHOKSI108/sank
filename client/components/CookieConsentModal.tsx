'use client';

import { useEffect, useState } from 'react';
import { X } from 'lucide-react';

interface CookieConsentModalProps {
  open: boolean;
  onClose: () => void;
}

export default function CookieConsentModal({ open, onClose }: CookieConsentModalProps) {
  const [analyticsConsent, setAnalyticsConsent] = useState(false);
  const [personalizationConsent, setPersonalizationConsent] = useState(false);
  const [savedNotice, setSavedNotice] = useState(false);

  useEffect(() => {
    if (!open) return;
    document.body.classList.add('no-scroll');
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => {
      document.body.classList.remove('no-scroll');
      window.removeEventListener('keydown', onKey);
    };
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="sank-modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="Cookie Preferences"
      onClick={onClose}
    >
      <div className="sank-consent-card" onClick={(e) => e.stopPropagation()}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
          <h3 style={{ margin: 0, fontSize: '1.25rem', fontWeight: 600 }}>Cookie Preferences</h3>
          <button
            type="button"
            aria-label="Close cookie preferences"
            onClick={onClose}
            style={{ background: 'transparent', border: 0, cursor: 'pointer', color: '#1f1f1f' }}
          >
            <X size={20} />
          </button>
        </div>
        <p style={{ fontSize: '0.92rem', color: '#555', marginBottom: '1.25rem', lineHeight: 1.5 }}>
          Frontend-only privacy preview. No external tracking scripts or analytics cookies are active in this Sank
          Next.js application.
        </p>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', marginBottom: '1.5rem' }}>
          <label style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span>Strictly Necessary (Session UI)</span>
            <input type="checkbox" checked disabled />
          </label>
          <label style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', cursor: 'pointer' }}>
            <span>Product Analytics</span>
            <input
              type="checkbox"
              checked={analyticsConsent}
              onChange={(e) => {
                setAnalyticsConsent(e.target.checked);
                setSavedNotice(false);
              }}
            />
          </label>
          <label style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', cursor: 'pointer' }}>
            <span>Personalization</span>
            <input
              type="checkbox"
              checked={personalizationConsent}
              onChange={(e) => {
                setPersonalizationConsent(e.target.checked);
                setSavedNotice(false);
              }}
            />
          </label>
        </div>
        {savedNotice && (
          <p style={{ fontSize: '0.85rem', color: '#343ced', marginBottom: '0.75rem' }}>
            Preferences updated locally in your browser session.
          </p>
        )}
        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem' }}>
          <button
            type="button"
            className="button-24 is-secondary w-button"
            onClick={() => setSavedNotice(true)}
          >
            Save Preferences
          </button>
          <button
            type="button"
            className="button-24 is-black w-button"
            onClick={() => {
              setAnalyticsConsent(true);
              setPersonalizationConsent(true);
              setSavedNotice(true);
            }}
          >
            Accept All
          </button>
        </div>
      </div>
    </div>
  );
}
