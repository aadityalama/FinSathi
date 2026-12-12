// Central place for values that change between environments.
//
// Vite exposes variables that start with VITE_ through import.meta.env.
// Set VITE_API_BASE_URL in frontend/.env.local (see .env.example).
//
// Important: open the app at http://localhost:5173 and keep the API at
// http://localhost:8000. Mixing "localhost" and "127.0.0.1" makes the browser
// treat them as different sites, and the refresh cookie stops working.

const DEFAULT_API_BASE_URL = 'http://localhost:8000/api/v1'

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || DEFAULT_API_BASE_URL
).replace(/\/+$/, '')

export const APP_NAME = 'FinSathi'
