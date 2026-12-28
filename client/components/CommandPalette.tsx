'use client';

import { useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { createPortal } from 'react-dom';
import { useRouter } from 'next/navigation';
import { Command } from 'cmdk';
import { ArrowRight, ExternalLink, Search } from 'lucide-react';
import { COMMAND_PALETTE_GROUPS, type CommandPaletteItem } from '@/data/command-palette-items';

export const OPEN_COMMAND_PALETTE_EVENT = 'sank:open-command-palette';

const emptySubscribe = () => () => {};
const isClient = () => true;
const isServer = () => false;

function PaletteRow({ item }: { item: CommandPaletteItem }) {
  const Icon = item.icon;
  const Arrow = item.external ? ExternalLink : ArrowRight;
  return (
    <>
      <span className="sank-cp-item-left">
        <Icon className="sank-cp-item-icon" aria-hidden="true" />
        <span className="sank-cp-item-label">{item.title}</span>
      </span>
      <Arrow className="sank-cp-item-arrow" aria-hidden="true" />
    </>
  );
}

export default function CommandPalette() {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const mounted = useSyncExternalStore(emptySubscribe, isClient, isServer);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setOpen((current) => !current);
      } else if (event.key === 'Escape') {
        setOpen(false);
      }
    };
    const onOpenRequest = () => setOpen(true);
    window.addEventListener('keydown', onKeyDown);
    window.addEventListener(OPEN_COMMAND_PALETTE_EVENT, onOpenRequest);
    return () => {
      window.removeEventListener('keydown', onKeyDown);
      window.removeEventListener(OPEN_COMMAND_PALETTE_EVENT, onOpenRequest);
    };
  }, []);

  useEffect(() => {
    if (open) inputRef.current?.focus();
  }, [open]);

  if (!mounted || !open) return null;

  return createPortal(
    <div className="sank-cp-overlay" onMouseDown={(event) => {
      if (event.target === event.currentTarget) setOpen(false);
    }}>
      <div className="sank-cp-modal" role="dialog" aria-modal="true" aria-label="Search Sank">
        <Command className="sank-cp-root" label="Search Sank" loop>
          <div className="sank-cp-header">
            <Search className="sank-cp-search-icon" aria-hidden="true" />
            <Command.Input
              ref={inputRef}
              autoFocus
              placeholder="Search pages, products, and resources..."
              className="sank-cp-input"
            />
          </div>

          <Command.List className="sank-cp-list" label="Search results">
            <Command.Empty className="sank-cp-empty">No results found.</Command.Empty>
            {COMMAND_PALETTE_GROUPS.map((group) => (
              <Command.Group key={group.heading} heading={group.heading} className="sank-cp-group">
                {group.items.map((item) =>
                  item.external ? (
                    <Command.Item
                      key={item.href}
                      value={`${item.title} ${group.heading}`}
                      asChild
                      className="sank-cp-item"
                    >
                      <a
                        href={item.href}
                        target="_blank"
                        rel="noopener noreferrer"
                        onClick={() => setOpen(false)}
                      >
                        <PaletteRow item={item} />
                      </a>
                    </Command.Item>
                  ) : (
                    <Command.Item
                      key={item.href}
                      value={`${item.title} ${group.heading}`}
                      onSelect={() => {
                        setOpen(false);
                        router.push(item.href);
                      }}
                      className="sank-cp-item"
                    >
                      <PaletteRow item={item} />
                    </Command.Item>
                  )
                )}
              </Command.Group>
            ))}
          </Command.List>

          <div className="sank-cp-footer">
            <span>↑↓ to navigate</span>
            <span>↵ to select</span>
            <span>esc to close</span>
          </div>
        </Command>
      </div>
    </div>,
    document.body
  );
}
