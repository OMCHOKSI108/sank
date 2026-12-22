'use client';

import { useEffect, useMemo, useRef, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { SEARCH_INDEX } from '@/data/siteData';

interface NavSearchBoxProps {
  onNavigate: () => void;
}

export default function NavSearchBox({ onNavigate }: NavSearchBoxProps) {
  const router = useRouter();
  const [searchQuery, setSearchQuery] = useState('');
  const [searchOpen, setSearchOpen] = useState(false);
  const searchWrapRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (searchWrapRef.current && !searchWrapRef.current.contains(e.target as Node)) {
        setSearchOpen(false);
      }
    };
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setSearchOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    window.addEventListener('keydown', handleKey);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      window.removeEventListener('keydown', handleKey);
    };
  }, []);

  const filteredSearch = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    if (!query) return SEARCH_INDEX.slice(0, 6);
    return SEARCH_INDEX.filter(
      (item) =>
        item.title.toLowerCase().includes(query) ||
        item.description.toLowerCase().includes(query) ||
        item.category.toLowerCase().includes(query)
    );
  }, [searchQuery]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (filteredSearch.length > 0) {
      const target = filteredSearch[0].href;
      setSearchOpen(false);
      onNavigate();
      router.push(target);
    }
  };

  return (
    <div id="sank_search_component" ref={searchWrapRef} className="search_component is-visible">
      <div className="search_modal_form w-form">
        <form id="wf-form-search-box" onSubmit={handleSearchSubmit}>
          <input
            className="search_modal is-icon-black w-input"
            maxLength={256}
            name="q"
            placeholder="Search"
            type="search"
            id="search-box"
            autoComplete="off"
            value={searchQuery}
            onFocus={() => setSearchOpen(true)}
            onChange={(e) => {
              setSearchQuery(e.target.value);
              setSearchOpen(true);
            }}
          />
        </form>
      </div>
      {searchOpen && (
        <div className="sank-search-dropdown" role="listbox" aria-label="Search suggestions">
          {filteredSearch.length > 0 ? (
            filteredSearch.map((item) => (
              <Link
                key={`${item.category}-${item.href}-${item.title}`}
                href={item.href}
                role="option"
                aria-selected="false"
                className="sank-search-result-item"
                onClick={() => {
                  setSearchOpen(false);
                  onNavigate();
                }}
              >
                <span className="sank-search-result-category">{item.category}</span>
                <span className="sank-search-result-title">{item.title}</span>
                <span className="sank-search-result-desc">{item.description}</span>
              </Link>
            ))
          ) : (
            <div className="sank-search-result-item">
              <span className="sank-search-result-desc">No matching sections found for “{searchQuery}”.</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
