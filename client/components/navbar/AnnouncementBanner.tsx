'use client';

import Link from 'next/link';
import { NavBannerArrowIcon, NavBannerCloseIcon } from '@/components/NavIcons';

interface AnnouncementBannerProps {
  visible: boolean;
  onDismiss: () => void;
}

export default function AnnouncementBanner({ visible, onDismiss }: AnnouncementBannerProps) {
  if (!visible) return null;

  return (
    <div id="top-banner" className="navbar_banner is-inside-nav is-go">
      <div id="announcement-banner" className="navbar_announcement_component is-go">
        <div className="navbar_banner_content-wrap">
          <div className="hide-tablet is-go">Bad AI architecture ate your token budget</div>
          <div className="navbar-banner_mobile-text is-go">Bad AI architecture ate your token budget</div>
          <Link
            id="nav-banner-cta-inside-navbar"
            data-event="nav_banner_cta_click"
            href="/ai-token-economics"
            className="nanobar-button w-inline-block"
          >
            <div className="nav-banner-link-text-wrap is-go">
              <div className="nanobar-button-text">Explore the AI Token Savings Story</div>
              <div className="navbar_banner_link_underline is-go" />
            </div>
            <div className="icon-embed-xxsmall is-nav-banner-icon is-green w-embed">
              <NavBannerArrowIcon />
            </div>
          </Link>
        </div>
      </div>
      <button
        type="button"
        tabIndex={0}
        aria-label="Close announcement banner"
        className="navbar_banner_close"
        style={{ background: 'transparent', border: 0, cursor: 'pointer' }}
        onClick={onDismiss}
      >
        <div className="navbar_banner_close-icon is-go w-embed">
          <NavBannerCloseIcon />
        </div>
      </button>
    </div>
  );
}
