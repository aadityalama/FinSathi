import { useState } from 'react'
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

export default function ChangePasswordPage() {
  useDocumentTitle('Change password')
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
    <div className="page page--narrow">
      <PageHeader
        eyebrow="Security"
        title="Change password"
        description="Use a strong password you do not use anywhere else."
      />

      <section className="card">
        <Alert type="info">
          After changing your password you will be logged out on every device, including this
          one.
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
          <div className="form__actions">
            <Button type="submit" loading={submitting} loadingText="Updating password…">
              <Icon name="lock" size={18} />
              Update password
            </Button>
          </div>
        </form>
      </section>
    </div>
  )
}
