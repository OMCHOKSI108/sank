import { Brain, Lock, Search, Workflow } from 'lucide-react';
import { CUSTOMER_LOGOS } from '@/data/industryData';
import { FEATURE_CARD_STYLE } from './authStyles';

const FEATURES = [
  { icon: Workflow, color: '#2563eb', title: 'Enterprise AI Platform', description: "Connect, understand, and act on your company's knowledge." },
  { icon: Search, color: '#16a34a', title: 'Intelligent Search', description: 'Find answers across all your apps, systems, and teams instantly.' },
  { icon: Brain, color: '#7c3aed', title: 'Unified Knowledge', description: 'Centralize fragmented information into actionable insights.' },
  { icon: Lock, color: '#d97706', title: 'Enterprise Security', description: 'Role-based access control, audit logs, and workspace isolation.' },
];

const TRUSTED_BY = CUSTOMER_LOGOS.slice(0, 6);

export function AuthFeatureCard() {
  return (
    <div style={FEATURE_CARD_STYLE}>
      <h2 style={{ margin: '0 0 1.5rem', fontSize: '1.3rem', fontWeight: 500, color: '#111111' }}>
        Enterprise AI for your company&apos;s knowledge
      </h2>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
        {FEATURES.map(({ icon: Icon, color, title, description }) => (
          <div key={title} style={{ display: 'flex', alignItems: 'flex-start', gap: '0.9rem' }}>
            <Icon size={22} color={color} strokeWidth={1.75} style={{ flexShrink: 0, marginTop: '0.15rem' }} />
            <div>
              <h3 style={{ margin: 0, fontSize: '0.9rem', fontWeight: 600, color: '#111111' }}>{title}</h3>
              <p style={{ margin: '0.2rem 0 0', fontSize: '0.82rem', color: '#666666', lineHeight: 1.4 }}>{description}</p>
            </div>
          </div>
        ))}
      </div>

      <div style={{ marginTop: '1.75rem', paddingTop: '1.25rem', borderTop: '1px solid rgba(0,0,0,0.1)' }}>
        <p style={{ margin: '0 0 0.9rem', fontSize: '0.72rem', letterSpacing: '0.08em', textTransform: 'uppercase', color: '#888888' }}>
          Trusted by
        </p>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1.25rem', alignItems: 'center' }}>
          {TRUSTED_BY.map((logo) => (
            // eslint-disable-next-line @next/next/no-img-element
            <img key={logo.alt} src={logo.src} alt={logo.alt} style={{ height: '1.4rem', width: 'auto', objectFit: 'contain', filter: 'brightness(0)' }} />
          ))}
        </div>
      </div>
    </div>
  );
}
