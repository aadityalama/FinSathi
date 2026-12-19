import { useState } from 'react'
import { Link } from 'react-router-dom'
import { forgotPassword } from '../api/auth.js'
import Alert from '../components/Alert.jsx'
import Button from '../components/Button.jsx'
import FormField from '../components/FormField.jsx'
import Icon from '../components/Icon.jsx'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'
import { useForm } from '../hooks/useForm.js'
import { compactErrors, validateEmail } from '../utils/validation.js'

function BackToSignIn() {
  return (
    <Link to="/login" className="link auth-card__back">
      <Icon name="arrowLeft" size={16} />
      Back to sign in
    </Link>
  )
}

export default function ForgotPasswordPage() {
  useDocumentTitle('Forgot password')
  const { values, errors, setErrors, handleChange } = useForm({ email: '' })
  const [formError, setFormError] = useState('')
  const [sentTo, setSentTo] = useState('')
  const [serverMessage, setServerMessage] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [resent, setResent] = useState(false)

  const send = async (email) => {
    const data = await forgotPassword(email)
    // The server sends the same message whether or not the email exists.
    setServerMessage(data.detail)
    setSentTo(email)
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    setFormError('')

    const clientErrors = compactErrors({ email: validateEmail(values.email) })
    if (Object.keys(clientErrors).length) {
      setErrors(clientErrors)
      return
    }

    setSubmitting(true)
    try {
      await send(values.email.trim())
    } catch (error) {
      setErrors(error.fieldErrors || {})
      setFormError(error.message)
    } finally {
      setSubmitting(false)
    }
  }

  const handleResend = async () => {
    setSubmitting(true)
    setFormError('')
    try {
      await send(sentTo)
      setResent(true)
    } catch (error) {
      setFormError(error.message)
    } finally {
      setSubmitting(false)
    }
  }

  if (sentTo) {
    return (
      <div className="auth-card__stack">
        <div>
          <BackToSignIn />
          <span className="auth-card__badge auth-card__badge--success" aria-hidden="true">
            <Icon name="mail" size={24} />
          </span>
          <div className="auth-card__header">
            <h1 className="auth-card__title t-h1">Check your inbox</h1>
            <p className="auth-card__subtitle t-body-l">
              If an account exists for <strong>{sentTo}</strong>, we&apos;ve sent a secure reset
              link. It expires in 15 minutes and works only once.
            </p>
            {serverMessage && <p className="sr-only">{serverMessage}</p>}
          </div>
        </div>

        {formError && <Alert type="error">{formError}</Alert>}
        {resent && !formError && <Alert type="success">A new link is on its way.</Alert>}

        <Link to="/login" className="btn btn--secondary btn--block">
          Back to sign in
        </Link>
        <p className="auth-card__footer">
          Didn&apos;t get it?{' '}
          <button
            type="button"
            className="link link--button"
            onClick={handleResend}
            disabled={submitting}
          >
            {submitting ? 'Sending…' : 'Resend link'}
          </button>
        </p>

        {import.meta.env.DEV && (
          <Alert type="info" title="Development mode">
            The reset link is printed in the Django server terminal, not emailed.
          </Alert>
        )}
      </div>
    )
  }

  return (
    <div className="auth-card__stack">
      <div>
        <BackToSignIn />
        <span className="auth-card__badge" aria-hidden="true">
          <Icon name="key" size={24} />
        </span>
        <div className="auth-card__header">
          <h1 className="auth-card__title t-h1">Forgot your password?</h1>
          <p className="auth-card__subtitle t-body-l">
            Enter your account email and we&apos;ll send you a secure link to choose a new
            password.
          </p>
        </div>
      </div>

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
        <Button type="submit" block loading={submitting} loadingText="Sending link…">
          Send reset link
          <Icon name="mail" size={18} />
        </Button>
      </form>

      <p className="subtle t-body-s">
        For your security we show the same message whether or not the email is registered.
      </p>
    </div>
  )
}
