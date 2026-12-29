interface CalligraphyPillarProps {
  side: 'left' | 'right';
  className?: string;
}

export default function CalligraphyPillar({ side, className }: CalligraphyPillarProps) {
  return (
    <div className={className} aria-hidden="true">
      <svg
        viewBox="0 0 180 760"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        style={{
          width: '100%',
          height: '100%',
          transform: side === 'right' ? 'scaleX(-1)' : undefined,
        }}
      >
        {/* Pillar capital scrollwork */}
        <path
          d="M28 54 C28 34, 52 24, 68 38 C78 46, 72 62, 58 60 C48 58, 46 46, 56 42"
          stroke="#b4a7f5"
          strokeWidth="1.6"
          strokeLinecap="round"
        />
        <path
          d="M152 54 C152 34, 128 24, 112 38 C102 46, 108 62, 122 60 C132 58, 134 46, 124 42"
          stroke="#b4a7f5"
          strokeWidth="1.6"
          strokeLinecap="round"
        />
        <path
          d="M22 72 H158 M32 82 H148 M38 92 H142"
          stroke="#d4d4d8"
          strokeWidth="1.4"
          strokeLinecap="round"
        />
        <path
          d="M90 18 C96 32, 104 42, 90 56 C76 42, 84 32, 90 18 Z"
          stroke="#8b7cf6"
          strokeWidth="1.4"
          fill="#f3f1ff"
        />

        {/* Fluted pillar shaft */}
        <line x1="48" y1="98" x2="48" y2="662" stroke="#e4e4e7" strokeWidth="1.5" />
        <line x1="66" y1="98" x2="66" y2="662" stroke="#ececf0" strokeWidth="1.2" />
        <line x1="90" y1="98" x2="90" y2="662" stroke="#d4d4d8" strokeWidth="1.4" />
        <line x1="114" y1="98" x2="114" y2="662" stroke="#ececf0" strokeWidth="1.2" />
        <line x1="132" y1="98" x2="132" y2="662" stroke="#e4e4e7" strokeWidth="1.5" />

        {/* Flowing vertical calligraphy ribbon & filigree */}
        <path
          d="M90 108 C52 150, 128 196, 90 242 C52 288, 128 334, 90 380 C52 426, 128 472, 90 518 C52 564, 128 610, 90 652"
          stroke="#8b7cf6"
          strokeWidth="1.75"
          strokeLinecap="round"
          opacity="0.7"
        />
        <path
          d="M72 172 C56 178, 54 196, 70 202 C82 206, 86 192, 76 188"
          stroke="#b4a7f5"
          strokeWidth="1.3"
          strokeLinecap="round"
        />
        <path
          d="M108 308 C124 314, 126 332, 110 338 C98 342, 94 328, 104 324"
          stroke="#b4a7f5"
          strokeWidth="1.3"
          strokeLinecap="round"
        />
        <path
          d="M72 444 C56 450, 54 468, 70 474 C82 478, 86 464, 76 460"
          stroke="#b4a7f5"
          strokeWidth="1.3"
          strokeLinecap="round"
        />
        <path
          d="M108 580 C124 586, 126 604, 110 610 C98 614, 94 600, 104 596"
          stroke="#b4a7f5"
          strokeWidth="1.3"
          strokeLinecap="round"
        />

        {/* Medallion accents along shaft */}
        <circle cx="90" cy="242" r="5" fill="#f3f1ff" stroke="#8b7cf6" strokeWidth="1.4" />
        <circle cx="90" cy="380" r="6" fill="#f3f1ff" stroke="#6d5dfc" strokeWidth="1.5" />
        <circle cx="90" cy="518" r="5" fill="#f3f1ff" stroke="#8b7cf6" strokeWidth="1.4" />

        {/* Pillar base plinth & scrollwork */}
        <path
          d="M38 668 H142 M30 678 H150 M20 690 H160"
          stroke="#d4d4d8"
          strokeWidth="1.5"
          strokeLinecap="round"
        />
        <path
          d="M28 706 C28 726, 52 736, 68 722 C78 714, 72 698, 58 700 C48 702, 46 714, 56 718"
          stroke="#b4a7f5"
          strokeWidth="1.6"
          strokeLinecap="round"
        />
        <path
          d="M152 706 C152 726, 128 736, 112 722 C102 714, 108 698, 122 700 C132 702, 134 714, 124 718"
          stroke="#b4a7f5"
          strokeWidth="1.6"
          strokeLinecap="round"
        />
        <path
          d="M90 742 C96 728, 104 718, 90 704 C76 718, 84 728, 90 742 Z"
          stroke="#8b7cf6"
          strokeWidth="1.4"
          fill="#f3f1ff"
        />
      </svg>
    </div>
  );
}
