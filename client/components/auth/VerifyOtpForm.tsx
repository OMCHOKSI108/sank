'use client';

import { useState } from 'react';
import { AlertCircle, CheckCircle2, Loader2 } from 'lucide-react';
import { verifyOtp } from '@/lib/authApi';
import {
  ERROR_NOTICE_STYLE,
  FORM_STYLE,
  PILL_INPUT_STYLE,
  PILL_SUBMIT_STYLE,
  SUCCESS_NOTICE_STYLE,
  SWITCH_BUTTON_STYLE,
  SWITCH_LINK_STYLE,
} from './authStyles';

interface VerifyOtpFormProps {
  email: string;
  onVerified: (resetToken: string | null) => void;
  onResend: () => Promise<unknown>;
  onBack: () => void;
}

export function VerifyOtpForm({ email, onVerified, onResend, onBack }: VerifyOtpFormProps) {
  const [otp, setOtp] = useState('');
  const [loading, setLoading] = useState(false);
  const [resending, setResending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const canSubmit = /^\d{6}$/.test(otp);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!canSubmit) {
      setError('Enter the 6-digit code we sent to your email.');
      return;
    }
    setLoading(true);
    try {
      const result = await verifyOtp(email, otp);
      onVerified(result.reset_token ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Verification failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleResend = async () => {
    setError(null);
    setNotice(null);
    setResending(true);
    try {
      await onResend();
      setNotice('A new code has been sent.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not resend the code.');
    } finally {
      setResending(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} style={FORM_STYLE}>
      <p style={{ margin: '0 0 0.25rem', fontSize: '0.85rem', color: '#555555', textAlign: 'center' }}>
        Enter the 6-digit code sent to <strong>{email}</strong>
      </p>

      {error && (
        <div style={ERROR_NOTICE_STYLE}>
          <AlertCircle size={18} style={{ flexShrink: 0 }} />
          <span>{error}</span>
        </div>
      )}
      {notice && (
        <div style={SUCCESS_NOTICE_STYLE}>
          <CheckCircle2 size={18} style={{ flexShrink: 0 }} />
          <span>{notice}</span>
        </div>
      )}

      <input
        type="text"
        inputMode="numeric"
        autoComplete="one-time-code"
        maxLength={6}
        value={otp}
        onChange={(e) => setOtp(e.target.value.replace(/\D/g, ''))}
        placeholder="000000"
        style={{ ...PILL_INPUT_STYLE, textAlign: 'center', letterSpacing: '0.4em', fontSize: '1.1rem' }}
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
            <span>Verifying...</span>
          </>
        ) : (
          <span>Verify</span>
        )}
      </button>

      <div style={SWITCH_LINK_STYLE}>
        Didn&apos;t get a code?{' '}
        <button type="button" onClick={handleResend} disabled={resending} style={SWITCH_BUTTON_STYLE}>
          {resending ? 'Resending...' : 'Resend'}
        </button>
      </div>

      <div style={SWITCH_LINK_STYLE}>
        <button type="button" onClick={onBack} style={SWITCH_BUTTON_STYLE}>
          Back
        </button>
      </div>
    </form>
  );
}
