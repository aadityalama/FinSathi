/**
 * Quick checks that run in the browser before a form is sent.
 * They give instant feedback, but the Django API remains the real authority:
 * it runs all four Django password validators and returns its own messages.
 */

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export const PASSWORD_HINT =
  'At least 8 characters, not only numbers, not a common password, and not similar to your name or email.'

export function validateEmail(email) {
  const value = (email || '').trim()
  if (!value) return 'Email is required.'
  if (!EMAIL_PATTERN.test(value)) return 'Enter a valid email address, like name@example.com.'
  return ''
}

export function validateRequired(value, label) {
  return value ? '' : `${label} is required.`
}

export function validateNewPassword(password) {
  if (!password) return 'Password is required.'
  if (password.length < 8) return 'Password must be at least 8 characters.'
  if (/^\d+$/.test(password)) return 'Password cannot be entirely numeric.'
  return ''
}

export function validateMatch(password, confirmation) {
  if (!confirmation) return 'Please confirm your password.'
  if (password !== confirmation) return 'Passwords do not match.'
  return ''
}

/** Removes empty messages so `Object.keys(errors).length` means "has errors". */
export function compactErrors(errors) {
  return Object.fromEntries(Object.entries(errors).filter(([, message]) => message))
}

export function validateLoginForm({ email, password }) {
  return compactErrors({
    email: validateEmail(email),
    password: validateRequired(password, 'Password'),
  })
}

export function validateRegisterForm({ email, password, password_confirm }) {
  return compactErrors({
    email: validateEmail(email),
    password: validateNewPassword(password),
    password_confirm: validateMatch(password, password_confirm),
  })
}

export function validateResetForm({ new_password, new_password_confirm }) {
  return compactErrors({
    new_password: validateNewPassword(new_password),
    new_password_confirm: validateMatch(new_password, new_password_confirm),
  })
}

export function validateChangePasswordForm({ old_password, new_password, new_password_confirm }) {
  const errors = {
    old_password: validateRequired(old_password, 'Current password'),
    new_password: validateNewPassword(new_password),
    new_password_confirm: validateMatch(new_password, new_password_confirm),
  }
  if (!errors.new_password && old_password && new_password === old_password) {
    errors.new_password = 'The new password must be different from the current one.'
  }
  return compactErrors(errors)
}
