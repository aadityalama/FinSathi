import { Navigate, Outlet, useLocation } from 'react-router-dom'
import FullPageLoader from '../components/FullPageLoader.jsx'
import { useAuth } from './useAuth.js'

/**
 * Pages such as Login and Register make no sense for someone already signed
 * in, so we send them to the dashboard (or the page they originally wanted).
 */
export default function PublicOnlyRoute() {
  const { status } = useAuth()
  const location = useLocation()

  if (status === 'loading') {
    return <FullPageLoader label="Checking your session…" />
  }

  if (status === 'authenticated') {
    const from = location.state?.from
    const target = from?.pathname ? `${from.pathname}${from.search || ''}` : '/dashboard'
    return <Navigate to={target} replace />
  }

  return <Outlet />
}
