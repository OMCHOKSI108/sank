'use client';

import { Suspense, useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  ArrowLeft,
  Check,
  CheckCircle2,
  ChevronRight,
  Copy,
  ExternalLink,
  Loader2,
  MoreHorizontal,
  RotateCw,
  ShieldCheck,
  Unplug,
} from 'lucide-react';
import { useRouter, useSearchParams } from 'next/navigation';
import {
  connectIntegration,
  disconnectIntegration,
  finishMemberIntegrations,
  getMe,
  listIntegrations,
  type IntegrationSummary,
} from '@/lib/authApi';
import { ProviderIcon } from './ProviderIcons';
import SyncRingLoader from './SyncRingLoader';
import styles from './integrations-setup.module.css';

type ProviderId =
  | 'notion'
  | 'slack'
  | 'outlook'
  | 'clickup'
  | 'google_chat'
  | 'google_workspace'
  | 'discord';

type UiState = 'not_connected' | 'connecting' | 'connected' | 'failed' | 'expired';

interface PlatformItem {
  id: ProviderId;
  name: string;
  permission: 'Read & Post' | 'Read & Write';
  description: string;
}

interface PlatformGroup {
  category: string;
  items: PlatformItem[];
}

const PLATFORM_GROUPS: PlatformGroup[] = [
  {
    category: 'Communication',
    items: [
      {
        id: 'slack',
        name: 'Slack',
        permission: 'Read & Post',
        description: 'Reads channels & threads · Posts AI replies and workflow updates',
      },
      {
        id: 'google_chat',
        name: 'Google Chat',
        permission: 'Read & Post',
        description: 'Reads spaces & messages · Sends summaries and task alerts',
      },
      {
        id: 'discord',
        name: 'Discord',
        permission: 'Read & Post',
        description: 'Reads server channels & threads · Posts AI responses and announcements',
      },
    ],
  },
  {
    category: 'Email & Calendar',
    items: [
      {
        id: 'google_workspace',
        name: 'Google Workspace',
        permission: 'Read & Post',
        description: 'Reads Gmail, Drive & Calendar · Drafts emails and creates events',
      },
      {
        id: 'outlook',
        name: 'Outlook',
        permission: 'Read & Post',
        description: 'Reads mail & calendar events · Sends replies and schedules invites',
      },
    ],
  },
  {
    category: 'Docs & Tasks',
    items: [
      {
        id: 'notion',
        name: 'Notion',
        permission: 'Read & Write',
        description: 'Reads pages & databases · Creates and updates docs with AI output',
      },
      {
        id: 'clickup',
        name: 'ClickUp',
        permission: 'Read & Write',
        description: 'Reads tasks, lists & comments · Creates tasks and posts status updates',
      },
    ],
  },
];

const ALL_PLATFORMS = PLATFORM_GROUPS.flatMap((g) => g.items);
const TOTAL_PLATFORMS = ALL_PLATFORMS.length;

function IntegrationsSetupInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const providerParam = searchParams.get('provider');
  const statusParam = searchParams.get('status');
  const reasonParam = searchParams.get('reason');

  const [records, setRecords] = useState<IntegrationSummary[]>([]);
  const [connectingId, setConnectingId] = useState<ProviderId | null>(null);
  const [openMenuId, setOpenMenuId] = useState<ProviderId | null>(null);
  const [failedProviders, setFailedProviders] = useState<Record<string, string>>(() =>
    providerParam && statusParam === 'error'
      ? { [providerParam]: reasonParam || 'Authorization failed. Please try again.' }
      : {}
  );
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [copiedLink, setCopiedLink] = useState(false);
  const [requestSent, setRequestSent] = useState(false);
  const [bannerError, setBannerError] = useState<string | null>(() =>
    statusParam === 'error' ? reasonParam || 'Authorization failed. Please try again.' : null
  );
  const [bannerSuccess, setBannerSuccess] = useState<string | null>(() =>
    providerParam && statusParam === 'connected'
      ? `${providerParam.replace('_', ' ')} connected successfully.`
      : null
  );

  const loadIntegrations = useCallback(async () => {
    const items = await listIntegrations();
    setRecords(items);
  }, []);

  useEffect(() => {
    Promise.all([getMe(), listIntegrations()])
      .then(([, items]) => {
        setRecords(items);
      })
      .catch(() => {
        router.replace('/auth?mode=signin');
      })
      .finally(() => setLoading(false));
  }, [router, providerParam, statusParam]);

  useEffect(() => {
    if (!openMenuId) return;
    const closeMenu = () => setOpenMenuId(null);
    window.addEventListener('click', closeMenu);
    return () => window.removeEventListener('click', closeMenu);
  }, [openMenuId]);

  const resolveState = (item: PlatformItem): { state: UiState; accountLabel: string | null } => {
    if (connectingId === item.id) {
      return { state: 'connecting', accountLabel: null };
    }
    if (failedProviders[item.id]) {
      return { state: 'failed', accountLabel: null };
    }
    const found = records.find((r) => r.provider === item.id);
    if (found) {
      if (found.status === 'expired') {
        return { state: 'expired', accountLabel: null };
      }
      if (found.status === 'error') {
        return { state: 'failed', accountLabel: null };
      }
      if (found.status === 'connected') {
        return { state: 'connected', accountLabel: found.provider_username || null };
      }
    }
    return { state: 'not_connected', accountLabel: null };
  };

  const handleConnect = async (id: ProviderId) => {
    setOpenMenuId(null);
    setConnectingId(id);
    setBannerError(null);
    setBannerSuccess(null);
    setFailedProviders((prev) => {
      const copy = { ...prev };
      delete copy[id];
      return copy;
    });
    try {
      const { authorize_url } = await connectIntegration(id);
      window.location.assign(authorize_url);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Unable to start OAuth connection.';
      setConnectingId(null);
      setFailedProviders((prev) => ({ ...prev, [id]: message }));
      setBannerError(message);
    }
  };

  const handleDisconnect = async (id: ProviderId) => {
    setOpenMenuId(null);
    setConnectingId(id);
    setBannerError(null);
    setBannerSuccess(null);
    try {
      await disconnectIntegration(id);
      await loadIntegrations();
      setBannerSuccess(`${id.replace('_', ' ')} disconnected.`);
    } catch (err) {
      setBannerError(err instanceof Error ? err.message : 'Could not disconnect integration.');
    } finally {
      setConnectingId(null);
    }
  };

  const handleCopySetupLink = async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      setCopiedLink(true);
      window.setTimeout(() => setCopiedLink(false), 2000);
    } catch {
      setBannerError('Could not copy setup link.');
    }
  };

  const handleFinish = async (skipped: boolean) => {
    setSubmitting(true);
    setBannerError(null);
    try {
      await finishMemberIntegrations(skipped);
      router.replace('/dashboard');
    } catch (err) {
      setBannerError(err instanceof Error ? err.message : 'Could not continue to workspace.');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <SyncRingLoader />;
  }

  const connectedCount = records.filter((r) => r.status === 'connected').length;
  const activePlatform = connectingId ? ALL_PLATFORMS.find((p) => p.id === connectingId) : null;

  return (
    <main className={styles.page} data-ui-font="sans">
      <section className={styles.shell} aria-labelledby="integrations-heading">
        <header className={styles.header}>
          <div className={styles.topRow}>
            <div className={styles.brandRow}>
              <img src="/logo.png" alt="Sank" className={styles.brandLogo} />
              <span className={styles.brandName} data-ui-font="serif">
                Sank
              </span>
            </div>
            <span className={styles.stepPill}>Step 2 of 2 · Integrations</span>
          </div>

          <h1 id="integrations-heading" data-ui-font="serif">
            Connect your workspace tools
          </h1>
          <p className={styles.subtitle}>
            Sank reads context from your apps so its AI can answer questions, run workflows, and draft or post updates back where your team works. Connect your primary tools now, or add them later in Settings.
          </p>
        </header>

        {bannerError && (
          <div className={styles.errorBanner} role="alert">
            <AlertCircle size={15} aria-hidden="true" />
            <span>{bannerError}</span>
          </div>
        )}

        {bannerSuccess && (
          <div className={styles.successBanner} role="status">
            <CheckCircle2 size={15} aria-hidden="true" />
            <span>{bannerSuccess}</span>
          </div>
        )}

        <div className={styles.panel}>
          <div className={styles.statusHeader}>
            <span className={styles.statusSummary}>
              {activePlatform ? (
                <>
                  <Loader2 size={14} className={styles.spin} aria-hidden="true" />
                  <span>Waiting for {activePlatform.name} authorization…</span>
                </>
              ) : connectedCount > 0 ? (
                <>
                  <CheckCircle2 size={14} className={styles.statusOkIcon} aria-hidden="true" />
                  <span>
                    {connectedCount} of {TOTAL_PLATFORMS} connected · Indexing context in the background
                  </span>
                </>
              ) : (
                <>
                  <ShieldCheck size={14} aria-hidden="true" />
                  <span>
                    0 of {TOTAL_PLATFORMS} connected · Encrypted OAuth · Permission-aware
                  </span>
                </>
              )}
            </span>
          </div>

          <div className={styles.groups}>
            {PLATFORM_GROUPS.map((group) => (
              <div key={group.category} className={styles.group}>
                <h2 className={styles.groupTitle}>{group.category}</h2>
                <ul className={styles.list}>
                  {group.items.map((item) => {
                    const { state, accountLabel } = resolveState(item);
                    const isConnected = state === 'connected';
                    const isConnecting = state === 'connecting';
                    const isFailedOrExpired = state === 'failed' || state === 'expired';
                    const menuOpen = openMenuId === item.id;

                    return (
                      <li key={item.id} className={styles.row}>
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
                            {isConnected && accountLabel && (
                              <span className={styles.accountTag}>{accountLabel}</span>
                            )}
                            {state === 'expired' && (
                              <span className={styles.errorTag}>Connection expired</span>
                            )}
                            {state === 'failed' && (
                              <span className={styles.errorTag}>Connection failed</span>
                            )}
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
                                    setOpenMenuId(menuOpen ? null : item.id);
                                  }}
                                >
                                  <MoreHorizontal size={15} aria-hidden="true" />
                                </button>
                                {menuOpen && (
                                  <div
                                    className={styles.dropdownMenu}
                                    role="menu"
                                    onClick={(e) => e.stopPropagation()}
                                  >
                                    <button
                                      type="button"
                                      role="menuitem"
                                      className={styles.menuItem}
                                      onClick={() => handleConnect(item.id)}
                                    >
                                      <ExternalLink size={13} aria-hidden="true" />
                                      <span>Manage permissions</span>
                                    </button>
                                    <button
                                      type="button"
                                      role="menuitem"
                                      className={`${styles.menuItem} ${styles.menuItemDanger}`}
                                      onClick={() => handleDisconnect(item.id)}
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
                                onClick={() => handleConnect(item.id)}
                              >
                                <RotateCw size={13} aria-hidden="true" />
                                <span>Retry</span>
                              </button>
                              <button
                                type="button"
                                className={styles.approvalBtn}
                                onClick={handleCopySetupLink}
                              >
                                <span>Request admin approval</span>
                              </button>
                            </div>
                          ) : (
                            <button
                              type="button"
                              className={styles.connectBtn}
                              disabled={isConnecting || submitting}
                              onClick={() => handleConnect(item.id)}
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
                  })}
                </ul>
              </div>
            ))}
          </div>
        </div>

        <footer className={styles.footer}>
          <button
            type="button"
            className={styles.backBtn}
            disabled={submitting}
            onClick={() => router.push('/member-setup')}
          >
            <ArrowLeft size={15} aria-hidden="true" />
            <span>Back</span>
          </button>

          {connectedCount > 0 ? (
            <button
              type="button"
              className={styles.continueBtn}
              disabled={submitting}
              onClick={() => handleFinish(false)}
            >
              {submitting ? <Loader2 size={15} className={styles.spin} aria-hidden="true" /> : null}
              <span>Continue to Sank</span>
              <ChevronRight size={16} aria-hidden="true" />
            </button>
          ) : (
            <button
              type="button"
              className={styles.continueBtn}
              disabled={submitting}
              onClick={() => handleFinish(true)}
            >
              {submitting ? <Loader2 size={15} className={styles.spin} aria-hidden="true" /> : null}
              <span>Skip for now</span>
              <ChevronRight size={16} aria-hidden="true" />
            </button>
          )}
        </footer>

        <div className={styles.microTrust}>
          <p>
            Sank respects your existing app permissions, uses encrypted OAuth tokens, and only posts when you confirm or enable a workflow.
          </p>
          <p className={styles.microLinks}>
            <span>Need IT or workspace admin approval?</span>{' '}
            <button type="button" className={styles.inlineLink} onClick={handleCopySetupLink}>
              {copiedLink ? <Check size={12} aria-hidden="true" /> : <Copy size={12} aria-hidden="true" />}
              <span>{copiedLink ? 'Setup link copied' : 'Copy setup link'}</span>
            </button>
            <span aria-hidden="true">·</span>
            <span>Don&apos;t see your tool?</span>{' '}
            <button type="button" className={styles.inlineLink} onClick={() => setRequestSent(true)}>
              <span>{requestSent ? 'Integration request noted' : 'Request an integration'}</span>
            </button>
          </p>
        </div>
      </section>
    </main>
  );
}

export default function IntegrationsSetup() {
  return (
    <Suspense fallback={null}>
      <IntegrationsSetupInner />
    </Suspense>
  );
}
