import { useId } from 'react'

/** FinSathi brand mark (Figma "Logo/Mark"): a rising line with a marigold summit. */
export default function Logo({ size = 36, showText = true, inverse = false }) {
  const gradientId = useId()
  return (
    <span className={`logo ${inverse ? 'logo--inverse' : ''}`.trim()}>
      <svg width={size} height={size} viewBox="0 0 40 40" aria-hidden="true" focusable="false">
        <defs>
          <linearGradient id={gradientId} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#2fa595" />
            <stop offset="1" stopColor="#0f766e" />
          </linearGradient>
        </defs>
        <rect width="40" height="40" rx="10" fill={`url(#${gradientId})`} />
        <path
          d="M10 26l6-6 5 4 9-10"
          fill="none"
          stroke="#fff"
          strokeWidth="3"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle cx="30" cy="14" r="2.6" fill="#e8a33d" />
      </svg>
      {showText && <span className="logo__text">FinSathi</span>}
    </span>
  )
}
