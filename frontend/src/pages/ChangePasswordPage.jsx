import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { changePassword } from '../api/auth.js'
import { useAuth } from '../auth/useAuth.js'
import Alert from '../components/Alert.jsx'
import Button from '../components/Button.jsx'
import FormField from '../components/FormField.jsx'
import Icon from '../components/Icon.jsx'
import PageHeader from '../components/PageHeader.jsx'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'
import { useForm } from '../hooks/useForm.js'
import { PASSWORD_HINT, validateChangePasswordForm } from '../utils/validation.js'

const TIPS = [
  'Use 12 or more characters with a mix of words and numbers.',
  'Never reuse your bank or email password.',
  'FinSathi staff will never ask for your password.',
]

export default function ChangePasswordPage() {
  useDocumentTitle('Change password')
  const navigate = useNavigate()
  const { endSession } = useAuth()
  const { values, errors, setErrors, handleChange } = useForm({
    old_password: '',
    new_password: '',
    new_password_confirm: '',
  })
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (event) => {
    event.preventDefault()
    setFormError('')

    const clientErrors = validateChangePasswordForm(values)
    if (Object.keys(clientErrors).length) {
      setErrors(clientErrors)
      return
    }

    setSubmitting(true)
    try {
      await changePassword(values)
      // The server revoked every refresh token, so the user must log in again.
      // ProtectedRoute sends them to /login, where this message is shown.
      endSession({
        type: 'success',
        text: 'Password changed. For your security, all devices were logged out. Please log in with your new password.',
      })
    } catch (error) {
      setErrors(error.fieldErrors || {})
      setFormError(error.message)
      setSubmitting(false)
    }
  }

  return (
    <div className="page">
      <PageHeader
        eyebrow="Security"
        title="Change password"
        description="Choose a new password for your FinSathi account."
      />

      <div className="cp-columns">
        <section className="card cp-card" aria-label="Change password form">
          <Alert type="info" title="You'll be signed out everywhere">
            After updating, every device — including this one — must sign in again with your new
            password.
          </Alert>

          {formError && <Alert type="error">{formError}</Alert>}

          <form className="form" onSubmit={handleSubmit} noValidate>
            <FormField
              label="Current password"
              name="old_password"
              type="password"
              value={values.old_password}
              onChange={handleChange}
              error={errors.old_password}
              autoComplete="current-password"
              required
            />
            <FormField
              label="New password"
              name="new_password"
              type="password"
              value={values.new_password}
              onChange={handleChange}
              error={errors.new_password}
              hint={values.new_password ? undefined : PASSWORD_HINT}
              showStrength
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
            <div className="form__actions">
              <Button variant="secondary" onClick={() => navigate('/profile')} disabled={submitting}>
                Cancel
              </Button>
              <Button type="submit" loading={submitting} loadingText="Updating password…">
                Update password
                <Icon name="check" size={18} />
              </Button>
            </div>
          </form>
        </section>

        <section className="card" aria-labelledby="tips-heading">
          <div className="card__header">
            <div>
              <h2 id="tips-heading" className="card__title">
                Password tips
              </h2>
              <p className="card__subtitle">Keep your FinSathi account safe</p>
            </div>
          </div>
          <ul className="check-list">
            {TIPS.map((tip) => (
              <li key={tip}>
                <span className="check-list__icon check-list__icon--brand" aria-hidden="true">
                  <Icon name="shield" size={13} />
                </span>
                {tip}
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  )
}
