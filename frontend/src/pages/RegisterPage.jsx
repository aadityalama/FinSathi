import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { register } from '../api/auth.js'
import { useAuth } from '../auth/useAuth.js'
import Alert from '../components/Alert.jsx'
import Button from '../components/Button.jsx'
import FormField from '../components/FormField.jsx'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'
import { useForm } from '../hooks/useForm.js'
import { PASSWORD_HINT, validateRegisterForm } from '../utils/validation.js'

export default function RegisterPage() {
  useDocumentTitle('Create account')
  const navigate = useNavigate()
  const { setFlash } = useAuth()
  const { values, errors, setErrors, handleChange } = useForm({
    first_name: '',
    last_name: '',
    email: '',
    password: '',
    password_confirm: '',
  })
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (event) => {
    event.preventDefault()
    setFormError('')

    const clientErrors = validateRegisterForm(values)
    if (Object.keys(clientErrors).length) {
      setErrors(clientErrors)
      return
    }

    setSubmitting(true)
    try {
      const user = await register({
        ...values,
        email: values.email.trim(),
        first_name: values.first_name.trim(),
        last_name: values.last_name.trim(),
      })
      // Registration does not log the user in, so send them to the login page.
      setFlash({
        type: 'success',
        text: 'Your account has been created. Please log in to continue.',
        email: user.email,
      })
      navigate('/login', { replace: true })
    } catch (error) {
      setErrors(error.fieldErrors || {})
      setFormError(error.message)
      setSubmitting(false)
    }
  }

  return (
    <>
      <div className="auth-card__header">
        <h1 className="auth-card__title">Create your account</h1>
        <p className="auth-card__subtitle">Start your journey to clearer, calmer finances.</p>
      </div>

      {formError && <Alert type="error">{formError}</Alert>}

      <form className="form" onSubmit={handleSubmit} noValidate>
        <div className="form__grid">
          <FormField
            label="First name"
            name="first_name"
            value={values.first_name}
            onChange={handleChange}
            error={errors.first_name}
            autoComplete="given-name"
            optional
          />
          <FormField
            label="Last name"
            name="last_name"
            value={values.last_name}
            onChange={handleChange}
            error={errors.last_name}
            autoComplete="family-name"
            optional
          />
        </div>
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
          hint={PASSWORD_HINT}
          autoComplete="new-password"
          required
        />
        <FormField
          label="Confirm password"
          name="password_confirm"
          type="password"
          value={values.password_confirm}
          onChange={handleChange}
          error={errors.password_confirm}
          autoComplete="new-password"
          required
        />
        <Button type="submit" block loading={submitting} loadingText="Creating account…">
          Create account
        </Button>
      </form>

      <p className="auth-card__footer">
        Already have an account?{' '}
        <Link to="/login" className="link">
          Log in
        </Link>
      </p>
    </>
  )
}
