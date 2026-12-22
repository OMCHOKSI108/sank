export function ArrowCircleBlueIcon({ idPrefix = 'blue' }: { idPrefix?: string }) {
  const filterId = `filter0_f_${idPrefix}`;
  return (
    <svg width="38" height="38" viewBox="0 0 38 38" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <g opacity="0.4" filter={`url(#${filterId})`}>
        <circle cx="19" cy="19" r="12" fill="#535BFF" />
      </g>
      <circle cx="19" cy="19" r="12" fill="#343CED" />
      <path d="M19.3945 14.5L23.3945 19L19.3945 23.5" stroke="white" strokeMiterlimit="10" />
      <path d="M14.3945 19H23.6045" stroke="white" strokeMiterlimit="10" />
      <defs>
        <filter
          id={filterId}
          x="0"
          y="0"
          width="38"
          height="38"
          filterUnits="userSpaceOnUse"
          colorInterpolationFilters="sRGB"
        >
          <feFlood floodOpacity="0" result="BackgroundImageFix" />
          <feBlend mode="normal" in="SourceGraphic" in2="BackgroundImageFix" result="shape" />
          <feGaussianBlur stdDeviation="3.5" result="effect1_foregroundBlur" />
        </filter>
      </defs>
    </svg>
  );
}

export function ArrowCircleOutlineMobileIcon() {
  return (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <circle cx="12" cy="12" r="11.75" stroke="black" strokeWidth="0.5" />
      <path d="M12.3945 7.5L16.3945 12L12.3945 16.5" stroke="black" strokeWidth="0.5" strokeMiterlimit="10" />
      <path d="M7.39453 12H16.6045" stroke="black" strokeWidth="0.5" strokeMiterlimit="10" />
    </svg>
  );
}

export function WorkAIDotIcon() {
  return (
    <svg width="3" height="3" viewBox="0 0 3 3" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <circle cx="1.5" cy="1.5" r="1.5" fill="currentColor" />
    </svg>
  );
}

export function WorkAIArrowIcon() {
  return (
    <svg width="17" height="12" viewBox="0 0 17 12" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <path d="M10.7792 0.332031L15.7399 5.91282L10.7792 11.4936" stroke="white" strokeMiterlimit="10" />
      <path d="M0 5.91553L16 5.91553" stroke="white" strokeMiterlimit="10" />
    </svg>
  );
}
