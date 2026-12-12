import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getDashboard } from '../api/auth.js'
import { useAuth } from '../auth/useAuth.js'
import Alert from '../components/Alert.jsx'
import Badge from '../components/Badge.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import PageHeader from '../components/PageHeader.jsx'
import StatCard from '../components/StatCard.jsx'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'
import { formatCurrency, getFirstName, getGreeting } from '../utils/format.js'

const SUMMARY_CARDS = [
  { key: 'total_income', label: 'Total income', icon: 'trendUp', tone: 'green' },
  { key: 'total_expenses', label: 'Total expenses', icon: 'trendDown', tone: 'red' },
  { key: 'balance', label: 'Balance', icon: 'wallet', tone: 'teal' },
  { key: 'monthly_budget', label: 'Monthly budget', icon: 'pie', tone: 'blue' },
  { key: 'savings_goal', label: 'Savings goal', icon: 'target', tone: 'amber' },
]

const UPCOMING_MODULES = [
  { icon: 'trendUp', title: 'Income tracking', text: 'Record salary, business and other income.' },
  { icon: 'trendDown', title: 'Expense tracking', text: 'Categorise spending and spot patterns.' },
  { icon: 'pie', title: 'Budgets', text: 'Set monthly limits for each category.' },
  { icon: 'target', title: 'Savings goals', text: 'Plan for the things that matter to you.' },
]

const SECURITY_POINTS = [
  'Short-lived access token kept only in memory',
  'Refresh token stored in a secure HttpOnly cookie',
  'CSRF protection on sign-in, refresh and sign-out',
]

export default function DashboardPage() {
  useDocumentTitle('Dashboard')
  const { user } = useAuth()
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  // Changing reloadKey re-runs the effect below, which fetches again.
  const [reloadKey, setReloadKey] = useState(0)

  // GET /dashboard/ when the page opens and whenever "Refresh" is pressed.
  useEffect(() => {
    let active = true
    getDashboard()
      .then((result) => {
        if (!active) return
        setData(result)
        setError('')
      })
      .catch((requestError) => {
        // A 401 means the session ended; ProtectedRoute handles redirecting.
        if (active && requestError.status !== 401) setError(requestError.message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [reloadKey])

  const loadDashboard = () => {
    setLoading(true)
    setError('')
    setReloadKey((key) => key + 1)
  }

  const currency = data?.currency || 'NPR'
  const displayUser = data?.user || user

  return (
    <div className="page">
      <PageHeader
        eyebrow={getGreeting()}
        title={`Welcome, ${getFirstName(displayUser)}`}
        description="Here is an overview of your FinSathi account."
        actions={
          <Button variant="secondary" onClick={loadDashboard} disabled={loading}>
            <Icon name="refresh" size={17} />
            Refresh
          </Button>
        }
      />

      {error && (
        <Alert type="error" title="Could not load your dashboard">
          {error}
        </Alert>
      )}

      <Alert type="warning" title="Preview data">
        {data?.note ||
          'Income, expense, budget and savings modules will fill these totals in future phases.'}{' '}
        All amounts below are placeholders, not real financial data.
      </Alert>

      <section aria-labelledby="summary-heading">
        <h2 id="summary-heading" className="section-title">
          Financial summary
        </h2>
        <div className="stat-grid" aria-busy={loading}>
          {SUMMARY_CARDS.map((card) =>
            loading && !data ? (
              <div key={card.key} className="stat-card stat-card--skeleton" aria-hidden="true">
                <span className="skeleton skeleton--icon" />
                <span className="skeleton skeleton--text" />
                <span className="skeleton skeleton--value" />
              </div>
            ) : (
              <StatCard
                key={card.key}
                label={card.label}
                icon={card.icon}
                tone={card.tone}
                value={formatCurrency(data?.summary?.[card.key], currency)}
                placeholder
              />
            ),
          )}
        </div>
      </section>

      <div className="dashboard-grid">
        <section className="card" aria-labelledby="upcoming-heading">
          <div className="card__header">
            <h2 id="upcoming-heading" className="card__title">
              Coming next to FinSathi
            </h2>
            <Badge tone="info">Roadmap</Badge>
          </div>
          <ul className="module-list">
            {UPCOMING_MODULES.map((module) => (
              <li key={module.title} className="module-list__item">
                <span className="module-list__icon">
                  <Icon name={module.icon} size={18} />
                </span>
                <div>
                  <p className="module-list__title">{module.title}</p>
                  <p className="module-list__text">{module.text}</p>
                </div>
                <Badge tone="muted">Not available yet</Badge>
              </li>
            ))}
          </ul>
        </section>

        <section className="card" aria-labelledby="security-heading">
          <div className="card__header">
            <h2 id="security-heading" className="card__title">
              Account security
            </h2>
            <Badge tone="success">Protected</Badge>
          </div>
          <ul className="check-list">
            {SECURITY_POINTS.map((point) => (
              <li key={point}>
                <Icon name="check" size={16} />
                {point}
              </li>
            ))}
          </ul>
          <div className="card__actions">
            <Link to="/change-password" className="btn btn--secondary">
              <Icon name="lock" size={17} />
              <span>Change password</span>
            </Link>
            <Link to="/profile" className="btn btn--ghost">
              <span>View profile</span>
              <Icon name="arrowRight" size={17} />
            </Link>
          </div>
        </section>
      </div>
    </div>
  )
}
