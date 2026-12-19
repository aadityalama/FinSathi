import { useEffect, useRef, useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../auth/useAuth.js'
import Badge from '../components/Badge.jsx'
import Icon from '../components/Icon.jsx'
import Logo from '../components/Logo.jsx'
import Spinner from '../components/Spinner.jsx'
import { getDisplayName, getInitials } from '../utils/format.js'

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: 'dashboard' },
  { to: '/profile', label: 'Profile', icon: 'user' },
  { to: '/change-password', label: 'Change password', icon: 'lock' },
]

// Shown so users can see what is planned. They are not links on purpose.
const UPCOMING_ITEMS = [
  { label: 'Income', icon: 'trendUp' },
  { label: 'Expenses', icon: 'trendDown' },
  { label: 'Budgets', icon: 'pie' },
  { label: 'Savings goals', icon: 'target' },
]

/** Signed-in layout (Figma "Sidebar" + "App bar"): sidebar ≥1024px, drawer below. */
export default function AppLayout() {
  const { user, logout } = useAuth()
  const [menuOpen, setMenuOpen] = useState(false)
  const [loggingOut, setLoggingOut] = useState(false)
  const menuButtonRef = useRef(null)
  const closeButtonRef = useRef(null)
  const closeMenu = () => setMenuOpen(false)

  // Escape closes the drawer; focus moves into it and back to the menu button.
  useEffect(() => {
    if (!menuOpen) return undefined
    closeButtonRef.current?.focus()
    const onKeyDown = (event) => {
      if (event.key === 'Escape') setMenuOpen(false)
    }
    window.addEventListener('keydown', onKeyDown)
    const menuButton = menuButtonRef.current
    return () => {
      window.removeEventListener('keydown', onKeyDown)
      menuButton?.focus()
    }
  }, [menuOpen])

  const handleLogout = async () => {
    setLoggingOut(true)
    await logout() // AuthProvider updates state; ProtectedRoute redirects to /login
  }

  return (
    <div className={`app-layout ${menuOpen ? 'app-layout--menu-open' : ''}`.trim()}>
      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>

      <aside className="sidebar" id="sidebar" aria-label="Main navigation">
        <div className="sidebar__header">
          <Logo size={32} inverse />
        </div>

        <nav aria-label="Primary">
          <p className="sidebar__section t-eyebrow">Menu</p>
          <ul className="sidebar__list">
            {NAV_ITEMS.map((item) => (
              <li key={item.to}>
                <NavLink to={item.to} className="sidebar__link" onClick={closeMenu}>
                  <Icon name={item.icon} size={18} />
                  <span className="sidebar__link-label">{item.label}</span>
                </NavLink>
              </li>
            ))}
          </ul>

          <p className="sidebar__section t-eyebrow">Coming soon</p>
          <ul className="sidebar__list" aria-label="Planned features (not available yet)">
            {UPCOMING_ITEMS.map((item) => (
              <li key={item.label}>
                <span className="sidebar__link sidebar__link--disabled" aria-disabled="true">
                  <Icon name={item.icon} size={18} />
                  <span className="sidebar__link-label">{item.label}</span>
                  <Badge tone="sidebar">Soon</Badge>
                </span>
              </li>
            ))}
          </ul>
        </nav>

        <div className="sidebar__footer">
          <div className="sidebar__account">
            <div className="sidebar__user">
              <span className="avatar avatar--sm" aria-hidden="true">
                {getInitials(user)}
              </span>
              <div className="sidebar__user-text">
                <span className="sidebar__user-name">{getDisplayName(user)}</span>
                <span className="sidebar__user-email" title={user?.email}>
                  {user?.email}
                </span>
              </div>
            </div>
            <button
              type="button"
              className="sidebar__logout"
              onClick={handleLogout}
              disabled={loggingOut}
            >
              {loggingOut ? <Spinner size={16} /> : <Icon name="logout" size={17} />}
              <span>{loggingOut ? 'Logging out…' : 'Log out'}</span>
            </button>
          </div>
        </div>
      </aside>

      {menuOpen && (
        <>
          <div className="sidebar-backdrop" onClick={closeMenu} aria-hidden="true" />
          <button
            ref={closeButtonRef}
            type="button"
            className="icon-btn sidebar__close"
            onClick={closeMenu}
            aria-label="Close menu"
          >
            <Icon name="close" />
          </button>
        </>
      )}

      <div className="app-main">
        <header className="topbar">
          <button
            ref={menuButtonRef}
            type="button"
            className="icon-btn"
            onClick={() => setMenuOpen(true)}
            aria-label="Open menu"
            aria-controls="sidebar"
            aria-expanded={menuOpen}
          >
            <Icon name="menu" />
          </button>
          <div className="topbar__brand">
            <Logo size={32} />
          </div>
          <NavLink to="/profile" className="topbar__profile" aria-label="Open your profile">
            <span className="avatar avatar--md" aria-hidden="true">
              {getInitials(user)}
            </span>
          </NavLink>
        </header>

        <main className="app-content" id="main-content" tabIndex={-1}>
          <Outlet />
        </main>
      </div>
    </div>
  )
}
