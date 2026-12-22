import type { CSSProperties } from 'react';

export const OUTER_FRAME_STYLE: CSSProperties = {
  minHeight: '100vh',
  background: '#ffffff',
  padding: '14px',
};

export const SPLIT_PAGE_STYLE: CSSProperties = {
  display: 'grid',
  minHeight: 'calc(100vh - 28px)',
  borderRadius: '1.25rem',
  overflow: 'hidden',
};

export const ILLUSTRATION_PANE_STYLE: CSSProperties = {
  position: 'relative',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  minHeight: '28rem',
  padding: '2rem',
  backgroundImage: "url('/images/scene-india-poster.webp')",
  backgroundSize: 'cover',
  backgroundPosition: 'center',
};

export const FEATURE_CARD_STYLE: CSSProperties = {
  width: '76%',
  maxWidth: '34rem',
  background: '#ffffff',
  borderRadius: '1.25rem',
  padding: '2.75rem',
  boxShadow: '0 20px 60px rgba(0,0,0,0.25)',
};

export const FORM_PANE_STYLE: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  padding: '3rem 1.5rem',
  background: '#ffffff',
};

export const FORM_COLUMN_STYLE: CSSProperties = {
  width: '100%',
  maxWidth: '22rem',
};

export const FORM_STYLE: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '0.85rem',
};

export const PILL_INPUT_STYLE: CSSProperties = {
  width: '100%',
  boxSizing: 'border-box',
  padding: '0.85rem 1.25rem',
  borderRadius: '9999px',
  border: '1px solid rgba(0,0,0,0.15)',
  fontSize: '0.9rem',
};

export const OAUTH_BUTTON_STYLE: CSSProperties = {
  width: '100%',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  gap: '0.6rem',
  padding: '0.8rem 1rem',
  borderRadius: '9999px',
  border: '1px solid rgba(0,0,0,0.08)',
  background: '#f1f1f1',
  color: '#111111',
  fontSize: '0.9rem',
  fontWeight: 500,
  cursor: 'pointer',
};

export const OAUTH_BUTTON_PRIMARY_STYLE: CSSProperties = {
  ...OAUTH_BUTTON_STYLE,
  border: '1.5px solid #a3a3a3',
};

export const PILL_SUBMIT_STYLE: CSSProperties = {
  width: '100%',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  gap: '0.5rem',
  padding: '0.85rem 1rem',
  borderRadius: '9999px',
  border: 0,
  fontSize: '0.9rem',
  fontWeight: 600,
};

export const DIVIDER_ROW_STYLE: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '0.75rem',
  margin: '0.25rem 0',
};

export const DIVIDER_LINE_STYLE: CSSProperties = {
  flex: 1,
  height: '1px',
  background: 'rgba(0,0,0,0.12)',
};

export const DIVIDER_TEXT_STYLE: CSSProperties = {
  fontSize: '0.75rem',
  color: '#888888',
  letterSpacing: '0.05em',
};

export const ERROR_NOTICE_STYLE: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '0.6rem',
  padding: '0.85rem 1rem',
  borderRadius: '0.9rem',
  background: '#f5f5f5',
  border: '1px solid rgba(0,0,0,0.16)',
  color: '#1f1f1f',
  fontSize: '0.85rem',
};

export const SUCCESS_NOTICE_STYLE: CSSProperties = {
  ...ERROR_NOTICE_STYLE,
  background: '#111111',
  border: '1px solid #111111',
  color: '#ffffff',
};

export const SWITCH_LINK_STYLE: CSSProperties = {
  textAlign: 'center',
  fontSize: '0.85rem',
  color: '#555555',
};

export const SWITCH_BUTTON_STYLE: CSSProperties = {
  background: 'none',
  border: 0,
  padding: 0,
  font: 'inherit',
  color: '#000000',
  fontWeight: 600,
  cursor: 'pointer',
  textDecoration: 'underline',
};

export const TERMS_ROW_STYLE: CSSProperties = {
  display: 'flex',
  alignItems: 'flex-start',
  gap: '0.5rem',
  fontSize: '0.78rem',
  fontWeight: 400,
  color: '#555555',
  lineHeight: 1.4,
};

export const TERMS_LINK_STYLE: CSSProperties = {
  color: '#111111',
  fontWeight: 400,
  textDecoration: 'underline',
};
