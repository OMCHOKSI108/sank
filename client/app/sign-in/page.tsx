import type { Metadata } from 'next';
import { DemoFormClient } from '@/components/DemoFormClient';

export const metadata: Metadata = {
  title: 'Sign in | Sank',
  description: 'Sign in to your Sank enterprise workspace (frontend UI preview).',
};

export default function SignInPage() {
  return (
    <main className="sank-subpage-shell">
      <div className="sank-subpage-card">
        <p
          style={{
            fontSize: '0.8rem',
            fontWeight: 600,
            letterSpacing: '0.06em',
            textTransform: 'uppercase',
            color: '#343ced',
            marginBottom: '0.5rem',
          }}
        >
          Sank Enterprise AI • Authentication Preview
        </p>
        <h1 style={{ fontSize: '2.25rem', lineHeight: 1.15, fontWeight: 500, marginBottom: '0.75rem', color: '#000' }}>
          Sign in to Sank
        </h1>
        <p style={{ fontSize: '1rem', lineHeight: 1.6, color: '#555', maxWidth: '42rem' }}>
          Access your organization workspace with enterprise SSO. (Frontend-only UI stub — external auth providers
          are disabled in this package.)
        </p>
        <DemoFormClient mode="signin" />
      </div>
    </main>
  );
}
