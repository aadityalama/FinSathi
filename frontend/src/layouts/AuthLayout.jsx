import { Outlet } from 'react-router-dom'
import Icon from '../components/Icon.jsx'
import Logo from '../components/Logo.jsx'

const HIGHLIGHTS = [
  { icon: 'shield', text: 'Secure sign-in with short-lived tokens and HttpOnly cookies' },
  { icon: 'pie', text: 'Budgets, savings and spending insights — coming soon' },
  { icon: 'wallet', text: 'Built for everyday money management in Nepal' },
]

const CURRENT_YEAR = new Date().getFullYear()

/** Two-column layout for login, register and password pages. */
export default function AuthLayout() {
  return (
    <div className="auth-layout">
      <aside className="auth-brand" aria-label="About FinSathi">
        <Logo size={40} inverse />
        <div className="auth-brand__content">
          <h2 className="auth-brand__title">Your trusted companion for smarter money.</h2>
          <p className="auth-brand__subtitle">
            FinSathi helps you understand where your money goes and plan with confidence.
          </p>
          <ul className="auth-brand__list">
            {HIGHLIGHTS.map((item) => (
              <li key={item.text}>
                <span className="auth-brand__icon">
                  <Icon name={item.icon} size={18} />
                </span>
                {item.text}
              </li>
            ))}
          </ul>
        </div>
        <p className="auth-brand__footer">© {CURRENT_YEAR} FinSathi</p>
      </aside>

      <main className="auth-main">
        <div className="auth-main__logo">
          <Logo size={36} />
        </div>
        <div className="auth-card">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
