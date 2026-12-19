import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/useAuth.js'
import Alert from '../components/Alert.jsx'
import Badge from '../components/Badge.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import PageHeader from '../components/PageHeader.jsx'
import Spinner from '../components/Spinner.jsx'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'
import { formatDate, getDisplayName, getInitials } from '../utils/format.js'

function memberSince(isoString) {
  if (!isoString) return null
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return null
  return new Intl.DateTimeFormat('en-GB', { month: 'short', year: 'numeric' }).format(date)
}

export default function ProfilePage() {
  useDocumentTitle('Profile')
  const { user, refreshUser, logout } = useAuth()
  const [refreshing, setRefreshing] = useState(true)
  const [error, setError] = useState('')
  const [loggingOut, setLoggingOut] = useState(false)

  // Fetch the latest profile from GET /auth/me/ when the page opens.
  useEffect(() => {
    let active = true
    refreshUser()
      .catch((requestError) => {
        if (active && requestError.status !== 401) setError(requestError.message)
      })
      .finally(() => {
        if (active) setRefreshing(false)
      })
    return () => {
      active = false
    }
  }, [refreshUser])

  const handleLogout = async () => {
    setLoggingOut(true)
    await logout()
  }

  const since = memberSince(user?.date_joined)
  const details = [
    { icon: 'user', label: 'First name', value: user?.first_name || 'Not provided', empty: !user?.first_name },
    { icon: 'user', label: 'Last name', value: user?.last_name || 'Not provided', empty: !user?.last_name },
    { icon: 'mail', label: 'Email address', value: user?.email },
    { icon: 'calendar', label: 'Member since', value: formatDate(user?.date_joined) },
  ]

  return (
    <div className="page">
      <PageHeader
        eyebrow="Account"
        title="Your profile"
        description="Your account details as stored by FinSathi."
      />

      {error && (
        <Alert type="error" title="Could not refresh your profile">
          {error}
        </Alert>
      )}

      <section className="card profile-hero" aria-labelledby="profile-name">
        <span className="avatar avatar--lg" aria-hidden="true">
          {getInitials(user)}
        </span>
        <div className="profile-hero__text">
          <h2 id="profile-name" className="profile-hero__name">
            {getDisplayName(user)}
          </h2>
          <p className="profile-hero__email">{user?.email}</p>
        </div>
        <dl className="profile-status">
          <div className="profile-status__item">
            <dt>Status</dt>
            <dd>
              <Badge tone="success">Active account</Badge>
            </dd>
          </div>
          {since && (
            <div className="profile-status__item">
              <dt>Member since</dt>
              <dd>{since}</dd>
            </div>
          )}
          <div className="profile-status__item">
            <dt>Account ID</dt>
            <dd className="is-mono">#{user?.id}</dd>
          </div>
        </dl>
        {refreshing && <Spinner size={16} label="Refreshing profile" />}
      </section>

      <div className="profile-columns">
        <section className="card" aria-labelledby="personal-heading">
          <div className="card__header">
            <div className="card__heading">
              <h2 id="personal-heading" className="card__title">
                Personal information
              </h2>
              <p className="card__subtitle">As registered with your FinSathi account</p>
            </div>
            <Badge tone="neutral" dot={false}>
              Read only
            </Badge>
          </div>
          <dl className="detail-list">
            {details.map((item) => (
              <div key={item.label} className="detail-list__row">
                <dt>
                  <Icon name={item.icon} size={16} />
                  {item.label}
                </dt>
                <dd className={item.empty ? 'is-empty' : undefined}>{item.value}</dd>
              </div>
            ))}
          </dl>
          <p className="note t-body-s">
            <Icon name="info" size={14} />
            Editing your profile details will be available in a future update.
          </p>
        </section>

        <section className="card" aria-labelledby="security-heading">
          <div className="card__header">
            <div className="card__heading">
              <h2 id="security-heading" className="card__title">
                Security
              </h2>
              <p className="card__subtitle">Password and sessions</p>
            </div>
            <Badge tone="success">Protected</Badge>
          </div>
          <ul className="action-list">
            <li className="action-row">
              <span className="icon-chip icon-chip--sm" aria-hidden="true">
                <Icon name="key" size={16} />
              </span>
              <div className="action-row__text">
                <p className="action-row__title">Password</p>
                <p className="action-row__desc">Change it and sign out of all devices.</p>
              </div>
              <Link to="/change-password" className="btn btn--secondary">
                <span>Change password</span>
              </Link>
            </li>
            <li className="action-row">
              <span className="icon-chip icon-chip--sm icon-chip--muted" aria-hidden="true">
                <Icon name="logout" size={16} />
              </span>
              <div className="action-row__text">
                <p className="action-row__title">Session</p>
                <p className="action-row__desc">Log out of FinSathi on this device.</p>
              </div>
              <Button
                variant="danger"
                onClick={handleLogout}
                loading={loggingOut}
                loadingText="Logging out…"
              >
                Log out
              </Button>
            </li>
          </ul>
          <ul className="check-list check-list--compact">
            <li>
              <span className="check-list__icon" aria-hidden="true">
                <Icon name="check" size={12} strokeWidth={2.25} />
              </span>
              Sessions use short-lived tokens and a secure HttpOnly cookie.
            </li>
          </ul>
        </section>
      </div>
    </div>
  )
}
