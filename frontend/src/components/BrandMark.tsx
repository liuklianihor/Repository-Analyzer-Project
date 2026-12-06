/** Знак: коротка гілка, що відокремлюється від основної лінії історії. */
export function BrandMark({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="7" fill="#13202B" />
      <path d="M10 7v18M10 21c0-6 12-4 12-10" fill="none" stroke="#7FA2FF" strokeWidth="2.4" strokeLinecap="round" />
      <circle cx="10" cy="7" r="3" fill="#fff" />
      <circle cx="10" cy="25" r="3" fill="#fff" />
      <circle cx="22" cy="11" r="3" fill="#F0A24B" />
    </svg>
  )
}
