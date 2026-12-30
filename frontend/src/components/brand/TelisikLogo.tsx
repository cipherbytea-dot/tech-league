"use client";

import { useId } from "react";

interface TelisikLogoProps {
  className?: string;
}

/** Logo resmi Telisik dari aset `logo-telisik.svg` di root repositori. */
export function TelisikLogo({ className }: TelisikLogoProps) {
  const uid = useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const folderClipId = `telisik-folder-${uid}`;
  const lensClipId = `telisik-lens-${uid}`;

  return (
    <svg
      aria-hidden="true"
      className={className}
      fill="none"
      viewBox="0 0 512 512"
      xmlns="http://www.w3.org/2000/svg"
    >
      <defs>
        <clipPath id={folderClipId}>
          <rect height="512" rx="84" width="512" x="0" y="0" />
        </clipPath>
        <clipPath id={lensClipId}>
          <circle cx="236" cy="246" r="118" />
        </clipPath>
      </defs>
      <g clipPath={`url(#${folderClipId})`}>
        <rect fill="#002045" height="512" rx="84" width="512" x="0" y="0" />
        <rect fill="#DDE2F3" height="414" width="318" x="114" y="64" />
        <rect fill="#FFFFFF" height="424" width="322" x="92" y="54" />
        <g fill="#C4C6CF">
          <rect height="10" rx="2" width="248" x="128" y="88" />
          <rect height="10" rx="2" width="248" x="128" y="114" />
          <rect height="10" rx="2" width="190" x="128" y="140" />
          <rect height="10" rx="2" width="248" x="128" y="180" />
          <rect height="10" rx="2" width="248" x="128" y="206" />
          <rect height="10" rx="2" width="248" x="128" y="232" />
          <rect height="10" rx="2" width="248" x="128" y="258" />
          <rect height="10" rx="2" width="248" x="128" y="284" />
          <rect height="10" rx="2" width="248" x="128" y="324" />
          <rect height="10" rx="2" width="210" x="128" y="350" />
          <rect height="10" rx="2" width="160" x="128" y="390" />
        </g>
        <g transform="translate(18 0)">
          <circle cx="236" cy="246" fill="#FFFFFF" r="122" />
          <g clipPath={`url(#${lensClipId})`}>
            <g fill="#B0BAC9">
              <rect height="11" rx="2" width="176" x="148" y="176" />
              <rect height="11" rx="2" width="46" x="136" y="204" />
              <rect height="11" rx="2" width="46" x="290" y="204" />
              <rect height="11" rx="2" width="54" x="132" y="232" />
              <rect height="11" rx="2" width="54" x="286" y="232" />
              <rect height="11" rx="2" width="50" x="136" y="260" />
              <rect height="11" rx="2" width="50" x="286" y="260" />
              <rect height="11" rx="2" width="46" x="148" y="288" />
              <rect height="11" rx="2" width="86" x="278" y="288" />
              <rect height="11" rx="2" width="140" x="166" y="316" />
            </g>
            <path
              d="M180 184 H292 V222 H276 L272 202 H247 V290 L264 294 V308 H208 V294 L225 290 V202 H200 L196 222 H180 Z"
              fill="#002045"
            />
            <path
              d="M148 190 A106 106 0 0 1 244 142"
              stroke="#D6E3FF"
              strokeLinecap="round"
              strokeWidth="10"
            />
          </g>
          <circle cx="236" cy="246" fill="none" r="133" stroke="#9AA5B8" strokeWidth="16" />
          <circle cx="236" cy="246" fill="none" r="144" stroke="#002045" strokeWidth="9" />
          <circle cx="236" cy="246" fill="none" r="122" stroke="#002045" strokeWidth="8" />
          <g transform="rotate(45 338 348)">
            <rect
              fill="#9AA5B8"
              height="32"
              stroke="#002045"
              strokeWidth="8"
              width="26"
              x="330"
              y="334"
            />
            <rect
              fill="#273141"
              height="48"
              rx="14"
              stroke="#002045"
              strokeWidth="8"
              width="136"
              x="354"
              y="326"
            />
            <rect fill="#434D5E" height="12" rx="6" width="110" x="366" y="336" />
          </g>
        </g>
      </g>
    </svg>
  );
}
