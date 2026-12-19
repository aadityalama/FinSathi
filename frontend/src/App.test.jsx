import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { getAccessToken, resetClientState } from './api/client.js'
import App from './App.jsx'
import { AuthProvider } from './auth/AuthProvider.jsx'
import { jsonResponse, mockFetch, TEST_USER } from './test/helpers.js'

const DASHBOARD = {
  user: TEST_USER,
  currency: 'NPR',
  summary: { total_income: 0, total_expenses: 0, balance: 0, monthly_budget: 0, savings_goal: 0 },
  note: 'Income, expense, budget and savings modules will fill these totals in future phases.',
}

const csrfOk = () => jsonResponse(200, { csrfToken: 'csrf-1' })
const noSession = () => jsonResponse(401, { detail: 'Refresh token cookie is missing.' })

function renderApp(path) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  )
}

describe('FinSathi app', () => {
  beforeEach(() => {
    resetClientState()
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('redirects visitors without a session from the dashboard to login', async () => {
    mockFetch({ 'GET /auth/csrf/': csrfOk, 'POST /auth/refresh/': noSession })

    renderApp('/dashboard')

    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
  })

  it('restores the session from the refresh cookie after a reload', async () => {
    mockFetch({
      'GET /auth/csrf/': csrfOk,
      'POST /auth/refresh/': () => jsonResponse(200, { access: 'restored' }),
      'GET /auth/me/': () => jsonResponse(200, TEST_USER),
      'GET /dashboard/': () => jsonResponse(200, DASHBOARD),
    })

    renderApp('/dashboard')

    expect(await screen.findByRole('heading', { name: 'Welcome back, Asha' })).toBeInTheDocument()
    // Hero badge renders while loading; the 4 stat-card badges appear once data arrives.
    await waitFor(() => expect(screen.getAllByText('Placeholder')).toHaveLength(5))
    expect(screen.getByText(/All amounts below are placeholders/)).toBeInTheDocument()
  })

  it('shows real API totals and labels every sample section as demo data', async () => {
    mockFetch({
      'GET /auth/csrf/': csrfOk,
      'POST /auth/refresh/': () => jsonResponse(200, { access: 'restored' }),
      'GET /auth/me/': () => jsonResponse(200, TEST_USER),
      'GET /dashboard/': () =>
        jsonResponse(200, { ...DASHBOARD, summary: { ...DASHBOARD.summary, balance: 1234 } }),
    })

    renderApp('/dashboard')

    // The balance comes from GET /dashboard/, not from the design samples.
    expect(await screen.findByText('NPR 1,234')).toBeInTheDocument()
    // Cash flow, transactions, spending and budgets are all marked as samples.
    expect(screen.getAllByText('Demo data')).toHaveLength(4)
    expect(screen.getByRole('table', { name: 'Sample transactions' })).toBeInTheDocument()
    // Unavailable features are labelled, not linked.
    expect(screen.getAllByText('Soon')).toHaveLength(4)
    expect(screen.getByRole('button', { name: 'Notifications (coming soon)' })).toBeDisabled()
  })

  it('shows mobile page dots for the summary cards and marks the selected one', async () => {
    const user = userEvent.setup()
    mockFetch({
      'GET /auth/csrf/': csrfOk,
      'POST /auth/refresh/': () => jsonResponse(200, { access: 'restored' }),
      'GET /auth/me/': () => jsonResponse(200, TEST_USER),
      'GET /dashboard/': () => jsonResponse(200, DASHBOARD),
    })

    renderApp('/dashboard')
    await screen.findByRole('heading', { name: 'Welcome back, Asha' })

    const dots = within(screen.getByRole('group', { name: 'Summary card pages' })).getAllByRole('button')
    expect(dots).toHaveLength(4)
    expect(dots[0]).toHaveAttribute('aria-current', 'true')

    await user.click(screen.getByRole('button', { name: 'Show Monthly budget (3 of 4)' }))
    expect(dots[2]).toHaveAttribute('aria-current', 'true')
    expect(dots[0]).not.toHaveAttribute('aria-current')
  })

  it('shows brand benefits on the sign-in screen instead of a sample balance', async () => {
    mockFetch({
      'GET /auth/csrf/': csrfOk,
      'POST /auth/refresh/': () => jsonResponse(401, { detail: 'No refresh token.' }),
    })

    renderApp('/login')
    await screen.findByRole('heading', { name: 'Welcome back' })

    expect(screen.getByText('Secure by design')).toBeInTheDocument()
    expect(screen.queryByText(/56,160/)).not.toBeInTheDocument()
    expect(screen.queryByText('Demo data')).not.toBeInTheDocument()
  })

  it('switches between light and dark mode and remembers the choice', async () => {
    const user = userEvent.setup()
    document.documentElement.dataset.theme = 'light'
    mockFetch({
      'GET /auth/csrf/': csrfOk,
      'POST /auth/refresh/': () => jsonResponse(200, { access: 'restored' }),
      'GET /auth/me/': () => jsonResponse(200, TEST_USER),
      'GET /dashboard/': () => jsonResponse(200, DASHBOARD),
    })
    renderApp('/dashboard')
    await screen.findByRole('heading', { name: 'Welcome back, Asha' })

    await user.click(screen.getByRole('button', { name: 'Switch to dark mode' }))

    expect(document.documentElement.dataset.theme).toBe('dark')
    expect(window.localStorage.getItem('finsathi-theme')).toBe('dark')
    expect(screen.getByRole('button', { name: 'Switch to light mode' })).toBeInTheDocument()

    window.localStorage.clear()
    document.documentElement.dataset.theme = 'light'
  })

  it('opens and closes the mobile menu', async () => {
    const user = userEvent.setup()
    mockFetch({
      'GET /auth/csrf/': csrfOk,
      'POST /auth/refresh/': () => jsonResponse(200, { access: 'restored' }),
      'GET /auth/me/': () => jsonResponse(200, TEST_USER),
      'GET /dashboard/': () => jsonResponse(200, DASHBOARD),
    })
    renderApp('/dashboard')
    await screen.findByRole('heading', { name: 'Welcome back, Asha' })

    const menuButton = screen.getByRole('button', { name: 'Open menu' })
    await user.click(menuButton)
    expect(menuButton).toHaveAttribute('aria-expanded', 'true')

    await user.keyboard('{Escape}')
    expect(menuButton).toHaveAttribute('aria-expanded', 'false')
    expect(screen.queryByRole('button', { name: 'Close menu' })).not.toBeInTheDocument()
  })

  it('shows client-side validation errors before calling the API', async () => {
    const user = userEvent.setup()
    const { calls } = mockFetch({ 'GET /auth/csrf/': csrfOk, 'POST /auth/refresh/': noSession })
    renderApp('/login')
    await screen.findByRole('heading', { name: 'Welcome back' })

    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(screen.getByText('Email is required.')).toBeInTheDocument()
    expect(screen.getByLabelText('Email address')).toHaveAttribute('aria-invalid', 'true')
    expect(calls.some((call) => call.key === 'POST /auth/login/')).toBe(false)
  })

  it('shows the server error for wrong credentials', async () => {
    const user = userEvent.setup()
    mockFetch({
      'GET /auth/csrf/': csrfOk,
      'POST /auth/refresh/': noSession,
      'POST /auth/login/': () => jsonResponse(401, { detail: 'Invalid email or password.' }),
    })
    renderApp('/login')
    await screen.findByRole('heading', { name: 'Welcome back' })

    await user.type(screen.getByLabelText('Email address'), 'asha@example.com')
    await user.type(screen.getByLabelText('Password'), 'wrong-password')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid email or password.')
  })

  it('logs in and opens the dashboard', async () => {
    const user = userEvent.setup()
    mockFetch({
      'GET /auth/csrf/': csrfOk,
      'POST /auth/refresh/': noSession,
      'POST /auth/login/': () => jsonResponse(200, { access: 'access-1', user: TEST_USER }),
      'GET /dashboard/': () => jsonResponse(200, DASHBOARD),
    })
    renderApp('/login')
    await screen.findByRole('heading', { name: 'Welcome back' })

    await user.type(screen.getByLabelText('Email address'), 'asha@example.com')
    await user.type(screen.getByLabelText('Password'), 'Kathmandu#2026')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(await screen.findByRole('heading', { name: 'Welcome back, Asha' })).toBeInTheDocument()
    expect(window.localStorage.length).toBe(0)
    expect(window.sessionStorage.length).toBe(0)
  })

  it('logs out and returns to the login page with a message', async () => {
    const user = userEvent.setup()
    mockFetch({
      'GET /auth/csrf/': csrfOk,
      'POST /auth/refresh/': () => jsonResponse(200, { access: 'restored' }),
      'GET /auth/me/': () => jsonResponse(200, TEST_USER),
      'GET /dashboard/': () => jsonResponse(200, DASHBOARD),
      'POST /auth/logout/': () => jsonResponse(200, { detail: 'Logged out successfully.' }),
    })
    renderApp('/dashboard')
    await screen.findByRole('heading', { name: 'Welcome back, Asha' })

    await user.click(screen.getByRole('button', { name: 'Log out' }))

    expect(await screen.findByText('You have been logged out securely.')).toBeInTheDocument()
    expect(getAccessToken()).toBeNull()
  })

  it('maps registration field errors from the API', async () => {
    const user = userEvent.setup()
    mockFetch({
      'GET /auth/csrf/': csrfOk,
      'POST /auth/refresh/': noSession,
      'POST /auth/register/': () =>
        jsonResponse(400, { email: ['An account with this email already exists.'] }),
    })
    renderApp('/register')
    await screen.findByRole('heading', { name: 'Create your account' })

    await user.type(screen.getByLabelText('Email address'), 'asha@example.com')
    await user.type(screen.getByLabelText('Password'), 'Kathmandu#2026')
    await user.type(screen.getByLabelText('Confirm password'), 'Kathmandu#2026')
    await user.click(screen.getByRole('button', { name: 'Create account' }))

    expect(await screen.findByText('An account with this email already exists.')).toBeInTheDocument()
  })

  it('shows an invalid-link message when the reset link is incomplete', async () => {
    mockFetch({ 'GET /auth/csrf/': csrfOk, 'POST /auth/refresh/': noSession })

    renderApp('/reset-password')

    expect(await screen.findByRole('heading', { name: 'Reset link not valid' })).toBeInTheDocument()
  })

  it('shows the 404 page for unknown routes', async () => {
    mockFetch({ 'GET /auth/csrf/': csrfOk, 'POST /auth/refresh/': noSession })

    renderApp('/this-page-does-not-exist')

    expect(screen.getByRole('heading', { name: 'Page not found' })).toBeInTheDocument()
    await waitFor(() => expect(screen.getByRole('link', { name: /Go to sign in/ })).toBeInTheDocument())
  })
})
