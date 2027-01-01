'use client';

import Link from 'next/link';
import { LogOut, MessageSquare, Plug, UserPlus } from 'lucide-react';
import { useRouter } from 'next/navigation';
import { logout, type AuthUser } from '@/lib/authApi';

interface TopBarProps {
  user?: AuthUser | null;
}

export default function TopBar({ user }: TopBarProps) {
  const router = useRouter();
  const initials =
    [user?.first_name?.[0], user?.last_name?.[0]]
      .filter(Boolean)
      .join('')
      .toUpperCase() ||
    user?.email?.[0]?.toUpperCase() ||
    'S';

  const handleLogout = async () => {
    await logout();
    router.replace('/');
  };

  return (
    <header className="dash-topbar" data-ui-font="sans">
      <div className="dash-topbar-left">
        <Link href="/" className="dash-brand-link">
          <img src="/logo.png" alt="Sank" className="dash-brand-logo" />
          <span className="dash-brand-text" data-ui-font="serif">
            Sank
          </span>
        </Link>
      </div>

      <nav className="dash-topbar-nav" aria-label="Workspace navigation">
        <Link href="/dashboard/chat" className="dash-nav-action">
          <MessageSquare size={15} aria-hidden="true" />
          <span>Chat</span>
        </Link>
        {user?.workspace_role === 'admin' && (
          <Link href="/workspace-setup" className="dash-nav-link">
            <UserPlus size={15} aria-hidden="true" />
            <span>Invite members</span>
          </Link>
        )}
        <Link href="/member-setup/integrations" className="dash-nav-link">
          <Plug size={15} aria-hidden="true" />
          <span>Integrations</span>
        </Link>
      </nav>

      <div className="dash-topbar-right">
        <div className="dash-avatar" title={user?.email || 'Account'}>
          {user?.profile_photo ? (
            <img src={user.profile_photo} alt="Profile" className="dash-avatar-img" />
          ) : (
            initials
          )}
          <span className="dash-avatar-dot" />
        </div>
        <button
          type="button"
          className="dash-logout-btn"
          onClick={handleLogout}
          aria-label="Log out"
        >
          <LogOut size={15} aria-hidden="true" />
          <span>Log out</span>
        </button>
      </div>
    </header>
  );
}
