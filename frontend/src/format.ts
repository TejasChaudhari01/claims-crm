export function money(value: string | number | null | undefined) {
  const n = Number(value || 0)
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(n)
}

export function shortDate(value: string | null | undefined) {
  if (!value) return '—'
  const d = new Date(value.length <= 10 ? `${value}T00:00:00` : value)
  if (Number.isNaN(d.getTime())) return value
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

export function deadlineLabel(days: number | null | undefined, known: boolean) {
  if (!known || days === null || days === undefined) return { text: 'Deadline unknown', tone: 'muted' as const }
  if (days < 0) return { text: `${Math.abs(days)}d overdue`, tone: 'danger' as const }
  if (days === 0) return { text: 'Due today', tone: 'danger' as const }
  if (days <= 14) return { text: `${days}d left`, tone: 'warn' as const }
  return { text: `${days}d left`, tone: 'ok' as const }
}

export function statusTone(status: string) {
  switch (status) {
    case 'Paid':
      return 'ok'
    case 'Denied - Final':
      return 'danger'
    case 'Appealed':
      return 'warn'
    case 'In Review':
      return 'teal'
    default:
      return 'muted'
  }
}
