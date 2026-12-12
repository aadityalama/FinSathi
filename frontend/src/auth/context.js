import { createContext } from 'react'

// Kept in its own file so AuthProvider and useAuth can import it separately.
export const AuthContext = createContext(null)
