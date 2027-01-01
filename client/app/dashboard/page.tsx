'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { ChevronRight, MessageSquare, Plug, UserPlus } from 'lucide-react';
import { useRouter } from 'next/navigation';
import { getMe, getWorkspace, type AuthUser, type WorkspaceSummary } from '@/lib/authApi';
import TopBar from '@/components/dashboard/TopBar';
import SyncRingLoader from '@/components/workspace/SyncRingLoader';
import './dashboard.css';

export default function DashboardPage() {
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const [user, setUser] = useState<AuthUser | null>(null);
  const [workspace, setWorkspace] = useState<WorkspaceSummary | null>(null);

  useEffect(() => {
    let cancelled = false;
    getMe()
      .then(async (me) => {
        if (cancelled) return;
        if (!me.onboarding_complete) {
          router.replace(me.workspace_id ? '/member-setup' : '/onboarding');
          return;
        }
        setUser(me);
        const ws = await getWorkspace().catch(() => null);
        if (!cancelled) {
          setWorkspace(ws);
          setReady(true);
        }
      })
      .catch(() => {
        if (!cancelled) router.replace('/auth?mode=signin');
      });
    return () => {
      cancelled = true;
    };
  }, [router]);

  if (!ready) return <SyncRingLoader />;

  const displayName =
    [user?.first_name, user?.last_name].filter(Boolean).join(' ').trim() ||
    user?.username ||
    user?.email?.split('@')[0] ||
    'there';

  const isAdmin =
    user?.workspace_role === 'admin' || workspace?.workspace_role === 'admin';

  return (
    <div className="dash-shell" data-ui-font="sans">
      <TopBar user={user} />

      <main className="dash-home">
        <section className="dash-home-container">
          <header className="dash-home-header">
            <p className="dash-home-eyebrow">{workspace?.company_name || 'Workspace'}</p>
            <h1 data-ui-font="serif">{workspace?.name || `Welcome, ${displayName}`}</h1>
            <p className="dash-home-subtitle">
              {isAdmin
                ? 'Manage your team members and connected workspace tools from one place.'
                : 'Manage your connected workspace tools from one place.'}
            </p>
          </header>

          <div className="dash-home-grid">
            <Link href="/dashboard/chat" className="dash-home-card">
              <div className="dash-home-card-icon">
                <MessageSquare size={18} aria-hidden="true" />
              </div>
              <div className="dash-home-card-body">
                <h2>Chat with Sank</h2>
                <p>Ask questions across all your connected platforms in one unified window.</p>
              </div>
              <ChevronRight size={17} className="dash-home-card-arrow" aria-hidden="true" />
            </Link>

            {isAdmin && (
              <Link href="/workspace-setup" className="dash-home-card">
                <div className="dash-home-card-icon">
                  <UserPlus size={18} aria-hidden="true" />
                </div>
                <div className="dash-home-card-body">
                  <h2>Invite members</h2>
                  <p>Add teammates, send one-click sign-in links, and track onboarding status.</p>
                </div>
                <ChevronRight size={17} className="dash-home-card-arrow" aria-hidden="true" />
              </Link>
            )}

            <Link href="/member-setup/integrations" className="dash-home-card">
              <div className="dash-home-card-icon">
                <Plug size={18} aria-hidden="true" />
              </div>
              <div className="dash-home-card-body">
                <h2>Workspace integrations</h2>
                <p>Connect Slack, Google Workspace, Notion, ClickUp, or Discord.</p>
              </div>
              <ChevronRight size={17} className="dash-home-card-arrow" aria-hidden="true" />
            </Link>
          </div>
        </section>
      </main>
    </div>
  );
}
