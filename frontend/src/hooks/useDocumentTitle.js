import { useEffect } from 'react'
import { APP_NAME } from '../config.js'

/** Sets the browser tab title, e.g. "Login · FinSathi". */
export function useDocumentTitle(title) {
  useEffect(() => {
    document.title = title ? `${title} · ${APP_NAME}` : APP_NAME
  }, [title])
}
