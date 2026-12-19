/**
 * SAMPLE CONTENT ONLY — never real user data.
 *
 * The FinSathi API does not yet have transactions, budgets or category
 * spending (they arrive with the Income/Expense/Budget modules). Until then the
 * dashboard shows these figures from the approved Figma design as clearly
 * labelled "Demo data" previews. Real totals always come from GET /dashboard/.
 */

export const SAMPLE_CASH_FLOW = [
  { income: 138000, expenses: 82000 },
  { income: 134000, expenses: 88000 },
  { income: 142000, expenses: 84000 },
  { income: 160000, expenses: 110000 },
  { income: 144000, expenses: 98000 },
  { income: 148500, expenses: 92340 },
]

export const SAMPLE_CASH_FLOW_MAX = 160000

export const SAMPLE_TRANSACTIONS = [
  { date: '14 Dec', text: 'Salary — Himalayan Tech Pvt. Ltd.', category: 'Salary', amount: 125000, income: true },
  { date: '13 Dec', text: 'Bhatbhateni Supermarket', category: 'Groceries', amount: 6840 },
  { date: '12 Dec', text: 'NEA electricity bill', category: 'Utilities', amount: 2315 },
  { date: '11 Dec', text: 'Pathao ride — Thamel', category: 'Transport', amount: 420 },
  { date: '10 Dec', text: 'Freelance design — Upwork', category: 'Freelance', amount: 23500, income: true },
  { date: '09 Dec', text: 'KUKL water bill', category: 'Utilities', amount: 640 },
  { date: '08 Dec', text: 'Daraz — study books', category: 'Education', amount: 3200 },
]

export const SAMPLE_SPENDING = {
  total: 92340,
  categories: [
    { label: 'Housing & rent', pct: 32, color: 'var(--chart-1)' },
    { label: 'Groceries', pct: 22, color: 'var(--chart-2)' },
    { label: 'Transport', pct: 14, color: 'var(--chart-3)' },
    { label: 'Dining out', pct: 12, color: 'var(--chart-4)' },
    { label: 'Other', pct: 20, color: 'var(--chart-5)' },
  ],
}

export const SAMPLE_BUDGETS = [
  { label: 'Groceries', spent: 9200, limit: 20000, color: 'var(--chart-1)' },
  { label: 'Dining out', spent: 12900, limit: 15000, color: 'var(--chart-2)' },
  { label: 'Transport', spent: 8450, limit: 8000, color: 'var(--text-danger)' },
  { label: 'Utilities', spent: 4630, limit: 9000, color: 'var(--chart-1)' },
]
