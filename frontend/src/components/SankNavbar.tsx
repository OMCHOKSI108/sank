"use client";

import { useState } from "react";

import { SankMark } from "@/components/SankMark";
import { navigation } from "@/lib/navigation";

function MenuIcon({ open }: { open: boolean }) {
  return open ? (
    <svg aria-hidden="true" viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="#3f3f46" strokeWidth="1.7">
      <path d="m6 6 12 12M18 6 6 18" />
    </svg>
  ) : (
    <svg aria-hidden="true" viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="#3f3f46" strokeWidth="1.7">
      <path d="M4 7h16M4 12h16M4 17h16" />
    </svg>
  );
}

export function SankNavbar() {
  const [open, setOpen] = useState(false);

  return (
    <header className="sticky top-0 z-50 border-b border-[#e5e5e5] bg-white">
      <div className="mx-auto flex h-[74px] max-w-[1440px] items-center justify-between px-5 sm:px-8 lg:px-12">
        <a href="#top" className="flex items-center gap-3" aria-label="Sank home">
          <SankMark size={44} />
          <span className="text-xl font-bold text-[#232432] tracking-[-0.04em]">sank</span>
        </a>

        <nav className="hidden items-center gap-8 lg:flex" aria-label="Main navigation">
          {navigation.map((item) => (
            <a key={item} href={`#${item.toLowerCase()}`} className="nav-link">
              {item}
              <span className="ml-1 text-[10px] text-[#3f3f46]">⌄</span>
            </a>
          ))}
        </nav>

        <div className="hidden items-center gap-5 lg:flex">
          <a href="#signin" className="nav-link">Sign in</a>
        </div>

        <button
          type="button"
          className="rounded-full border border-[#e5e5e5] p-2 lg:hidden"
          aria-label={open ? "Close menu" : "Open menu"}
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          <MenuIcon open={open} />
        </button>
      </div>

      {open && (
        <div className="border-t border-[#e5e5e5] bg-white px-5 py-5 lg:hidden">
          <nav className="flex flex-col gap-4" aria-label="Mobile navigation">
            {navigation.map((item) => (
              <a key={item} href={`#${item.toLowerCase()}`} className="nav-link text-base" onClick={() => setOpen(false)}>
                {item}
              </a>
            ))}
            <div className="mt-2 flex items-center gap-4 border-t border-[#e5e5e5] pt-4">
              <a href="#signin" className="nav-link">Sign in</a>
            </div>
          </nav>
        </div>
      )}
    </header>
  );
}
