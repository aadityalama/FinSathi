import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { resetPassword } from '../api/auth.js'
import { useAuth } from '../auth/useAuth.js'
import Alert from '../components/Alert.jsx'
import Button from '../components/Button.jsx'
import FormField from '../components/FormField.jsx'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'
import { useForm } from '../hooks/useForm.js'
import { PASSWORD_HINT, validateResetForm } from '../utils/validation.js'

export default function ResetPasswordPage() {
  useDocumentTitle('Reset password')
  const navigate = useNavigate()
  const { endSession } = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()

  // Read uid + token from the emailed link once, then remove them from the
  // address bar so the secret token is not left in browser history.
  const [link] = useState(() => ({
    uid: searchParams.get('uid') || '',
    token: searchParams.get('token') || '',
  }))
  useEffect(() => {
    if (searchParams.has('uid') || searchParams.has('token')) {
      setSearchParams({}, { replace: true })
    }
  }, [searchParams, setSearchParams])

  const { values, errors, setErrors, handleChange } = useForm({
    new_password: '',
    new_password_confirm: '',
  })
  const [formError, setFormError] = useState('')
  const [linkInvalid, setLinkInvalid] = useState(!link.uid || !link.token)
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (event) => {
    event.preventDefault()
    setFormError('')

    const clientErrors = validateResetForm(values)
    if (Object.keys(clientErrors).length) {
      setErrors(clientErrors)
      return
    }

    setSubmitting(true)
    try {
      await resetPassword({ uid: link.uid, token: link.token, ...values })
      // The server logged out every device, so end any session here as well.
      endSession({
        type: 'success',
        text: 'Your password has been reset. Please log in with your new password.',
      })
      navigate('/login', { replace: true })
    } catch (error) {
      const { token, uid, ...fieldErrors } = error.fieldErrors || {}
      if (token || uid) {
        setLinkInvalid(true)
      } else {
        setErrors(fieldErrors)
        setFormError(error.message)
      }
      setSubmitting(false)
    }
  }

  if (linkInvalid) {
    return (
      <>
        <div className="auth-card__header">
          <h1 className="auth-card__title">Reset link not valid</h1>
          <p className="auth-card__subtitle">
            This password reset link is invalid, has expired, or has already been used.
          </p>
        </div>
        <Alert type="warning">
          Reset links expire after 15 minutes and work only once. Request a new link to continue.
        </Alert>
        <Link to="/forgot-password" className="btn btn--primary btn--block">
          Request a new link
        </Link>
        <p className="auth-card__footer">
          <Link to="/login" className="link">
            Back to log in
          </Link>
        </p>
      </>
    )
  }

  return (
    <>
      <div className="auth-card__header">
        <h1 className="auth-card__title">Choose a new password</h1>
        <p className="auth-card__subtitle">
          For your security, all devices will be logged out after the reset.
        </p>
      </div>

      {formError && <Alert type="error">{formError}</Alert>}

      <form className="form" onSubmit={handleSubmit} noValidate>
        <FormField
          label="New password"
          name="new_password"
          type="password"
          value={values.new_password}
          onChange={handleChange}
          error={errors.new_password}
          hint={PASSWORD_HINT}
          autoComplete="new-password"
          required
        />
        <FormField
          label="Confirm new password"
          name="new_password_confirm"
          type="password"
          value={values.new_password_confirm}
          onChange={handleChange}
          error={errors.new_password_confirm}
          autoComplete="new-password"
          required
        />
        <Button type="submit" block loading={submitting} loadingText="Resetting password…">
          Reset password
        </Button>
      </form>
    </>
  )
}
