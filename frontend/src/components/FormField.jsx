import { useState } from 'react'
import Icon from './Icon.jsx'

/**
 * Accessible labelled input.
 *  - The <label> is linked to the input with htmlFor/id.
 *  - Hints and errors are linked with aria-describedby.
 *  - aria-invalid tells screen readers when the value has a problem.
 *  - type="password" adds a Show/Hide button.
 */
export default function FormField({
  label,
  name,
  type = 'text',
  value,
  onChange,
  error,
  hint,
  optional = false,
  id,
  ...inputProps
}) {
  const [revealed, setRevealed] = useState(false)
  const inputId = id || `field-${name}`
  const hintId = hint ? `${inputId}-hint` : undefined
  const errorId = error ? `${inputId}-error` : undefined
  const describedBy = [errorId, hintId].filter(Boolean).join(' ') || undefined
  const isPassword = type === 'password'

  return (
    <div className={`field ${error ? 'field--invalid' : ''}`.trim()}>
      <label className="field__label" htmlFor={inputId}>
        {label}
        {optional && <span className="field__optional">Optional</span>}
      </label>
      <div className="field__control">
        <input
          id={inputId}
          name={name}
          type={isPassword && revealed ? 'text' : type}
          value={value}
          onChange={onChange}
          className="field__input"
          aria-invalid={error ? 'true' : undefined}
          aria-describedby={describedBy}
          {...inputProps}
        />
        {isPassword && (
          <button
            type="button"
            className="field__toggle"
            onClick={() => setRevealed((shown) => !shown)}
            aria-label={revealed ? `Hide ${label.toLowerCase()}` : `Show ${label.toLowerCase()}`}
            aria-pressed={revealed}
            aria-controls={inputId}
          >
            <Icon name={revealed ? 'eyeOff' : 'eye'} size={18} />
          </button>
        )}
      </div>
      {error && (
        <p className="field__error" id={errorId}>
          <Icon name="alert" size={14} />
          <span>{error}</span>
        </p>
      )}
      {hint && (
        <p className="field__hint" id={hintId}>
          {hint}
        </p>
      )}
    </div>
  )
}
