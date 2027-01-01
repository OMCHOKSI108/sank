'use client';

import type { ReactNode } from 'react';
import type { CitationItem } from '@/lib/memoryApi';
import { BrandIcon, brandLabel } from './BrandIcon';
import styles from '../chat.module.css';

interface MessageContentProps {
  text: string;
  citations?: CitationItem[];
  onOpenCitation: (citation: CitationItem, index: number) => void;
}

function shortCitationLabel(c: CitationItem): string {
  const raw = c.title || c.container || c.external_item_id || brandLabel(c.source_provider);
  return raw.length > 22 ? `${raw.slice(0, 20)}…` : raw;
}

function renderInline(
  line: string,
  citations: CitationItem[],
  onOpenCitation: (citation: CitationItem, index: number) => void,
  keyPrefix: string
): ReactNode[] {
  const tokenRe = /(\[source=([^,\]]+),\s*id=([^\]]+)\]|\[(\d{1,2})\]|\*\*([^*]+)\*\*|`([^`]+)`)/g;
  const parts: ReactNode[] = [];
  let last = 0;
  let match: RegExpExecArray | null;
  let k = 0;

  while ((match = tokenRe.exec(line)) !== null) {
    if (match.index > last) {
      parts.push(line.slice(last, match.index));
    }
    const [full, , srcProv, srcId, numStr, boldTxt, codeTxt] = match;
    if (srcProv && srcId) {
      const idx = citations.findIndex(
        (c) => c.source_provider === srcProv.trim() && c.external_item_id === srcId.trim()
      );
      if (idx >= 0) {
        const c = citations[idx];
        parts.push(
          <button
            key={`${keyPrefix}-c-${k++}`}
            type="button"
            className={styles.inlineCitePill}
            onClick={() => onOpenCitation(c, idx + 1)}
            title={`Inspect ${brandLabel(c.source_provider)} source`}
          >
            <BrandIcon provider={c.source_provider} size={11} />
            <span>{shortCitationLabel(c)}</span>
          </button>
        );
      } else {
        parts.push(full);
      }
    } else if (numStr) {
      const n = Number(numStr);
      const c = citations[n - 1];
      if (c) {
        parts.push(
          <button
            key={`${keyPrefix}-n-${k++}`}
            type="button"
            className={styles.inlineCitePill}
            onClick={() => onOpenCitation(c, n)}
            title={`Inspect ${brandLabel(c.source_provider)} source`}
          >
            <BrandIcon provider={c.source_provider} size={11} />
            <span>{shortCitationLabel(c)}</span>
          </button>
        );
      } else {
        parts.push(full);
      }
    } else if (boldTxt) {
      parts.push(<strong key={`${keyPrefix}-b-${k++}`}>{boldTxt}</strong>);
    } else if (codeTxt) {
      parts.push(<code key={`${keyPrefix}-cd-${k++}`}>{codeTxt}</code>);
    }
    last = match.index + full.length;
  }

  if (last < line.length) parts.push(line.slice(last));
  return parts;
}

export default function MessageContent({
  text,
  citations = [],
  onOpenCitation,
}: MessageContentProps) {
  if (!text) return null;
  const blocks = text.split(/(```[\s\S]*?```)/g);

  return (
    <div className={styles.mdBody}>
      {blocks.map((block, bIdx) => {
        if (block.startsWith('```') && block.endsWith('```')) {
          const code = block.replace(/^```[^\n]*\n?/, '').replace(/```$/, '');
          return (
            <pre key={`pre-${bIdx}`} className={styles.codeBlock}>
              <code>{code}</code>
            </pre>
          );
        }
        const lines = block.split('\n');
        return (
          <div key={`blk-${bIdx}`} className={styles.mdBlock}>
            {lines.map((line, lIdx) => {
              const trimmed = line.trim();
              if (!trimmed) return <div key={`sp-${lIdx}`} className={styles.mdSpacer} />;
              if (trimmed.startsWith('### ')) {
                return (
                  <h4 key={`h-${lIdx}`} className={styles.mdH}>
                    {renderInline(trimmed.slice(4), citations, onOpenCitation, `${bIdx}-${lIdx}`)}
                  </h4>
                );
              }
              if (trimmed.startsWith('## ') || trimmed.startsWith('# ')) {
                const content = trimmed.replace(/^#{1,2}\s+/, '');
                return (
                  <h3 key={`h-${lIdx}`} className={styles.mdH}>
                    {renderInline(content, citations, onOpenCitation, `${bIdx}-${lIdx}`)}
                  </h3>
                );
              }
              if (/^[-*]\s+/.test(trimmed)) {
                return (
                  <div key={`li-${lIdx}`} className={styles.mdLi}>
                    <span className={styles.mdBullet} aria-hidden="true">•</span>
                    <span>
                      {renderInline(trimmed.replace(/^[-*]\s+/, ''), citations, onOpenCitation, `${bIdx}-${lIdx}`)}
                    </span>
                  </div>
                );
              }
              return (
                <p key={`p-${lIdx}`} className={styles.mdP}>
                  {renderInline(line, citations, onOpenCitation, `${bIdx}-${lIdx}`)}
                </p>
              );
            })}
          </div>
        );
      })}
    </div>
  );
}
