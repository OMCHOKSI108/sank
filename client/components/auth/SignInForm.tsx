'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { AlertCircle, CheckCircle2, Eye, EyeOff, Loader2 } from 'lucide-react';
import { login, storeSession } from '@/lib/authApi';
import { OAuthButtons } from './OAuthButtons';
import {
  DIVIDER_LINE_STYLE,
  DIVIDER_ROW_STYLE,
  DIVIDER_TEXT_STYLE,
  ERROR_NOTICE_STYLE,
  FORM_STYLE,
  PILL_INPUT_STYLE,
  PILL_SUBMIT_STYLE,
  SUCCESS_NOTICE_STYLE,
  SWITCH_BUTTON_STYLE,
  SWITCH_LINK_STYLE,
} from './authStyles';

interface SignInFormProps {
  onSwitchToSignUp: () => void;
  onForgotPassword: () => void;
  initialNotice?: string;
  initialEmail?: string;
}

export function SignInForm({ onSwitchToSignUp, onForgotPassword, initialNotice, initialEmail }: SignInFormProps) {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(initialNotice ?? null);
  const [showPassword, setShowPassword] = useState(false);
  const [data, setData] = useState({ identifier: initialEmail ?? '', password: '' });

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    setData((prev) => ({ ...prev, [name]: value }));
  };

  const canSubmit = data.identifier.trim().length > 0 && data.password.length > 0;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    if (!canSubmit) {
      setError('Email/username and password are required.');
      return;
    }

    setLoading(true);
    try {
      const result = await login({ identifier: data.identifier.trim(), password: data.password });
      storeSession(result);
      setSuccess('Signed in successfully!');
      const nextRoute = result.user.onboarding_complete
        ? '/dashboard'
        : result.user.workspace_id
          ? '/member-setup'
          : '/onboarding';
      setTimeout(() => router.replace(nextRoute), 800);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sign in failed. Please try again.');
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
      {success && (
        <div style={SUCCESS_NOTICE_STYLE}>
          <CheckCircle2 size={18} style={{ flexShrink: 0 }} />
          <span>{success}</span>
        </div>
      )}

      <OAuthButtons onUnavailable={(provider) => setError(`Sign in with ${provider} is coming soon. Please use email for now.`)} />

      <div style={DIVIDER_ROW_STYLE}>
        <span style={DIVIDER_LINE_STYLE} />
        <span style={DIVIDER_TEXT_STYLE}>OR</span>
        <span style={DIVIDER_LINE_STYLE} />
      </div>

      <input
        name="identifier"
        type="text"
        autoComplete="username"
        value={data.identifier}
        onChange={handleChange}
        placeholder="e.g., name@company.com"
        style={PILL_INPUT_STYLE}
        required
      />

      <div style={{ position: 'relative' }}>
        <input
          name="password"
          type={showPassword ? 'text' : 'password'}
          autoComplete="current-password"
          value={data.password}
          onChange={handleChange}
          placeholder="Password"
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

      <div style={{ textAlign: 'right', marginTop: '-0.4rem' }}>
        <button type="button" onClick={onForgotPassword} style={{ ...SWITCH_BUTTON_STYLE, fontWeight: 400, fontSize: '0.82rem' }}>
          Forgot password?
        </button>
      </div>

      <button
        type="submit"
        disabled={loading || !canSubmit}
        style={{ ...PILL_SUBMIT_STYLE, background: canSubmit ? '#111111' : '#9a9a9a', color: '#ffffff', cursor: canSubmit ? 'pointer' : 'not-allowed' }}
      >
        {loading ? (
          <>
            <Loader2 size={18} style={{ animation: 'spin 0.8s linear infinite' }} />
            <span>Signing in...</span>
          </>
        ) : (
          <span>Continue</span>
        )}
      </button>

      <div style={SWITCH_LINK_STYLE}>
        Don&apos;t have an account?{' '}
        <button type="button" onClick={onSwitchToSignUp} style={SWITCH_BUTTON_STYLE}>
          Create one
        </button>
      </div>
    </form>
  );
}
