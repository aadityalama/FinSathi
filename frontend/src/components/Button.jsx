import Spinner from './Spinner.jsx'

/**
 * Reusable button.
 * variant: "primary" | "secondary" | "ghost" | "danger"
 * loading: shows a spinner, disables the button, and announces "busy".
 */
export default function Button({
  children,
  variant = 'primary',
  type = 'button',
  loading = false,
  loadingText,
  disabled = false,
  block = false,
  className = '',
  ...rest
}) {
  const classes = ['btn', `btn--${variant}`, block ? 'btn--block' : '', className]
    .filter(Boolean)
    .join(' ')

  return (
    <button
      type={type}
      className={classes}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...rest}
    >
      {loading && <Spinner size={16} />}
      <span>{loading && loadingText ? loadingText : children}</span>
    </button>
  )
}
