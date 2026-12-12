import { useEffect, useState } from 'react'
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

/** Signed-in layout: sidebar on desktop, slide-in drawer on mobile. */
export default function AppLayout() {
  const { user, logout } = useAuth()
  const [menuOpen, setMenuOpen] = useState(false)
  const [loggingOut, setLoggingOut] = useState(false)
  const closeMenu = () => setMenuOpen(false)

  // Close the mobile menu with the Escape key.
  useEffect(() => {
    if (!menuOpen) return undefined
    const onKeyDown = (event) => {
      if (event.key === 'Escape') setMenuOpen(false)
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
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
          <Logo size={34} inverse />
          <button
            type="button"
            className="icon-btn sidebar__close"
            onClick={() => setMenuOpen(false)}
            aria-label="Close menu"
          >
            <Icon name="close" />
          </button>
        </div>

        <nav className="sidebar__nav">
          <p className="sidebar__section">Menu</p>
          <ul>
            {NAV_ITEMS.map((item) => (
              <li key={item.to}>
                <NavLink to={item.to} className="sidebar__link" onClick={closeMenu}>
                  <Icon name={item.icon} size={19} />
                  <span>{item.label}</span>
                </NavLink>
              </li>
            ))}
          </ul>

          <p className="sidebar__section">Coming soon</p>
          <ul aria-label="Planned features (not available yet)">
            {UPCOMING_ITEMS.map((item) => (
              <li key={item.label}>
                <span className="sidebar__link sidebar__link--disabled" aria-disabled="true">
                  <Icon name={item.icon} size={19} />
                  <span>{item.label}</span>
                  <Badge tone="muted">Soon</Badge>
                </span>
              </li>
            ))}
          </ul>
        </nav>

        <div className="sidebar__footer">
          <div className="sidebar__user">
            <span className="avatar avatar--sm" aria-hidden="true">
              {getInitials(user)}
            </span>
            <div className="sidebar__user-text">
              <span className="sidebar__user-name">{getDisplayName(user)}</span>
              <span className="sidebar__user-email">{user?.email}</span>
            </div>
          </div>
          <button
            type="button"
            className="sidebar__logout"
            onClick={handleLogout}
            disabled={loggingOut}
          >
            {loggingOut ? <Spinner size={16} /> : <Icon name="logout" size={18} />}
            <span>{loggingOut ? 'Logging out…' : 'Log out'}</span>
          </button>
        </div>
      </aside>

      {menuOpen && (
        <div className="sidebar-backdrop" onClick={() => setMenuOpen(false)} aria-hidden="true" />
      )}

      <div className="app-main">
        <header className="topbar">
          <button
            type="button"
            className="icon-btn topbar__menu"
            onClick={() => setMenuOpen(true)}
            aria-label="Open menu"
            aria-controls="sidebar"
            aria-expanded={menuOpen}
          >
            <Icon name="menu" />
          </button>
          <div className="topbar__brand">
            <Logo size={30} />
          </div>
          <div className="topbar__spacer" />
          <NavLink
            to="/profile"
            className="topbar__profile"
            aria-label="Open your profile"
            onClick={closeMenu}
          >
            <span className="topbar__name">{getDisplayName(user)}</span>
            <span className="avatar avatar--sm" aria-hidden="true">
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
