'use client';

import { createPortal } from 'react-dom';
import { useEffect, useRef, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Command } from 'cmdk';
import { ArrowRight, ExternalLink, Search, X } from 'lucide-react';
import { COMMAND_PALETTE_GROUPS, type CommandPaletteItem } from '@/data/command-palette-items';
import styles from '@/components/CommandPalette.module.css';

export const OPEN_COMMAND_PALETTE_EVENT = 'sank:open-command-palette';

function PaletteRow({ item }: { item: CommandPaletteItem }) {
  const Icon = item.icon;
  const Arrow = item.external ? ExternalLink : ArrowRight;
  return <><span className={styles.cp_left}><Icon className={styles.cp_icon} aria-hidden="true" /><span className={styles.cp_label}>{item.title}</span></span><Arrow className={styles.cp_arrow} aria-hidden="true" /></>;
}

export default function CommandPalette() {
  const router = useRouter();
  const [mounted, setMounted] = useState(false);
  const [open, setOpen] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const previousActiveElement = useRef<HTMLElement | null>(null);

  useEffect(() => {
    // The portal must wait until the browser owns document.body after hydration.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setMounted(true);
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setOpen((current) => !current);
      }
      if (event.key === 'Escape') setOpen(false);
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
    if (!open) return;
    previousActiveElement.current = document.activeElement as HTMLElement | null;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    inputRef.current?.focus();
    return () => {
      document.body.style.overflow = previousOverflow;
      previousActiveElement.current?.focus();
    };
  }, [open]);

  const selectItem = (item: CommandPaletteItem) => {
    setOpen(false);
    if (item.external) window.open(item.href, '_blank', 'noopener,noreferrer');
    else router.push(item.href);
  };

  if (!mounted || !open) return null;
  return createPortal(
    <div className={styles.cp_overlay} onMouseDown={(event) => event.target === event.currentTarget && setOpen(false)}>
      <div className={styles.cp_modal} role="dialog" aria-modal="true" aria-labelledby="command-palette-title">
        <Command label="Search Sank" loop className={styles.cp_root}>
          <div className={styles.cp_header}>
            <Search className={styles.cp_search_icon} aria-hidden="true" />
            <Command.Input ref={inputRef} autoFocus placeholder="Search pages, products, and resources..." className={styles.cp_input} />
            <span id="command-palette-title" className={styles.cp_sr_only}>Search Sank</span>
            <button type="button" className={styles.cp_close} aria-label="Close search" onClick={() => setOpen(false)}><X aria-hidden="true" /></button>
          </div>
          <Command.List className={styles.cp_list} label="Search results">
            <Command.Empty className={styles.cp_empty}>No results found.</Command.Empty>
            {COMMAND_PALETTE_GROUPS.map((group) => <Command.Group key={group.heading} heading={group.heading} className={styles.cp_group}>
              {group.items.map((item) => <Command.Item key={item.href} value={`${item.title} ${group.heading}`} onSelect={() => selectItem(item)} className={styles.cp_item}><PaletteRow item={item} /></Command.Item>)}
            </Command.Group>)}
          </Command.List>
          <div className={styles.cp_footer}><span>↑↓ to navigate</span><span>↵ to select</span><span>esc to close</span></div>
        </Command>
      </div>
    </div>,
    document.body,
  );
}
