/** THE LONG CON's glyphs: the office door's frosted glass, and the book. Drawn SVG, no emoji. */
import React from "react";

/** VANCE & VANCE on frosted glass, the second one fainter than the first. */
export function DoorMark({ size = 20 }) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} aria-hidden="true">
      <rect x="4.5" y="2.5" width="15" height="19" rx="1" fill="none" stroke="currentColor" strokeWidth="1.2" />
      <path d="M7.5 9h9M7.5 12h9" stroke="currentColor" strokeWidth="1" opacity="0.85" />
      <path d="M7.5 15h9" stroke="currentColor" strokeWidth="1" opacity="0.35" />
    </svg>
  );
}

/** A ledger, closed, with a ribbon: the book of what is carried and what is owed. */
export function BookIcon() {
  return (
    <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.2">
      <path d="M6 3.5h11.5a1 1 0 0 1 1 1v15a1 1 0 0 1-1 1H6z" />
      <path d="M6 3.5v17M9 8h6.5M9 11h6.5" />
      <path d="M14.5 20.5v-4l1.5 1 1.5-1v4" />
    </svg>
  );
}
