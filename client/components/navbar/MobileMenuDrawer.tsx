'use client';

import Link from 'next/link';
import {
  NavDropdownCaretIcon,
  NavMobileBackIcon,
  NavMobileCloseIcon,
  NavMobileSignInUserIcon,
  NavRightArrowIcon,
} from '@/components/NavIcons';
import { useAuthUser } from '@/hooks/useAuthUser';
import CompanyDropdown from './CompanyDropdown';
import CustomersDropdown from './CustomersDropdown';
import ProductDropdown from './ProductDropdown';
import ResourcesDropdown from './ResourcesDropdown';
import SolutionsDropdown from './SolutionsDropdown';
import { MenuKey, NAV_KEYS } from './types';

const Z_INDEX = {
  mobileDrawer: 1050,
  sidePane: 10,
} as const;

function MobileMenuHeader({ onClose, showDemoCta }: { onClose: () => void; showDemoCta: boolean }) {
  return (
    <div className="page-padding hide-desktop" style={{ width: '100%' }}>
      <div className="nav-25_container">
        <div className="nav-25_left-wrap">
          <Link href="/" className="brand-link w-inline-block" onClick={onClose}>
            <img
              width={105}
              height={36}
              alt="Sank"
              src="/sank-lockup.png"
              loading="lazy"
              style={{ height: '36px', width: 'auto', objectFit: 'contain' }}
            />
          </Link>
        </div>
        <div className="nav-25_right-wrap">
          <div className="navbar-buttons is-mobile-list">
            {showDemoCta && (
              <div className="hide-desktop">
                <Link
                  href="/get-a-demo"
                  onClick={onClose}
                  className="button-24 w-variant-215429e8-4f87-9171-6d6b-7f94d2e039cd w-button"
                >
                  Get a demo
                </Link>
              </div>
            )}
          </div>
          <button
            type="button"
            aria-label="Close mobile menu"
            className="nav-25_mobile-menu_close is-transparent-bg w-embed"
            style={{ background: 'transparent', border: 0, cursor: 'pointer', display: 'flex' }}
            onClick={onClose}
          >
            <NavMobileCloseIcon />
          </button>
        </div>
      </div>
    </div>
  );
}

interface MobileMenuDrawerProps {
  open: boolean;
  activePane: MenuKey | null;
  onSelectPane: (pane: MenuKey | null) => void;
  onClose: () => void;
}

export default function MobileMenuDrawer({
  open,
  activePane,
  onSelectPane,
  onClose,
}: MobileMenuDrawerProps) {
  const { isLoggedIn, hasToken } = useAuthUser();
  const showDemoCta = !isLoggedIn && !hasToken;
  const paneClass =
    activePane === 'customers' ? 'nav-26_mobile-menu_customers-pane' : `nav-25_mobile-menu_${activePane}-pane`;

  return (
    <div
      id="nav-mobile-menu"
      className="nav26_mobile-menu"
      style={{
        display: open ? 'flex' : 'none',
        flexDirection: 'column',
        opacity: open ? 1 : 0,
        position: 'fixed',
        inset: 0,
        height: '100dvh',
        backgroundColor: '#fbf6f4',
        zIndex: Z_INDEX.mobileDrawer,
      }}
    >
      <MobileMenuHeader onClose={onClose} showDemoCta={showDemoCta} />

      <div
        className="nav-26_mobile-menu_list"
        style={{
          display: 'flex',
          flexDirection: 'column',
          flex: 1,
          width: '100%',
          overflowY: 'auto',
        }}
      >
        {NAV_KEYS.map(({ key, label }) => (
          <button
            key={key}
            type="button"
            id={`nav-mobile-${key}-toggle`}
            className="nav-25_dpdown-toggle_mobile"
            style={{ width: '100%', background: 'transparent', border: 0, textAlign: 'left', cursor: 'pointer' }}
            onClick={() => onSelectPane(key)}
          >
            <div>{label}</div>
            <div className="nav-25_dpdown-toggle_icon w-embed">
              <NavDropdownCaretIcon />
            </div>
          </button>
        ))}

        <div className="nav-26_mobile_menu-divider">
          <div className="nav-26_mobile_menu-divider_line" />
        </div>

        <div className="nav-25_buttons-wrap" style={{ display: 'flex', width: '100%', padding: '1rem' }}>
          <Link href="/auth" onClick={onClose} className="nav_text_link_signin w-inline-block">
            <div className="nav_menu_dpdown_signin_link-icon w-embed">
              <NavMobileSignInUserIcon />
            </div>
            <div>Sign up</div>
            <div className="nav_text_link_signin_arrow">
              <NavRightArrowIcon />
            </div>
          </Link>
        </div>
      </div>

      <div
        className="nav-25_mobile-menu_side-pane is-creambg"
        style={{
          display: activePane ? 'flex' : 'none',
          flexDirection: 'column',
          position: 'absolute',
          inset: 0,
          left: activePane ? '0%' : '102%',
          opacity: activePane ? 1 : 0,
          backgroundColor: '#fbf6f4',
          zIndex: Z_INDEX.sidePane,
        }}
      >
        {activePane && (
          <div
            className={`${paneClass} is-bottom-padding-small`}
            style={{ display: 'flex', flexDirection: 'column', flex: 1, overflowY: 'auto', minHeight: 0 }}
          >
            <MobileMenuHeader onClose={onClose} showDemoCta={showDemoCta} />

            <div className="nav-26_mobile-menu_top">
              <button
                type="button"
                className="nav-26_mobile-menu_back"
                aria-label="Back to main menu"
                style={{ background: 'transparent', border: 0, cursor: 'pointer' }}
                onClick={() => onSelectPane(null)}
              >
                <div className="nav-25_mobile-menu_back-icon w-embed">
                  <NavMobileBackIcon />
                </div>
              </button>
              <div className="nav-26_mobile-menu_top-text">{activePane.toUpperCase()}</div>
            </div>

            {activePane === 'product' && <ProductDropdown onNavigate={onClose} />}
            {activePane === 'customers' && <CustomersDropdown onNavigate={onClose} />}
            {activePane === 'solutions' && <SolutionsDropdown onNavigate={onClose} />}
            {activePane === 'resources' && <ResourcesDropdown onNavigate={onClose} />}
            {activePane === 'company' && <CompanyDropdown onNavigate={onClose} />}
          </div>
        )}
      </div>
    </div>
  );
}
