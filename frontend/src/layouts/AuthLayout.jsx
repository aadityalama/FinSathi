import { Outlet } from 'react-router-dom'
import Icon from '../components/Icon.jsx'
import Logo from '../components/Logo.jsx'
import Ridge from '../components/Ridge.jsx'

// Every point describes what FinSathi does today, or says plainly that it is coming.
const BENEFITS = [
  {
    icon: 'shield',
    title: 'Secure by design',
    text: 'Short-lived sessions, HttpOnly cookies and CSRF protection.',
  },
  {
    icon: 'wallet',
    title: 'Made for Nepal',
    text: 'Amounts in NPR, grouped the way you read them — 1,48,500.',
  },
  {
    icon: 'pie',
    title: 'Plan with confidence',
    text: 'Income, budgets and savings goals are coming soon.',
  },
]

const TRUST = ['Free to use', 'No bank details needed', 'Never asks for your bank PIN']

const CURRENT_YEAR = new Date().getFullYear()

/** Split layout for login, register and password pages (Figma "Auth / Brand panel"). */
export default function AuthLayout() {
  return (
    <div className="auth-layout">
      <aside className="auth-brand ink-surface" aria-label="About FinSathi">
        <Ridge className="auth-brand__ridge" />
        <Logo size={36} inverse />
        <div className="auth-brand__content">
          <p className="auth-brand__eyebrow t-eyebrow">Personal finance · Made for Nepal</p>
          <h2 className="auth-brand__title t-display-l">
            Your trusted companion for smarter money.
          </h2>
          <p className="auth-brand__subtitle t-body-l">
            FinSathi helps you understand where your money goes and plan with confidence.
          </p>
          <ul className="auth-brand__list">
            {BENEFITS.map((item) => (
              <li key={item.title}>
                <span className="auth-brand__icon" aria-hidden="true">
                  <Icon name={item.icon} size={18} />
                </span>
                <span className="auth-brand__benefit">
                  <span className="auth-brand__benefit-title">{item.title}</span>
                  <span className="auth-brand__benefit-text">{item.text}</span>
                </span>
              </li>
            ))}
          </ul>
          <ul className="auth-brand__trust" aria-label="Why FinSathi">
            {TRUST.map((item) => (
              <li key={item}>
                <Icon name="check" size={13} strokeWidth={2.25} />
                {item}
              </li>
            ))}
          </ul>
        </div>
        <p className="auth-brand__footer t-body-s">
          © {CURRENT_YEAR} FinSathi · Secure personal finance for Nepal
        </p>
      </aside>

      <main className="auth-main">
        <div className="auth-main__logo">
          <Logo size={36} />
        </div>
        <div className="auth-card">
          <Outlet />
        </div>
        <p className="auth-main__footer t-body-s">
          © {CURRENT_YEAR} FinSathi · Secure personal finance for Nepal
        </p>
        <Ridge className="auth-main__ridge" />
      </main>
    </div>
  )
}
