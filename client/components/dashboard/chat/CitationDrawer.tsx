'use client';

import { useEffect } from 'react';
import { ExternalLink, RefreshCw, X } from 'lucide-react';
import type { ActiveMemorySource, CitationItem } from '@/lib/memoryApi';
import { BrandIcon, brandLabel } from './BrandIcon';
import type { DrawerState } from './types';
import styles from '../chat.module.css';

interface CitationDrawerProps {
  drawer: DrawerState;
  sources: ActiveMemorySource[];
  syncingProvider: string | null;
  onSelectCitation: (citation: CitationItem, index: number) => void;
  onSyncProvider: (provider: string) => void;
  onClose: () => void;
}

function CitationDetail({ citation, index }: { citation: CitationItem; index: number }) {
  return (
    <div className={styles.drawerBody}>
      <div className={styles.drawerBadge}>
        <BrandIcon provider={citation.source_provider} size={15} />
        <span>
          [{index}] {brandLabel(citation.source_provider)}
        </span>
      </div>
      <h3 className={styles.drawerSubTitle}>
        {citation.title || citation.container || citation.external_item_id}
      </h3>
      <dl className={styles.drawerMeta}>
        <div>
          <dt>Origin</dt>
          <dd>{citation.origin}</dd>
        </div>
        {citation.score !== null && (
          <div>
            <dt>Relevance</dt>
            <dd>{citation.score.toFixed(2)}</dd>
          </div>
        )}
        {citation.author && (
          <div>
            <dt>Author</dt>
            <dd>{citation.author}</dd>
          </div>
        )}
        {citation.timestamp && (
          <div>
            <dt>Updated</dt>
            <dd>{citation.timestamp}</dd>
          </div>
        )}
        <div>
          <dt>Source ID</dt>
          <dd className={styles.mono}>{citation.external_item_id}</dd>
        </div>
      </dl>
      <div className={styles.drawerSnippet}>{citation.snippet}</div>
      {citation.url && (
        <a
          href={citation.url}
          target="_blank"
          rel="noopener noreferrer"
          className={styles.drawerExternal}
        >
          <span>Open in {brandLabel(citation.source_provider)}</span>
          <ExternalLink size={13} />
        </a>
      )}
    </div>
  );
}

export default function CitationDrawer({
  drawer,
  sources,
  syncingProvider,
  onSelectCitation,
  onSyncProvider,
  onClose,
}: CitationDrawerProps) {
  useEffect(() => {
    if (!drawer) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [drawer, onClose]);

  if (!drawer) return null;

  const heading =
    drawer.kind === 'citation'
      ? 'Source excerpt'
      : drawer.kind === 'sources'
        ? `All sources (${drawer.citations.length})`
        : 'Integration status';

  const syncSource =
    drawer.kind === 'sync' ? sources.find((s) => s.provider === drawer.provider) : null;

  return (
    <aside className={styles.drawer} aria-label={heading}>
      <div className={styles.drawerHead}>
        <h2>{heading}</h2>
        <button type="button" className={styles.iconBtn} onClick={onClose} aria-label="Close panel">
          <X size={15} />
        </button>
      </div>

      {drawer.kind === 'citation' && (
        <CitationDetail citation={drawer.citation} index={drawer.index} />
      )}

      {drawer.kind === 'sources' && (
        <div className={styles.drawerBody}>
          {drawer.citations.map((c, idx) => (
            <button
              key={`${c.source_provider}-${c.external_item_id}-${idx}`}
              type="button"
              className={styles.drawerListCard}
              onClick={() => onSelectCitation(c, idx + 1)}
            >
              <div className={styles.drawerBadge}>
                <BrandIcon provider={c.source_provider} size={13} />
                <span>
                  [{idx + 1}] {c.title || brandLabel(c.source_provider)}
                </span>
              </div>
              <p>{c.snippet.slice(0, 140)}{c.snippet.length > 140 ? '…' : ''}</p>
            </button>
          ))}
        </div>
      )}

      {drawer.kind === 'sync' && syncSource && (
        <div className={styles.drawerBody}>
          <div className={styles.drawerBadge}>
            <BrandIcon provider={syncSource.provider} size={18} />
            <strong>{syncSource.display_name}</strong>
          </div>
          <p className={styles.drawerDesc}>{syncSource.description}</p>
          <dl className={styles.drawerMeta}>
            <div>
              <dt>Indexed chunks</dt>
              <dd>{syncSource.indexed_chunk_count}</dd>
            </div>
            <div>
              <dt>Live fetch</dt>
              <dd>{syncSource.supports_live_fetch ? 'Enabled' : 'Disabled'}</dd>
            </div>
            <div>
              <dt>Last synced</dt>
              <dd>
                {syncSource.last_indexed_at
                  ? new Date(syncSource.last_indexed_at).toLocaleString()
                  : 'Never'}
              </dd>
            </div>
          </dl>
          {syncSource.supports_indexed_memory && (
            <button
              type="button"
              className={styles.approveBtn}
              onClick={() => onSyncProvider(syncSource.provider)}
              disabled={syncingProvider === syncSource.provider}
            >
              <RefreshCw
                size={13}
                className={syncingProvider === syncSource.provider ? styles.spin : ''}
              />
              <span>{syncingProvider === syncSource.provider ? 'Syncing…' : 'Sync now'}</span>
            </button>
          )}
        </div>
      )}
    </aside>
  );
}
