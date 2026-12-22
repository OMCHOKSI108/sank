import Link from 'next/link';
import { X } from 'lucide-react';
import type { TestimonialItem } from '@/data/homeSectionsData';

interface TestimonialSlideProps {
  slide: TestimonialItem & { batch: string };
  isActive: boolean;
  isCompact: boolean;
  isPlaying: boolean;
  onSelect: () => void;
  onPlay: () => void;
  onCloseVideo: () => void;
  setSlideRef: (el: HTMLDivElement | null) => void;
  setVideoRef: (el: HTMLVideoElement | null) => void;
}

export default function TestimonialSlide({
  slide,
  isActive,
  isCompact,
  isPlaying,
  onSelect,
  onPlay,
  onCloseVideo,
  setSlideRef,
  setVideoRef,
}: TestimonialSlideProps) {
  return (
    <div
      ref={setSlideRef}
      role="listitem"
      className={`testimonial-v1-slider_item splide__slide w-dyn-item${isActive ? ' is-active' : ''}${
        isCompact ? ' is-compact' : ''
      }`}
      onClick={() => {
        if (!isActive) onSelect();
      }}
    >
      <div className="testimonial-v1-slider-parent">
        <div className={`testimonial-v1-slider-frame${isPlaying ? ' is-playing' : ''}`}>
          <div className={`testimonial-v1-slider${isPlaying ? ' is-playing' : ''}`}>
            <div className="testimonial-v1-item-top">
              <img src={slide.logo} loading="lazy" alt={slide.id} className="testimonial-v1-logo" />
              <div className="testimonial-v1-control_wrap">
                <button
                  type="button"
                  data-event={slide.playEvent}
                  data-yt-id={slide.ytId}
                  aria-label={`Play ${slide.id} testimonial video`}
                  className="testimonial-video-icons is-play w-inline-block"
                  style={{ cursor: 'pointer' }}
                  onClick={(e) => {
                    e.stopPropagation();
                    onPlay();
                  }}
                >
                  <div className="testimonial-v1-icon w-embed">
                    <svg xmlns="http://www.w3.org/2000/svg" width="100%" height="100%" viewBox="0 0 20 20" fill="none" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
                      <path
                        d="M4.375 17.5C4.20924 17.5 4.05027 17.4342 3.93306 17.317C3.81585 17.1998 3.75 17.0408 3.75 16.875V3.12505C3.74999 3.01643 3.77829 2.90969 3.8321 2.81535C3.88591 2.721 3.96338 2.64231 4.05687 2.58702C4.15037 2.53174 4.25665 2.50177 4.36525 2.50008C4.47385 2.49838 4.58102 2.52502 4.67619 2.57736L17.1762 9.45236C17.2743 9.50629 17.356 9.58556 17.413 9.6819C17.47 9.77823 17.5 9.8881 17.5 10C17.5 10.1119 17.47 10.2218 17.413 10.3181C17.356 10.4145 17.2743 10.4937 17.1762 10.5477L4.67619 17.4227C4.58391 17.4734 4.48031 17.5 4.375 17.5Z"
                        fill="currentColor"
                      />
                    </svg>
                  </div>
                </button>
                <Link
                  data-event={slide.landingEvent}
                  href={slide.href}
                  aria-label={`Read ${slide.id} customer story`}
                  className="testimonial-video-icons w-inline-block"
                >
                  <div className="testimonial-v1-icon w-embed">
                    <svg xmlns="http://www.w3.org/2000/svg" width="100%" height="100%" viewBox="0 0 20 20" fill="none" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
                      <path
                        d="M6.25 3.75V5H14.1188L3.75 15.3688L4.63125 16.25L15 5.88125V13.75H16.25V3.75H6.25Z"
                        fill="currentColor"
                      />
                    </svg>
                  </div>
                </Link>
              </div>
            </div>

            <div className="testimonial-v1-slider-quote">
              <div className="testimonial-quote-text">{slide.quote}</div>
              <div className="testimonial-quote-author_wrap">
                <div>{slide.author}</div>
              </div>
            </div>
          </div>

          <div className="tetimonial-video-overlay">
            <div className="testimonial-v1-overlay" />
            <div className="testimonial-video-overlay w-embed">
              <video
                ref={setVideoRef}
                src={slide.videoSrc}
                muted
                loop
                playsInline
                preload={slide.batch === 'main' ? 'auto' : 'metadata'}
                style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover' }}
              />
            </div>
          </div>

          <div className={`testimonial-v1-slider-video${isPlaying ? ' is-playing' : ''}`}>
            {isPlaying && (
              <>
                <button
                  type="button"
                  aria-label="Close video"
                  onClick={(e) => {
                    e.stopPropagation();
                    onCloseVideo();
                  }}
                  style={{
                    position: 'absolute',
                    top: '1rem',
                    right: '1rem',
                    zIndex: 10,
                    width: '36px',
                    height: '36px',
                    borderRadius: '999px',
                    border: '1px solid rgba(255,255,255,0.4)',
                    background: 'rgba(0,0,0,0.65)',
                    color: '#ffffff',
                    display: 'inline-flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    cursor: 'pointer',
                  }}
                >
                  <X size={18} />
                </button>
                <iframe
                  title={`${slide.id} customer story video`}
                  src={`https://www.youtube-nocookie.com/embed/${encodeURIComponent(
                    slide.ytId
                  )}?autoplay=1&rel=0&playsinline=1`}
                  allow="autoplay; encrypted-media; picture-in-picture; fullscreen"
                  allowFullScreen
                />
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
