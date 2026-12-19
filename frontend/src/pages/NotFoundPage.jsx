import { Link } from 'react-router-dom'
import { useAuth } from '../auth/useAuth.js'
import Icon from '../components/Icon.jsx'
import Logo from '../components/Logo.jsx'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'

export default function NotFoundPage() {
  useDocumentTitle('Page not found')
  const { isAuthenticated } = useAuth()

  return (
    <main className="not-found">
      <Logo size={36} />
      <div className="not-found__card">
        <span className="auth-card__badge" aria-hidden="true" style={{ marginBottom: 0 }}>
          <Icon name="compass" size={26} />
        </span>
        <p className="not-found__code t-eyebrow">Error 404</p>
        <h1 className="t-h1">Page not found</h1>
        <p className="muted">The page you are looking for does not exist or may have been moved.</p>
        <Link to={isAuthenticated ? '/dashboard' : '/login'} className="btn btn--primary">
          <Icon name="arrowLeft" size={18} />
          <span>{isAuthenticated ? 'Back to dashboard' : 'Go to sign in'}</span>
        </Link>
      </div>
    </main>
  )
}
