'use client';

import { useState } from 'react';
import { Calculator, ChevronDown, ChevronRight, Loader2 } from 'lucide-react';
import { BrandIcon, brandLabel } from './BrandIcon';
import type { CalcEventItem, RetrieveEventState, RouteSelectionEvent } from './types';
import styles from '../chat.module.css';

interface SseStatusStepperProps {
  routes?: RouteSelectionEvent[];
  retrieve?: RetrieveEventState;
  calcs?: CalcEventItem[];
  streaming?: boolean;
  hasText: boolean;
}

export default function SseStatusStepper({
  routes = [],
  retrieve,
  calcs = [],
  streaming = false,
  hasText,
}: SseStatusStepperProps) {
  const [expanded, setExpanded] = useState(false);

  const hasRoute = routes.length > 0;
  const hasRetrieve = retrieve && retrieve.phase !== 'idle';
  if (!hasRoute && !hasRetrieve && calcs.length === 0 && !streaming) return null;

  const isRunning = streaming && !hasText;
  const isCollapsed = hasText && !expanded && retrieve?.phase === 'done';
  const elapsedLabel =
    retrieve?.elapsedMs !== null && retrieve?.elapsedMs !== undefined
      ? ` · ${(retrieve.elapsedMs / 1000).toFixed(1)}s`
      : '';

  return (
    <div className={styles.stepperWrap}>
      {isRunning && !hasRoute && (
        <div className={styles.routeLine}>
          <Loader2 size={12} className={styles.spin} />
          <span>Routing across connected workspace tools…</span>
        </div>
      )}

      {hasRoute && !isCollapsed && (
        <div className={styles.routeLine}>
          <span className={styles.routeLabel}>Selected:</span>
          {routes.map((r) => (
            <span key={`${r.provider}-${r.mode}`} className={styles.routeChip}>
              <BrandIcon provider={r.provider} size={13} />
              <span>{brandLabel(r.provider)}</span>
              <span className={styles.routeMode}>{r.mode}</span>
            </span>
          ))}
        </div>
      )}

      {hasRetrieve && (
        <div className={styles.retrieveBlock}>
          <button
            type="button"
            className={styles.retrieveToggle}
            onClick={() => setExpanded((cur) => !cur)}
            disabled={retrieve.phase === 'running'}
          >
            {retrieve.phase === 'running' ? (
              <Loader2 size={12} className={styles.spin} />
            ) : expanded || isCollapsed ? (
              expanded ? <ChevronDown size={12} /> : <ChevronRight size={12} />
            ) : (
              <ChevronDown size={12} />
            )}
            <span>
              {retrieve.phase === 'running'
                ? `Checking ${retrieve.sources.map((s) => `${brandLabel(s.provider)} (${s.mode})`).join(' & ')}…`
                : `Searched ${retrieve.sources.length} source${retrieve.sources.length === 1 ? '' : 's'} · ${retrieve.totalChunks} chunk${retrieve.totalChunks === 1 ? '' : 's'}${elapsedLabel}`}
            </span>
          </button>

          {(expanded || (retrieve.phase === 'running' && retrieve.sources.length > 0)) && (
            <div className={styles.retrieveDetails}>
              {retrieve.sources.map((s) => (
                <div key={`${s.provider}-${s.mode}`} className={styles.retrieveRow}>
                  <BrandIcon provider={s.provider} size={13} />
                  <span className={styles.retrieveName}>{brandLabel(s.provider)}</span>
                  <span className={styles.routeMode}>{s.mode}</span>
                  {retrieve.phase === 'done' && (
                    <span className={styles.retrieveCount}>
                      {s.indexed_hits ?? 0} idx / {s.live_hits ?? 0} live
                    </span>
                  )}
                  {s.error && <span className={styles.retrieveErr}>{s.error}</span>}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {calcs.map((c, idx) => (
        <div key={`${c.expression}-${idx}`} className={styles.calcPill}>
          <Calculator size={12} aria-hidden="true" />
          <span>
            Verified calculation: <code>{c.expression}</code> = <strong>{c.result}</strong>
          </span>
        </div>
      ))}
    </div>
  );
}
