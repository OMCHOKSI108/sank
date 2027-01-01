'use client';

import { ExternalLink, Loader2, MoreHorizontal, RotateCw, Unplug } from 'lucide-react';
import { useState } from 'react';
import { sendSlackMessage, syncIntegration, verifyIntegration } from '@/lib/workspaceApi';
import { GOOGLE_APPS } from './integrationCatalog';
import type { PlatformItem, ProviderId, UiState } from './integrationCatalog';
import { ProviderIcon } from './ProviderIcons';
import styles from './integrations-setup.module.css';

interface IntegrationRowProps {
  item: PlatformItem;
  state: UiState;
  accountLabel: string | null;
  scopes?: string | null;
  menuOpen: boolean;
  submitting: boolean;
  onToggleMenu: (id: ProviderId) => void;
  onConnect: (id: ProviderId, apps?: string[]) => void;
  onDisconnect: (id: ProviderId) => void;
  onRequestApproval: () => void;
}

export default function IntegrationRow({
  item,
  state,
  accountLabel,
  scopes,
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

  const workspace = item.id === 'google_workspace';
  const canSync = workspace || item.id === 'google_chat' || item.id === 'slack';
  const granted = GOOGLE_APPS.filter(([, , scope]) => scopes?.split(' ').includes('https://www.googleapis.com/auth/' + scope));
  const [apps, setApps] = useState<string[]>(() => scopes ? granted.map(([key]) => key) : ['gmail', 'drive', 'calendar']);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState('');
  const [channel, setChannel] = useState('');
  const [message, setMessage] = useState('');
  async function send() {
    if (busy || !message.trim() || !/^[CG][A-Z0-9]{8,15}$/.test(channel)) return;
    setBusy(true);
    setNotice('Sending as Sank…');
    try {
      const result = await sendSlackMessage(channel, message.trim());
      setMessage('');
      setNotice(result.message);
    } catch (err) {
      setNotice(err instanceof Error && !(err instanceof TypeError)
        ? err.message : 'Delivery unconfirmed. Check Slack before retrying.');
    } finally {
      setBusy(false);
    }
  }
  const connect = () => onConnect(item.id, workspace ? apps : undefined);
  const disabled = busy || isConnecting || submitting || (workspace && !apps.length);

  async function run(action: 'verify' | 'sync') {
    onToggleMenu(item.id);
    setBusy(true);
    setNotice(action === 'sync' ? 'Syncing recent items…' : 'Checking access…');
    try {
      if (action === 'verify') {
        const result = await verifyIntegration(item.id);
        setNotice(result.message);
      } else {
        const result = await syncIntegration(item.id);
        const failed = result.failed_apps?.length ? ' Unavailable apps — ' + result.failed_apps.join(', ') : '';
        setNotice(`Synced ${result.items_fetched} items.${failed}`);
      }
    } catch (err) {
      setNotice(err instanceof Error ? err.message : 'Please reconnect and try again.');
    } finally {
      setBusy(false);
    }
  }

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
            title={item.description}
          >
            {item.permission}
          </span>
          {isConnected && accountLabel && <span className={styles.accountTag}>{accountLabel}</span>}
          {state === 'expired' && <span className={styles.errorTag}>Connection expired</span>}
          {state === 'failed' && <span className={styles.errorTag}>Connection failed</span>}
        </div>
        <p className={styles.scopeText}>{item.description}</p>
        {item.id === 'slack' && isConnected && (
          scopes?.split(' ').includes('chat:write') ? (
            <details className={styles.composer}>
              <summary>Send a Slack message</summary>
              <p>Invite Sank to the channel first. Copy its ID from the channel details in Slack.</p>
              <label>Channel ID
                <input value={channel} disabled={busy} placeholder="C0123456789" maxLength={16}
                  onChange={(e) => setChannel(e.target.value.trim().toUpperCase())} />
              </label>
              <label>Message
                <textarea rows={3} maxLength={4000} value={message} disabled={busy}
                  onChange={(e) => setMessage(e.target.value)} />
              </label>
              <button type="button" className={styles.connectBtn}
                disabled={busy || !message.trim() || !/^[CG][A-Z0-9]{8,15}$/.test(channel)}
                onClick={send}>Send as Sank</button>
            </details>
          ) : <button type="button" className={styles.connectBtn} disabled={disabled} onClick={connect}>
            Reconnect for bot posting
          </button>
        )}
        {workspace && (
          <fieldset className={styles.appChoices}>
            <legend>{isConnected ? 'Select apps, then choose Manage permissions' : 'Choose at least one app'}</legend>
            {GOOGLE_APPS.map(([key, label]) => (
              <label key={key}>
                <input type="checkbox" checked={apps.includes(key)} disabled={busy || isConnecting}
                  onChange={(e) => setApps(e.target.checked ? [...apps, key] : apps.filter((a) => a !== key))} />
                {label}
              </label>
            ))}
            {isConnected && <span>Granted access · {granted.map(([, label]) => label).join(', ') || 'Reconnect to update'}</span>}
          </fieldset>
        )}
        {notice && <span className={styles.scopeText} role="status">{notice}</span>}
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
                disabled={busy}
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
                    disabled={disabled}
                    onClick={connect}
                  >
                    <ExternalLink size={13} aria-hidden="true" />
                    <span>{item.id === 'slack' ? 'Switch workspace or permissions' : 'Manage permissions'}</span>
                  </button>
                  {canSync && <button type="button" role="menuitem" className={styles.menuItem}
                    disabled={busy} onClick={() => run('sync')}>Sync recent items</button>}
                  <button type="button" role="menuitem" className={styles.menuItem}
                    disabled={busy} onClick={() => run('verify')}>Verify connection</button>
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
              disabled={disabled}
              onClick={connect}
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
            disabled={disabled}
            onClick={connect}
          >
            <span>{isConnecting ? 'Connecting…' : item.id === 'slack' ? 'Add to Slack' : 'Connect'}</span>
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
