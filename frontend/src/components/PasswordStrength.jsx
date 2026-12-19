import { scorePassword } from '../utils/passwordStrength.js'
import Icon from './Icon.jsx'

/** Visual guide only (Figma "Password strength"). */

const LABELS = {
  1: 'Too weak · use at least 8 characters, not only numbers',
  2: 'Fair · add more characters or mix letters, numbers and symbols',
  3: 'Strong password · 12+ characters, mixed case and a number',
  4: 'Very strong password',
}

export default function PasswordStrength({ password, id }) {
  const level = scorePassword(password)
  if (!level) return null
  return (
    <div className="strength" data-level={level} id={id}>
      <div className="strength__bars" aria-hidden="true">
        <span className="strength__bar" />
        <span className="strength__bar" />
        <span className="strength__bar" />
        <span className="strength__bar" />
      </div>
      <p className="strength__text" aria-live="polite">
        {level >= 3 && <Icon name="check" size={14} />}
        <span>{LABELS[level]}</span>
      </p>
    </div>
  )
}
