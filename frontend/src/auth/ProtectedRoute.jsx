import { Navigate, Outlet, useLocation } from 'react-router-dom'
import FullPageLoader from '../components/FullPageLoader.jsx'
import { useAuth } from './useAuth.js'

/** Only signed-in users can see the pages inside this route. */
export default function ProtectedRoute() {
  const { status, signOutReason } = useAuth()
  const location = useLocation()

  if (status === 'loading') {
    return <FullPageLoader label="Restoring your secure session…" />
  }

  if (status !== 'authenticated') {
    // Remember where the user was so we can return after login — but not
    // after a deliberate logout, where the next user should start fresh.
    const state = signOutReason === 'manual' ? undefined : { from: location }
    return <Navigate to="/login" replace state={state} />
  }

  return <Outlet />
}
