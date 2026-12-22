'use client';

import { useState } from 'react';
import Link from 'next/link';
import { AlertCircle, Eye, EyeOff, Loader2 } from 'lucide-react';
import { signup, validatePassword } from '@/lib/authApi';
import { OAuthButtons } from './OAuthButtons';
import {
  DIVIDER_LINE_STYLE,
  DIVIDER_ROW_STYLE,
  DIVIDER_TEXT_STYLE,
  ERROR_NOTICE_STYLE,
  FORM_STYLE,
  PILL_INPUT_STYLE,
  PILL_SUBMIT_STYLE,
  SWITCH_BUTTON_STYLE,
  SWITCH_LINK_STYLE,
  TERMS_LINK_STYLE,
  TERMS_ROW_STYLE,
} from './authStyles';

interface SignUpFormProps {
  onSwitchToSignIn: () => void;
  onSignedUp: (email: string) => void;
}

export function SignUpForm({ onSwitchToSignIn, onSignedUp }: SignUpFormProps) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showPassword, setShowPassword] = useState(false);
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [data, setData] = useState({
    first_name: '',
    last_name: '',
    email: '',
    password: '',
    organization_name: '',
  });

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    setData((prev) => ({ ...prev, [name]: value }));
  };

  const canSubmit = data.first_name.trim() && data.last_name.trim() && data.email.trim() && data.password && acceptedTerms;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!data.first_name.trim() || !data.last_name.trim() || !data.email.trim()) {
      setError('First name, last name, and email are required.');
      return;
    }
    if (!acceptedTerms) {
      setError('Please accept the terms of service and privacy policy.');
      return;
    }
    const passwordError = validatePassword(data.password);
    if (passwordError) {
      setError(passwordError);
      return;
    }

    setLoading(true);
    try {
      const email = data.email.trim().toLowerCase();
      await signup({
        first_name: data.first_name.trim(),
        last_name: data.last_name.trim(),
        email,
        password: data.password,
        organization_name: data.organization_name.trim() || null,
      });
      onSignedUp(email);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Signup failed. Please try again.');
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

      <OAuthButtons onUnavailable={(provider) => setError(`Sign up with ${provider} is coming soon. Please use email for now.`)} />

      <div style={DIVIDER_ROW_STYLE}>
        <span style={DIVIDER_LINE_STYLE} />
        <span style={DIVIDER_TEXT_STYLE}>OR</span>
        <span style={DIVIDER_LINE_STYLE} />
      </div>

      <div style={{ display: 'flex', gap: '0.6rem' }}>
        <input name="first_name" type="text" autoComplete="given-name" value={data.first_name} onChange={handleChange} placeholder="First Name" style={PILL_INPUT_STYLE} required />
        <input name="last_name" type="text" autoComplete="family-name" value={data.last_name} onChange={handleChange} placeholder="Last Name" style={PILL_INPUT_STYLE} required />
      </div>

      <input name="email" type="email" autoComplete="email" value={data.email} onChange={handleChange} placeholder="e.g., name@company.com" style={PILL_INPUT_STYLE} required />

      <div style={{ position: 'relative' }}>
        <input
          name="password"
          type={showPassword ? 'text' : 'password'}
          autoComplete="new-password"
          value={data.password}
          onChange={handleChange}
          placeholder="Create Password"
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

      <input name="organization_name" type="text" autoComplete="organization" value={data.organization_name} onChange={handleChange} placeholder="Organization (optional)" style={PILL_INPUT_STYLE} />

      <label style={TERMS_ROW_STYLE}>
        <input type="checkbox" checked={acceptedTerms} onChange={(e) => setAcceptedTerms(e.target.checked)} style={{ marginTop: '0.15rem' }} />
        <span>
          I accept the <Link href="/website-terms" style={TERMS_LINK_STYLE}>terms of service</Link> &{' '}
          <Link href="/privacy" style={TERMS_LINK_STYLE}>privacy policy</Link>
        </span>
      </label>

      <button
        type="submit"
        disabled={loading || !canSubmit}
        style={{ ...PILL_SUBMIT_STYLE, background: canSubmit ? '#111111' : '#9a9a9a', color: '#ffffff', cursor: canSubmit ? 'pointer' : 'not-allowed' }}
      >
        {loading ? (
          <>
            <Loader2 size={18} style={{ animation: 'spin 0.8s linear infinite' }} />
            <span>Creating account...</span>
          </>
        ) : (
          <span>Continue</span>
        )}
      </button>

      <div style={SWITCH_LINK_STYLE}>
        Already have an account?{' '}
        <button type="button" onClick={onSwitchToSignIn} style={SWITCH_BUTTON_STYLE}>
          Sign in
        </button>
      </div>
    </form>
  );
}
