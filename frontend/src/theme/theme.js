import { useCallback, useEffect, useState } from 'react'

/**
 * Light / Dark theme.
 *
 * The <html data-theme> attribute switches every colour token in base.css.
 * A small inline script in index.html applies the theme before React loads,
 * so the page never flashes the wrong colours.
 *
 * Only the user's explicit choice is stored (key below). It is a display
 * preference, never account data, and nothing is stored until the user
 * presses the theme button; until then the operating-system setting is used.
 */
export const THEME_STORAGE_KEY = 'finsathi-theme'

function readStoredTheme() {
  try {
    const value = window.localStorage.getItem(THEME_STORAGE_KEY)
    return value === 'light' || value === 'dark' ? value : null
  } catch {
    return null
  }
}

function systemTheme() {
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export function getInitialTheme() {
  return document.documentElement.dataset.theme || readStoredTheme() || systemTheme()
}

export function applyTheme(theme) {
  document.documentElement.dataset.theme = theme
}

export function useTheme() {
  const [theme, setTheme] = useState(getInitialTheme)

  useEffect(() => {
    applyTheme(theme)
  }, [theme])

  // Follow the operating system until the user picks a theme themselves.
  useEffect(() => {
    const query = window.matchMedia?.('(prefers-color-scheme: dark)')
    if (!query?.addEventListener) return undefined
    const onChange = (event) => {
      if (!readStoredTheme()) setTheme(event.matches ? 'dark' : 'light')
    }
    query.addEventListener('change', onChange)
    return () => query.removeEventListener('change', onChange)
  }, [])

  const toggleTheme = useCallback(() => {
    setTheme((current) => {
      const next = current === 'dark' ? 'light' : 'dark'
      try {
        window.localStorage.setItem(THEME_STORAGE_KEY, next)
      } catch {
        // Storage can be blocked (private mode); the toggle still works for this visit.
      }
      return next
    })
  }, [])

  return { theme, toggleTheme }
}
