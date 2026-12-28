'use client';

import { useEffect, useRef, useState } from 'react';
import { usePathname, useRouter } from 'next/navigation';
import Link from 'next/link';
import { useNavbarMenus } from '@/hooks/useNavbarMenus';
import { positionNavDropdown } from '@/lib/dropdownPosition';
import { AuthUser, getMe, logout } from '@/lib/authApi';
import { NavDropdownCaretIcon } from './NavIcons';
import CompanyDropdown from './navbar/CompanyDropdown';
import CustomersDropdown from './navbar/CustomersDropdown';
import MobileMenuDrawer from './navbar/MobileMenuDrawer';
import NavSearchBox from './navbar/NavSearchBox';
import ProductDropdown from './navbar/ProductDropdown';
import ResourcesDropdown from './navbar/ResourcesDropdown';
import SolutionsDropdown from './navbar/SolutionsDropdown';
import type { MenuKey } from './navbar/types';
import { NAV_KEYS } from './navbar/types';
import DemoCtaIfLoggedOut from '@/components/DemoCtaIfLoggedOut';

export default function Navbar() {
  const pathname = usePathname();
  const router = useRouter();
  const isStandalonePage = pathname === '/auth' || pathname?.startsWith('/dashboard');
  const [isScrolled, setIsScrolled] = useState(false);
  const [user, setUser] = useState<AuthUser | null>(null);

  const middleWrapRef = useRef<HTMLDivElement>(null);
  const bgRef = useRef<HTMLDivElement>(null);
  const dropdownPanelRef = useRef<HTMLDivElement>(null);

  const {
    activeDesktopMenu,
    activeTransitionMenu,
    resourceSweep,
    mobileMenuOpen,
    setMobileMenuOpen,
    activeMobilePane,
    setActiveMobilePane,
    closeDesktopMenus,
    closeAllMenus,
    handleDesktopEnter,
    handleDesktopLeave,
    cancelLeaveTimer,
    handleToggleClick,
  } = useNavbarMenus();

  useEffect(() => {
    const token = localStorage.getItem('access_token');
    if (!token) {
      queueMicrotask(() => setUser(null));
      return;
    }
    getMe().then(setUser).catch(() => setUser(null));
  }, [pathname]);

  useEffect(() => {
    const handleStorageChange = () => {
      const token = localStorage.getItem('access_token');
      if (!token) {
        setUser(null);
      }
    };
    window.addEventListener('storage', handleStorageChange);
    return () => window.removeEventListener('storage', handleStorageChange);
  }, []);

  const handleLogout = async () => {
    await logout();
    router.push('/auth');
    localStorage.removeItem('access_token');
  };

  return (
    <nav className="navbar-fixed is-sticky">
      <div className="nav-container" ref={middleWrapRef}>
        <div className="nav-brand" ref={bgRef}>
          <Link href="/">
            <svg
              width="24"
              height="24"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <rect x="3" y="11" width="15" height="11" rx="2" ry="2" />
              <path d="M7 11l-.5.5L2 14l.5.5 4 4-.5.5L14 19l4.5-4-.5-.5L7 11z" />
            </svg>
          </Link>
        </div>

        <div className="nav-middle">
          <ul className="nav-list">
            <li className="nav-list-item">
              <Link href="/platform" className="nav-link">
                Platform
              </Link>
            </li>
            <li className="nav-list-item">
              <Link href="/ai-assistant" className="nav-link">
                Assistant
              </Link>
            </li>
            <li className="nav-list-item">
              <Link href="/ai-agents" className="nav-link">
                Agents
              </Link>
            </li>
          </ul>
        </div>

        <div className="nav-right">
          <div className="hide-tablet">
            <DemoCtaIfLoggedOut
              href="/get-a-demo"
              dataEvent="navbar_get-demo_desktop-click"
            >
              Get a demo
            </DemoCtaIfLoggedOut>
          </div>

          <div className="hide-desktop">
            <DemoCtaIfLoggedOut
              href="/get-a-demo"
              dataEvent="navbar_get-demo_mobile-click"
            >
              Get a demo
            </DemoCtaIfLoggedOut>
          </div>
        </div>
      </div>

      <div
        ref={dropdownPanelRef}
        className="nav-25_dpdown"
        style={{
          display: activeDesktopMenu ? 'block' : 'none',
          opacity: activeTransitionMenu ? 1 : 0,
          position: 'absolute',
          top: '100%',
          left: '50%',
          transform: 'translateX(-50%)',
          width: 'calc(100% - 2rem)',
          maxWidth: '86rem',
          paddingTop: '0.5rem',
        }}
        onPointerEnter={cancelLeaveTimer}
        onPointerLeave={handleDesktopLeave}
      >
        {activeDesktopMenu === 'product' && <ProductDropdown onNavigate={closeAllMenus} />}
        {activeDesktopMenu === 'customers' && <CustomersDropdown onNavigate={closeAllMenus} />}
        {activeDesktopMenu === 'solutions' && <SolutionsDropdown onNavigate={closeAllMenus} />}
        {activeDesktopMenu === 'resources' && (
          <ResourcesDropdown isSweeping={resourceSweep} onNavigate={closeAllMenus} />
        )}
        {activeDesktopMenu === 'company' && <CompanyDropdown onNavigate={closeAllMenus} />}
      </div>

      <MobileMenuDrawer
        open={mobileMenuOpen}
        activePane={activeMobilePane}
        onSelectPane={(pane) => (pane ? handleToggleClick(pane as MenuKey) : undefined)}
        onClose={closeAllMenus}
      />
    </nav>
  );
}