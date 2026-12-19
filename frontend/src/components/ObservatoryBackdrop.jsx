const stars = Array.from({ length: 84 }, (_, index) => ({
  x: (index * 197 + 53) % 1200,
  y: 18 + ((index * 83 + 29) % 300),
  r: 0.55 + ((index * 17) % 9) / 10,
  opacity: 0.16 + ((index * 13) % 7) / 13,
}));

const columns = Array.from({ length: 22 }, (_, index) => 408 + index * 18);

/** Lightweight, deterministic SVG artwork for the DataSense observatory hero. */
export default function ObservatoryBackdrop() {
  return (
    <svg viewBox="0 0 1200 620" preserveAspectRatio="xMidYMid slice" role="presentation" focusable="false">
      <defs>
        <linearGradient id="ds-observatory-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#101a2a"/>
          <stop offset=".68" stopColor="#26394a"/>
          <stop offset="1" stopColor="#506b70"/>
        </linearGradient>
        <radialGradient id="ds-observatory-glow" cx="70%" cy="54%" r="55%">
          <stop offset="0" stopColor="#d9c99f" stopOpacity=".28"/>
          <stop offset=".48" stopColor="#9eaa9a" stopOpacity=".08"/>
          <stop offset="1" stopColor="#9eaa9a" stopOpacity="0"/>
        </radialGradient>
        <linearGradient id="ds-observatory-water" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#435e68"/>
          <stop offset="1" stopColor="#142638"/>
        </linearGradient>
        <linearGradient id="ds-observatory-reflection" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#e8d7b5" stopOpacity=".36"/>
          <stop offset="1" stopColor="#e8d7b5" stopOpacity="0"/>
        </linearGradient>
        <filter id="ds-observatory-soften"><feGaussianBlur stdDeviation="13"/></filter>
      </defs>

      <rect width="1200" height="620" fill="url(#ds-observatory-sky)"/>
      <rect width="1200" height="620" fill="url(#ds-observatory-glow)"/>
      <g fill="#f4ead3">
        {stars.map((star, index) => <circle key={index} cx={star.x} cy={star.y} r={star.r} opacity={star.opacity}/>)}
      </g>

      <g opacity=".3" fill="none" stroke="#9aa99b" strokeWidth="1.3">
        <path d="M0 0 C95 95 58 172 118 252 S166 335 120 420"/>
        <path d="M0 0 C142 82 123 170 174 238 S201 333 170 385"/>
        <path d="M1200 0 C1105 95 1142 172 1082 252 S1034 335 1080 420"/>
        <path d="M1200 0 C1058 82 1077 170 1026 238 S999 333 1030 385"/>
      </g>
      <g fill="#82988a" opacity=".34">
        {Array.from({ length: 19 }, (_, index) => (
          <ellipse key={index} cx={index * 8 + 9} cy={index * 17 + 34} rx="8" ry="2.1" transform={`rotate(${index % 2 ? 34 : -34} ${index * 8 + 9} ${index * 17 + 34})`}/>
        ))}
        {Array.from({ length: 19 }, (_, index) => (
          <ellipse key={index} cx={1191 - index * 8} cy={index * 17 + 34} rx="8" ry="2.1" transform={`rotate(${index % 2 ? -34 : 34} ${1191 - index * 8} ${index * 17 + 34})`}/>
        ))}
      </g>

      <ellipse cx="760" cy="416" rx="360" ry="72" fill="#d7c59a" opacity=".09" filter="url(#ds-observatory-soften)"/>
      <path d="M0 408 C150 390 238 421 350 404 S540 394 620 408 H890 C1000 385 1090 419 1200 395 V455 H0Z" fill="#182b3a"/>
      <g transform="translate(0 0)">
        <path d="M370 420 V344 H830 V420Z" fill="#233b49"/>
        <path d="M394 346 H806 L780 321 H420Z" fill="#304b56"/>
        <path d="M440 321 H760 L737 300 H463Z" fill="#344e57"/>
        <path d="M493 300 A107 92 0 0 1 707 300Z" fill="#344d57"/>
        <path d="M485 300 A115 98 0 0 1 715 300" fill="none" stroke="#d8c79c" strokeWidth="2" opacity=".62"/>
        <path d="M594 300 V280 H606 V300" fill="#c8b47d"/>
        <circle cx="600" cy="273" r="4" fill="#e8d7b5"/>
        <path d="M570 420 V376 A30 30 0 0 1 630 376 V420Z" fill="#d7c69d" opacity=".76"/>
        <path d="M580 420 V379 A20 20 0 0 1 620 379 V420Z" fill="#182b3a"/>
        {columns.map((x) => <path key={x} d={`M${x} 350 V418`} stroke="#d9d2b9" strokeWidth="2" opacity=".25"/>)}
        <path d="M350 420 H850 M386 345 H814 M460 300 H740" stroke="#b9aa83" strokeWidth="1.2" opacity=".45"/>
        <path d="M360 421 H840" stroke="#e3d2a9" strokeWidth="2" opacity=".32"/>
      </g>
      <g fill="#142735">
        <path d="M0 422 C74 389 122 400 174 420 C221 389 267 395 310 421 V465 H0Z"/>
        <path d="M890 420 C944 394 1000 389 1052 420 C1094 398 1148 391 1200 417 V465 H890Z"/>
        <path d="M70 422 Q102 350 129 422 Q155 358 180 422 Q207 371 228 422Z"/>
        <path d="M980 422 Q1008 347 1037 422 Q1063 354 1087 422 Q1114 367 1138 422Z"/>
      </g>

      <rect y="455" width="1200" height="165" fill="url(#ds-observatory-water)"/>
      <path d="M540 456 H660 L720 620 H480Z" fill="url(#ds-observatory-reflection)" opacity=".62"/>
      <g fill="none" stroke="#d5c49c" opacity=".2">
        {Array.from({ length: 13 }, (_, index) => <path key={index} d={`M${455 - index * 15} ${476 + index * 10} Q600 ${470 + index * 10} ${745 + index * 15} ${476 + index * 10}`} strokeWidth={index % 3 === 0 ? 1.4 : .7}/>)}
      </g>
      <g fill="#8ea19a" opacity=".12">
        {Array.from({ length: 9 }, (_, index) => <path key={index} d={`M${index * 150} ${500 + (index % 3) * 22} h90`} stroke="#a9b8a7" strokeWidth="1"/>)}
      </g>
      <path d="M0 455 H1200" stroke="#d7c79e" strokeWidth="1.2" opacity=".24"/>
    </svg>
  );
}
