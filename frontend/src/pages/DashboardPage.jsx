import { useEffect, useRef, useState } from 'react'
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
import {
  formatCurrency,
  formatLongDate,
  formatMonthYear,
  formatNumber,
  getFirstName,
  getGreeting,
  lastMonths,
} from '../utils/format.js'
import {
  SAMPLE_BUDGETS,
  SAMPLE_CASH_FLOW,
  SAMPLE_CASH_FLOW_MAX,
  SAMPLE_SPENDING,
  SAMPLE_TRANSACTIONS,
} from './dashboardSamples.js'

// Real totals from GET /dashboard/ (placeholders until the modules exist).
const SUMMARY_CARDS = [
  { key: 'total_income', label: 'Total income', icon: 'trendUp', caption: 'This month', captionIcon: 'calendar' },
  { key: 'total_expenses', label: 'Total expenses', icon: 'trendDown', caption: 'This month', captionIcon: 'calendar' },
  { key: 'monthly_budget', label: 'Monthly budget', icon: 'pie', caption: 'Future update', captionIcon: 'info' },
  { key: 'savings_goal', label: 'Savings goal', icon: 'target', caption: 'Future update', captionIcon: 'info' },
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

// Y-axis ticks for the sample chart (SAMPLE_CASH_FLOW_MAX = 1.6 lakh).
const AXIS = ['1.6L', '1.2L', '80K', '40K', '0']

function savedShare(summary) {
  const income = Number(summary?.total_income) || 0
  const expenses = Number(summary?.total_expenses) || 0
  if (income <= 0) return '—'
  return `${Math.round(((income - expenses) / income) * 100)}%`
}

function BalanceHero({ data, loading, currency }) {
  const summary = data?.summary
  const mini = [
    { label: 'Income', value: formatCurrency(summary?.total_income, currency), color: 'var(--sidebar-text-brand)' },
    { label: 'Expenses', value: formatCurrency(summary?.total_expenses, currency), color: 'var(--sidebar-badge-text)' },
    { label: 'Saved', value: savedShare(summary), color: 'var(--sidebar-text)' },
  ]
  return (
    <section className="hero ink-surface" aria-labelledby="balance-heading">
      <div className="hero__top">
        <h2 id="balance-heading" className="hero__label t-eyebrow">
          Net balance · {formatMonthYear()}
        </h2>
        <Badge tone="accent">Placeholder</Badge>
      </div>
      <div className="hero__main">
        {loading && !data ? (
          <span className="skeleton hero__skeleton" />
        ) : (
          <p className="hero__value">{formatCurrency(summary?.balance, currency)}</p>
        )}
        <p className="hero__trend t-body-s">
          <Icon name="info" size={14} />
          <span>Totals fill in once Income &amp; Expense tracking launches.</span>
        </p>
      </div>
      <dl className="hero__mini">
        {mini.map((item) => (
          <div key={item.label} className="hero__mini-item">
            <dt className="hero__mini-label">
              <span className="hero__mini-dot" style={{ background: item.color }} />
              {item.label}
            </dt>
            <dd className="hero__mini-value">{item.value}</dd>
          </div>
        ))}
      </dl>
    </section>
  )
}

function SampleCardHeader({ id, title, subtitle, children }) {
  return (
    <div className="card__header">
      <div className="card__heading">
        <h2 id={id} className="card__title">
          {title}
        </h2>
        <p className="card__subtitle">{subtitle}</p>
      </div>
      <div className="card__header-side">
        {children}
        <Badge tone="accent">Demo data</Badge>
      </div>
    </div>
  )
}

function CashFlowCard() {
  const months = lastMonths(6)
  const latest = SAMPLE_CASH_FLOW[SAMPLE_CASH_FLOW.length - 1]
  return (
    <section className="card dash-card cashflow" aria-labelledby="cashflow-heading">
      <SampleCardHeader
        id="cashflow-heading"
        title="Cash flow"
        subtitle="Income vs expenses · last 6 months · NPR (L = lakh) · sample data"
      />
      <div className="cashflow__meta">
        <dl className="cashflow__totals">
          <div>
            <dt>
              <span className="legend__swatch" style={{ background: 'var(--chart-1)' }} aria-hidden="true" />
              Income · {months[months.length - 1]}
            </dt>
            <dd>NPR {formatNumber(latest.income)}</dd>
          </div>
          <div>
            <dt>
              <span className="legend__swatch" style={{ background: 'var(--chart-2)' }} aria-hidden="true" />
              Expenses · {months[months.length - 1]}
            </dt>
            <dd>NPR {formatNumber(latest.expenses)}</dd>
          </div>
        </dl>
      </div>
      <figure className="bar-chart" aria-label="Sample chart of monthly income and expenses">
        <div className="bar-chart__axis t-mono-s" aria-hidden="true">
          {AXIS.map((label) => (
            <span key={label}>{label}</span>
          ))}
        </div>
        <div className="bar-chart__plot">
          {SAMPLE_CASH_FLOW.map((point, index) => (
            <div
              key={months[index]}
              className="bar-chart__group"
              role="img"
              aria-label={`${months[index]}: income NPR ${formatNumber(point.income)}, expenses NPR ${formatNumber(point.expenses)} (sample)`}
            >
              <span
                className="bar-chart__bar"
                style={{ height: `${(point.income / SAMPLE_CASH_FLOW_MAX) * 100}%`, background: 'var(--chart-1)' }}
              />
              <span
                className="bar-chart__bar"
                style={{ height: `${(point.expenses / SAMPLE_CASH_FLOW_MAX) * 100}%`, background: 'var(--chart-2)' }}
              />
            </div>
          ))}
        </div>
        <div className="bar-chart__labels" aria-hidden="true">
          {months.map((month, index) => (
            <span key={month} className={index === months.length - 1 ? 'is-current' : undefined}>
              {month}
            </span>
          ))}
        </div>
      </figure>
    </section>
  )
}

function TransactionsCard() {
  return (
    <section className="card card--flush dash-card" aria-labelledby="tx-heading">
      <SampleCardHeader
        id="tx-heading"
        title="Recent transactions"
        subtitle={`Last ${SAMPLE_TRANSACTIONS.length} entries · sample data`}
      />
      <div className="tx-table" role="table" aria-label="Sample transactions">
        <div className="tx-row tx-row--head t-eyebrow" role="row">
          <span role="columnheader">Date</span>
          <span role="columnheader">Description</span>
          <span role="columnheader" className="tx-row__cat">
            Category
          </span>
          <span role="columnheader" className="tx-row__amount">
            Amount
          </span>
        </div>
        {SAMPLE_TRANSACTIONS.map((tx) => (
          <div key={`${tx.date}-${tx.text}`} className="tx-row" role="row">
            <span className="tx-row__date t-mono-s" role="cell">
              {tx.date}
            </span>
            <span className="tx-row__desc" role="cell">
              <span
                className={`icon-chip icon-chip--sm ${tx.income ? 'icon-chip--success' : 'icon-chip--muted'}`}
                aria-hidden="true"
              >
                <Icon name={tx.income ? 'trendUp' : 'wallet'} size={15} />
              </span>
              <span className="tx-row__desc-text">
                <span className="tx-row__title">{tx.text}</span>
                <span className="tx-row__sub t-mono-s">
                  {tx.date} · {tx.category}
                </span>
              </span>
            </span>
            <span className="tx-row__cat" role="cell">
              <Badge tone={tx.income ? 'success' : 'neutral'}>{tx.category}</Badge>
            </span>
            <span
              className={`tx-row__amount ${tx.income ? 'tx-row__amount--in' : ''}`.trim()}
              role="cell"
            >
              {tx.income ? '+' : '−'} NPR {formatNumber(tx.amount)}
            </span>
          </div>
        ))}
      </div>
      <p className="card__footer">
        <Icon name="info" size={14} />
        <span>Full transaction history arrives with Income &amp; Expense tracking.</span>
        <Badge tone="info" dot={false}>
          Coming soon
        </Badge>
      </p>
    </section>
  )
}

// Where each donut segment starts, as a percentage of the ring.
const SPENDING_SEGMENTS = SAMPLE_SPENDING.categories.map((category, index, all) => ({
  ...category,
  start: all.slice(0, index).reduce((sum, item) => sum + item.pct, 0),
  amount: Math.round((SAMPLE_SPENDING.total * category.pct) / 100),
}))

function SpendingCard() {
  return (
    <section className="card dash-card" aria-labelledby="spending-heading">
      <SampleCardHeader
        id="spending-heading"
        title="Spending by category"
        subtitle={`${formatMonthYear().split(' ')[0]} · sample data`}
      />
      <div className="donut-wrap">
        <div className="donut">
          <svg viewBox="0 0 42 42" aria-hidden="true" focusable="false">
            {SPENDING_SEGMENTS.map((category) => (
              <circle
                key={category.label}
                cx="21"
                cy="21"
                r="15.9155"
                fill="none"
                stroke={category.color}
                strokeWidth="5"
                strokeDasharray={`${category.pct - 0.8} ${100 - category.pct + 0.8}`}
                strokeDashoffset={-category.start}
              />
            ))}
          </svg>
          <div className="donut__center">
            <span className="donut__value">NPR {formatNumber(SAMPLE_SPENDING.total)}</span>
            <span className="donut__caption">sample total</span>
          </div>
        </div>
        <ul className="donut-legend">
          {SPENDING_SEGMENTS.map((category) => (
            <li key={category.label}>
              <span className="legend__swatch" style={{ background: category.color }} aria-hidden="true" />
              <span className="donut-legend__label">{category.label}</span>
              <span className="donut-legend__amount">{formatNumber(category.amount)}</span>
              <span className="donut-legend__pct">{category.pct}%</span>
            </li>
          ))}
        </ul>
      </div>
    </section>
  )
}

function BudgetsCard() {
  const onTrack = SAMPLE_BUDGETS.filter((budget) => budget.spent <= budget.limit).length
  return (
    <section className="card dash-card" aria-labelledby="budgets-heading">
      <SampleCardHeader
        id="budgets-heading"
        title="Budget overview"
        subtitle={`${onTrack} of ${SAMPLE_BUDGETS.length} categories on track · sample data`}
      />
      <ul className="budget-list">
        {SAMPLE_BUDGETS.map((budget) => {
          const over = budget.spent > budget.limit
          const pct = Math.round((budget.spent / budget.limit) * 100)
          return (
            <li key={budget.label} className="budget">
              <div className="budget__row">
                <span className="budget__name">{budget.label}</span>
                <span className="budget__amount">
                  NPR {formatNumber(budget.spent)} / {formatNumber(budget.limit)}
                </span>
                <span className={`budget__pct ${over ? 'budget__pct--over' : ''}`.trim()}>
                  {pct}%{over && <span className="sr-only"> — over budget</span>}
                </span>
              </div>
              <div className="budget__track" aria-hidden="true">
                <div
                  className="budget__fill"
                  style={{ width: `${Math.min(100, pct)}%`, background: budget.color }}
                />
              </div>
            </li>
          )
        })}
      </ul>
    </section>
  )
}

/** Summary cards: a grid on desktop, a swipeable row with page dots on mobile. */
function SummaryCards({ data, loading, currency }) {
  const scrollerRef = useRef(null)
  const [active, setActive] = useState(0)

  // Work out which card is most visible from the scroll position.
  const handleScroll = () => {
    const el = scrollerRef.current
    if (!el) return
    const max = el.scrollWidth - el.clientWidth
    if (max <= 0) return setActive(0)
    setActive(Math.round((el.scrollLeft / max) * (SUMMARY_CARDS.length - 1)))
  }

  const goTo = (index) => {
    setActive(index)
    const card = scrollerRef.current?.children[index]
    card?.scrollIntoView?.({ behavior: 'smooth', block: 'nearest', inline: 'start' })
  }

  return (
    <section aria-labelledby="summary-heading" className="summary">
      <h2 id="summary-heading" className="sr-only">
        Financial summary
      </h2>
      {/* Focusable so keyboard users can scroll the cards sideways on mobile. */}
      <div
        ref={scrollerRef}
        className="dash-stats"
        aria-busy={loading}
        role="region"
        aria-label="Summary cards"
        tabIndex={0}
        onScroll={handleScroll}
      >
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
              value={formatCurrency(data?.summary?.[card.key], currency)}
              caption={card.caption}
              captionIcon={card.captionIcon}
              badge="Placeholder"
            />
          ),
        )}
      </div>
      <div className="page-dots" role="group" aria-label="Summary card pages">
        {SUMMARY_CARDS.map((card, index) => (
          <button
            key={card.key}
            type="button"
            className="page-dots__dot"
            aria-label={`Show ${card.label} (${index + 1} of ${SUMMARY_CARDS.length})`}
            aria-current={active === index ? 'true' : undefined}
            onClick={() => goTo(index)}
          />
        ))}
      </div>
    </section>
  )
}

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
    <div className="page dashboard">
      <PageHeader
        eyebrow={`${getGreeting()} · ${formatLongDate()}`}
        title={`Welcome back, ${getFirstName(displayUser)}`}
        actions={
          <>
            <button
              type="button"
              className="icon-btn"
              disabled
              aria-label="Notifications (coming soon)"
              title="Notifications — coming soon"
            >
              <Icon name="bell" size={19} />
            </button>
            <Button variant="secondary" onClick={loadDashboard} disabled={loading}>
              Refresh
              <Icon name="refresh" size={16} />
            </Button>
          </>
        }
      />

      {error && (
        <Alert type="error" title="Could not load your dashboard">
          {error}
        </Alert>
      )}

      <p className="notice" role="note">
        <Icon name="info" size={16} className="notice__icon" />
        <span>
          <strong className="notice__title">Preview.</strong> All amounts below are placeholders,
          not real financial data. Cards marked “Demo data” show design samples.
        </span>
      </p>

      <div className="dash-hero-row">
        <BalanceHero data={data} loading={loading} currency={currency} />
        <CashFlowCard />
      </div>

      <SummaryCards data={data} loading={loading} currency={currency} />

      <div className="dash-detail-row">
        <TransactionsCard />
        <div className="dash-side">
          <SpendingCard />
          <BudgetsCard />
        </div>
      </div>

      <div className="dash-info-row">
        <section className="card dash-card" aria-labelledby="upcoming-heading">
          <div className="card__header">
            <div className="card__heading">
              <h2 id="upcoming-heading" className="card__title">
                Coming soon
              </h2>
              <p className="card__subtitle">Modules planned for the next steps</p>
            </div>
            <Badge tone="info">Roadmap</Badge>
          </div>
          <ul className="module-grid">
            {UPCOMING_MODULES.map((module) => (
              <li key={module.title} className="module-tile">
                <span className="icon-chip icon-chip--sm icon-chip--muted" aria-hidden="true">
                  <Icon name={module.icon} size={16} />
                </span>
                <div>
                  <p className="module-tile__title">{module.title}</p>
                  <p className="module-tile__text">{module.text}</p>
                </div>
              </li>
            ))}
          </ul>
        </section>

        <section className="card dash-card security-card" aria-labelledby="security-heading">
          <div className="card__header">
            <div className="card__heading">
              <h2 id="security-heading" className="card__title">
                Account security
              </h2>
              <p className="card__subtitle">How FinSathi keeps your session safe</p>
            </div>
            <Badge tone="success">Protected</Badge>
          </div>
          <ul className="check-list">
            {SECURITY_POINTS.map((point) => (
              <li key={point}>
                <span className="check-list__icon" aria-hidden="true">
                  <Icon name="check" size={13} strokeWidth={2.25} />
                </span>
                {point}
              </li>
            ))}
          </ul>
          <div className="security-card__actions">
            <Link to="/change-password" className="btn btn--secondary">
              <span>Change password</span>
              <Icon name="key" size={16} />
            </Link>
          </div>
        </section>
      </div>
    </div>
  )
}
