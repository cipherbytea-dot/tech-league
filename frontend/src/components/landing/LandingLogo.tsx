interface LandingLogoProps {
  className?: string;
}

export function LandingLogo({ className }: LandingLogoProps) {
  return (
    <svg
      aria-hidden="true"
      className={className}
      fill="none"
      viewBox="0 0 512 512"
      xmlns="http://www.w3.org/2000/svg"
    >
      <rect fill="#001B3A" height="512" rx="96" width="512" />
      <rect fill="#E2E8F5" height="412" width="18" x="416" y="64" />
      <rect fill="#FFFFFF" height="422" width="324" x="92" y="54" />
      <g fill="#B0BAC9">
        <rect height="10" rx="5" width="248" x="128" y="88" />
        <rect height="10" rx="5" width="248" x="128" y="114" />
        <rect height="10" rx="5" width="180" x="128" y="140" />
        <rect height="10" rx="5" width="160" x="128" y="394" />
        <rect height="10" rx="5" width="210" x="128" y="420" />
      </g>
      <g transform="rotate(42 352 362)">
        <rect
          fill="#94A3B8"
          height="34"
          stroke="#001B3A"
          strokeLinejoin="round"
          strokeWidth="10"
          width="36"
          x="334"
          y="352"
        />
        <rect
          fill="#1E293B"
          height="118"
          rx="22"
          stroke="#001B3A"
          strokeWidth="10"
          width="60"
          x="322"
          y="382"
        />
      </g>
      <circle cx="256" cy="248" fill="#001B3A" r="144" />
      <circle cx="256" cy="248" fill="#94A3B8" r="132" />
      <circle cx="256" cy="248" fill="#001B3A" r="116" />
      <circle cx="256" cy="248" fill="#FFFFFF" r="106" />
      <g fill="#B0BAC9">
        <rect height="10" rx="5" width="160" x="176" y="176" />
        <rect height="10" rx="5" width="46" x="158" y="204" />
        <rect height="10" rx="5" width="46" x="308" y="204" />
        <rect height="10" rx="5" width="52" x="152" y="232" />
        <rect height="10" rx="5" width="52" x="308" y="232" />
        <rect height="10" rx="5" width="46" x="158" y="260" />
        <rect height="10" rx="5" width="46" x="308" y="260" />
        <rect height="10" rx="5" width="42" x="172" y="288" />
        <rect height="10" rx="5" width="42" x="298" y="288" />
        <rect height="10" rx="5" width="132" x="190" y="316" />
      </g>
      <path
        d="M 168 198 A 104 104 0 0 1 258 152"
        stroke="#DBEAFE"
        strokeLinecap="round"
        strokeWidth="11"
      />
      <path
        d="M 196 184 H 316 V 222 H 294 V 204 H 274 V 296 H 290 V 314 H 222 V 296 H 238 V 204 H 218 V 222 H 196 Z"
        fill="#001B3A"
      />
    </svg>
  );
}
