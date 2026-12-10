// Flat, filled icons for the campaign register (no outlines, one 24px grid).
import type { RankingPrize } from "./types";

interface IconProps {
  className?: string;
  size?: number;
}

export function MotorbikeIcon({ className, size = 24 }: IconProps) {
  return (
    <svg className={className} width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <circle cx="5.5" cy="16.5" r="3.5" fill="currentColor" />
      <circle cx="18.5" cy="16.5" r="3.5" fill="currentColor" />
      <circle cx="5.5" cy="16.5" r="1.4" fill="var(--surface-0)" />
      <circle cx="18.5" cy="16.5" r="1.4" fill="var(--surface-0)" />
      <path d="M8 14.5h6.5l2.2-5H19l1 2.6-2.4 3.9h-1.5L13 13H9.4z" fill="currentColor" />
      <path d="M14.2 6h2.6l.9 3.5h-1.6z" fill="currentColor" />
      <rect x="6" y="10" width="6" height="2.6" rx="1.3" fill="currentColor" />
    </svg>
  );
}

export function CashIcon({ className, size = 24 }: IconProps) {
  return (
    <svg className={className} width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <rect x="2" y="6" width="20" height="12" rx="2.5" fill="currentColor" />
      <circle cx="12" cy="12" r="3" fill="var(--surface-0)" />
      <circle cx="5.5" cy="12" r="1.1" fill="var(--surface-0)" />
      <circle cx="18.5" cy="12" r="1.1" fill="var(--surface-0)" />
    </svg>
  );
}

export function FlagIcon({ className, size = 24 }: IconProps) {
  return (
    <svg className={className} width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <rect x="4" y="3" width="2.4" height="19" rx="1.2" fill="currentColor" />
      <path d="M6.4 4h12.6l-3 4.5 3 4.5H6.4z" fill="currentColor" />
    </svg>
  );
}

export function LockIcon({ className, size = 24 }: IconProps) {
  return (
    <svg className={className} width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        d="M7.5 10V7.8a4.5 4.5 0 0 1 9 0V10h-2.4V7.8a2.1 2.1 0 0 0-4.2 0V10z"
        fill="currentColor"
      />
      <rect x="5" y="10" width="14" height="11" rx="2.5" fill="currentColor" />
      <circle cx="12" cy="15.5" r="1.6" fill="var(--surface-0)" />
    </svg>
  );
}

export function StarIcon({ className, size = 24 }: IconProps) {
  return (
    <svg className={className} width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        d="M12 2.5l2.9 6 6.6.8-4.9 4.5 1.3 6.5L12 17l-5.9 3.3 1.3-6.5-4.9-4.5 6.6-.8z"
        fill="currentColor"
      />
    </svg>
  );
}

export function CheckIcon({ className, size = 24 }: IconProps) {
  return (
    <svg className={className} width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path d="M9.5 16.2 5.3 12l-1.8 1.8 6 6L20.5 8.8 18.7 7z" fill="currentColor" />
    </svg>
  );
}

export function PrizeIcon({ prize, className, size }: IconProps & { prize: RankingPrize }) {
  if (prize === "MOTORCYCLE") return <MotorbikeIcon className={className} size={size} />;
  if (prize === "NONE") return null;
  return <CashIcon className={className} size={size} />;
}
