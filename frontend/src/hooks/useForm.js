import { useCallback, useState } from 'react'

/**
 * Minimal form-state helper.
 * Typing in a field clears that field's error so messages never go stale.
 */
export function useForm(initialValues) {
  const [values, setValues] = useState(initialValues)
  const [errors, setErrors] = useState({})

  const handleChange = useCallback((event) => {
    const { name, value } = event.target
    setValues((previous) => ({ ...previous, [name]: value }))
    setErrors((previous) => {
      if (!previous[name]) return previous
      const next = { ...previous }
      delete next[name]
      return next
    })
  }, [])

  return { values, setValues, errors, setErrors, handleChange }
}
