/** Display helpers shared by several pages. */

export function formatCurrency(amount, currency = 'NPR') {
  const value = Number(amount) || 0
  try {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency,
      currencyDisplay: 'code',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(value)
  } catch {
    return `${currency} ${value.toFixed(2)}`
  }
}

export function formatDate(isoString) {
  if (!isoString) return '—'
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return '—'
  return new Intl.DateTimeFormat('en-GB', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(date)
}

export function getDisplayName(user) {
  if (!user) return ''
  const fullName = [user.first_name, user.last_name].filter(Boolean).join(' ').trim()
  return fullName || user.email
}

export function getFirstName(user) {
  if (!user) return ''
  return user.first_name || user.email?.split('@')[0] || ''
}

export function getInitials(user) {
  if (!user) return '?'
  const letters = [user.first_name, user.last_name]
    .filter(Boolean)
    .map((part) => part.trim()[0])
    .join('')
  return (letters || user.email?.[0] || '?').toUpperCase().slice(0, 2)
}

export function getGreeting(date = new Date()) {
  const hour = date.getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 17) return 'Good afternoon'
  return 'Good evening'
}
