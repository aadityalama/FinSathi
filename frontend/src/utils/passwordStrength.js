/**
 * Rough strength score from 0 (empty) to 4 for the visual meter only.
 * The Django password validators remain the authority on what is accepted.
 */
export function scorePassword(password) {
  if (!password) return 0
  const variety = [/[a-z]/, /[A-Z]/, /\d/, /[^A-Za-z0-9]/].filter((re) => re.test(password)).length
  if (password.length < 8 || /^\d+$/.test(password)) return 1
  if (password.length >= 12 && variety >= 3) return variety === 4 ? 4 : 3
  return variety >= 2 ? 2 : 1
}
