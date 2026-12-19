/**
 * Small pill label (Figma "Badge").
 * tone: neutral | brand | success | danger | warning | info | accent | sidebar
 * Use tone="accent" for anything that is sample/demo content.
 */
export default function Badge({ children, tone = 'neutral', dot = true }) {
  return (
    <span className={`badge badge--${tone}`}>
      {dot && <span className="badge__dot" aria-hidden="true" />}
      {children}
    </span>
  )
}
