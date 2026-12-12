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
        <span className="not-found__icon">
          <Icon name="compass" size={30} />
        </span>
        <p className="not-found__code">404</p>
        <h1 className="not-found__title">Page not found</h1>
        <p className="muted">
          The page you are looking for does not exist or may have been moved.
        </p>
        <Link to={isAuthenticated ? '/dashboard' : '/login'} className="btn btn--primary">
          <Icon name="arrowLeft" size={18} />
          <span>{isAuthenticated ? 'Back to dashboard' : 'Go to log in'}</span>
        </Link>
      </div>
    </main>
  )
}
