'use client';

import { ChevronDown, ClipboardList, Clock, FileText, Inbox, Mic, Sparkles, SquareCheckBig, Video } from 'lucide-react';

const UTILITY_ICONS = [SquareCheckBig, Inbox, ClipboardList, Video, Mic, Clock, FileText];

export default function TopBar() {
  return (
    <header className="dash-topbar">
      <div className="dash-topbar-center">
        <div className="dash-search-pill">
          <span>Search</span>
          <span className="dash-search-kbd">Ctrl K</span>
        </div>
        <button type="button" className="dash-create-btn">
          Create
          <Sparkles size={15} color="#FB7185" />
        </button>
      </div>

      <div className="dash-topbar-right">
        {UTILITY_ICONS.map((Icon, i) => (
          <button type="button" key={i} className="dash-icon-btn" aria-label="Utility action">
            <Icon size={16} />
          </button>
        ))}

        <div className="dash-avatar-wrap">
          <div className="dash-avatar">
            OC
            <span className="dash-avatar-dot" />
          </div>
          <ChevronDown size={14} color="#9ca3af" />
        </div>
      </div>
    </header>
  );
}
