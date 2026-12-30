import type { ReactNode } from 'react';

export function ProviderIcon({ provider }: { provider: string }): ReactNode {
  switch (provider) {
    case 'notion':
      return (
        <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
          <rect x="2.5" y="2.5" width="19" height="19" rx="4" fill="#E4E4E7" />
          <path
            d="M7.5 7.5h2.3l4.6 6.8V7.5h2.1v9h-2.2l-4.7-6.9v6.9H7.5v-9z"
            fill="#18181B"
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
    case 'outlook':
      return (
        <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
          <rect x="9" y="5" width="12" height="14" rx="2" fill="#0364B8" />
          <path d="M9 9l6 4 6-4" stroke="#50D9FF" strokeWidth="1.5" fill="none" />
          <rect x="3" y="7" width="10" height="10" rx="2" fill="#0078D4" />
          <circle cx="8" cy="12" r="2.6" stroke="#ffffff" strokeWidth="1.6" fill="none" />
        </svg>
      );
    case 'clickup':
      return (
        <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
          <path d="M4.5 14.5l2.7-2.1c1.4 1.9 3 2.8 4.8 2.8s3.4-.9 4.8-2.8l2.7 2.1C17.4 17.2 14.9 18.5 12 18.5s-5.4-1.3-7.5-4z" fill="#8930FD" />
          <path d="M12 4.5l6.6 5.6-2.2 2.6L12 9l-4.4 3.7-2.2-2.6L12 4.5z" fill="#FF02F0" />
        </svg>
      );
    case 'google_chat':
      return (
        <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
          <path d="M4 5.5A2.5 2.5 0 0 1 6.5 3h11A2.5 2.5 0 0 1 20 5.5v8a2.5 2.5 0 0 1-2.5 2.5H9l-5 4.5V5.5z" fill="#00AC47" />
          <path d="M7.5 7.5h9v2h-9v-2zm0 3.5h6v2h-6v-2z" fill="#ffffff" />
        </svg>
      );
    case 'google_workspace':
      return (
        <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
          <rect x="3" y="3" width="8" height="8" rx="2" fill="#4285F4" />
          <rect x="13" y="3" width="8" height="8" rx="2" fill="#EA4335" />
          <rect x="3" y="13" width="8" height="8" rx="2" fill="#FBBC04" />
          <rect x="13" y="13" width="8" height="8" rx="2" fill="#34A853" />
        </svg>
      );
    case 'discord':
      return (
        <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
          <path
            d="M19.5 6.3a15.3 15.3 0 0 0-3.8-1.2l-.5 1a14 14 0 0 0-6.4 0l-.5-1a15.3 15.3 0 0 0-3.8 1.2C2.1 9.9 1.5 13.4 1.8 16.9a15.5 15.5 0 0 0 4.6 2.3l1-1.6a9.8 9.8 0 0 1-1.5-.7l.4-.3a11 11 0 0 0 9.4 0l.4.3a9.8 9.8 0 0 1-1.5.7l1 1.6a15.5 15.5 0 0 0 4.6-2.3c.4-4-.6-7.5-2.7-10.6zM9.2 14.5c-.9 0-1.6-.8-1.6-1.8s.7-1.8 1.6-1.8 1.6.8 1.6 1.8-.7 1.8-1.6 1.8zm5.6 0c-.9 0-1.6-.8-1.6-1.8s.7-1.8 1.6-1.8 1.6.8 1.6 1.8-.7 1.8-1.6 1.8z"
            fill="#5865F2"
          />
        </svg>
      );
    default:
      return null;
  }
}
