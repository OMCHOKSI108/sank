import type { ReactNode } from 'react';

export interface BrandMeta {
  id: string;
  label: string;
  mention: string;
}

export const BRAND_META: Record<string, BrandMeta> = {
  slack: { id: 'slack', label: 'Slack', mention: '@slack' },
  clickup: { id: 'clickup', label: 'ClickUp', mention: '@clickup' },
  notion: { id: 'notion', label: 'Notion', mention: '@notion' },
  discord: { id: 'discord', label: 'Discord', mention: '@discord' },
  google_chat: { id: 'google_chat', label: 'Google Chat', mention: '@gchat' },
  google_workspace: { id: 'google_workspace', label: 'Google Workspace', mention: '@gworkspace' },
};

export function brandLabel(provider: string): string {
  return BRAND_META[provider]?.label ?? provider.replace(/_/g, ' ');
}

export function brandMention(provider: string): string {
  return BRAND_META[provider]?.mention ?? `@${provider}`;
}

interface BrandIconProps {
  provider: string;
  size?: number;
  className?: string;
}

/**
 * Renders official brand marks in their original colors (never recolored or grayscaled).
 * Reuses the official Slack SVG already shipped in client/public/images/.
 */
export function BrandIcon({ provider, size = 16, className }: BrandIconProps): ReactNode {
  const style = { flexShrink: 0, display: 'block' as const };

  switch (provider) {
    case 'slack':
      return (
        <img
          src="/images/6127a8_68db8e3409581eef79dba08d_slack-icon.svg"
          alt=""
          width={size}
          height={size}
          style={style}
          className={className}
          aria-hidden="true"
        />
      );
    case 'clickup':
      return (
        <svg viewBox="0 0 24 24" width={size} height={size} style={style} className={className} aria-hidden="true">
          <path d="M4.5 14.5l2.7-2.1c1.4 1.9 3 2.8 4.8 2.8s3.4-.9 4.8-2.8l2.7 2.1C17.4 17.2 14.9 18.5 12 18.5s-5.4-1.3-7.5-4z" fill="#7B68EE" />
          <path d="M12 4.5l6.6 5.6-2.2 2.6L12 9l-4.4 3.7-2.2-2.6L12 4.5z" fill="#FF02F0" />
        </svg>
      );
    case 'notion':
      return (
        <svg viewBox="0 0 24 24" width={size} height={size} style={style} className={className} aria-hidden="true">
          <rect x="2.5" y="2.5" width="19" height="19" rx="4" fill="#FFFFFF" stroke="#000000" strokeWidth="1.4" />
          <path d="M7.5 7.5h2.3l4.6 6.8V7.5h2.1v9h-2.2l-4.7-6.9v6.9H7.5v-9z" fill="#000000" />
        </svg>
      );
    case 'discord':
      return (
        <svg viewBox="0 0 24 24" width={size} height={size} style={style} className={className} aria-hidden="true">
          <path
            d="M19.5 6.3a15.3 15.3 0 0 0-3.8-1.2l-.5 1a14 14 0 0 0-6.4 0l-.5-1a15.3 15.3 0 0 0-3.8 1.2C2.1 9.9 1.5 13.4 1.8 16.9a15.5 15.5 0 0 0 4.6 2.3l1-1.6a9.8 9.8 0 0 1-1.5-.7l.4-.3a11 11 0 0 0 9.4 0l.4.3a9.8 9.8 0 0 1-1.5.7l1 1.6a15.5 15.5 0 0 0 4.6-2.3c.4-4-.6-7.5-2.7-10.6zM9.2 14.5c-.9 0-1.6-.8-1.6-1.8s.7-1.8 1.6-1.8 1.6.8 1.6 1.8-.7 1.8-1.6 1.8zm5.6 0c-.9 0-1.6-.8-1.6-1.8s.7-1.8 1.6-1.8 1.6.8 1.6 1.8-.7 1.8-1.6 1.8z"
            fill="#5865F2"
          />
        </svg>
      );
    case 'google_chat':
      return (
        <svg viewBox="0 0 24 24" width={size} height={size} style={style} className={className} aria-hidden="true">
          <path d="M4 5.5A2.5 2.5 0 0 1 6.5 3h11A2.5 2.5 0 0 1 20 5.5v8a2.5 2.5 0 0 1-2.5 2.5H9l-5 4.5V5.5z" fill="#00AC47" />
          <path d="M7.5 7.5h9v2h-9v-2zm0 3.5h6v2h-6v-2z" fill="#FFFFFF" />
        </svg>
      );
    case 'google_workspace':
      return (
        <svg viewBox="0 0 24 24" width={size} height={size} style={style} className={className} aria-hidden="true">
          <rect x="3" y="3" width="8" height="8" rx="2" fill="#4285F4" />
          <rect x="13" y="3" width="8" height="8" rx="2" fill="#EA4335" />
          <rect x="3" y="13" width="8" height="8" rx="2" fill="#FBBC04" />
          <rect x="13" y="13" width="8" height="8" rx="2" fill="#34A853" />
        </svg>
      );
    default:
      return (
        <img
          src="/logo.png"
          alt=""
          width={size}
          height={size}
          style={{ ...style, objectFit: 'contain' }}
          className={className}
          aria-hidden="true"
        />
      );
  }
}
