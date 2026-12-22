'use client';

import type { CSSProperties, FormEvent } from 'react';
import { useState } from 'react';
import Link from 'next/link';

const LABEL_STYLE: CSSProperties = {
  display: 'block',
  fontSize: '0.9rem',
  fontWeight: 500,
  marginBottom: '0.35rem',
};

const INPUT_STYLE: CSSProperties = {
  width: '100%',
  padding: '0.75rem 1rem',
  borderRadius: '0.5rem',
  border: '1px solid rgba(0,0,0,0.2)',
  fontSize: '0.95rem',
};

const NOTICE_STYLE: CSSProperties = {
  padding: '1.25rem',
  borderRadius: '0.75rem',
  background: '#f4f5ff',
  border: '1px solid rgba(52,60,237,0.2)',
};

const FORM_STYLE: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '1rem',
};

interface FormFieldProps {
  id: string;
  label: string;
  type: 'text' | 'email';
  placeholder: string;
  value: string;
  onChange: (value: string) => void;
}

function FormField({ id, label, type, placeholder, value, onChange }: FormFieldProps) {
  return (
    <div>
      <label htmlFor={id} style={LABEL_STYLE}>
        {label}
      </label>
      <input
        id={id}
        type={type}
        required
        placeholder={placeholder}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        style={INPUT_STYLE}
      />
    </div>
  );
}

export function DemoFormClient({ mode }: { mode: 'demo' | 'signin' }) {
  const [submitted, setSubmitted] = useState(false);
  const [email, setEmail] = useState('');
  const [name, setName] = useState('');
  const [company, setCompany] = useState('');

  const handleSubmit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setSubmitted(true);
  };

  if (mode === 'signin') {
    return (
      <div style={{ maxWidth: '28rem', marginTop: '1.5rem' }}>
        {!submitted ? (
          <form onSubmit={handleSubmit} style={FORM_STYLE}>
            <FormField
              id="sank-work-email"
              label="Work Email"
              type="email"
              placeholder="name@company.com"
              value={email}
              onChange={setEmail}
            />
            <button type="submit" className="button-24 is-black w-button" style={{ width: 'fit-content' }}>
              Continue with SSO (Frontend Preview)
            </button>
          </form>
        ) : (
          <div style={NOTICE_STYLE}>
            <p style={{ margin: 0, fontWeight: 500, color: '#1f1f1f' }}>
              Frontend preview notice: Authentication for <strong>{email}</strong> is not connected to an external
              identity provider or backend in this static UI package.
            </p>
            <div style={{ marginTop: '1rem' }}>
              <Link href="/" className="button-24 w-button">
                Return to Home
              </Link>
            </div>
          </div>
        )}
      </div>
    );
  }

  return (
    <div style={{ maxWidth: '32rem', marginTop: '1.5rem' }}>
      {!submitted ? (
        <form onSubmit={handleSubmit} style={FORM_STYLE}>
          <FormField
            id="sank-demo-name"
            label="Full Name"
            type="text"
            placeholder="Alex Rivera"
            value={name}
            onChange={setName}
          />
          <FormField
            id="sank-demo-email"
            label="Work Email"
            type="email"
            placeholder="alex@company.com"
            value={email}
            onChange={setEmail}
          />
          <FormField
            id="sank-demo-company"
            label="Company"
            type="text"
            placeholder="Acme Corp"
            value={company}
            onChange={setCompany}
          />
          <button type="submit" className="button-24 w-button" style={{ width: 'fit-content' }}>
            Request Demo (Frontend Preview)
          </button>
        </form>
      ) : (
        <div style={NOTICE_STYLE}>
          <p style={{ margin: 0, fontWeight: 500, color: '#1f1f1f' }}>
            Thank you, {name} ({company}). This form runs strictly in the local React UI preview — no external CRM or
            Marketo submission was sent.
          </p>
          <div style={{ marginTop: '1rem' }}>
            <Link href="/" className="button-24 is-black w-button">
              Back to Sank Home
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}
