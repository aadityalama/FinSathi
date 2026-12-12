import Badge from './Badge.jsx'
import Icon from './Icon.jsx'

/** Summary tile for one number on the dashboard. */
export default function StatCard({ label, value, icon, tone = 'teal', placeholder = false, caption }) {
  return (
    <article className={`stat-card stat-card--${tone}`}>
      <div className="stat-card__top">
        <span className="stat-card__icon">
          <Icon name={icon} size={20} />
        </span>
        {placeholder && <Badge tone="warning">Placeholder</Badge>}
      </div>
      <p className="stat-card__label">{label}</p>
      <p className="stat-card__value">{value}</p>
      {caption && <p className="stat-card__caption">{caption}</p>}
    </article>
  )
}
