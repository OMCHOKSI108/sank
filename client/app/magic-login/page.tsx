'use client';

import { Suspense, useEffect, useState } from 'react';
import { AlertCircle } from 'lucide-react';
import { useRouter, useSearchParams } from 'next/navigation';
import SyncRingLoader from '@/components/workspace/SyncRingLoader';
import { magicLogin, storeSession } from '@/lib/authApi';

function MagicLoginInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const token = searchParams.get('token');
  const [error, setError] = useState<string | null>(() =>
    token ? null : 'Missing magic login token. Please request a new password reset email.'
  );

  useEffect(() => {
    if (!token) return;
    let cancelled = false;
    magicLogin(token)
      .then((result) => {
        if (cancelled) return;
        storeSession(result);
        const nextRoute = result.user.onboarding_complete
          ? '/dashboard'
          : result.user.workspace_id
            ? '/member-setup'
            : '/onboarding';
        router.replace(nextRoute);
      })
      .catch((err) => {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : 'This magic login link is invalid or expired. Please request a new one.'
          );
        }
      });
    return () => {
      cancelled = true;
    };
  }, [token, router]);

  if (!error) {
    return <SyncRingLoader />;
  }

  return (
    <main
      style={{
        minHeight: '100vh',
        display: 'grid',
        placeItems: 'center',
        padding: '24px',
        background: '#fafafa',
        color: '#18181b',
      }}
    >
      <section
        style={{
          width: 'min(420px, 100%)',
          padding: '32px 28px',
          border: '1px solid #e4e4e7',
          borderRadius: '16px',
          background: '#fff',
          textAlign: 'center',
        }}
      >
        <img
          src="/logo.png"
          alt="Sank"
          width={48}
          height={48}
          style={{ width: 48, height: 48, objectFit: 'contain', margin: '0 auto 16px' }}
        />
        <div
          role="alert"
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: 8,
            padding: '10px 12px',
            borderRadius: '10px',
            border: '1px solid #fecaca',
            background: '#fef2f2',
            color: '#b91c1c',
            fontSize: '14px',
            marginBottom: '18px',
          }}
        >
          <AlertCircle size={16} style={{ flexShrink: 0 }} />
          <span>{error}</span>
        </div>
        <button
          type="button"
          onClick={() => router.replace('/auth?mode=signin')}
          style={{
            height: 40,
            padding: '0 18px',
            border: 0,
            borderRadius: '10px',
            background: '#111',
            color: '#fff',
            font: 'inherit',
            fontSize: '14px',
            fontWeight: 600,
            cursor: 'pointer',
          }}
        >
          Back to Sign in
        </button>
      </section>
    </main>
  );
}

export default function MagicLoginPage() {
  return (
    <Suspense fallback={null}>
      <MagicLoginInner />
    </Suspense>
  );
}
