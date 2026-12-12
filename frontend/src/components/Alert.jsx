import Icon from './Icon.jsx'

const ICONS = { success: 'check', error: 'alert', warning: 'alert', info: 'info' }

/**
 * Message box for success, error, warning and info messages.
 * Errors use role="alert" so screen readers announce them immediately.
 */
export default function Alert({ type = 'info', title, children, className = '' }) {
  if (!children && !title) return null
  return (
    <div
      className={`alert alert--${type} ${className}`.trim()}
      role={type === 'error' ? 'alert' : 'status'}
    >
      <Icon name={ICONS[type]} size={18} className="alert__icon" />
      <div className="alert__body">
        {title && <p className="alert__title">{title}</p>}
        {children && <div className="alert__text">{children}</div>}
      </div>
    </div>
  )
}
