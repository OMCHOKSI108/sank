import type { ReactNode } from 'react';

export function ProviderIcon({ provider }: { provider: string }): ReactNode {
  switch (provider) {
    case 'notion':
      return (
        <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
          <rect x="2" y="2" width="20" height="20" rx="4" fill="#ffffff" />
          <path
            d="M7.2 7.2h2.4l4.8 7.1V7.2h2.2v9.6h-2.3l-4.9-7.2v7.2H7.2V7.2z"
            fill="#111111"
          />
        </svg>
      );
    case 'slack':
      return (
        <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
          <path d="M6.5 14.5a2 2 0 1 1-2-2h2v2zm1 0a2 2 0 0 1 4 0v5a2 2 0 1 1-4 0v-5z" fill="#E01E5A" />
          <path d="M9.5 6.5a2 2 0 1 1 2-2v2h-2zm0 1a2 2 0 0 1 0 4h-5a2 2 0 1 1 0-4h5z" fill="#36C5F0" />
          <path d="M17.5 9.5a2 2 0 1 1 2 2h-2v-2zm-1 0a2 2 0 0 1-4 0v-5a2 2 0 1 1 4 0v5z" fill="#2EB67D" />
          <path d="M14.5 17.5a2 2 0 1 1-2 2v-2h2zm0-1a2 2 0 0 1 0-4h5a2 2 0 1 1 0 4h-5z" fill="#ECB22E" />
        </svg>
      );
    case 'gmail':
      return (
        <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
          <path d="M3 7.5V18a1.5 1.5 0 0 0 1.5 1.5H7V11l5 3.7L17 11v8.5h2.5A1.5 1.5 0 0 0 21 18V7.5l-9 6.5-9-6.5z" fill="#EA4335" />
          <path d="M3 7.5A1.5 1.5 0 0 1 4.5 6h.7L12 11l6.8-5h.7A1.5 1.5 0 0 1 21 7.5l-9 6.5-9-6.5z" fill="#FBBC05" />
          <path d="M3 7.5V18a1.5 1.5 0 0 0 1.5 1.5H7V11L3 7.5z" fill="#4285F4" />
          <path d="M21 7.5V18a1.5 1.5 0 0 1-1.5 1.5H17V11l4-3.5z" fill="#34A853" />
        </svg>
      );
    case 'outlook':
      return (
        <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
          <rect x="9" y="5" width="12" height="14" rx="2" fill="#0364B8" />
          <path d="M9 9l6 4 6-4" stroke="#50D9FF" strokeWidth="1.5" fill="none" />
          <rect x="3" y="7" width="10" height="10" rx="2" fill="#0078D4" />
          <circle cx="8" cy="12" r="2.6" stroke="#ffffff" strokeWidth="1.6" fill="none" />
        </svg>
      );
    case 'google_drive':
      return (
        <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
          <path d="M8.5 4h7l5.5 9.5h-7L8.5 4z" fill="#FBBC04" />
          <path d="M3 13.5L8.5 4l3.5 6-5.5 9.5L3 13.5z" fill="#0F9D58" />
          <path d="M6.5 19.5l3.5-6H21l-3.5 6H6.5z" fill="#4285F4" />
        </svg>
      );
    case 'sharepoint':
      return (
        <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
          <circle cx="14" cy="9" r="5" fill="#038387" />
          <circle cx="16.5" cy="15.5" r="4" fill="#1BA1E2" />
          <rect x="3" y="7" width="10" height="10" rx="2" fill="#036C70" />
          <path d="M6.5 13.8c0 .8.7 1.2 1.6 1.2.9 0 1.5-.4 1.5-1.1 0-.6-.4-.9-1.3-1.1l-.6-.1c-.5-.1-.7-.3-.7-.6 0-.4.4-.7 1-.7.6 0 1 .3 1.1.7h1c-.1-.9-.9-1.5-2.1-1.5-1.1 0-1.9.6-1.9 1.5 0 .7.5 1.1 1.4 1.3l.6.1c.5.1.7.3.7.6 0 .4-.4.6-.9.6-.6 0-1-.3-1.1-.7H6.5z" fill="#ffffff" />
        </svg>
      );
    default:
      return null;
  }
}
