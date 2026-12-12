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

export default function ForgotPasswordPage() {
  useDocumentTitle('Forgot password')
  const { values, errors, setErrors, handleChange } = useForm({ email: '' })
  const [formError, setFormError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')
  const [submitting, setSubmitting] = useState(false)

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
      const data = await forgotPassword(values.email.trim())
      // The server sends the same message whether or not the email exists.
      setSuccessMessage(data.detail)
    } catch (error) {
      setErrors(error.fieldErrors || {})
      setFormError(error.message)
    } finally {
      setSubmitting(false)
    }
  }

  if (successMessage) {
    return (
      <div className="auth-success">
        <span className="auth-success__icon">
          <Icon name="mail" size={26} />
        </span>
        <h1 className="auth-card__title">Check your email</h1>
        <p className="auth-card__subtitle">{successMessage}</p>
        <p className="muted small">The link expires in 15 minutes and can be used only once.</p>
        {import.meta.env.DEV && (
          <Alert type="info" title="Local development">
            Emails are not really sent yet. Copy the reset link printed in the Django server
            terminal. The terminal shows it encoded: change every <code>=3D</code> to{' '}
            <code>=</code>, and join the line that ends with <code>=</code> to the next line
            (removing that last <code>=</code>).
          </Alert>
        )}
        <Link to="/login" className="btn btn--secondary btn--block">
          <Icon name="arrowLeft" size={18} />
          <span>Back to log in</span>
        </Link>
      </div>
    )
  }

  return (
    <>
      <div className="auth-card__header">
        <h1 className="auth-card__title">Forgot your password?</h1>
        <p className="auth-card__subtitle">
          Enter the email you registered with and we will send you a secure reset link.
        </p>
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
        </Button>
      </form>

      <p className="auth-card__footer">
        Remembered it?{' '}
        <Link to="/login" className="link">
          Back to log in
        </Link>
      </p>
    </>
  )
}
