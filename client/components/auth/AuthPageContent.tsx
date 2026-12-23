'use client';

import { useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { forgotPassword, getAccessToken, resendVerification } from '@/lib/authApi';
import { AuthFeatureCard } from './AuthFeatureCard';
import { SignUpForm } from './SignUpForm';
import { SignInForm } from './SignInForm';
import { VerifyOtpForm } from './VerifyOtpForm';
import { ForgotPasswordForm } from './ForgotPasswordForm';
import { ResetPasswordForm } from './ResetPasswordForm';
import { FORM_COLUMN_STYLE, FORM_PANE_STYLE, ILLUSTRATION_PANE_STYLE, OUTER_FRAME_STYLE, SPLIT_PAGE_STYLE } from './authStyles';

type AuthMode = 'signup' | 'signin' | 'verify-signup' | 'forgot' | 'verify-reset' | 'reset';

const HEADINGS: Record<AuthMode, string> = {
  signup: 'Create your account',
  signin: 'Log into your account',
  'verify-signup': 'Verify your email',
  forgot: 'Reset your password',
  'verify-reset': 'Enter reset code',
  reset: 'Choose a new password',
};

export function AuthPageContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [mode, setMode] = useState<AuthMode>(searchParams.get('mode') === 'signin' ? 'signin' : 'signup');
  const [pendingEmail, setPendingEmail] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [signInNotice, setSignInNotice] = useState<string | undefined>();

  useEffect(() => {
    if (getAccessToken()) {
      router.replace('/dashboard');
    }
  }, [router]);

  return (
    <main style={OUTER_FRAME_STYLE}>
      <div style={{ ...SPLIT_PAGE_STYLE, gridTemplateColumns: '1fr' }} className="sank-auth-grid">
        <style>{`
          @media (min-width: 900px) {
            .sank-auth-grid { grid-template-columns: 1.1fr 1fr !important; }
          }
        `}</style>

        <div style={ILLUSTRATION_PANE_STYLE}>
          <AuthFeatureCard />
        </div>

        <div style={FORM_PANE_STYLE}>
          <div style={FORM_COLUMN_STYLE}>
            <div style={{ display: 'flex', justifyContent: 'center', marginBottom: '1.5rem' }}>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src="/logo.png" alt="Sank" width={40} height={40} style={{ height: '40px', width: '40px', objectFit: 'contain' }} />
            </div>

            <h1
              style={{
                fontFamily: 'var(--font-pt-serif), serif',
                textAlign: 'center',
                fontSize: '1.6rem',
                fontWeight: 400,
                margin: '0 0 1.75rem',
                color: '#111111',
              }}
            >
              {HEADINGS[mode]}
            </h1>

            {mode === 'signup' && (
              <SignUpForm
                onSwitchToSignIn={() => setMode('signin')}
                onSignedUp={(email) => {
                  setPendingEmail(email);
                  setMode('verify-signup');
                }}
              />
            )}
            {mode === 'signin' && (
              <SignInForm
                onSwitchToSignUp={() => setMode('signup')}
                onForgotPassword={() => setMode('forgot')}
                initialNotice={signInNotice}
              />
            )}
            {mode === 'verify-signup' && (
              <VerifyOtpForm
                email={pendingEmail}
                onResend={() => resendVerification(pendingEmail)}
                onVerified={() => {
                  setSignInNotice('Email verified! Please sign in.');
                  setMode('signin');
                }}
                onBack={() => setMode('signup')}
              />
            )}
            {mode === 'forgot' && (
              <ForgotPasswordForm
                onSubmitted={(email) => {
                  setPendingEmail(email);
                  setMode('verify-reset');
                }}
                onBack={() => setMode('signin')}
              />
            )}
            {mode === 'verify-reset' && (
              <VerifyOtpForm
                email={pendingEmail}
                onResend={() => forgotPassword(pendingEmail)}
                onVerified={(token) => {
                  setResetToken(token ?? '');
                  setMode('reset');
                }}
                onBack={() => setMode('forgot')}
              />
            )}
            {mode === 'reset' && (
              <ResetPasswordForm
                resetToken={resetToken}
                onDone={() => {
                  setSignInNotice('Password reset! Please sign in.');
                  setMode('signin');
                }}
              />
            )}
          </div>
        </div>
      </div>
    </main>
  );
}
