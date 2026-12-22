import type { CSSProperties } from 'react';
import { Suspense } from 'react';
import Link from 'next/link';
import IntegrationCallbackContent from '@/components/integrations/IntegrationCallbackContent';

const PAGE_STYLE: CSSProperties = {
  minHeight: '60vh',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  padding: '6rem 1.5rem',
};

export default function IntegrationsPage() {
  return (
    <main style={PAGE_STYLE}>
      <Suspense
        fallback={
          <div style={{ textAlign: 'center' }}>
            <p>Loading integration status...</p>
            <Link href="/" className="button-24 w-button">
              Back to Home
            </Link>
          </div>
        }
      >
        <IntegrationCallbackContent />
      </Suspense>
    </main>
  );
}
