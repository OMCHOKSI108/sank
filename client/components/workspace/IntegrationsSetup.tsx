'use client';

import { Suspense, useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  ChevronRight,
  Clock,
  ExternalLink,
  Loader2,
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
import styles from './integrations-setup.module.css';

type ProviderId = 'notion' | 'slack' | 'gmail' | 'outlook' | 'google_drive' | 'sharepoint';
type UiState =
  | 'not_connected'
  | 'connecting'
  | 'connected'
  | 'failed'
  | 'expired'
  | 'connection_required';

interface PlatformItem {
  id: ProviderId;
  name: string;
  defaultState: UiState;
}

const PLATFORMS: PlatformItem[] = [
  { id: 'notion', name: 'Notion', defaultState: 'not_connected' },
  { id: 'slack', name: 'Slack', defaultState: 'connection_required' },
  { id: 'gmail', name: 'Gmail', defaultState: 'not_connected' },
  { id: 'outlook', name: 'Outlook', defaultState: 'connection_required' },
  { id: 'google_drive', name: 'Google Drive', defaultState: 'connection_required' },
  { id: 'sharepoint', name: 'SharePoint', defaultState: 'connection_required' },
];

const STATE_LABEL: Record<UiState, string> = {
  not_connected: 'Not connected',
  connecting: 'Connecting…',
  connected: 'Connected',
  failed: 'Connection failed',
  expired: 'Connection expired',
  connection_required: 'Connection required',
};

function IntegrationsSetupInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const providerParam = searchParams.get('provider');
  const statusParam = searchParams.get('status');
  const reasonParam = searchParams.get('reason');
  const [records, setRecords] = useState<IntegrationSummary[]>([]);
  const [connectingId, setConnectingId] = useState<ProviderId | null>(null);
  const [failedProviders, setFailedProviders] = useState<Record<string, string>>(() =>
    providerParam && statusParam === 'error'
      ? { [providerParam]: reasonParam || 'Authorization failed. Please try again.' }
      : {}
  );
  const [skippedIds, setSkippedIds] = useState<ProviderId[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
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

  const resolveState = (item: PlatformItem): { state: UiState; subtitle: string } => {
    if (connectingId === item.id) {
      return { state: 'connecting', subtitle: STATE_LABEL.connecting };
    }
    if (failedProviders[item.id]) {
      return { state: 'failed', subtitle: STATE_LABEL.failed };
    }
    const found = records.find((r) => r.provider === item.id);
    if (found) {
      if (found.status === 'expired') {
        return { state: 'expired', subtitle: STATE_LABEL.expired };
      }
      if (found.status === 'error') {
        return { state: 'failed', subtitle: STATE_LABEL.failed };
      }
      if (found.status === 'connected') {
        return {
          state: 'connected',
          subtitle: found.provider_username ? `Connected · ${found.provider_username}` : STATE_LABEL.connected,
        };
      }
    }
    if (skippedIds.includes(item.id)) {
      return { state: 'not_connected', subtitle: 'Skipped for now' };
    }
    return { state: item.defaultState, subtitle: STATE_LABEL[item.defaultState] };
  };

  const handleConnect = async (id: ProviderId) => {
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

  const handleSkipItem = (id: ProviderId) => {
    setSkippedIds((prev) => (prev.includes(id) ? prev : [...prev, id]));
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
    return (
      <main className={styles.loading}>
        <Loader2 size={22} className={styles.spin} />
        <span>Loading integrations…</span>
      </main>
    );
  }

  const connectedCount = records.filter((r) => r.status === 'connected').length;

  return (
    <main className={styles.page}>
      <section className={styles.shell} aria-labelledby="integrations-heading">
        <header className={styles.header}>
          <div className={styles.brandRow}>
            <img src="/logo.png" alt="Sank" className={styles.brandLogo} />
            <span className={styles.brandName}>Sank</span>
          </div>
          <h1 id="integrations-heading">Connect your workspace tools</h1>
          <p className={styles.subtitle}>
            Bring your team&apos;s knowledge into Sank. You can connect these now or skip and set them up later in Settings.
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
            <span className={styles.waitingStatus}>
              <Clock size={14} aria-hidden="true" />
              <span>
                {connectedCount > 0
                  ? `${connectedCount} of ${PLATFORMS.length} connected`
                  : 'Waiting for connection'}
              </span>
            </span>
          </div>

          <ul className={styles.list}>
            {PLATFORMS.map((item) => {
              const { state, subtitle } = resolveState(item);
              const isConnected = state === 'connected';
              const isConnecting = state === 'connecting';
              const isSkipped = skippedIds.includes(item.id);

              return (
                <li key={item.id} className={styles.row}>
                  <span className={styles.iconBox}>
                    <ProviderIcon provider={item.id} />
                  </span>

                  <div className={styles.meta}>
                    <strong>{item.name}</strong>
                    <span
                      className={`${styles.stateText}${
                        isConnected
                          ? ` ${styles.stateConnected}`
                          : state === 'failed' || state === 'expired'
                            ? ` ${styles.stateError}`
                            : ''
                      }`}
                    >
                      {subtitle}
                    </span>
                  </div>

                  <div className={styles.actions}>
                    {isConnected ? (
                      <>
                        <span className={styles.connectedPill}>
                          <CheckCircle2 size={13} aria-hidden="true" /> Connected
                        </span>
                        <button
                          type="button"
                          className={styles.disconnectBtn}
                          disabled={isConnecting || submitting}
                          onClick={() => handleDisconnect(item.id)}
                        >
                          <Unplug size={13} aria-hidden="true" />
                          <span>Disconnect</span>
                        </button>
                      </>
                    ) : (
                      <>
                        {!isSkipped && (
                          <button
                            type="button"
                            className={styles.skipItemBtn}
                            disabled={isConnecting || submitting}
                            onClick={() => handleSkipItem(item.id)}
                          >
                            Skip
                          </button>
                        )}
                        <button
                          type="button"
                          className={styles.connectBtn}
                          disabled={isConnecting || submitting}
                          onClick={() => handleConnect(item.id)}
                        >
                          {isConnecting ? (
                            <Loader2 size={14} className={styles.spin} aria-hidden="true" />
                          ) : (
                            <ExternalLink size={14} aria-hidden="true" />
                          )}
                          <span>{isConnecting ? 'Connecting…' : 'Connect'}</span>
                        </button>
                      </>
                    )}
                  </div>
                </li>
              );
            })}
          </ul>
        </div>

        <footer className={styles.footer}>
          <button
            type="button"
            className={styles.skipAllBtn}
            disabled={submitting}
            onClick={() => handleFinish(true)}
          >
            Skip for now
          </button>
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
        </footer>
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
