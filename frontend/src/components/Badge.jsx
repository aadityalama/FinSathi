/** Small label, e.g. "Placeholder" or "Coming soon". tone: neutral|info|warning|success */
export default function Badge({ children, tone = 'neutral' }) {
  return <span className={`badge badge--${tone}`}>{children}</span>
}
