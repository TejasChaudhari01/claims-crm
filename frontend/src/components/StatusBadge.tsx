import { statusTone } from '../format'

const tones: Record<string, string> = {
  ok: 'bg-[#e8f6ee] text-[var(--ok)]',
  danger: 'bg-[#fdeceb] text-[var(--danger)]',
  warn: 'bg-[#fff4e5] text-[var(--warn)]',
  teal: 'bg-[#e7f3f2] text-[var(--teal-mid)]',
  muted: 'bg-[#eef1f0] text-[var(--muted)]',
}

export function StatusBadge({ status }: { status: string }) {
  return (
    <span className={`inline-flex rounded-md px-2 py-1 text-xs font-semibold ${tones[statusTone(status)]}`}>
      {status}
    </span>
  )
}

export function DeadlineBadge({
  days,
  known,
}: {
  days: number | null | undefined
  known: boolean
}) {
  const label =
    !known || days === null || days === undefined
      ? { text: 'Unknown', className: tones.muted }
      : days < 0
        ? { text: `${Math.abs(days)}d overdue`, className: tones.danger }
        : days <= 14
          ? { text: `${days}d left`, className: tones.warn }
          : { text: `${days}d left`, className: tones.ok }

  return <span className={`inline-flex rounded-md px-2 py-1 text-xs font-semibold ${label.className}`}>{label.text}</span>
}
