'use client';

import { useSyncExternalStore } from 'react';
import { Search } from 'lucide-react';
import { OPEN_COMMAND_PALETTE_EVENT } from '@/components/CommandPalette';

interface NavSearchBoxProps {
  onNavigate: () => void;
}

const noopSubscribe = () => () => {};
const getClientPlatform = () => /Mac|iPhone|iPad|iPod/.test(navigator.userAgent);
const getServerPlatform = () => true;

export default function NavSearchBox({ onNavigate }: NavSearchBoxProps) {
  const isMac = useSyncExternalStore(noopSubscribe, getClientPlatform, getServerPlatform);

  const openPalette = () => {
    onNavigate();
    window.dispatchEvent(new Event(OPEN_COMMAND_PALETTE_EVENT));
  };

  return (
    <button
      type="button"
      id="sank_search_component"
      aria-label="Search Sank"
      aria-keyshortcuts="Meta+K Control+K"
      onClick={openPalette}
      className="sank-search-trigger"
    >
      <Search className="h-4 w-4 shrink-0" aria-hidden="true" />
      <span>Search</span>
      <kbd className="sank-search-trigger-kbd">{isMac ? '⌘K' : 'Ctrl K'}</kbd>
    </button>
  );
}
