/** Display helpers shared by several pages. */

export function formatCurrency(amount, currency = 'NPR') {
  const value = Number(amount) || 0
  try {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency,
      currencyDisplay: 'code',
      minimumFractionDigits: 0,
      maximumFractionDigits: 2,
    })
      .format(value)
      .replace(/ /g, ' ')
  } catch {
    return `${currency} ${value.toFixed(2)}`
  }
}

/** Whole-number amount with Indian/Nepali digit grouping, e.g. 125000 → "1,25,000". */
export function formatNumber(amount) {
  return new Intl.NumberFormat('en-IN', { maximumFractionDigits: 0 }).format(Number(amount) || 0)
}

/** "Sunday, 14 Dec 2026" */
export function formatLongDate(date = new Date()) {
  return new Intl.DateTimeFormat('en-GB', {
    weekday: 'long',
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  }).format(date)
}

/** "December 2026" */
export function formatMonthYear(date = new Date()) {
  return new Intl.DateTimeFormat('en-GB', { month: 'long', year: 'numeric' }).format(date)
}

/** Short month names for the last `count` months, oldest first. */
export function lastMonths(count, date = new Date()) {
  return Array.from({ length: count }, (_, index) => {
    const month = new Date(date.getFullYear(), date.getMonth() - (count - 1 - index), 1)
    // Figma uses 3-letter labels; en-GB would give "Sept".
    return new Intl.DateTimeFormat('en-GB', { month: 'short' }).format(month).slice(0, 3)
  })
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
