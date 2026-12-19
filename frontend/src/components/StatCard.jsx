import Badge from './Badge.jsx'
import Icon from './Icon.jsx'

/** Summary tile for one number: icon + label, the amount, then caption + status badge. */
export default function StatCard({ label, value, icon, caption, captionIcon = 'chart', badge }) {
  return (
    <article className="stat-card">
      <div className="stat-card__top">
        <span className="icon-chip icon-chip--sm" aria-hidden="true">
          <Icon name={icon} size={16} />
        </span>
        <p className="stat-card__label">{label}</p>
      </div>
      <p className="stat-card__value">{value}</p>
      {(caption || badge) && (
        <div className="stat-card__foot">
          {caption && (
            <p className="stat-card__caption">
              <Icon name={captionIcon} size={13} />
              <span>{caption}</span>
            </p>
          )}
          {badge && <Badge tone="accent">{badge}</Badge>}
        </div>
      )}
    </article>
  )
}
