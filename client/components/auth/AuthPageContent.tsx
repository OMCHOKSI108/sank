'use client';

import { useEffect, useRef, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { forgotPassword, getAccessToken, getMe, magicLogin, resendVerification, storeSession } from '@/lib/authApi';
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
  const [signInNotice, setSignInNotice] = useState<string | undefined>(
    searchParams.get('verified') === '1' ? 'Email verified! Please sign in.' : undefined
  );
  const inviteToken = searchParams.get('token');
  const [signingInWithLink, setSigningInWithLink] = useState(Boolean(inviteToken));
  const magicHandledRef = useRef(false);

  const isAuthBypass = searchParams.get('verified') === '1' || searchParams.get('invite') === '1' || Boolean(inviteToken);

  useEffect(() => {
    if (!inviteToken || magicHandledRef.current) return;
    // Never discard the resolved session on StrictMode/hydration remount:
    // the backend single-use token is consumed as soon as the POST succeeds.
    magicLogin(inviteToken)
      .then((result) => {
        if (magicHandledRef.current) return;
        magicHandledRef.current = true;
        storeSession(result);
        const nextRoute = result.user.onboarding_complete
          ? '/dashboard'
          : result.user.workspace_id
            ? '/member-setup'
            : '/onboarding';
        router.replace(nextRoute);
      })
      .catch(() => {
        if (magicHandledRef.current) return;
        magicHandledRef.current = true;
        setSigningInWithLink(false);
        setSignInNotice('This one-time sign-in link has already been used or expired. Please sign in with your password.');
      });
  }, [inviteToken, router]);

  useEffect(() => {
    if (isAuthBypass || !getAccessToken()) return;
    let cancelled = false;
    getMe()
      .then((user) => {
        if (!cancelled) {
          const nextRoute = user.onboarding_complete
            ? '/dashboard'
            : user.workspace_id
              ? '/member-setup'
              : '/onboarding';
          router.replace(nextRoute);
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [isAuthBypass, router]);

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
            {signingInWithLink ? (
              <p style={{ textAlign: 'center', color: '#52525b', fontSize: '0.95rem' }}>
                Signing you in…
              </p>
            ) : (
              mode === 'signin' && (
                <SignInForm
                  onSwitchToSignUp={() => setMode('signup')}
                  onForgotPassword={() => setMode('forgot')}
                  initialNotice={signInNotice}
                  initialEmail={searchParams.get('email') || undefined}
                />
              )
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
