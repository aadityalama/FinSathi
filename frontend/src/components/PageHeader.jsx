import ThemeToggle from './ThemeToggle.jsx'

/** Page title block (Figma "Page header"). The theme switch is always available. */
export default function PageHeader({ eyebrow, title, description, actions, themeToggle = true }) {
  return (
    <header className="page-header">
      <div className="page-header__text">
        {eyebrow && <p className="page-header__eyebrow t-eyebrow">{eyebrow}</p>}
        <h1 className="page-header__title t-h1">{title}</h1>
        {description && <p className="page-header__description t-body-m">{description}</p>}
      </div>
      {(actions || themeToggle) && (
        <div className="page-header__actions">
          {themeToggle && <ThemeToggle />}
          {actions}
        </div>
      )}
    </header>
  )
}
