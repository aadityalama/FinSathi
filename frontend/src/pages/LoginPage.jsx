import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/useAuth.js'
import Alert from '../components/Alert.jsx'
import Button from '../components/Button.jsx'
import FormField from '../components/FormField.jsx'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'
import { useForm } from '../hooks/useForm.js'
import { validateLoginForm } from '../utils/validation.js'

export default function LoginPage() {
  useDocumentTitle('Log in')
  const { login, flash, clearFlash } = useAuth()

  // Show a one-time message (e.g. "Account created") and then forget it.
  const [notice] = useState(() => flash)
  useEffect(() => {
    clearFlash()
  }, [clearFlash])

  const { values, errors, setErrors, handleChange } = useForm({
    email: notice?.email || '',
    password: '',
  })
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (event) => {
    event.preventDefault()
    setFormError('')

    const clientErrors = validateLoginForm(values)
    if (Object.keys(clientErrors).length) {
      setErrors(clientErrors)
      return
    }

    setSubmitting(true)
    try {
      // On success AuthProvider marks the user as signed in and
      // PublicOnlyRoute redirects to the dashboard (or the page they wanted).
      await login(values.email.trim(), values.password)
    } catch (error) {
      setErrors(error.fieldErrors || {})
      setFormError(error.message)
      setSubmitting(false)
    }
  }

  return (
    <>
      <div className="auth-card__header">
        <h1 className="auth-card__title">Welcome back</h1>
        <p className="auth-card__subtitle">Log in to continue managing your finances.</p>
      </div>

      {notice && !formError && <Alert type={notice.type}>{notice.text}</Alert>}
      {formError && <Alert type="error">{formError}</Alert>}

      <form className="form" onSubmit={handleSubmit} noValidate>
        <FormField
          label="Email address"
          name="email"
          type="email"
          value={values.email}
          onChange={handleChange}
          error={errors.email}
          autoComplete="email"
          inputMode="email"
          placeholder="name@example.com"
          required
        />
        <FormField
          label="Password"
          name="password"
          type="password"
          value={values.password}
          onChange={handleChange}
          error={errors.password}
          autoComplete="current-password"
          required
        />
        <div className="form__row form__row--end">
          <Link to="/forgot-password" className="link">
            Forgot password?
          </Link>
        </div>
        <Button type="submit" block loading={submitting} loadingText="Logging in…">
          Log in
        </Button>
      </form>

      <p className="auth-card__footer">
        New to FinSathi?{' '}
        <Link to="/register" className="link">
          Create an account
        </Link>
      </p>
    </>
  )
}
