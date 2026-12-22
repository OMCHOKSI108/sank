'use client';

import type { CSSProperties } from 'react';
import Link from 'next/link';
import { useSearchParams } from 'next/navigation';
import { CheckCircle2, PlugZap } from 'lucide-react';

const PROVIDER_LABELS: Record<string, string> = {
  discord: 'Discord',
  clickup: 'ClickUp',
  slack: 'Slack',
  gmail: 'Gmail',
  google_drive: 'Google Drive',
};

const CARD_STYLE: CSSProperties = {
  maxWidth: '32rem',
  width: '100%',
  borderRadius: '1rem',
  border: '1px solid rgba(0, 0, 0, 0.12)',
  padding: '2rem',
  background: '#ffffff',
  textAlign: 'center',
};

export default function IntegrationCallbackContent() {
  const params = useSearchParams();
  const providerKey = (params.get('provider') || '').toLowerCase();
  const status = (params.get('status') || '').toLowerCase();
  const providerName = PROVIDER_LABELS[providerKey] || (providerKey ? providerKey : 'Integration');
  const isConnected = status === 'connected';

  return (
    <div style={CARD_STYLE}>
      <div style={{ display: 'flex', justifyContent: 'center', marginBottom: '1rem', color: isConnected ? '#16a34a' : '#000000' }}>
        {isConnected ? <CheckCircle2 size={44} /> : <PlugZap size={44} />}
      </div>
      <h1 style={{ fontSize: '1.75rem', fontWeight: 600, margin: '0 0 0.75rem', color: '#111827' }}>
        {isConnected ? `${providerName} Connected` : 'Integrations'}
      </h1>
      <p style={{ margin: '0 0 1.5rem', color: '#4b5563', lineHeight: 1.6 }}>
        {isConnected
          ? `Your ${providerName} account is now securely linked to Sank. You can safely close this tab or return to the app.`
          : 'Connect external tools like Discord and ClickUp from your Sank workspace to enable secure context and actions.'}
      </p>
      <div style={{ display: 'flex', justifyContent: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
        <Link href="/" className="button-24 is-black w-button">
          Back to Home
        </Link>
        <Link href="/auth?mode=signin" className="button-24 is-secondary w-button">
          Sign in
        </Link>
      </div>
    </div>
  );
}
