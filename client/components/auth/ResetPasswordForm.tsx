'use client';

import { useState } from 'react';
import { AlertCircle, Eye, EyeOff, Loader2 } from 'lucide-react';
import { resetPassword, validatePassword } from '@/lib/authApi';
import { ERROR_NOTICE_STYLE, FORM_STYLE, PILL_INPUT_STYLE, PILL_SUBMIT_STYLE } from './authStyles';

interface ResetPasswordFormProps {
  resetToken: string;
  onDone: () => void;
}

export function ResetPasswordForm({ resetToken, onDone }: ResetPasswordFormProps) {
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canSubmit = password.length > 0 && confirm.length > 0;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const passwordError = validatePassword(password);
    if (passwordError) {
      setError(passwordError);
      return;
    }
    if (password !== confirm) {
      setError('Passwords do not match.');
      return;
    }

    setLoading(true);
    try {
      await resetPassword(resetToken, password);
      onDone();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not reset password. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} style={FORM_STYLE}>
      {error && (
        <div style={ERROR_NOTICE_STYLE}>
          <AlertCircle size={18} style={{ flexShrink: 0 }} />
          <span>{error}</span>
        </div>
      )}

      <div style={{ position: 'relative' }}>
        <input
          type={showPassword ? 'text' : 'password'}
          autoComplete="new-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="New password"
          style={{ ...PILL_INPUT_STYLE, paddingRight: '2.75rem' }}
          required
        />
        <button
          type="button"
          onClick={() => setShowPassword((v) => !v)}
          aria-label={showPassword ? 'Hide password' : 'Show password'}
          style={{ position: 'absolute', right: '1rem', top: '50%', transform: 'translateY(-50%)', background: 'none', border: 0, padding: 0, display: 'flex', color: '#555555', cursor: 'pointer' }}
        >
          {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
        </button>
      </div>

      <input
        type={showPassword ? 'text' : 'password'}
        autoComplete="new-password"
        value={confirm}
        onChange={(e) => setConfirm(e.target.value)}
        placeholder="Confirm new password"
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
            <span>Resetting...</span>
          </>
        ) : (
          <span>Reset password</span>
        )}
      </button>
    </form>
  );
}
