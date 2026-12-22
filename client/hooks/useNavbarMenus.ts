import { useCallback, useEffect, useRef, useState } from 'react';
import type { MenuKey } from '@/components/navbar/types';

export function useNavbarMenus() {
  const [activeDesktopMenu, setActiveDesktopMenu] = useState<MenuKey | null>(null);
  const [activeTransitionMenu, setActiveTransitionMenu] = useState<MenuKey | null>(null);
  const [resourceSweep, setResourceSweep] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [activeMobilePane, setActiveMobilePane] = useState<MenuKey | null>(null);

  const hoverTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const leaveTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const sweepTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const justOpenedGraceTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const justOpenedByHoverRef = useRef(false);

  const clearTimers = useCallback(() => {
    if (hoverTimeoutRef.current) {
      clearTimeout(hoverTimeoutRef.current);
      hoverTimeoutRef.current = null;
    }
    if (leaveTimeoutRef.current) {
      clearTimeout(leaveTimeoutRef.current);
      leaveTimeoutRef.current = null;
    }
    if (sweepTimeoutRef.current) {
      clearTimeout(sweepTimeoutRef.current);
      sweepTimeoutRef.current = null;
    }
    if (justOpenedGraceTimerRef.current) {
      clearTimeout(justOpenedGraceTimerRef.current);
      justOpenedGraceTimerRef.current = null;
    }
  }, []);

  const closeDesktopMenus = useCallback(() => {
    setActiveDesktopMenu(null);
    setActiveTransitionMenu(null);
    setResourceSweep(false);
  }, []);

  const closeAllMenus = useCallback(() => {
    clearTimers();
    closeDesktopMenus();
    setMobileMenuOpen(false);
    setActiveMobilePane(null);
  }, [clearTimers, closeDesktopMenus]);

  const handleDesktopEnter = useCallback(
    (key: MenuKey) => {
      clearTimers();
      if (activeDesktopMenu !== key) {
        justOpenedByHoverRef.current = true;
        justOpenedGraceTimerRef.current = setTimeout(() => {
          justOpenedByHoverRef.current = false;
        }, 280);
      }
      setActiveDesktopMenu(key);
      if (key !== 'resources') setResourceSweep(false);

      hoverTimeoutRef.current = setTimeout(() => {
        setActiveTransitionMenu(key);
        if (key === 'resources') {
          sweepTimeoutRef.current = setTimeout(() => setResourceSweep(true), 180);
        }
      }, 30);
    },
    [activeDesktopMenu, clearTimers]
  );

  const handleDesktopLeave = useCallback(() => {
    if (hoverTimeoutRef.current) clearTimeout(hoverTimeoutRef.current);
    if (sweepTimeoutRef.current) clearTimeout(sweepTimeoutRef.current);
    leaveTimeoutRef.current = setTimeout(() => {
      closeDesktopMenus();
    }, 220);
  }, [closeDesktopMenus]);

  const cancelLeaveTimer = useCallback(() => {
    if (leaveTimeoutRef.current) clearTimeout(leaveTimeoutRef.current);
  }, []);

  const handleToggleClick = useCallback(
    (key: MenuKey) => {
      if (activeDesktopMenu === key) {
        if (justOpenedByHoverRef.current) return;
        clearTimers();
        closeDesktopMenus();
      } else {
        handleDesktopEnter(key);
      }
    },
    [activeDesktopMenu, clearTimers, closeDesktopMenus, handleDesktopEnter]
  );

  useEffect(() => {
    const desktopMQ = window.matchMedia('(min-width: 992px)');
    const handleChange = (e: MediaQueryListEvent) => {
      if (e.matches) {
        setMobileMenuOpen(false);
        setActiveMobilePane(null);
      }
    };
    desktopMQ.addEventListener('change', handleChange);
    return () => desktopMQ.removeEventListener('change', handleChange);
  }, []);

  useEffect(() => {
    if (mobileMenuOpen) document.body.classList.add('no-scroll');
    else document.body.classList.remove('no-scroll');
    return () => document.body.classList.remove('no-scroll');
  }, [mobileMenuOpen]);

  useEffect(() => clearTimers, [clearTimers]);

  return {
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
  };
}
