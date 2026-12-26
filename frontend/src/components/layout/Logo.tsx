import { Link } from "react-router-dom";

export function HangerMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden>
      <rect width="32" height="32" rx="6" fill="#f5b82e" />
      <path
        d="M13 10.2a3 3 0 1 1 4.6 2.5c-1 .6-1.6 1.2-1.6 2.3l9.3 5.6c1.6 1 .9 3.4-1 3.4H7.700c-1.900 0-2.600-2.400-1-3.400L16 15"
        fill="none"
        stroke="#161d3d"
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function Logo() {
  return (
    <Link to="/" className="flex items-center gap-2.5 text-lg font-bold tracking-tight whitespace-nowrap" aria-label="StyleFit AI home">
      <HangerMark className="size-8 shrink-0" />
      <span style={{ fontStretch: "118%" }}>StyleFit AI</span>
    </Link>
  );
}
