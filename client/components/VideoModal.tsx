'use client';

import { useEffect } from 'react';
import { X } from 'lucide-react';

interface VideoModalProps {
  youtubeId: string | null;
  title?: string;
  onClose: () => void;
}

export default function VideoModal({ youtubeId, title = 'Sank Product Overview', onClose }: VideoModalProps) {
  useEffect(() => {
    if (!youtubeId) return;
    document.body.classList.add('no-scroll');
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKey);
    return () => {
      document.body.classList.remove('no-scroll');
      window.removeEventListener('keydown', handleKey);
    };
  }, [youtubeId, onClose]);

  if (!youtubeId) return null;

  return (
    <div
      className="sank-modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label={title}
      onClick={onClose}
    >
      <button
        type="button"
        className="sank-modal-close"
        aria-label="Close video dialog"
        onClick={onClose}
      >
        <X size={22} />
      </button>
      <div className="sank-modal-frame" onClick={(e) => e.stopPropagation()}>
        <iframe
          width="100%"
          height="100%"
          src={`https://www.youtube-nocookie.com/embed/${encodeURIComponent(youtubeId)}?autoplay=1&rel=0`}
          title={title}
          allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; fullscreen"
          allowFullScreen
          style={{ border: 0 }}
        />
      </div>
    </div>
  );
}
