import type { Metadata } from 'next';
import { DemoFormClient } from '@/components/DemoFormClient';

export const metadata: Metadata = {
  title: 'Request a Demo | Sank Work AI',
  description:
    'Schedule a live frontend preview demo of Sank Enterprise Context, Assistant, and Agent Orchestration.',
};

export default function GetADemoPage() {
  return (
    <main className="sank-subpage-shell">
      <div className="sank-subpage-card">
        <p
          style={{
            fontSize: '0.8rem',
            fontWeight: 600,
            letterSpacing: '0.06em',
            textTransform: 'uppercase',
            color: '#000000',
            marginBottom: '0.5rem',
          }}
        >
          Sank Enterprise AI • Demo Preview
        </p>
        <h1 style={{ fontSize: '2.25rem', lineHeight: 1.15, fontWeight: 500, marginBottom: '0.75rem', color: '#000' }}>
          Request a Sank Demo
        </h1>
        <p style={{ fontSize: '1rem', lineHeight: 1.6, color: '#555', maxWidth: '42rem' }}>
          Schedule a tailored walkthrough of Sank Enterprise Context, Assistant, and Agent orchestration.
          (Frontend-only demo preview — no external backend connected.)
        </p>
        <DemoFormClient mode="demo" />
      </div>
    </main>
  );
}
