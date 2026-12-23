export default function AgentGlyph({ size = 28 }: { size?: number }) {
  const h = size;
  const w = size * 1.5;
  return (
    <svg width={w} height={h} viewBox="0 0 30 20" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <defs>
        <linearGradient id="dashGlyphLeft" x1="0" y1="0" x2="12" y2="20" gradientUnits="userSpaceOnUse">
          <stop stopColor="#F43F5E" />
          <stop offset="1" stopColor="#FB923C" />
        </linearGradient>
        <linearGradient id="dashGlyphRight" x1="18" y1="0" x2="30" y2="20" gradientUnits="userSpaceOnUse">
          <stop stopColor="#6366F1" />
          <stop offset="1" stopColor="#38BDF8" />
        </linearGradient>
      </defs>
      <rect x="10" y="8" width="10" height="4" rx="2" fill="#D1D5DB" />
      <rect x="0" y="2" width="14" height="16" rx="8" fill="url(#dashGlyphLeft)" />
      <rect x="16" y="2" width="14" height="16" rx="8" fill="url(#dashGlyphRight)" />
    </svg>
  );
}
