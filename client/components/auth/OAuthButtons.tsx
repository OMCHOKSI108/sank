import { Phone } from 'lucide-react';
import { OAUTH_BUTTON_PRIMARY_STYLE, OAUTH_BUTTON_STYLE } from './authStyles';

function GoogleIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24">
      <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
      <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
      <path fill="#FBBC05" d="M5.84 14.09a6.96 6.96 0 0 1 0-4.18V7.07H2.18a11 11 0 0 0 0 9.86l3.66-2.84z" />
      <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" />
    </svg>
  );
}

function MicrosoftIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 23 23">
      <path fill="#f35325" d="M1 1h10v10H1z" />
      <path fill="#81bc06" d="M12 1h10v10H12z" />
      <path fill="#05a6f0" d="M1 12h10v10H1z" />
      <path fill="#ffba08" d="M12 12h10v10H12z" />
    </svg>
  );
}

function AppleIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="#111111">
      <path d="M16.365 1.43c0 1.14-.52 2.26-1.26 3.08-.8.9-2.1 1.6-3.18 1.5-.13-1.08.45-2.24 1.2-3.02.84-.9 2.26-1.57 3.24-1.56zM20.9 17.1c-.56 1.3-.83 1.88-1.56 3.02-1.02 1.6-2.46 3.6-4.24 3.62-1.58.02-1.98-1.02-4.12-1.01-2.14.01-2.58 1.03-4.16 1.01-1.78-.02-3.14-1.82-4.16-3.42-2.85-4.4-3.15-9.56-1.4-12.32 1.24-1.96 3.2-3.1 5.04-3.1 1.88 0 3.06 1.04 4.6 1.04 1.5 0 2.42-1.04 4.6-1.04 1.64 0 3.38.9 4.62 2.44-4.06 2.24-3.4 8.06.78 9.76z" />
    </svg>
  );
}

const PROVIDERS = [
  { name: 'Google', Icon: GoogleIcon },
  { name: 'Microsoft', Icon: MicrosoftIcon },
  { name: 'Apple', Icon: AppleIcon },
];

interface OAuthButtonsProps {
  onUnavailable: (provider: string) => void;
}

export function OAuthButtons({ onUnavailable }: OAuthButtonsProps) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
      {PROVIDERS.map(({ name, Icon }) => (
        <button
          key={name}
          type="button"
          style={name === 'Google' ? OAUTH_BUTTON_PRIMARY_STYLE : OAUTH_BUTTON_STYLE}
          onClick={() => onUnavailable(name)}
        >
          <Icon />
          <span>Continue with {name}</span>
        </button>
      ))}
      <button type="button" style={OAUTH_BUTTON_STYLE} onClick={() => onUnavailable('phone')}>
        <Phone size={18} />
        <span>Continue with phone</span>
      </button>
    </div>
  );
}
