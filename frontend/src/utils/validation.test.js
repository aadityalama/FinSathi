import { describe, expect, it } from 'vitest'
import {
  validateChangePasswordForm,
  validateEmail,
  validateLoginForm,
  validateRegisterForm,
  validateResetForm,
} from './validation.js'

describe('validation', () => {
  it('checks email format', () => {
    expect(validateEmail('')).toBe('Email is required.')
    expect(validateEmail('not-an-email')).toMatch(/valid email/)
    expect(validateEmail(' asha@example.com ')).toBe('')
  })

  it('requires email and password to log in', () => {
    expect(validateLoginForm({ email: '', password: '' })).toEqual({
      email: 'Email is required.',
      password: 'Password is required.',
    })
    expect(validateLoginForm({ email: 'a@b.co', password: 'x' })).toEqual({})
  })

  it('checks new passwords and confirmation on registration', () => {
    expect(
      validateRegisterForm({ email: 'a@b.co', password: '1234567', password_confirm: '1234567' }),
    ).toEqual({ password: 'Password must be at least 8 characters.' })
    expect(
      validateRegisterForm({ email: 'a@b.co', password: '12345678', password_confirm: '12345678' }),
    ).toEqual({ password: 'Password cannot be entirely numeric.' })
    expect(
      validateRegisterForm({ email: 'a@b.co', password: 'Kathmandu#2026', password_confirm: 'nope' }),
    ).toEqual({ password_confirm: 'Passwords do not match.' })
  })

  it('checks reset and change-password forms', () => {
    expect(validateResetForm({ new_password: 'Kathmandu#2026', new_password_confirm: 'Kathmandu#2026' })).toEqual({})
    expect(
      validateChangePasswordForm({
        old_password: 'Kathmandu#2026',
        new_password: 'Kathmandu#2026',
        new_password_confirm: 'Kathmandu#2026',
      }),
    ).toEqual({ new_password: 'The new password must be different from the current one.' })
  })
})
