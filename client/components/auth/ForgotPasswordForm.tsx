'use client';

import { useState } from 'react';
import { AlertCircle, Loader2 } from 'lucide-react';
import { forgotPassword } from '@/lib/authApi';
import { ERROR_NOTICE_STYLE, FORM_STYLE, PILL_INPUT_STYLE, PILL_SUBMIT_STYLE, SWITCH_BUTTON_STYLE, SWITCH_LINK_STYLE } from './authStyles';

interface ForgotPasswordFormProps {
  onSubmitted: (email: string) => void;
  onBack: () => void;
}

export function ForgotPasswordForm({ onSubmitted, onBack }: ForgotPasswordFormProps) {
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canSubmit = email.trim().length > 0;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!canSubmit) {
      setError('Enter your email address.');
      return;
    }
    const trimmed = email.trim().toLowerCase();
    setLoading(true);
    try {
      await forgotPassword(trimmed);
      onSubmitted(trimmed);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not send reset code. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} style={FORM_STYLE}>
      <p style={{ margin: '0 0 0.25rem', fontSize: '0.85rem', color: '#555555', textAlign: 'center' }}>
        Enter your email and we&apos;ll send you a code to reset your password.
      </p>

      {error && (
        <div style={ERROR_NOTICE_STYLE}>
          <AlertCircle size={18} style={{ flexShrink: 0 }} />
          <span>{error}</span>
        </div>
      )}

      <input
        type="email"
        autoComplete="email"
        value={email}
        onChange={(e) => {
          setEmail(e.target.value);
          if (error) setError(null);
        }}
        placeholder="e.g., name@company.com"
        style={PILL_INPUT_STYLE}
        required
      />

      <button
        type="submit"
        disabled={loading || !canSubmit}
        style={{ ...PILL_SUBMIT_STYLE, background: canSubmit ? '#111111' : '#9a9a9a', color: '#ffffff', cursor: canSubmit ? 'pointer' : 'not-allowed' }}
      >
        {loading ? (
          <>
            <Loader2 size={18} style={{ animation: 'spin 0.8s linear infinite' }} />
            <span>Sending...</span>
          </>
        ) : (
          <span>Send reset code</span>
        )}
      </button>

      <div style={SWITCH_LINK_STYLE}>
        <button type="button" onClick={onBack} style={SWITCH_BUTTON_STYLE}>
          Back to sign in
        </button>
      </div>
    </form>
  );
}
