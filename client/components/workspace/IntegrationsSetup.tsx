'use client';

import { Suspense, useCallback, useEffect, useState } from 'react';
import {
  AlertCircle, ArrowLeft, Check, CheckCircle2, ChevronRight, Copy, Loader2, ShieldCheck,
} from 'lucide-react';
import { useRouter, useSearchParams } from 'next/navigation';
import {
  connectIntegration, disconnectIntegration, finishMemberIntegrations, getMe, listIntegrations,
  type IntegrationSummary,
} from '@/lib/authApi';
import {
  ALL_PLATFORMS, PLATFORM_GROUPS, TOTAL_PLATFORMS, type PlatformItem, type ProviderId, type UiState,
} from './integrationCatalog';
import { useIntegrationSync, type IntegrationSyncEvent } from '@/hooks/useIntegrationSync';
import IntegrationRow from './IntegrationRow';
import SyncRingLoader from './SyncRingLoader';
import styles from './integrations-setup.module.css';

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

  const loadIntegrations = useCallback(async () => setRecords(await listIntegrations()), []);

  useEffect(() => {
    Promise.all([getMe(), listIntegrations()])
      .then(([, items]) => setRecords(items))
      .catch(() => router.replace('/auth?mode=signin'))
      .finally(() => setLoading(false));
  }, [router, providerParam, statusParam]);

  const handleSyncEvent = useCallback((evt?: IntegrationSyncEvent) => {
    listIntegrations().then((items) => { setRecords(items); setConnectingId(null); }).catch(() => {});
    if (!evt) return;
    if (evt.status === 'connected') {
      setFailedProviders((prev) => { const c = { ...prev }; delete c[evt.provider]; return c; });
      setBannerError(null);
      setBannerSuccess(`${evt.provider.replace('_', ' ')} connected successfully.`);
    } else if (evt.status === 'error') {
      const msg = evt.reason || 'Authorization failed. Please try again.';
      setFailedProviders((prev) => ({ ...prev, [evt.provider]: msg }));
      setBannerError(msg);
    }
  }, []);

  useIntegrationSync({ providerParam, statusParam, reasonParam, onSync: handleSyncEvent });

  useEffect(() => {
    if (!openMenuId) return;
    const closeMenu = () => setOpenMenuId(null);
    window.addEventListener('click', closeMenu);
    return () => window.removeEventListener('click', closeMenu);
  }, [openMenuId]);

  const resolveState = (item: PlatformItem): { state: UiState; accountLabel: string | null } => {
    if (connectingId === item.id) return { state: 'connecting', accountLabel: null };
    if (failedProviders[item.id]) return { state: 'failed', accountLabel: null };
    const found = records.find((r) => r.provider === item.id);
    if (found?.status === 'expired') return { state: 'expired', accountLabel: null };
    if (found?.status === 'error') return { state: 'failed', accountLabel: null };
    if (found?.status === 'connected') {
      const accountLabel = item.id === 'slack'
        ? [found.external_workspace_name || found.external_workspace_id, found.provider_username].filter(Boolean).join(' · ')
        : found.provider_username;
      return { state: 'connected', accountLabel: accountLabel || null };
    }
    return { state: 'not_connected', accountLabel: null };
  };

  const handleConnect = async (id: ProviderId, apps?: string[]) => {
    setOpenMenuId(null);
    setConnectingId(id);
    setBannerError(null);
    setBannerSuccess(null);
    setFailedProviders((prev) => {
      const copy = { ...prev };
      delete copy[id];
      return copy;
    });
    // Open synchronously in the click gesture; never pass `noopener` before checking return value.
    const popup = window.open('', '_blank');
    if (popup) popup.opener = null;
    try {
      const { authorize_url } = await connectIntegration(id, apps);
      if (popup && !popup.closed) {
        popup.location.replace(authorize_url);
        setBannerSuccess(`Opened ${id.replace('_', ' ')} authorization in a new tab.`);
      } else {
        setBannerError('Popup blocked. Allow popups for this site and click Connect again.');
      }
      setConnectingId(null);
    } catch (err) {
      if (popup && !popup.closed) popup.close();
      const message = err instanceof Error ? err.message : 'Unable to start OAuth connection.';
      setConnectingId(null);
      if (!records.some((r) => r.provider === id && r.status === "connected")) setFailedProviders((prev) => ({ ...prev, [id]: message }));
      setBannerError(message);
    }
  };

  const handleDisconnect = async (id: ProviderId) => {
    setOpenMenuId(null); setConnectingId(id); setBannerError(null); setBannerSuccess(null);
    try { await disconnectIntegration(id); await loadIntegrations(); setBannerSuccess(`${id.replace('_', ' ')} disconnected.`); }
    catch (err) { setBannerError(err instanceof Error ? err.message : 'Could not disconnect integration.'); }
    finally { setConnectingId(null); }
  };

  const handleCopySetupLink = async () => {
    try { await navigator.clipboard.writeText(window.location.href); setCopiedLink(true); window.setTimeout(() => setCopiedLink(false), 2000); }
    catch { setBannerError('Could not copy setup link.'); }
  };

  const handleFinish = async (skipped: boolean) => {
    setSubmitting(true); setBannerError(null);
    try { await finishMemberIntegrations(skipped); router.replace('/dashboard'); }
    catch (err) { setBannerError(err instanceof Error ? err.message : 'Could not continue to workspace.'); }
    finally { setSubmitting(false); }
  };

  if (loading) return <SyncRingLoader />;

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
            Choose where Sank can look for answers. You can change permissions or disconnect an account at any time.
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
                    {connectedCount} of {TOTAL_PLATFORMS} connected · Manage a connection to sync recent items
                  </span>
                </>
              ) : (
                <>
                  <ShieldCheck size={14} aria-hidden="true" />
                  <span>0 of {TOTAL_PLATFORMS} connected · Encrypted OAuth · Permission-aware</span>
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
                    return (
                      <IntegrationRow
                        key={item.id + (records.find((r) => r.provider === item.id)?.external_workspace_id ?? '') + (records.find((r) => r.provider === item.id)?.scopes ?? '')}
                        scopes={records.find((r) => r.provider === item.id)?.scopes}
                        item={item}
                        state={state}
                        accountLabel={accountLabel}
                        menuOpen={openMenuId === item.id}
                        submitting={submitting}
                        onToggleMenu={(id) => setOpenMenuId((cur) => (cur === id ? null : id))}
                        onConnect={handleConnect}
                        onDisconnect={handleDisconnect}
                        onRequestApproval={handleCopySetupLink}
                      />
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

          <button
            type="button"
            className={styles.continueBtn}
            disabled={submitting}
            onClick={() => handleFinish(connectedCount === 0)}
          >
            {submitting ? <Loader2 size={15} className={styles.spin} aria-hidden="true" /> : null}
            <span>{connectedCount > 0 ? 'Continue to Sank' : 'Skip for now'}</span>
            <ChevronRight size={16} aria-hidden="true" />
          </button>
        </footer>

        <div className={styles.microTrust}>
          <p>
            Google access is read-only. Slack can post as the Sank bot. Sank encrypts your connection tokens.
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
    <Suspense fallback={<SyncRingLoader />}>
      <IntegrationsSetupInner />
    </Suspense>
  );
}
