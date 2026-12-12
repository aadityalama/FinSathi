import { useContext } from 'react'
import { AuthContext } from './context.js'

/** Read the signed-in user and auth actions from any component. */
export function useAuth() {
  const value = useContext(AuthContext)
  if (!value) {
    throw new Error('useAuth must be used inside <AuthProvider>.')
  }
  return value
}
