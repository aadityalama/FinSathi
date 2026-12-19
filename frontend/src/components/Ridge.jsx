/** Decorative Himalayan ridge lines (Figma "Ridge motif"). Hidden from screen readers. */
export default function Ridge({ className = '', dot = true }) {
  return (
    <svg
      className={`ridge ${className}`.trim()}
      viewBox="0 0 560 260"
      preserveAspectRatio="none"
      fill="none"
      aria-hidden="true"
      focusable="false"
    >
      <path
        d="M0 160 60 120 110 150 170 60 230 110 300 10 370 120 420 40 480 100 560 60"
        stroke="var(--sidebar-text-brand)"
        strokeOpacity="0.55"
        strokeWidth="1.5"
      />
      <path
        d="M0 190 80 150 140 170 210 100 270 140 330 70 400 140 460 90 520 130 560 110"
        stroke="var(--sidebar-text-brand)"
        strokeOpacity="0.32"
        strokeWidth="1.5"
      />
      <path
        d="M0 220 70 190 150 200 230 150 300 180 380 130 450 170 520 150 560 160"
        stroke="var(--sidebar-text-brand)"
        strokeOpacity="0.2"
        strokeWidth="1.5"
      />
      {dot && <circle cx="300" cy="10" r="5" fill="var(--bg-accent)" />}
    </svg>
  )
}
