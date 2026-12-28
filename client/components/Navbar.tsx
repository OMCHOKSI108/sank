'use client';

import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { usePathname, useRouter } from 'next/navigation';
import Link from 'next/link';
import { useHasAccessToken } from '@/hooks/useAuthUser';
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
import { NAV_KEYS } from './navbar/types';

export default function Navbar() {
  const pathname = usePathname();
  const router = useRouter();
  const isStandalonePage = pathname === '/auth' || pathname?.startsWith('/dashboard');
  const [isScrolled, setIsScrolled] = useState(false);
  const [user, setUser] = useState<AuthUser | null>(null);
  const hasToken = useHasAccessToken();

  const middleWrapRef = useRef<HTMLDivElement>(null);
  const bgRef = useRef<HTMLDivElement>(null);
  const navRootRef = useRef<HTMLElement>(null);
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
    let cancelled = false;

    if (!hasToken) {
      queueMicrotask(() => {
        if (!cancelled) setUser(null);
      });
      return;
    }
    getMe()
      .then((me) => {
        if (!cancelled) setUser(me);
      })
      .catch(() => {
        if (!cancelled) setUser(null);
      });

    return () => {
      cancelled = true;
    };
  }, [pathname, hasToken]);

  const handleLogout = async () => {
    await logout();
    setUser(null);
    router.replace('/');
  };

  useEffect(() => {
    const onScroll = () => setIsScrolled(window.scrollY > 100);
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  useLayoutEffect(() => {
    const nav = navRootRef.current;
    if (!nav) return;
    const setHeight = () => {
      document.documentElement.style.setProperty('--nav-height', `${nav.getBoundingClientRect().height}px`);
    };
    setHeight();
    const observer = new ResizeObserver(setHeight);
    observer.observe(nav);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') closeAllMenus();
    };
    const onDocDown = (e: MouseEvent) => {
      if (navRootRef.current && !navRootRef.current.contains(e.target as Node)) {
        closeDesktopMenus();
      }
    };
    window.addEventListener('keydown', onKey);
    document.addEventListener('mousedown', onDocDown);
    return () => {
      window.removeEventListener('keydown', onKey);
      document.removeEventListener('mousedown', onDocDown);
    };
  }, [closeAllMenus, closeDesktopMenus]);

  useLayoutEffect(() => {
    if (!activeDesktopMenu) return;
    const update = () => positionNavDropdown(dropdownPanelRef.current, middleWrapRef.current, bgRef.current);
    update();
    window.addEventListener('resize', update, { passive: true });
    return () => window.removeEventListener('resize', update);
  }, [activeDesktopMenu, isScrolled]);

  // Skip navbar on standalone pages (auth, dashboard) - they have their own header
  if (isStandalonePage) return null;

  return (
    <header ref={navRootRef} className="nav-25_outer-wrap">

      <div className={`nav-25_component${isScrolled ? ' navbar-scroll' : ''}`}>
        <div className="page-padding z-index-2">
          <div className="nav-25_container is-container_large">
            <div className="nav-25_left-wrap">
              <Link
                id="nav-brand-link"
                data-event="nav_sank_logo_click"
                href="/"
                className="brand-link w-inline-block w--current"
                onClick={closeAllMenus}
              >
                <img
                  width={105}
                  height={36}
                  alt="Sank"
                  src="/sank-lockup.png"
                  loading="eager"
                  className="brand_link_logo"
                  style={{ height: '36px', width: 'auto', objectFit: 'contain' }}
                />
              </Link>

              <div className="nav-25_middle_wrap" ref={middleWrapRef}>
                <nav className="nav-25_list" aria-label="Primary navigation">
                  {NAV_KEYS.map(({ key, label }) => {
                    const isEnter = activeDesktopMenu === key;
                    const isActive = activeTransitionMenu === key;
                    return (
                      <div
                        key={key}
                        className={`nav-25_list_item${isEnter ? ' trigger-enter' : ''}${isActive ? ' trigger-enter-active' : ''}`}
                        onPointerEnter={() => handleDesktopEnter(key)}
                        onPointerLeave={handleDesktopLeave}
                      >
                        <button
                          type="button"
                          className={`nav-25_dpdown-toggle${isEnter ? ' toggle-active' : ''}`}
                          style={{ background: 'transparent', border: 0, cursor: 'pointer' }}
                          aria-expanded={isEnter}
                          onClick={() => handleToggleClick(key)}
                        >
                          <div>{label}</div>
                          <div className={`nav-25_dpdown-toggle_icon w-embed${isEnter ? ' icon-rotated' : ''}`}>
                            <NavDropdownCaretIcon />
                          </div>
                        </button>
                      </div>
                    );
                  })}
                </nav>

                <div
                  ref={bgRef}
                  className={`nav-25_dropdown-bg${activeDesktopMenu ? ' open' : ''}`}
                  style={{ display: activeDesktopMenu ? 'block' : 'none' }}
                >
                  <div className="nav-25_dropdown-bg_arrow" />
                </div>
              </div>
            </div>

            <div className="nav-25_right-wrap">
              <div className="navbar-buttons">
                <NavSearchBox onNavigate={closeAllMenus} />

                <div className="hide-tablet">
                  <div className="sign-up-btn_control">
                    {user ? (
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                        <span style={{ fontSize: '0.85rem', color: '#111111' }}>
                          {user.username || user.email.split('@')[0]}
                        </span>
                        <button
                          type="button"
                          onClick={handleLogout}
                          className="button-24 is-secondary is-text-signinblack w-button"
                          style={{ background: 'transparent', border: 0, cursor: 'pointer' }}
                        >
                          Log out
                        </button>
                      </div>
                    ) : (
                      <Link
                        id="nav-sign-up-desktop"
                        aria-label="Sign up for Sank"
                        data-event="nav_signup_desktop-click"
                        href="/auth"
                        className="button-24 is-secondary is-text-signinblack w-button"
                      >
                        Sign up
                      </Link>
                    )}
                  </div>
                </div>

                {!user && !hasToken && (
                  <>
                    <div className="hide-tablet">
                      <div className="nav-demo-cta-wrapper-newsweep">
                        <Link
                          id="nav-get-demo-desktop-new"
                          data-event="navbar_get-demo_desktop-click"
                          href="/get-a-demo"
                          className="button-24 is-nav-primary is-sweepblack w-inline-block"
                        >
                          <div className="z-index-1">Get a demo</div>
                        </Link>
                      </div>
                    </div>

                    <div className="hide-desktop">
                      <div className="nav-demo-cta-wrapper-newsweep">
                        <Link
                          id="nav-get-demo-mobile-new"
                          data-event="navbar_get-demo_mobile-click"
                          href="/get-a-demo"
                          className="button-24 is-sweepblack w-inline-block"
                        >
                          <div className="z-index-1">Get a demo</div>
                        </Link>
                      </div>
                    </div>
                  </>
                )}
              </div>

              <button
                type="button"
                id="nav-mobile-menu-icon"
                className="nav-25_mobile_menu-icon"
                aria-label="Open navigation menu"
                aria-expanded={mobileMenuOpen}
                style={{ background: 'transparent', border: 0, cursor: 'pointer' }}
                onClick={() => {
                  setMobileMenuOpen(true);
                  setActiveMobilePane(null);
                }}
              >
                <div className="mobile-nav_icon_line-top" />
                <div className="mobile-nav_icon_line-middle">
                  <div className="menu-icon_line-middle-inner" />
                </div>
                <div className="mobile-nav_icon_line-bottom" />
              </button>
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
          onSelectPane={setActiveMobilePane}
          onClose={closeAllMenus}
        />
      </div>

      <div className="nav-blur-overlay" />
    </header>
  );
}
