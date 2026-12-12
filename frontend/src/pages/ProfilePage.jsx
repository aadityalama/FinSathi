import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/useAuth.js'
import Alert from '../components/Alert.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import PageHeader from '../components/PageHeader.jsx'
import Spinner from '../components/Spinner.jsx'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'
import { formatDate, getDisplayName, getInitials } from '../utils/format.js'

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

  const details = [
    { icon: 'user', label: 'First name', value: user?.first_name || 'Not provided' },
    { icon: 'user', label: 'Last name', value: user?.last_name || 'Not provided' },
    { icon: 'mail', label: 'Email address', value: user?.email },
    { icon: 'calendar', label: 'Member since', value: formatDate(user?.date_joined) },
    { icon: 'hash', label: 'Account ID', value: user?.id },
  ]

  return (
    <div className="page page--narrow">
      <PageHeader
        eyebrow="Account"
        title="Your profile"
        description="Your personal details as stored in FinSathi."
      />

      {error && (
        <Alert type="error" title="Could not refresh your profile">
          {error}
        </Alert>
      )}

      <section className="card profile-card">
        <div className="profile-card__hero">
          <span className="avatar avatar--lg" aria-hidden="true">
            {getInitials(user)}
          </span>
          <div>
            <h2 className="profile-card__name">{getDisplayName(user)}</h2>
            <p className="profile-card__email">{user?.email}</p>
          </div>
          {refreshing && (
            <span className="profile-card__status">
              <Spinner size={16} label="Refreshing profile" />
            </span>
          )}
        </div>

        <dl className="detail-list">
          {details.map((item) => (
            <div key={item.label} className="detail-list__row">
              <dt>
                <Icon name={item.icon} size={17} />
                {item.label}
              </dt>
              <dd>{item.value}</dd>
            </div>
          ))}
        </dl>

        <p className="muted small">
          Editing your profile details will be available in a future update.
        </p>
      </section>

      <section className="card">
        <div className="card__header">
          <h2 className="card__title">Security</h2>
        </div>
        <div className="security-actions">
          <div className="security-actions__item">
            <div>
              <p className="security-actions__title">Password</p>
              <p className="muted small">Change your password and log out of all devices.</p>
            </div>
            <Link to="/change-password" className="btn btn--secondary">
              <Icon name="key" size={17} />
              <span>Change password</span>
            </Link>
          </div>
          <div className="security-actions__item">
            <div>
              <p className="security-actions__title">Session</p>
              <p className="muted small">Log out of FinSathi on this device.</p>
            </div>
            <Button variant="danger" onClick={handleLogout} loading={loggingOut} loadingText="Logging out…">
              <Icon name="logout" size={17} />
              Log out
            </Button>
          </div>
        </div>
      </section>
    </div>
  )
}
