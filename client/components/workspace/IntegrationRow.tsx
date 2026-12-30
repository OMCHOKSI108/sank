'use client';

import { ExternalLink, Loader2, MoreHorizontal, RotateCw, Unplug } from 'lucide-react';
import type { PlatformItem, ProviderId, UiState } from './integrationCatalog';
import { ProviderIcon } from './ProviderIcons';
import styles from './integrations-setup.module.css';

interface IntegrationRowProps {
  item: PlatformItem;
  state: UiState;
  accountLabel: string | null;
  menuOpen: boolean;
  submitting: boolean;
  onToggleMenu: (id: ProviderId) => void;
  onConnect: (id: ProviderId) => void;
  onDisconnect: (id: ProviderId) => void;
  onRequestApproval: () => void;
}

export default function IntegrationRow({
  item,
  state,
  accountLabel,
  menuOpen,
  submitting,
  onToggleMenu,
  onConnect,
  onDisconnect,
  onRequestApproval,
}: IntegrationRowProps) {
  const isConnected = state === 'connected';
  const isConnecting = state === 'connecting';
  const isFailedOrExpired = state === 'failed' || state === 'expired';

  return (
    <li className={styles.row}>
      <span className={styles.iconBox}>
        <ProviderIcon provider={item.id} />
      </span>

      <div className={styles.meta}>
        <div className={styles.titleLine}>
          <strong>{item.name}</strong>
          <span
            className={styles.permissionPill}
            title="AI drafts stay private until you confirm or enable a workflow"
          >
            {item.permission}
          </span>
          {isConnected && accountLabel && <span className={styles.accountTag}>{accountLabel}</span>}
          {state === 'expired' && <span className={styles.errorTag}>Connection expired</span>}
          {state === 'failed' && <span className={styles.errorTag}>Connection failed</span>}
        </div>
        <p className={styles.scopeText}>{item.description}</p>
      </div>

      <div className={styles.actions}>
        {isConnected ? (
          <div className={styles.connectedWrap}>
            <span className={styles.connectedBadge}>
              <span className={styles.greenDot} aria-hidden="true" />
              Connected
            </span>
            <div className={styles.menuContainer}>
              <button
                type="button"
                className={styles.overflowBtn}
                aria-label={`Manage ${item.name} connection`}
                aria-expanded={menuOpen}
                onClick={(e) => {
                  e.stopPropagation();
                  onToggleMenu(item.id);
                }}
              >
                <MoreHorizontal size={15} aria-hidden="true" />
              </button>
              {menuOpen && (
                <div className={styles.dropdownMenu} role="menu" onClick={(e) => e.stopPropagation()}>
                  <button
                    type="button"
                    role="menuitem"
                    className={styles.menuItem}
                    onClick={() => onConnect(item.id)}
                  >
                    <ExternalLink size={13} aria-hidden="true" />
                    <span>Manage permissions</span>
                  </button>
                  <button
                    type="button"
                    role="menuitem"
                    className={`${styles.menuItem} ${styles.menuItemDanger}`}
                    onClick={() => onDisconnect(item.id)}
                  >
                    <Unplug size={13} aria-hidden="true" />
                    <span>Disconnect</span>
                  </button>
                </div>
              )}
            </div>
          </div>
        ) : isFailedOrExpired ? (
          <div className={styles.failedActions}>
            <button
              type="button"
              className={styles.connectBtn}
              disabled={isConnecting || submitting}
              onClick={() => onConnect(item.id)}
            >
              <RotateCw size={13} aria-hidden="true" />
              <span>Retry</span>
            </button>
            <button type="button" className={styles.approvalBtn} onClick={onRequestApproval}>
              <span>Request admin approval</span>
            </button>
          </div>
        ) : (
          <button
            type="button"
            className={styles.connectBtn}
            disabled={isConnecting || submitting}
            onClick={() => onConnect(item.id)}
          >
            <span>{isConnecting ? 'Connecting…' : 'Connect'}</span>
            {isConnecting ? (
              <Loader2 size={14} className={styles.spin} aria-hidden="true" />
            ) : (
              <ExternalLink size={14} aria-hidden="true" />
            )}
          </button>
        )}
      </div>
    </li>
  );
}
